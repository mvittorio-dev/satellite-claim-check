"""Sentinel-2 optical change between cloud-masked median composites.

Index by claim type:
- burned: dNBR = NBR before - NBR after (positive = burn scar)
- flooded: NDWI after - NDWI before (positive = more water)
- destroyed, built, untouched: mean absolute change of B02, B03, B04, B08
  reflectance (any change)
"""

from __future__ import annotations

from datetime import timedelta

import numpy as np

from ..claims import ChangeType, Claim
from ..geometry import bbox_lonlat, footprint, masks_xy, utm_epsg
from ..stats import nbr, ndwi, site_z
from ..verdict import Evidence

STAC_URL = "https://earth-search.aws.element84.com/v1"
COLLECTION = "sentinel-2-c1-l2a"
PRE_DAYS = 90
POST_EXTRA_DAYS = 30
MAX_SITE_CLOUD = 0.20
# Scene classification classes kept as clear: vegetation, bare, water, unclassified, snow
CLEAR_SCL = (4, 5, 6, 7, 11)
BANDS = ("blue", "green", "red", "nir", "swir22")


def composite(stack: dict[str, np.ndarray], clear: np.ndarray) -> dict[str, np.ndarray]:
    """Per-band median over clear observations. ``stack`` bands are (time, rows, cols)
    reflectance (0-1); ``clear`` is a boolean (time, rows, cols) mask."""
    out = {}
    for b, v in stack.items():
        w = np.where(clear, v, np.nan)
        with np.errstate(all="ignore"):
            out[b] = np.nanmedian(w, axis=0)
    return out


def change_index(before: dict, after: dict, change: ChangeType) -> np.ndarray:
    if change is ChangeType.BURNED:
        return nbr(before["nir"], before["swir22"]) - nbr(after["nir"], after["swir22"])
    if change is ChangeType.FLOODED:
        return ndwi(after["green"], after["nir"]) - ndwi(before["green"], before["nir"])
    diffs = [np.abs(after[b] - before[b]) for b in ("blue", "green", "red", "nir")]
    return np.mean(np.stack(diffs), axis=0)


def from_arrays(before: dict, after: dict, change: ChangeType,
                site: np.ndarray, ring: np.ndarray) -> Evidence:
    idx = change_index(before, after, change)
    s = idx[site]
    valid = ~np.isnan(s)
    cloud_frac = 1 - valid.mean() if s.size else 1.0
    if cloud_frac > MAX_SITE_CLOUD:
        return Evidence("sentinel2", usable=False, reason="cloud_over_site",
                        details={"site_missing_fraction": round(float(cloud_frac), 3)})
    return Evidence("sentinel2", z=site_z(idx, site, ring),
                    absolute=float(np.percentile(s[valid], 90)), usable=True,
                    details={"site_missing_fraction": round(float(cloud_frac), 3)})


def evidence(claim: Claim) -> Evidence:  # pragma: no cover - needs network
    import odc.stac
    import pystac_client
    from pyproj import Transformer

    fp = footprint(claim)
    epsg = utm_epsg(claim.lon, claim.lat)
    cx, cy = Transformer.from_crs(4326, epsg, always_xy=True).transform(claim.lon, claim.lat)
    h = fp.half_width_m
    cat = pystac_client.Client.open(STAC_URL)

    def load(start, end):
        items = list(cat.search(collections=[COLLECTION], bbox=bbox_lonlat(claim, fp),
                                datetime=f"{start}/{end}",
                                query={"eo:cloud_cover": {"lt": 60}}).items())
        if not items:
            return None
        ds = odc.stac.load(items, bands=[*BANDS, "scl"], crs=f"EPSG:{epsg}", resolution=10,
                           x=(cx - h, cx + h), y=(cy - h, cy + h), groupby="solar_day")
        clear = np.isin(ds["scl"].values, CLEAR_SCL)
        # Collection 1 L2A reflectance: scale 1e-4, offset -0.1 (applied by odc if
        # raster:bands metadata is present; otherwise apply here)
        stack = {b: ds[b].values.astype("float32") for b in BANDS}
        if np.nanmax(stack["red"]) > 2:
            stack = {b: v * 1e-4 - 0.1 for b, v in stack.items()}
        return composite(stack, clear), ds

    pre = load(claim.start - timedelta(days=PRE_DAYS), claim.start - timedelta(days=1))
    post = load(claim.start, claim.end + timedelta(days=POST_EXTRA_DAYS))
    if pre is None or post is None:
        return Evidence("sentinel2", usable=False, reason="no_scenes")
    (before, ds), (after, _) = pre, post
    site, ring = masks_xy(ds.x.values, ds.y.values, cx, cy, fp)
    return from_arrays(before, after, claim.change, site, ring)
