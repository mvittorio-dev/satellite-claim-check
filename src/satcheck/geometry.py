"""The claimed site and its comparison patches, in metres."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .claims import Claim

MIN_SITE_M = 100.0     # smallest site disc, so a few pixels are always sampled
GAP_M = 1000.0         # gap between the site edge and the comparison patches
MIN_COPIES, MAX_COPIES = 6, 24


@dataclass(frozen=True)
class Footprint:
    """The claimed site (a disc) and same-size comparison patches around it.

    The patches are copies of the site disc, centred on a circle so that each
    is ``GAP_M`` beyond the site edge. Comparing the site with whole patches
    (not scattered pixels) respects the patchiness of real landscapes, so the
    spread does not shrink towards zero for large sites.
    """
    site_m: float
    gap_m: float = GAP_M

    @property
    def copy_dist_m(self) -> float:
        return 2 * self.site_m + self.gap_m

    @property
    def ring_in_m(self) -> float:
        return self.site_m + self.gap_m

    @property
    def ring_out_m(self) -> float:
        return 3 * self.site_m + self.gap_m

    @property
    def half_width_m(self) -> float:
        return self.ring_out_m + 50.0

    @property
    def n_copies(self) -> int:
        k = int(2 * math.pi * self.copy_dist_m // (2 * self.site_m))
        return max(MIN_COPIES, min(MAX_COPIES, k))

    def copy_centres(self) -> list[tuple[float, float]]:
        k, r = self.n_copies, self.copy_dist_m
        return [(r * math.cos(2 * math.pi * i / k), r * math.sin(2 * math.pi * i / k))
                for i in range(k)]


MAX_GRID_PX = 1000     # pixels across the loaded window, to bound memory and time


def resolution_m(fp: Footprint, base_m: float = 10.0, max_px: int = MAX_GRID_PX) -> float:
    """Pixel size for loading imagery: 10 m unless the window would be wider
    than ``max_px`` pixels, then doubled until it fits (20 m, 40 m, ...).

    A 5 km site with its comparison patches spans about 32 km: at 10 m that is
    3,200 x 3,200 pixels per image, too much for a year of radar passes.
    """
    r = base_m
    while 2 * fp.half_width_m / r > max_px:
        r *= 2
    return r


def footprint(claim: Claim) -> Footprint:
    """Site radius = the larger of the geocoding uncertainty and the object's own size."""
    obj = math.sqrt(claim.object_m2 / math.pi) if claim.object_m2 else 0.0
    return Footprint(max(claim.radius_km * 1000.0, obj, MIN_SITE_M))


def masks_xy(x: np.ndarray, y: np.ndarray, cx: float, cy: float,
             fp: Footprint) -> tuple[np.ndarray, list[np.ndarray]]:
    """Site mask and comparison-patch masks on a projected grid.

    ``x``, ``y`` are 1-D pixel-centre coordinates in metres; (cx, cy) is the site centre.
    """
    xx, yy = np.meshgrid(np.asarray(x) - cx, np.asarray(y) - cy)
    site = np.hypot(xx, yy) <= fp.site_m
    copies = [np.hypot(xx - px, yy - py) <= fp.site_m for px, py in fp.copy_centres()]
    return site, copies


def masks_lonlat(lon: np.ndarray, lat: np.ndarray, clon: float, clat: float,
                 fp: Footprint) -> tuple[np.ndarray, list[np.ndarray]]:
    """Same, on a lon/lat grid (equirectangular approximation, fine at these distances)."""
    m_per_deg = 111_320.0
    x = (np.asarray(lon) - clon) * m_per_deg * math.cos(math.radians(clat))
    y = (np.asarray(lat) - clat) * m_per_deg
    return masks_xy(x, y, 0.0, 0.0, fp)


def bbox_lonlat(claim: Claim, fp: Footprint) -> tuple[float, float, float, float]:
    """(west, south, east, north) box that contains the site and its comparison patches."""
    dlat = fp.half_width_m / 111_320.0
    dlon = fp.half_width_m / (111_320.0 * math.cos(math.radians(claim.lat)))
    return (claim.lon - dlon, claim.lat - dlat, claim.lon + dlon, claim.lat + dlat)


def utm_epsg(lon: float, lat: float) -> int:
    zone = int((lon + 180) // 6) + 1
    return (32600 if lat >= 0 else 32700) + zone
