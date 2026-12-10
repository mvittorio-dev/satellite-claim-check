"""Structure-level war damage in Ukraine from UNOSAT (destroyed claim set, step 2).

Reads UNOSAT comprehensive damage assessments (CDA: one feature per
structure) and writes data/screening/unosat_ukraine_structures.csv with one
row per structure:

    dataset, layer, settlement, site_id, lon, lat, n_rounds, final_class,
    first_destroyed_date, previous_date, sensor_ids, confidence_ids

Damage classes follow UNOSAT's schema (1 destroyed, 2 severe, 3 moderate,
4 possible). ``first_destroyed_date`` is the first imaging round in which the
structure is class 1; ``previous_date`` is the round before it (empty if it was
already destroyed in the first round). Rapid assessments (RDA: area polygons,
not structures) are skipped.

Also writes data/screening/unosat_domains.txt: the code tables stored in the
geodatabases (e.g. which satellite each SensorID means), read with ogrinfo.

Usage (GitHub Actions): python scripts/harvest_unosat_ukraine.py
"""

from __future__ import annotations

import csv
import re
import subprocess
import zipfile
from pathlib import Path

import requests

DATASETS = [
    "unosat-damage-assessment-overview-map-livoberezhnyi-district-mariupol-city-ukraine",
    "mariupol-updated-building-damage-assessment-overview-map-livoberezhnyi-and-zhovtnevyi-districts",
    "kremenchuk-damage-assessment-overview",
]
PKG = "https://data.humdata.org/api/3/action/package_show"
FILES = Path("data/raw/unosat/files")
OUT = Path("data/screening/unosat_ukraine_structures.csv")
DOMAINS = Path("data/screening/unosat_domains.txt")


def resolve(name: str) -> dict:
    """package_show by name; fall back to a search when the name is truncated."""
    r = requests.get(PKG, params={"id": name}, timeout=120)
    if r.ok:
        return r.json()["result"]
    s = requests.get("https://data.humdata.org/api/3/action/package_search",
                     params={"q": name.replace("-", " "), "fq": "organization:unosat", "rows": 5},
                     timeout=120).json()["result"]["results"]
    hits = [p for p in s if p["name"].startswith(name[:40])] or s
    return hits[0]


def fetch(pkg: dict) -> Path:
    folder = FILES / pkg["name"]
    folder.mkdir(parents=True, exist_ok=True)
    for res in pkg.get("resources") or []:
        url = res.get("url", "")
        fname = url.split("/")[-1].split("?")[0]
        if not fname.lower().endswith(".zip"):
            continue
        dest = folder / fname
        if not dest.exists():
            with requests.get(url, timeout=600, stream=True) as r:
                r.raise_for_status()
                with dest.open("wb") as fh:
                    for chunk in r.iter_content(1 << 20):
                        fh.write(chunk)
        with zipfile.ZipFile(dest) as z:
            z.extractall(folder / dest.stem)
    return folder


def settlement_of(layer: str, row) -> str:
    for col in ("Settlement_Name", "Settlement", "SettlementName"):
        v = row.get(col) if hasattr(row, "get") else None
        if isinstance(v, str) and v.strip():
            return v.strip()
    return re.split(r"[_\d]", layer)[0]


def rounds(columns) -> list[tuple[str, str, str, str]]:
    """(date, class, sensor, confidence) column names per imaging round."""
    out = []
    for k in [""] + [f"_{i}" for i in range(2, 30)]:
        date = f"SensorDate{k}"
        cls = next((c for c in (f"Main_Damage_Site_Class{k}", f"Main_Damage_Site_Clas{k.strip('_')}")
                    if c in columns), None)
        if date in columns and cls:
            out.append((date, cls, f"SensorID{k}", f"ConfidenceID{k}"))
    return out


