"""Evidence pictures for one claim: before/after Sentinel-2, change maps.

Used by the README examples and by the triage report. Needs the ``eo`` extra
and network access to the imagery catalogues (runs in GitHub Actions).

Panels, left to right:
- before and after: the clearest Sentinel-2 dates either side of the claim,
  the claimed site circled;
- a change map with the site and its comparison patches: radar change
  (Sentinel-1) for every type, burn severity (dNBR, Sentinel-2) for
  ``burned``, and year-on-year change (AlphaEarth) for ``destroyed``/``built``.
"""

from __future__ import annotations

import math
from datetime import timedelta
from pathlib import Path

import numpy as np

from .claims import ChangeType, Claim, after_window
from .evidence import alphaearth, sentinel1, sentinel2
from .geometry import Footprint, bbox_lonlat, footprint
from .stats import cosine_distance, nbr

# Reference palette (dataviz skill): sequential blue ramp, orange overlay, text inks
BLUE_STEPS = ["#ffffff", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]
OVERLAY = "#f47230"
TEXT, TEXT2 = "#191919", "#666666"
PHOTO_MAX_PX = 800


def photo_half_m(fp: Footprint) -> float:
    """How much of the scene the photos show (half width, metres)."""
    return float(min(max(700.0, 3 * fp.site_m), 15000.0))


def photo_resolution_m(half_m: float) -> float:
    r = 10.0
    while 2 * half_m / r > PHOTO_MAX_PX * 1.5:
        r *= 2
    return r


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


def extent(grid):
    x, y = grid
    dx = abs(x[1] - x[0]) / 2
    dy = abs(y[1] - y[0]) / 2
    return [x.min() - dx, x.max() + dx, y.min() - dy, y.max() + dy]


def radar_map(claim: Claim, log=print):
    by_orbit, _, _, grid = sentinel1._load(claim)
    if by_orbit is None:
        return None
    need = sentinel1.MIN_POST_BY_TYPE.get(claim.change, sentinel1.MIN_POST)
    stats = [sentinel1.oriented_t(pre, post, claim.change) for pre, post in by_orbit
             if pre["vv"].shape[0] >= sentinel1.MIN_PRE and post["vv"].shape[0] >= need]
    log(f"radar: {len(stats)} usable tracks of {len(by_orbit)}")
    if not stats:
        return None
    return np.nanmax(np.stack(stats), axis=0), grid


