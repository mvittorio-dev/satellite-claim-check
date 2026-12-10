"""Negative controls (protocol section 6): shifted place and shifted date.

A good engine should almost never call a shifted claim "supported".
"""

from __future__ import annotations

import math
from dataclasses import replace
from datetime import date

import numpy as np

from .claims import Claim, Truth

EARTH_RADIUS_KM = 6371.0088


def offset_point(lat: float, lon: float, distance_km: float, bearing_deg: float) -> tuple[float, float]:
    """Point at a given distance and bearing on a sphere."""
    d = distance_km / EARTH_RADIUS_KM
    b = math.radians(bearing_deg)
    p1, l1 = math.radians(lat), math.radians(lon)
    p2 = math.asin(math.sin(p1) * math.cos(d) + math.cos(p1) * math.sin(d) * math.cos(b))
    l2 = l1 + math.atan2(math.sin(b) * math.sin(d) * math.cos(p1),
                         math.cos(d) - math.sin(p1) * math.sin(p2))
    return math.degrees(p2), (math.degrees(l2) + 540) % 360 - 180


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def shift_place(claim: Claim, rng: np.random.Generator,
                min_km: float = 5.0, max_km: float = 20.0) -> Claim:
    """Move the claim 5-20 km in a random direction.

    Matching land cover is done later, by the caller, which can redraw if the
    new point falls on a different land-cover class.
    """
    dist = float(rng.uniform(min_km, max_km))
    lat, lon = offset_point(claim.lat, claim.lon, dist, float(rng.uniform(0, 360)))
    return replace(claim, claim_id=f"{claim.claim_id}__place", lat=lat, lon=lon,
                   truth=Truth.UNRESOLVED, pool="control",
                   truth_source="negative control (moved place); no event expected",
                   tags=[*claim.tags, "control:shifted_place"])


def _minus_one_year(d: date) -> date:
    try:
        return d.replace(year=d.year - 1)
    except ValueError:              # 29 February
        return d.replace(year=d.year - 1, day=28)


def shift_date(claim: Claim) -> Claim:
    """Move the claim window back one year."""
    return replace(claim, claim_id=f"{claim.claim_id}__date",
                   start=_minus_one_year(claim.start), end=_minus_one_year(claim.end),
                   truth=Truth.UNRESOLVED, pool="control",
                   truth_source="negative control (one year earlier); no event expected",
                   tags=[*claim.tags, "control:shifted_date"])


def shift_abroad(claim: Claim, town: str, lon: float, lat: float, rng: np.random.Generator,
                 max_km: float = 1.0) -> Claim:
    """Same dates, moved to a town outside the war zone (within ``max_km`` of its centre).

    Keeps the season, the year and the satellite coverage of that year, which a
    one-year-earlier control cannot (e.g. Sentinel-1B stopped in December 2021).
    """
    lat2, lon2 = offset_point(lat, lon, float(max_km * math.sqrt(rng.uniform())),
                              float(rng.uniform(0, 360)))
    return replace(claim, claim_id=f"{claim.claim_id}__abroad", lat=lat2, lon=lon2,
                   truth=Truth.UNRESOLVED, pool="control",
                   truth_source=f"negative control (same dates, {town}, outside the war zone); "
                                "no event expected",
                   tags=[*claim.tags, "control:abroad"])
