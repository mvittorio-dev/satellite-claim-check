"""Figures for the README: before/after Sentinel-2, radar change, AlphaEarth change.

Runs in GitHub Actions (``figures`` workflow), because the imagery catalogues
are reachable there. For each example claim it also gathers the evidence and
writes the verdict to ``docs/img/cases.json``.

Usage: python examples/case_figures.py data/claims/examples.jsonl docs/img
"""

from __future__ import annotations

import json
import math
import sys
from datetime import timedelta
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.patches import Circle  # noqa: E402

from satcheck.claims import ChangeType, load_claims  # noqa: E402
from satcheck.engine import gather  # noqa: E402
from satcheck.evidence import alphaearth, sentinel1, sentinel2  # noqa: E402
from satcheck.geometry import footprint, masks_lonlat  # noqa: E402
from satcheck.stats import cosine_distance  # noqa: E402
from satcheck.verdict import Thresholds, decide  # noqa: E402

# Reference palette (dataviz skill): sequential blue ramp, orange overlay, text inks
BLUES = LinearSegmentedColormap.from_list(
    "blues", ["#ffffff", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
OVERLAY = "#f47230"
TEXT, TEXT2 = "#191919", "#666666"
plt.rcParams.update({"font.size": 9, "text.color": TEXT, "axes.labelcolor": TEXT2,
                     "axes.edgecolor": "#cccccc", "xtick.color": TEXT2, "ytick.color": TEXT2})

# How much of the scene each case shows in the photos (half width, metres)
PHOTO_HALF_M = {"example-mariupol-theatre": 700, "example-oleshky-flood": 4500}


def true_colour(st, i):
    rgb = np.stack([st.bands[b][i] for b in ("red", "green", "blue")], axis=-1)
    rgb = np.clip(rgb / 0.25, 0, 1) ** (1 / 1.4)
    return np.nan_to_num(rgb, nan=1.0)


def clearest(st, after: bool, view_mask):
    """Index of the clearest date: latest one before, earliest one after."""
    frac = np.array([st.clear[i][view_mask].mean() for i in range(len(st.dates))])
    order = range(len(frac)) if after else range(len(frac) - 1, -1, -1)
    for want in (0.97, 0.9, 0.75):
        for i in order:
            if frac[i] >= want:
                return i, float(frac[i])
    i = int(np.argmax(frac))
    return i, float(frac[i])


def draw_site(ax, fp, patches=True):
    """Claimed site (solid) and, on change maps, the comparison patches (dashed)."""
    circles = [((0.0, 0.0), "-")]
    if patches:
        circles += [(c, (0, (3, 2))) for c in fp.copy_centres()]
    for (px, py), ls in circles:
        ax.add_patch(Circle((px, py), fp.site_m, fill=False, ec="#191919", lw=2.4, ls=ls, alpha=0.55))
        ax.add_patch(Circle((px, py), fp.site_m, fill=False, ec=OVERLAY, lw=1.3, ls=ls))


def scalebar(ax, half_m, km):
    x0 = -half_m * 0.9
    y0 = -half_m * 0.88
    ax.plot([x0, x0 + km * 1000], [y0, y0], color="#191919", lw=4, solid_capstyle="butt")
    ax.plot([x0, x0 + km * 1000], [y0, y0], color="white", lw=2, solid_capstyle="butt")
    ax.text(x0, y0 + half_m * 0.05, f"{km:g} km", color="#191919", fontsize=8,
            bbox=dict(fc="white", ec="none", alpha=0.8, pad=1))


def style(ax, half_m, title):
    ax.set_xlim(-half_m, half_m)
    ax.set_ylim(-half_m, half_m)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title(title, loc="left", fontsize=9.5, color=TEXT)


def radar_map(claim, log):
    by_orbit, site, ring, grid = sentinel1._load(claim)
    if by_orbit is None:
        return None
    need = sentinel1.MIN_POST_BY_TYPE.get(claim.change, sentinel1.MIN_POST)
    stats = [sentinel1.oriented_t(pre, post, claim.change) for pre, post in by_orbit
             if pre["vv"].shape[0] >= sentinel1.MIN_PRE and post["vv"].shape[0] >= need]
    log(f"radar: {len(stats)} usable orbits of {len(by_orbit)}")
    if not stats:
        return None
    t = np.nanmax(np.stack(stats), axis=0)
    return t, grid


def alphaearth_map(claim):
    m = alphaearth.Mosaic()
    fp = footprint(claim)
    years = alphaearth.years_to_compare(claim, m.years)
    if isinstance(years, str):
        return None
    from satcheck.geometry import bbox_lonlat
    box = bbox_lonlat(claim, fp)
    before, lon, lat = m.window(*box, years[0])
    after, _, _ = m.window(*box, years[1])
    d = cosine_distance(np.moveaxis(before, 0, -1), np.moveaxis(after, 0, -1))
    k = 111_320.0
    x = (lon - claim.lon) * k * math.cos(math.radians(claim.lat))
    y = (lat - claim.lat) * k
    return d, (x, y), years


def extent(grid):
    x, y = grid
    dx = abs(x[1] - x[0]) / 2
    dy = abs(y[1] - y[0]) / 2
    return [x.min() - dx, x.max() + dx, y.min() - dy, y.max() + dy]


def run(claims_path: str, out_dir: str) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    summary = {}
    th = Thresholds.from_toml("config/thresholds.toml")
    for c in load_claims(claims_path):
        log = lambda msg, cid=c.claim_id: print(f"[{cid}] {msg}", flush=True)  # noqa: E731
        evs = gather(c, Path("data/evidence"), refresh=True)
        res = decide(c, evs, th)
        from satcheck.verdict import explain
        summary[c.claim_id] = {
            "verdict": res.verdict.value, "reason": res.reason, "explanation": explain(res),
            "evidence": {e.source: {"z": None if math.isnan(e.z) else round(e.z, 2),
                                     "absolute": None if math.isnan(e.absolute) else round(e.absolute, 3),
                                     "usable": e.usable, "reason": e.reason,
                                     **{k: v for k, v in e.details.items() if k != "trace"}}
                         for e in evs}}
        log(f"verdict {res.verdict.value} ({res.reason})")
        if c.claim_id not in PHOTO_HALF_M:
            continue

        fp = footprint(c)
        half = PHOTO_HALF_M[c.claim_id]
        pre = sentinel2.load_stack(c.lon, c.lat, half, c.start - timedelta(days=150),
                                   c.start - timedelta(days=1), log)
        post_days = 12 if c.change is ChangeType.FLOODED else 60
        post = sentinel2.load_stack(c.lon, c.lat, half, c.start, c.end + timedelta(days=post_days), log)
        panels = []
        if pre is not None and post is not None:
            xx, yy = np.meshgrid(pre.x, pre.y)
            view = (np.abs(xx) < half) & (np.abs(yy) < half)
            i, f1 = clearest(pre, False, view)
            j, f2 = clearest(post, True, view)
            log(f"photos: before {pre.dates[i]} ({f1:.0%} clear), after {post.dates[j]} ({f2:.0%} clear)")
            summary[c.claim_id]["photos"] = {"before": str(pre.dates[i]), "after": str(post.dates[j]),
                                            "catalogue": pre.catalogue}
            panels.append(("photo", true_colour(pre, i), (pre.x, pre.y),
                           f"Before: {pre.dates[i]:%d %b %Y}"))
            panels.append(("photo", true_colour(post, j), (post.x, post.y),
                           f"After: {post.dates[j]:%d %b %Y}"))
        rm = radar_map(c, log)
        if rm is not None:
            label = "Radar change, Sentinel-1"
            panels.append(("radar", rm[0], rm[1], label))
        if c.change in (ChangeType.DESTROYED, ChangeType.BUILT):
            am = alphaearth_map(c)
            if am is not None:
                panels.append(("aef", am[0], am[1],
                               f"Year-on-year change, AlphaEarth ({am[2][0]} to {am[2][1]})"))

        fig, axes = plt.subplots(1, len(panels), figsize=(3.6 * len(panels), 4.1),
                                 constrained_layout=True)
        axes = np.atleast_1d(axes)
        for ax, (kind, arr, grid, title) in zip(axes, panels):
            if kind == "photo":
                ax.imshow(arr, extent=extent(grid), interpolation="nearest")
                style(ax, half, title)
                draw_site(ax, fp, patches=False)
                scalebar(ax, half, 0.5 if half < 1500 else 2)
            else:
                vmax = 10 if kind == "radar" else 0.3
                arr = np.clip(arr, 0, None)
                im = ax.imshow(arr, extent=extent(grid), cmap=BLUES, vmin=0, vmax=vmax,
                               interpolation="nearest")
                style(ax, fp.ring_out_m * 1.05, title)
                draw_site(ax, fp, patches=True)
                scalebar(ax, fp.ring_out_m * 1.05, 0.5 if fp.ring_out_m < 2000 else 2)
                cb = fig.colorbar(im, ax=ax, orientation="horizontal", fraction=0.05, pad=0.02,
                                  shrink=0.85)
                cb.set_label("more change →" if kind == "radar" else
                             "more change (cosine distance) →", color=TEXT2, fontsize=8)
                cb.outline.set_visible(False)
        year = c.start.year
        credit = (f"Orange circle: claimed site. Dashed circles: same-size comparison patches. "
                  f"Contains modified Copernicus Sentinel data {year - 1}-{year}.")
        if any(p[0] == "aef" for p in panels):
            credit += " AlphaEarth Foundations embeddings: Google and Google DeepMind (CC BY 4.0)."
        fig.text(0.0, -0.02, credit, fontsize=7, color=TEXT2, ha="left")
        fig.savefig(out / f"{c.claim_id}.png", dpi=150, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        log(f"wrote {out / (c.claim_id + '.png')}")
    (out / "cases.json").write_text(json.dumps(summary, indent=1, default=str))


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