def alphaearth_map(claim: Claim):
    m = alphaearth.Mosaic()
    fp = footprint(claim)
    years = alphaearth.years_to_compare(claim, m.years)
    if isinstance(years, str):
        return None
    box = bbox_lonlat(claim, fp)
    step = max(1, int(fp.half_width_m // 4000))   # bound memory for large sites
    before, lon, lat = m.window(*box, years[0], step=step)
    after, _, _ = m.window(*box, years[1], step=step)
    d = cosine_distance(np.moveaxis(before, 0, -1), np.moveaxis(after, 0, -1))
    k = 111_320.0
    x = (lon - claim.lon) * k * math.cos(math.radians(claim.lat))
    y = (lat - claim.lat) * k
    return d, (x, y), years


def case_figure(claim: Claim, out_path: str | Path, log=print) -> dict:
    """Draw the evidence pictures for one claim to ``out_path`` (PNG).

    Returns what was drawn: photo dates and catalogue, and the panel titles.
    Returns ``{"skipped": reason}`` and draws nothing if no panel could be made.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.patches import Circle

    blues = LinearSegmentedColormap.from_list("blues", BLUE_STEPS)
    plt.rcParams.update({"font.size": 9, "text.color": TEXT, "axes.labelcolor": TEXT2,
                         "axes.edgecolor": "#cccccc"})

    def draw_site(ax, fp, patches):
        circles = [((0.0, 0.0), "-")]
        if patches:
            circles += [(c, (0, (3, 2))) for c in fp.copy_centres()]
        for (px, py), ls in circles:
            ax.add_patch(Circle((px, py), fp.site_m, fill=False, ec="#191919", lw=2.4,
                                ls=ls, alpha=0.55))
            ax.add_patch(Circle((px, py), fp.site_m, fill=False, ec=OVERLAY, lw=1.3, ls=ls))

    def scalebar(ax, half_m):
        km = 0.5 if half_m < 1500 else 2 if half_m < 6000 else 5
        x0, y0 = -half_m * 0.9, -half_m * 0.88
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

    fp = footprint(claim)
    half = photo_half_m(fp)
    res = photo_resolution_m(half)
    info: dict = {"panels": []}
    post_days = 12 if claim.change is ChangeType.FLOODED else 60
    pre = sentinel2.load_stack(claim.lon, claim.lat, half, claim.start - timedelta(days=150),
                               claim.start - timedelta(days=1), log, resolution=res)
    post = None
    if pre is not None:
        first, _ = after_window(claim)
        post = sentinel2.load_stack(claim.lon, claim.lat, half, first,
                                    claim.end + timedelta(days=post_days), log,
                                    catalogues=(pre.catalogue,), resolution=res)
    panels = []
    if pre is not None and post is not None:
        xx, yy = np.meshgrid(pre.x, pre.y)
        view = (np.abs(xx) < half) & (np.abs(yy) < half)
        i, f1 = clearest(pre, False, view)
        j, f2 = clearest(post, True, view)
        log(f"photos: before {pre.dates[i]} ({f1:.0%} clear), after {post.dates[j]} ({f2:.0%} clear)")
        info["photos"] = {"before": str(pre.dates[i]), "after": str(post.dates[j]),
                          "catalogue": pre.catalogue, "clear_before": round(f1, 2),
                          "clear_after": round(f2, 2)}
        panels.append(("photo", true_colour(pre, i), (pre.x, pre.y),
                       f"Before: {pre.dates[i]:%d %b %Y}"))
        panels.append(("photo", true_colour(post, j), (post.x, post.y),
                       f"After: {post.dates[j]:%d %b %Y}"))
        if claim.change is ChangeType.BURNED:
            dnbr = (nbr(pre.bands["nir"][i], pre.bands["swir22"][i])
                    - nbr(post.bands["nir"][j], post.bands["swir22"][j]))
            # The burn index means nothing over water: mask dark-NIR pixels
            dnbr[(pre.bands["nir"][i] < 0.08) | (post.bands["nir"][j] < 0.08)] = np.nan
            panels.append(("dnbr", dnbr, (pre.x, pre.y), "Burn severity (dNBR), Sentinel-2"))
    try:
        rm = radar_map(claim, log)
    except Exception as exc:  # a missing radar panel should not lose the photos
        log(f"radar map failed: {type(exc).__name__}: {exc}")
        rm = None
    if rm is not None:
        panels.append(("radar", rm[0], rm[1], "Radar change, Sentinel-1"))
    if claim.change in (ChangeType.DESTROYED, ChangeType.BUILT):
        try:
            am = alphaearth_map(claim)
        except Exception as exc:
            log(f"AlphaEarth map failed: {type(exc).__name__}: {exc}")
            am = None
        if am is not None:
            panels.append(("aef", am[0], am[1],
                           f"Year-on-year change, AlphaEarth ({am[2][0]} to {am[2][1]})"))
    if not panels:
        return {"skipped": "no imagery"}

    fig, axes = plt.subplots(1, len(panels), figsize=(3.6 * len(panels), 4.1),
                             constrained_layout=True)
    axes = np.atleast_1d(axes)
    vmax = {"radar": 10, "aef": 0.3, "dnbr": 0.66}
    label = {"radar": "more change →", "aef": "more change (cosine distance) →",
             "dnbr": "more severe burn →"}
    for ax, (kind, arr, grid, title) in zip(axes, panels):
        info["panels"].append(title)
        if kind == "photo":
            ax.imshow(arr, extent=extent(grid), interpolation="nearest")
            style(ax, half, title)
            draw_site(ax, fp, patches=False)
            scalebar(ax, half)
            continue
        view = half if kind == "dnbr" else fp.ring_out_m * 1.05
        blues.set_bad("#e6e6e6")   # masked (e.g. water in the burn map): light grey
        im = ax.imshow(np.clip(arr, 0, None), extent=extent(grid), cmap=blues, vmin=0,
                       vmax=vmax[kind], interpolation="nearest")
        style(ax, view, title)
        draw_site(ax, fp, patches=kind != "dnbr")
        scalebar(ax, view)
        cb = fig.colorbar(im, ax=ax, orientation="horizontal", fraction=0.05, pad=0.02,
                          shrink=0.85)
        cb.set_label(label[kind], color=TEXT2, fontsize=8)
        cb.outline.set_visible(False)
    year = claim.start.year
    credit = ("Orange circle: claimed site. Dashed circles: same-size comparison patches. "
              f"Contains modified Copernicus Sentinel data {year - 1}-{year}.")
    if any(p[0] == "dnbr" for p in panels):
        credit += " Grey in the burn map: water, masked."
    if any(p[0] == "aef" for p in panels):
        credit += " AlphaEarth Foundations embeddings: Google and Google DeepMind (CC BY 4.0)."
    fig.text(0.0, -0.02, credit, fontsize=7, color=TEXT2, ha="left")
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=110, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    log(f"wrote {out_path}")
    return info
