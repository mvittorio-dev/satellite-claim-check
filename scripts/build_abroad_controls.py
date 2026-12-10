"""Same-dates controls outside the war zone for a Ukraine claims file.

Each claim gets a twin with the same window, placed within 1 km of the centre
of a town in Poland, Slovakia, Hungary or Romania (none attacked in 2022), in
seeded random order. Writes <claims>_abroad.jsonl next to the input.

Usage: python scripts/build_abroad_controls.py data/claims/ukr_dev.jsonl
"""
from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path

import numpy as np

from satcheck.claims import load_claims
from satcheck.controls import shift_abroad

SEED = 20261211
TOWNS = {   # town centre (lon, lat), rounded; towns near the Ukrainian border
    "Rzeszow PL": (21.999, 50.041), "Przemysl PL": (22.768, 49.784), "Lublin PL": (22.568, 51.247),
    "Zamosc PL": (23.252, 50.723), "Chelm PL": (23.472, 51.143), "Bialystok PL": (23.169, 53.133),
    "Kosice SK": (21.261, 48.716), "Presov SK": (21.234, 48.999), "Nyiregyhaza HU": (21.717, 47.955),
    "Debrecen HU": (21.627, 47.532), "Suceava RO": (26.256, 47.651), "Iasi RO": (27.601, 47.159),
}


def main(path: str) -> None:
    rng = np.random.default_rng(SEED)
    claims = load_claims(path)
    names = list(TOWNS)
    order = rng.permutation(len(claims))
    out = Path(path).with_name(Path(path).stem + "_abroad.jsonl")
    with out.open("w", encoding="utf-8") as fh:
        for k, i in enumerate(order):
            town = names[k % len(names)]
            c = shift_abroad(claims[i], town, *TOWNS[town], rng)
            d = asdict(c)
            for key, v in d.items():
                if hasattr(v, "isoformat"):
                    d[key] = v.isoformat()
                elif hasattr(v, "value"):
                    d[key] = v.value
            fh.write(json.dumps(d, ensure_ascii=False) + "\n")
    print(f"wrote {out}: {len(claims)} controls")


if __name__ == "__main__":
    main(sys.argv[1])
