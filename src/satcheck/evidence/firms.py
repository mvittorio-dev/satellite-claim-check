"""NASA FIRMS active-fire detections in the site, compared with earlier years.

Needs a free FIRMS MAP_KEY in the environment variable ``FIRMS_MAP_KEY``
(stored as a GitHub Actions secret). The area API returns up to a few days
per request, so the window is fetched in chunks.

Two sensors (VIIRS on Suomi NPP, and MODIS) are counted for the claim window
and for the same weeks in three earlier years. For each sensor and day the
standard-processing archive (``_SP``) is used where it exists, otherwise the
near-real-time product (``_NRT``), which covers the most recent months that
the archive has not reached yet. Without this, a recent true fire would read
as "no fires". Availability is read from the FIRMS data-availability service.
Any non-CSV answer (a bad key, a rate limit) raises, so it is never read as
zero fires.
"""

from __future__ import annotations

import io
import math
import os
import time
from datetime import date, timedelta

import numpy as np

from ..claims import Claim
from ..controls import haversine_km
from ..geometry import bbox_lonlat, footprint
from ..verdict import Evidence

API = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
AVAILABILITY = "https://firms.modaps.eosdis.nasa.gov/api/data_availability/csv"
SENSORS = ("VIIRS_SNPP", "MODIS")
# A detection is the centre of a sensor pixel; a fire in the site can be
# recorded up to about one pixel away. Count detections within the site
# radius plus the pixel size (VIIRS 375 m, MODIS 1 km).
PIXEL_KM = {"VIIRS_SNPP": 0.375, "MODIS": 1.0}
MAX_DAYS = 5
BASELINE_YEARS = 3
PAUSE_S = 0.3          # keep well under 5,000 requests per 10 minutes


class FirmsError(RuntimeError):
    """FIRMS answered with something other than CSV (bad key, limit, outage)."""


def parse_csv(text: str):
    """Detections table from an area-API answer; raise on anything but CSV."""
    import pandas as pd
    head = text.lstrip().split("\n", 1)[0].lower()
    if "latitude" not in head or "longitude" not in head:
        raise FirmsError(text.strip()[:200] or "empty answer")
    return pd.read_csv(io.StringIO(text))


def product_for(sensor: str, day: date, availability: dict) -> str | None:
    """Archive product if it covers ``day``, else near-real-time, else None."""
    for suffix in ("_SP", "_NRT"):
        rng = availability.get(sensor + suffix)
        if rng and rng[0] <= day <= rng[1]:
            return sensor + suffix
    return None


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


def _availability(key: str) -> dict:  # pragma: no cover - needs network
    import requests
    r = requests.get(f"{AVAILABILITY}/{key}/ALL", timeout=60)
    r.raise_for_status()
    import pandas as pd
    df = pd.read_csv(io.StringIO(r.text))
    if "data_id" not in df.columns:
        raise FirmsError(r.text.strip()[:200])
    return {row.data_id: (date.fromisoformat(str(row.min_date)), date.fromisoformat(str(row.max_date)))
            for row in df.itertuples()}


def _count(lat, lon, site_km, box, start: date, end: date, key: str,
           availability: dict) -> tuple[int, list[str]]:  # pragma: no cover
    import requests

    area = ",".join(f"{v:.4f}" for v in box)
    total, seen, used = 0, set(), set()
    for sensor in SENSORS:
        d = start
        while d <= end:
            n = min(MAX_DAYS, (end - d).days + 1)
            product = product_for(sensor, d, availability)
            if product is None:
                raise FirmsError(f"no {sensor} product covers {d}")
            used.add(product)
            r = requests.get(f"{API}/{key}/{product}/{area}/{n}/{d.isoformat()}", timeout=60)
            r.raise_for_status()
            df = parse_csv(r.text)
            for la, lo, dt in zip(df.latitude, df.longitude, df.acq_date):
                k = (sensor, round(la, 3), round(lo, 3), dt)
                if haversine_km(lat, lon, la, lo) <= site_km + PIXEL_KM[sensor] and k not in seen:
                    seen.add(k)
                    total += 1
            d += timedelta(days=n)
            time.sleep(PAUSE_S)
    return total, sorted(used)


def _years_back(d: date, k: int) -> date:
    try:
        return d.replace(year=d.year - k)
    except ValueError:  # 29 February
        return d.replace(year=d.year - k, day=28)


def evidence(claim: Claim) -> Evidence:  # pragma: no cover - needs network
    key = os.environ.get("FIRMS_MAP_KEY")
    if not key:
        return Evidence("firms", usable=False, reason="no_map_key")
    avail = _availability(key)
    fp = footprint(claim)
    box = bbox_lonlat(claim, fp)          # reaches > 1 km beyond the site edge
    site_km = fp.site_m / 1000
    count, used = _count(claim.lat, claim.lon, site_km, box, claim.start, claim.end, key, avail)
    base = []
    for k in range(1, BASELINE_YEARS + 1):
        s, e = _years_back(claim.start, k), _years_back(claim.end, k)
        c, u = _count(claim.lat, claim.lon, site_km, box, s, e, key, avail)
        base.append(c)
        used += u
    ev = from_counts(count, base)
    ev.details["products"] = sorted(set(used))
    return ev
