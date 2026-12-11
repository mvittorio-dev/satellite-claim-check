"""Diagnostic: is the high radar change in spring 2022 a property of that year?

Takes 24 of the same-dates controls abroad (seeded) and moves each window one
year back (2021: Sentinel-1A and 1B both flying) and one year forward (2023:
Sentinel-1A only, before and after). Same places, no war. Not part of the
registered outcomes; reported as a diagnostic.

Writes data/claims/diag_radar_year.jsonl.
"""
import json
import random
from dataclasses import asdict, replace
from datetime import date

from satcheck.claims import load_claims
from satcheck.controls import shift_date


def plus_one_year(d: date) -> date:
    return d.replace(year=d.year + 1)


def main() -> None:
    claims = load_claims("data/claims/ukr_dev_abroad.jsonl")
    random.Random(20261211).shuffle(claims)
    out = []
    for c in claims[:24]:
        out.append(replace(shift_date(c), claim_id=c.claim_id + "__y2021",
                           tags=[*c.tags, "diag:2021"]))
        out.append(replace(c, claim_id=c.claim_id + "__y2023", start=plus_one_year(c.start),
                           end=plus_one_year(c.end), tags=[*c.tags, "diag:2023"]))
    with open("data/claims/diag_radar_year.jsonl", "w", encoding="utf-8") as fh:
        for c in out:
            d = asdict(c)
            for k, v in d.items():
                if hasattr(v, "isoformat"):
                    d[k] = v.isoformat()
                elif hasattr(v, "value"):
                    d[k] = v.value
            fh.write(json.dumps(d, ensure_ascii=False) + "\n")
    print(len(out), "claims")


if __name__ == "__main__":
    main()
