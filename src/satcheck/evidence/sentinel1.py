"""Sentinel-1 radar change, in the style of the Pixel-Wise T-Test.

Method after Ballinger (2024), "Open Access Battle Damage Detection via
Pixel-Wise T-Test on Sentinel-1 Imagery", arXiv:2405.06323. Re-implemented
here (not the authors' code) so it runs on open STAC catalogues instead of
Google Earth Engine.

Pre-period: 12 months before the claim. Post-period: the claim window plus
30 days. Each relative orbit is tested on its own (look geometry differs);
the per-pixel result is the largest value across orbits with enough data.
"""

from __future__ import annotations

from datetime import timedelta

import numpy as np

from ..claims import POST_EXTRA_DAYS as POST_DAYS_BY_TYPE, ChangeType, Claim
from ..geometry import footprint, masks_xy, utm_epsg
from ..stats import anomaly_z, site_z, welch_t
from ..verdict import Evidence

STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"
COLLECTION = "sentinel-1-rtc"
PRE_DAYS = 365
MIN_PRE, MIN_POST = 10, 2
# A flood can be judged from one after-pass: water darkens radar sharply
# against the pixel's own history (anomaly z instead of a two-sample test).
MIN_POST_BY_TYPE = {ChangeType.FLOODED: 1}


def to_db(linear: np.ndarray) -> np.ndarray:
    with np.errstate(divide="ignore", invalid="ignore"):
        out = 10 * np.log10(linear)
    out[~np.isfinite(out)] = np.nan
    return out


def oriented_t(pre: dict[str, np.ndarray], post: dict[str, np.ndarray],
               change: ChangeType) -> np.ndarray:
    """Per-pixel statistic oriented so that larger = the claimed change.

    ``pre``/``post`` map polarisation ("vv", "vh") to (time, rows, cols) dB stacks.
    Floods darken radar (specular water), so for ``flooded`` the statistic is
    minus the VV t-value. For other types any change counts: max |t| over VV, VH.
    """
    if change is ChangeType.FLOODED:
        if post["vv"].shape[0] < 2:
            return -anomaly_z(pre["vv"], post["vv"])
        return -welch_t(pre["vv"], post["vv"])
    ts = [np.abs(welch_t(pre[p], post[p])) for p in ("vv", "vh") if p in pre]
    return np.nanmax(np.stack(ts), axis=0)


def from_arrays(by_orbit: list[tuple[dict, dict]], change: ChangeType,
                site: np.ndarray, copies: list) -> Evidence:
    """Evidence from per-orbit (pre, post) stacks on a common grid."""
    stats, counts = [], []
    for pre, post in by_orbit:
        n_pre, n_post = pre["vv"].shape[0], post["vv"].shape[0]
        counts.append((n_pre, n_post))
        if n_pre >= MIN_PRE and n_post >= MIN_POST_BY_TYPE.get(change, MIN_POST):
            stats.append(oriented_t(pre, post, change))
    if not stats:
        return Evidence("sentinel1", usable=False, reason="too_few_acquisitions",
                        details={"counts": counts})
    t = np.nanmax(np.stack(stats), axis=0)
    s = t[site]
    s = s[~np.isnan(s)]
    if s.size == 0:
        return Evidence("sentinel1", usable=False, reason="no_valid_pixels")
    return Evidence("sentinel1", z=site_z(t, site, copies),
                    absolute=float(np.percentile(s, 90)), usable=True,
                    details={"orbits_used": len(stats), "counts": counts})


def _load(claim: Claim):  # pragma: no cover - needs network (runs in Actions)
    import odc.stac
    import planetary_computer
    import pystac_client
    from pyproj import Transformer

    from ..geometry import bbox_lonlat

    fp = footprint(claim)
    pre_start = claim.start - timedelta(days=PRE_DAYS)
    post_end = claim.end + timedelta(days=POST_DAYS_BY_TYPE[claim.change])
    epsg = utm_epsg(claim.lon, claim.lat)
    cx, cy = Transformer.from_crs(4326, epsg, always_xy=True).transform(claim.lon, claim.lat)
    h = fp.half_width_m
    cat = pystac_client.Client.open(STAC_URL, modifier=planetary_computer.sign_inplace)
    items = list(cat.search(collections=[COLLECTION], bbox=bbox_lonlat(claim, fp),
                            datetime=f"{pre_start}/{post_end}").items())
    if not items:
        return None, None, None, None
    groups: dict = {}
    for it in items:
        groups.setdefault(it.properties.get("sat:relative_orbit"), []).append(it)
    by_orbit, site, copies, grid = [], None, None, None
    start = np.datetime64(claim.start)
    for orbit_items in groups.values():
        # Load each relative orbit on its own so passes with different look
        # geometry are never merged; same grid for all orbits.
        ds = odc.stac.load(orbit_items, bands=["vv", "vh"], crs=f"EPSG:{epsg}",
                           resolution=10, x=(cx - h, cx + h), y=(cy - h, cy + h),
                           groupby="solar_day")
        if site is None:
            site, copies = masks_xy(ds.x.values, ds.y.values, cx, cy, fp)
            grid = (ds.x.values - cx, ds.y.values - cy)
        when = ds.time.values.astype("datetime64[D]")
        pre = {p: to_db(ds[p].values[when < start]) for p in ("vv", "vh")}
        post = {p: to_db(ds[p].values[when >= start]) for p in ("vv", "vh")}
        by_orbit.append((pre, post))
    return by_orbit, site, copies, grid


def evidence(claim: Claim) -> Evidence:  # pragma: no cover - needs network
    by_orbit, site, copies, _ = _load(claim)
    if by_orbit is None:
        return Evidence("sentinel1", usable=False, reason="no_scenes")
    return from_arrays(by_orbit, claim.change, site, copies)
