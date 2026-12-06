"""Site and ring around a claim, in metres."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .claims import Claim

MIN_SITE_M = 100.0     # smallest site disc, so a few pixels are always sampled
RING_GAP_M = 1000.0    # ring starts this far beyond the site edge
RING_WIDTH_M = 2000.0  # and is this wide


@dataclass(frozen=True)
class Footprint:
    site_m: float
    ring_in_m: float
    ring_out_m: float

    @property
    def half_width_m(self) -> float:
        return self.ring_out_m


def footprint(claim: Claim) -> Footprint:
    """Site radius = the larger of the geocoding uncertainty and the object's own size."""
    obj = math.sqrt(claim.object_m2 / math.pi) if claim.object_m2 else 0.0
    site = max(claim.radius_km * 1000.0, obj, MIN_SITE_M)
    return Footprint(site, site + RING_GAP_M, site + RING_GAP_M + RING_WIDTH_M)


def masks_xy(x: np.ndarray, y: np.ndarray, cx: float, cy: float,
             fp: Footprint) -> tuple[np.ndarray, np.ndarray]:
    """Site and ring masks on a projected grid (x, y are 1-D pixel-centre coordinates in metres)."""
    xx, yy = np.meshgrid(np.asarray(x) - cx, np.asarray(y) - cy)
    d = np.hypot(xx, yy)
    return d <= fp.site_m, (d >= fp.ring_in_m) & (d <= fp.ring_out_m)


def masks_lonlat(lon: np.ndarray, lat: np.ndarray, clon: float, clat: float,
                 fp: Footprint) -> tuple[np.ndarray, np.ndarray]:
    """Same, on a lon/lat grid (equirectangular approximation, fine at these distances)."""
    m_per_deg = 111_320.0
    x = (np.asarray(lon) - clon) * m_per_deg * math.cos(math.radians(clat))
    y = (np.asarray(lat) - clat) * m_per_deg
    return masks_xy(x, y, 0.0, 0.0, fp)


def bbox_lonlat(claim: Claim, fp: Footprint) -> tuple[float, float, float, float]:
    """(west, south, east, north) box that contains the ring."""
    dlat = fp.half_width_m / 111_320.0
    dlon = fp.half_width_m / (111_320.0 * math.cos(math.radians(claim.lat)))
    return (claim.lon - dlon, claim.lat - dlat, claim.lon + dlon, claim.lat + dlat)


def utm_epsg(lon: float, lat: float) -> int:
    zone = int((lon + 180) // 6) + 1
    return (32600 if lat >= 0 else 32700) + zone
