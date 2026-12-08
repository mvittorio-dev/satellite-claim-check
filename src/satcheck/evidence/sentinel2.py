"""Sentinel-2 optical change between cloud-masked median composites.

Index by claim type:
- burned: dNBR = NBR before - NBR after (positive = burn scar)
- flooded: NDWI after - NDWI before (positive = more water)
- destroyed, built, untouched: mean absolute change of B02, B03, B04, B08
  reflectance (any change)

Scenes come from Element 84 Earth Search (Collection 1 L2A) and, if that
returns nothing for a window, from Microsoft Planetary Computer (L2A).
Reflectance is DN x 1e-4 minus 0.1 where the processing baseline adds the
+1000 offset (all of Collection 1; Planetary Computer scenes with baseline
04.00 or later).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np

from ..claims import POST_EXTRA_DAYS as POST_DAYS_BY_TYPE, ChangeType, Claim
from ..geometry import footprint, masks_xy, resolution_m, utm_epsg
from ..stats import nbr, ndwi, site_z
from ..verdict import Evidence

PRE_DAYS = 90
MAX_SCENE_CLOUD = 80          # scene-level filter; the pixel mask does the rest
MAX_SITE_CLOUD = 0.20
CLEAR_SCL = (4, 5, 6, 7, 11)  # vegetation, bare, water, unclassified, snow
BANDS = ("blue", "green", "red", "nir", "swir22")

CATALOGUES = {
    "earth-search": {
        "url": "https://earth-search.aws.element84.com/v1",
        "collection": "sentinel-2-c1-l2a",
        "bands": {"blue": "blue", "green": "green", "red": "red", "nir": "nir",
                  "swir22": "swir22", "scl": "scl"},
    },
    "planetary-computer": {
        "url": "https://planetarycomputer.microsoft.com/api/stac/v1",
        "collection": "sentinel-2-l2a",
        "bands": {"blue": "B02", "green": "B03", "red": "B04", "nir": "B08",
                  "swir22": "B12", "scl": "SCL"},
    },
}


def composite(stack: dict[str, np.ndarray], clear: np.ndarray) -> dict[str, np.ndarray]:
    """Per-band median over clear observations. ``stack`` bands are (time, rows, cols)
    reflectance (0-1); ``clear`` is a boolean (time, rows, cols) mask."""
    out = {}
    for b, v in stack.items():
        w = np.where(clear, v, np.nan)
        with np.errstate(all="ignore"):
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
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
                site: np.ndarray, copies: list) -> Evidence:
    idx = change_index(before, after, change)
    s = idx[site]
    valid = ~np.isnan(s)
    cloud_frac = 1 - valid.mean() if s.size else 1.0
    if cloud_frac > MAX_SITE_CLOUD:
        return Evidence("sentinel2", usable=False, reason="cloud_over_site",
                        details={"site_missing_fraction": round(float(cloud_frac), 3)})
    return Evidence("sentinel2", z=site_z(idx, site, copies),
                    absolute=float(np.percentile(s[valid], 90)), usable=True,
                    details={"site_missing_fraction": round(float(cloud_frac), 3)})


@dataclass
class Stack:
    """Reflectance (time, y, x) per band, clear mask, dates and grid."""
    bands: dict
    clear: np.ndarray
    dates: list
    x: np.ndarray
    y: np.ndarray
    catalogue: str


def _offset(catalogue: str, props: dict) -> float:
    if catalogue == "earth-search":
        return 0.1
    pb = props.get("s2:processing_baseline", "00.00")
    try:
        return 0.1 if float(pb) >= 4.0 else 0.0
    except ValueError:
        return 0.0


def load_stack(lon: float, lat: float, half_width_m: float, start: date, end: date,
               log=print, catalogues: tuple[str, ...] | None = None,
               resolution: float = 10.0) -> Stack | None:  # pragma: no cover - needs network
    """Load all scenes over a square around (lon, lat) between two dates,
    from the first catalogue (in ``catalogues`` order) that has any."""
    import odc.stac
    import pystac_client
    from pyproj import Transformer

    epsg = utm_epsg(lon, lat)
    cx, cy = Transformer.from_crs(4326, epsg, always_xy=True).transform(lon, lat)
    h = half_width_m
    import math
    dlat = h / 111_320.0
    dlon = h / (111_320.0 * math.cos(math.radians(lat)))
    bbox = (lon - dlon, lat - dlat, lon + dlon, lat + dlat)
    for name in catalogues or tuple(CATALOGUES):
        cat = CATALOGUES[name]
        modifier = None
        if name == "planetary-computer":
            import planetary_computer
            modifier = planetary_computer.sign_inplace
        client = pystac_client.Client.open(cat["url"], modifier=modifier)
        items = list(client.search(collections=[cat["collection"]], bbox=bbox,
                                   datetime=f"{start}/{end}").items())
        n_all = len(items)
        items = [it for it in items
                 if it.properties.get("eo:cloud_cover", 0) <= MAX_SCENE_CLOUD]
        log(f"sentinel2 {name}: {n_all} scenes {start}..{end}, {len(items)} under "
            f"{MAX_SCENE_CLOUD}% cloud")
        if not items:
            continue
        b = cat["bands"]
        ds = odc.stac.load(items, bands=list(b.values()), crs=f"EPSG:{epsg}",
                           resolution=resolution, x=(cx - h, cx + h), y=(cy - h, cy + h),
                           groupby="solar_day")
        day_offset = {}
        for it in items:
            day_offset[it.datetime.date()] = _offset(name, it.properties)
        dates = [np.datetime64(t, "D").astype(date) for t in ds.time.values]
        offs = np.array([day_offset.get(d, 0.1) for d in dates])[:, None, None]
        bands = {}
        for k in BANDS:
            dn = ds[b[k]].values.astype("float32")
            refl = dn * 1e-4 - offs
            refl[dn == 0] = np.nan
            bands[k] = refl
        clear = np.isin(ds[b["scl"]].values, CLEAR_SCL)
        return Stack(bands, clear, dates, ds.x.values - cx, ds.y.values - cy, name)
    return None


def evidence(claim: Claim) -> Evidence:  # pragma: no cover - needs network
    """Before and after composites, both from the same catalogue (calibration and
    processing differ between catalogues, so they are never mixed)."""
    fp = footprint(claim)
    windows = ((claim.start - timedelta(days=PRE_DAYS), claim.start - timedelta(days=1)),
               (claim.start, claim.end + timedelta(days=POST_DAYS_BY_TYPE[claim.change])))
    for name in CATALOGUES:
        res = resolution_m(fp)
        pre = load_stack(claim.lon, claim.lat, fp.half_width_m, *windows[0],
                         catalogues=(name,), resolution=res)
        if pre is None:
            continue
        post = load_stack(claim.lon, claim.lat, fp.half_width_m, *windows[1],
                          catalogues=(name,), resolution=res)
        if post is None:
            continue
        before, after = composite(pre.bands, pre.clear), composite(post.bands, post.clear)
        if before["red"].shape != after["red"].shape:
            return Evidence("sentinel2", usable=False, reason="grid_mismatch")
        site, copies = masks_xy(pre.x, pre.y, 0.0, 0.0, fp)
        ev = from_arrays(before, after, claim.change, site, copies)
        ev.details.update({"catalogue": name, "scenes_pre": len(pre.dates),
                           "scenes_post": len(post.dates), "resolution_m": res})
        return ev
    return Evidence("sentinel2", usable=False, reason="no_scenes")
