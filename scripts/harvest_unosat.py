"""Inventory of UNOSAT damage assessments on the Humanitarian Data Exchange (HDX).

First step of the "destroyed" claim set: lists every UNOSAT dataset on HDX
whose title mentions damage, with its dates, files and the satellites its
description names. Raw CKAN answers are kept for provenance.

Writes data/raw/unosat/_packages.json (raw) and
data/screening/unosat_inventory.csv:

    name, title, country, dataset_date, modified, n_resources, formats,
    resource_urls, sensors_named, mentions_sentinel, license, description

Runs in GitHub Actions (HDX is not reachable from every machine).
Usage: python scripts/harvest_unosat.py
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import time
from datetime import date, datetime, timezone
from pathlib import Path

import requests

API = "https://data.humdata.org/api/3/action/package_search"
RAW = Path("data/raw/unosat")
OUT = Path("data/screening/unosat_inventory.csv")
SENSORS = re.compile(r"(WorldView[- ]?\d|GeoEye[- ]?\d|Pl[ée]iades(?: Neo)?|SPOT[- ]?\d|"
                     r"Sentinel[- ]?\d|Kompsat[- ]?\d|SkySat|PlanetScope|Jilin|SuperView|"
                     r"Gaofen|Maxar|Airbus|ICEYE|Capella|COSMO[- ]?SkyMed|TerraSAR)", re.I)


def search(start: int, rows: int = 100) -> dict:
    params = {"fq": "organization:unosat", "q": "damage", "rows": rows, "start": start,
              "sort": "metadata_created asc"}
    for attempt in range(4):
        try:
            r = requests.get(API, params=params, timeout=120,
                             headers={"User-Agent": "satellite-claim-check (research; GitHub mvittorio-dev)"})
            r.raise_for_status()
            return r.json()["result"]
        except Exception:
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    packages, start = [], 0
    while True:
        res = search(start)
        packages += res["results"]
        start += len(res["results"])
        if not res["results"] or start >= res["count"]:
            break
        time.sleep(0.5)
    (RAW / "_packages.json").write_text(json.dumps(packages, indent=1, ensure_ascii=False))

    rows = []
    for p in packages:
        if "damage" not in (p.get("title") or "").lower():
            continue
        text = " ".join([p.get("notes") or "", p.get("methodology_other") or "",
                         p.get("caveats") or ""])
        sensors = sorted({m.group(0) for m in SENSORS.finditer(text)}, key=str.lower)
        res = p.get("resources") or []
        rows.append({
            "name": p.get("name", ""),
            "title": p.get("title", ""),
            "country": ";".join(g.get("display_name", "") for g in p.get("groups") or []),
            "dataset_date": p.get("dataset_date", ""),
            "modified": p.get("metadata_modified", "")[:10],
            "n_resources": len(res),
            "formats": ";".join(sorted({(r.get("format") or "").upper() for r in res})),
            "resource_urls": " ".join(r.get("url", "") for r in res),
            "sensors_named": ";".join(sensors),
            "mentions_sentinel": any(s.lower().startswith("sentinel") for s in sensors),
            "license": p.get("license_title", ""),
            "description": re.sub(r"\s+", " ", (p.get("notes") or ""))[:1500],
        })
    fields = list(rows[0]) if rows else ["name"]
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    (RAW / "_provenance.json").write_text(json.dumps({
        "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "api": API, "query": "organization:unosat, q=damage",
        "packages": len(packages), "damage_datasets": len(rows),
        "csv_sha256": hashlib.sha256(OUT.read_bytes()).hexdigest(),
        "run_date": date.today().isoformat()}, indent=1))
    print(f"{len(packages)} UNOSAT packages matched; {len(rows)} damage datasets", flush=True)
    by_country = {}
    for r in rows:
        by_country[r["country"]] = by_country.get(r["country"], 0) + 1
    for c, n in sorted(by_country.items(), key=lambda kv: -kv[1])[:20]:
        print(f"  {n:3d}  {c}")


if __name__ == "__main__":
    main()
