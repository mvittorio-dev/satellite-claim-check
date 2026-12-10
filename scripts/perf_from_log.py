"""Per-claim, per-source run times from an evidence log.

Reads lines such as
    2026-12-10T04:28:19Z ems-emsr656-aoi01 sentinel2: z=0.65 raw=0.896 (128 s)
    ... sentinel2: no_scenes (74 s)
from `satcheck gather` output (a GitHub Actions log or gather.log) and writes
a CSV: claims_file, run_id, claim_id, source, status, seconds.

Usage: python scripts/perf_from_log.py LOG --claims FILE --run RUN_ID --out CSV
"""
from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

LINE = re.compile(r"(?P<claim>[A-Za-z0-9_.-]+) (?P<source>sentinel1|sentinel2|firms|alphaearth): "
                  r"(?P<status>.*?) \((?P<s>\d+(?:\.\d+)?) s\)\s*$")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--claims", required=True)
    ap.add_argument("--run", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = []
    for line in Path(a.log).read_text(errors="replace").splitlines():
        m = LINE.search(line)
        if m:
            st = "ok" if m["status"].startswith("z=") else m["status"].split()[0]
            rows.append([a.claims, a.run, m["claim"], m["source"], st, float(m["s"])])
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    new = not out.exists()
    with out.open("a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["claims_file", "run_id", "claim_id", "source", "status", "seconds"])
        w.writerows(rows)
    print(f"{len(rows)} timings -> {out}")


if __name__ == "__main__":
    main()
