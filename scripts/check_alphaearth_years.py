"""Is the AlphaEarth year-to-year distance comparable across year pairs?

For each place, reads a small window (about 300 x 300 m) of every annual
layer and computes the median per-pixel cosine distance between consecutive
years (and each year against 2017). Places: a sample of the Ukraine
development sites (destroyed in spring 2022) and reference places far from
the war. If one year pair is high everywhere, the jump is a property of the
dataset, not of the places.

Writes data/screening/alphaearth_year_pairs.csv.
Usage: python scripts/check_alphaearth_years.py [--sites N]
"""
from __future__ import annotations

import argparse
import csv
import json
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from satcheck.evidence.alphaearth import Mosaic
from satcheck.stats import cosine_distance

HALF_DEG = 0.0014   # about 150 m in latitude
REFERENCE = {       # name: (lon, lat); towns and countryside away from the fighting
    "Lviv centre": (24.0316, 49.8419),
    "Lviv countryside": (23.70, 49.70),
    "Uzhhorod": (22.2879, 48.6208),
    "Krakow": (19.9450, 50.0647),
    "Warsaw": (21.0122, 52.2297),
    "Polish farmland": (20.50, 51.50),
    "Vienna": (16.3738, 48.2082),
    "Bologna": (11.3426, 44.4949),
    "New Haven": (-72.9279, 41.3083),
    "Connecticut forest": (-72.60, 41.75),
}
POSITIVE = {        # known large change with a documented date: reader and year-order check
    "Tesla Giga Berlin (forest cleared Feb 2020, built 2020-21)": (13.790, 52.395),
}


def window(m: Mosaic, lon: float, lat: float, year: int) -> np.ndarray:
    d, _, _ = m.window(lon - HALF_DEG * 1.5, lat - HALF_DEG, lon + HALF_DEG * 1.5, lat + HALF_DEG, year)
    return np.moveaxis(d, 0, -1)


def pairs(m: Mosaic, lon: float, lat: float) -> dict:
    stack = {y: window(m, lon, lat, y) for y in m.years}
    out = {}
    for a, b in zip(m.years, m.years[1:]):
        out[f"{a}-{b}"] = float(np.nanmedian(cosine_distance(stack[a], stack[b])))
    for y in m.years[1:]:
        out[f"2017-{y}"] = float(np.nanmedian(cosine_distance(stack[m.years[0]], stack[y])))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sites", type=int, default=24)
    a = ap.parse_args()
    claims = [json.loads(line) for line in open("data/claims/ukr_dev.jsonl")]
    random.Random(20261210).shuffle(claims)
    places = [("ukraine_destroyed_2022", c["claim_id"], c["lon"], c["lat"]) for c in claims[:a.sites]]
    places += [("reference", k, *v) for k, v in REFERENCE.items()]
    places += [("positive_check", k, *v) for k, v in POSITIVE.items()]
    m = Mosaic()

    def run(p):
        return {"group": p[0], "place": p[1], "lon": p[2], "lat": p[3], **pairs(m, p[2], p[3])}

    with ThreadPoolExecutor(8) as ex:
        rows = list(ex.map(run, places))
    out = Path("data/screening/alphaearth_year_pairs.csv")
    with out.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {out}: {len(rows)} places")


if __name__ == "__main__":
    main()
