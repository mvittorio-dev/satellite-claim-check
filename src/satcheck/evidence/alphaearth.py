"""AlphaEarth year-on-year change (annual embeddings, so only year-level timing).

Reads the public GeoZarr mosaic of the AlphaEarth Foundations Satellite
Embedding dataset on Source Cooperative (CC BY 4.0). The reader follows
geofm-italy's ``aef.py``.
"""

from __future__ import annotations

import math

import numpy as np

from ..claims import Claim
from ..geometry import bbox_lonlat, footprint, masks_lonlat
from ..stats import cosine_distance, site_z
from ..verdict import Evidence

MOSAIC_URL = "https://data.source.coop/tge-labs/aef-mosaic"
ATTRIBUTION = ("The AlphaEarth Foundations Satellite Embedding dataset is produced "
               "by Google and Google DeepMind.")
NODATA = -128


def dequantize(values) -> np.ndarray:
    v = np.asarray(values, dtype=np.float32)
    out = np.sign(v) * (v / 127.5) ** 2
    out[np.asarray(values) == NODATA] = np.nan
    return out


class Mosaic:
    def __init__(self, url: str = MOSAIC_URL):
        import zarr
        g = zarr.open_group(url, mode="r")
        self.array = g["embeddings"]
        self.years = [int(y) for y in g["time"][:]]
        attrs = g.attrs.asdict() if hasattr(g.attrs, "asdict") else dict(g.attrs)
        a, _, x0, _, e, y0 = attrs["spatial:transform"]
        self.res_x, self.x0, self.res_y, self.y0 = a, x0, e, y0

    def window(self, west, south, east, north, year, step: int = 1):
        """(64, rows, cols) floats plus 1-D lon and lat of pixel centres.

        ``step`` > 1 reads every n-th pixel, to keep large areas in memory.
        """
        c0 = int(math.floor((west - self.x0) / self.res_x))
        c1 = int(math.floor((east - self.x0) / self.res_x))
        r0 = int(math.floor((north - self.y0) / self.res_y))
        r1 = int(math.floor((south - self.y0) / self.res_y))
        t = self.years.index(year)
        data = dequantize(self.array[t, :, r0:r1 + 1:step, c0:c1 + 1:step])
        lon = self.x0 + (np.arange(c0, c1 + 1, step) + 0.5) * self.res_x
        lat = self.y0 + (np.arange(r0, r1 + 1, step) + 0.5) * self.res_y
        return data, lon, lat


def from_arrays(before: np.ndarray, after: np.ndarray, site: np.ndarray,
                copies: list) -> Evidence:
    """Evidence from two (64, rows, cols) embedding windows and masks."""
    dist = cosine_distance(np.moveaxis(before, 0, -1), np.moveaxis(after, 0, -1))
    s = dist[site]
    s = s[~np.isnan(s)]
    if s.size == 0:
        return Evidence("alphaearth", usable=False, reason="no_valid_pixels")
    return Evidence("alphaearth", z=site_z(dist, site, copies),
                    absolute=float(np.percentile(s, 90)), usable=True,
                    details={"site_pixels": int(s.size)})


def years_to_compare(claim: Claim, available: list[int]) -> tuple[int, int] | str:
    """Which yearly layers to compare, or the reason none can be used.

    The year before the event is compared with the event year if the event is
    in the first half of the year; otherwise with the following year, because
    an annual layer for a late event is mostly made of pre-event images and
    would make a changed site look quiet.
    """
    y = claim.start.year
    after = y if claim.start.month <= 6 else y + 1
    if (y - 1) not in available:
        return "year_not_available"
    if after not in available:
        return "late_in_year" if after == y + 1 and y in available else "year_not_available"
    return (y - 1, after)


def evidence(claim: Claim, mosaic: Mosaic | None = None) -> Evidence:
    m = mosaic or Mosaic()
    years = years_to_compare(claim, m.years)
    if isinstance(years, str):
        return Evidence("alphaearth", usable=False,
                        reason=f"{years}:{m.years[0]}-{m.years[-1]}")
    fp = footprint(claim)
    box = bbox_lonlat(claim, fp)
    step = max(1, int(fp.half_width_m // 4000))   # about 800 x 800 pixels at most
    before, lon, lat = m.window(*box, years[0], step=step)
    after, _, _ = m.window(*box, years[1], step=step)
    site, copies = masks_lonlat(lon, lat, claim.lon, claim.lat, fp)
    ev = from_arrays(before, after, site, copies)
    ev.details.update({"years": list(years), "step": step})
    return ev