def main() -> None:
    import geopandas as gpd
    import pandas as pd
    import pyogrio

    FILES.mkdir(parents=True, exist_ok=True)
    rows, domains = [], []
    for name in DATASETS:
        pkg = resolve(name)
        folder = fetch(pkg)
        domains.append(f"# {pkg['name']}\n{pkg.get('notes', '')}\n" + "\n".join(
            f"- {r.get('name')}: {r.get('description', '')[:300]} ({r.get('url', '').split('/')[-1]})"
            for r in pkg.get("resources") or []))
        read_ok = False
        sources = sorted(folder.rglob("*.gdb"))
        sources += sorted(folder.rglob("*.shp"))
        for gdb in sources:
            if gdb.suffix.lower() == ".shp" and read_ok:
                continue
            if gdb.suffix.lower() == ".gdb":
              try:
                ver = subprocess.run(["ogrinfo", "--version"], capture_output=True, text=True).stdout
                txt = subprocess.run(["ogrinfo", "-ro", "-so", "-json", str(gdb)],
                                     capture_output=True, text=True, timeout=300).stdout
                try:
                    import json as _json
                    doms = _json.loads(txt).get("domains", {})
                    txt = ver + _json.dumps(doms, indent=1)
                except Exception:
                    txt = ver + txt[:20000]
                names = []
                domains.append(f"## {pkg['name']} / {gdb.name}\n{txt}")
                for dn in [n for n in names if re.search(r"sensor|damage|conf", n, re.I)]:
                    d = subprocess.run(["ogrinfo", "-ro", "-so", "-fielddomain", dn, str(gdb)],
                                       capture_output=True, text=True, timeout=120).stdout
                    domains.append(d)
              except Exception as exc:
                domains.append(f"## {gdb.name}: ogrinfo failed: {exc}")
            try:
                layers = pyogrio.list_layers(gdb)
            except Exception as exc:
                print(f"skip unreadable {gdb.name}: {type(exc).__name__}", flush=True)
                continue
            for layer, geom in layers:
                if "RDA" in layer.upper() or not geom:
                    continue
                try:
                    df = gpd.read_file(gdb, layer=layer, engine="pyogrio")
                except Exception as exc:
                    print(f"skip {layer}: {exc}")
                    continue
                rs = rounds(df.columns)
                if not rs or df.empty:
                    continue
                read_ok = True
                df = df.to_crs(4326)
                pts = df.geometry.representative_point()
                for i, row in df.iterrows():
                    first, prev, sensors, confs = None, None, [], []
                    last_date = None
                    for date_c, cls_c, sen_c, conf_c in rs:
                        d, c = row.get(date_c), row.get(cls_c)
                        if pd.isna(d) or pd.isna(c):
                            continue
                        d = pd.Timestamp(d).date()
                        sensors.append(str(row.get(sen_c)))
                        confs.append(str(row.get(conf_c)))
                        if first is None and int(float(c)) == 1:
                            first, prev = d, last_date
                        last_date = d
                    final = None
                    for date_c, cls_c, *_ in reversed(rs):
                        if not pd.isna(row.get(cls_c)):
                            final = int(float(row.get(cls_c)))
                            break
                    rows.append({
                        "dataset": pkg["name"], "layer": layer,
                        "settlement": settlement_of(layer, row),
                        "site_id": row.get("SiteID", i),
                        "lon": round(pts[i].x, 6), "lat": round(pts[i].y, 6),
                        "n_rounds": len(sensors), "final_class": final,
                        "first_destroyed_date": first.isoformat() if first else "",
                        "previous_date": prev.isoformat() if prev else "",
                        "sensor_ids": ";".join(sensors), "confidence_ids": ";".join(confs),
                    })
                print(f"{pkg['name'][:40]} / {layer}: {len(df)} structures, {len(rs)} rounds", flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    DOMAINS.write_text("\n".join(domains), encoding="utf-8")
    print(f"wrote {OUT}: {len(rows)} structures; "
          f"{sum(1 for r in rows if r['first_destroyed_date'])} ever destroyed")


if __name__ == "__main__":
    main()
