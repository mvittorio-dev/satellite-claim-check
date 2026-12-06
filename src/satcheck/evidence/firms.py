"""NASA FIRMS active-fire detections in the site, compared with earlier years.

Needs a free FIRMS MAP_KEY in the environment variable ``FIRMS_MAP_KEY``
(stored as a GitHub Actions secret). The area API returns up to a few days
per request, so the window is fetched in chunks; check ``MAX_DAYS`` against
the FIRMS API documentation on the first run.
"""

from __future__ import annotations

import io
import math
import os
from datetime import date, timedelta

import numpy as np

from ..claims import Claim
from ..controls import haversine_km
from ..geometry import bbox_lonlat, footprint
from ..verdict import Evidence

API = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
# Standard-processing archives; near-real-time products cover recent weeks
SOURCES = ("VIIRS_SNPP_SP", "MODIS_SP")
MAX_DAYS = 5
BASELINE_YEARS = 3


def poisson_z(count: int, baseline: list[int]) -> float:
    """How far a count is above the earlier years' mean, on a Poisson scale.

    Uses sqrt(mean + 1) as the spread so a site with no past fires is not
    infinitely surprised by a single detection.
    """
    mu = float(np.mean(baseline)) if baseline else 0.0
    return (count - mu) / math.sqrt(mu + 1.0)


def from_counts(count: int, baseline: list[int]) -> Evidence:
    return Evidence("firms", z=poisson_z(count, baseline), absolute=float(count),
                    usable=True, details={"count": count, "baseline": baseline})


def _count(lat, lon, site_km, box, start: date, end: date, key: str) -> int:  # pragma: no cover
    import pandas as pd
    import requests

    area = ",".join(f"{v:.4f}" for v in box)
    total, seen = 0, set()
    for src in SOURCES:
        d = start
        while d <= end:
            n = min(MAX_DAYS, (end - d).days + 1)
            r = requests.get(f"{API}/{key}/{src}/{area}/{n}/{d.isoformat()}", timeout=60)
            r.raise_for_status()
            if r.text.strip() and not r.text.lower().startswith("invalid"):
                df = pd.read_csv(io.StringIO(r.text))
                for la, lo, dt in zip(df.latitude, df.longitude, df.acq_date):
                    k = (round(la, 3), round(lo, 3), dt)
                    if haversine_km(lat, lon, la, lo) <= site_km and k not in seen:
                        seen.add(k)
                        total += 1
            d += timedelta(days=n)
    return total


def _years_back(d: date, k: int) -> date:
    try:
        return d.replace(year=d.year - k)
    except ValueError:  # 29 February
        return d.replace(year=d.year - k, day=28)


def evidence(claim: Claim) -> Evidence:  # pragma: no cover - needs network
    key = os.environ.get("FIRMS_MAP_KEY")
    if not key:
        return Evidence("firms", usable=False, reason="no_map_key")
    fp = footprint(claim)
    box = bbox_lonlat(claim, fp)
    site_km = fp.site_m / 1000
    count = _count(claim.lat, claim.lon, site_km, box, claim.start, claim.end, key)
    base = []
    for k in range(1, BASELINE_YEARS + 1):
        s, e = _years_back(claim.start, k), _years_back(claim.end, k)
        base.append(_count(claim.lat, claim.lon, site_km, box, s, e, key))
    return from_counts(count, base)
