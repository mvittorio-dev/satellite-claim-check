"""Harvest Copernicus EMS Rapid Mapping activations for the true-event pool.

Saves every raw API answer (data/raw/ems/<code>.json, untouched, for
provenance) and one flat table, data/screening/ems_products.csv, with one row
per area of interest (AOI) and product:

    code, hazard, event_time, activation_time, countries, aoi_number, aoi_name,
    aoi_extent_wkt, product_type, status_code, monitoring, monitoring_number,
    sensors_post, sensors_pre, first_post_image, uses_sentinel,
    observed_event_json, download_path

``observed_event_json`` links the mapped affected-area polygons (GeoJSON).
``uses_sentinel`` is True when any image used for the product is Sentinel-1
or Sentinel-2 (Sentinel-3 and others do not count): such a map is not independent of this tool's evidence and the
claim is flagged ``circular`` (protocol section 3).

API (documented at mapping.emergency.copernicus.eu/about/how-to-harvest-cems-
mapping-data/emergency-response-data/):
  list:    https://rapidmapping.emergency.copernicus.eu/backend/dashboard-api/public-activations-info/
  details: https://rapidmapping.emergency.copernicus.eu/backend/dashboard-api/public-activations/?code=EMSR842

Runs in GitHub Actions (the host is not reachable from every machine).
Usage: python scripts/harvest_ems.py [--since 2015-01-01] [--limit N]
"""

from __future__ import annotations

import argparse
import ast
import csv
import re
import hashlib
import json
import time
from datetime import date, datetime, timezone
from pathlib import Path

import requests

BASE = "https://rapidmapping.emergency.copernicus.eu/backend/dashboard-api"
RAW = Path("data/raw/ems")
OUT = Path("data/screening/ems_products.csv")
PROVENANCE = Path("data/raw/ems/_provenance.json")
PAUSE_S = 0.5


def get_json(url: str, params: dict | None = None):
    for attempt in range(4):
        try:
            r = requests.get(url, params=params, timeout=90,
                             headers={"User-Agent": "satellite-claim-check (research; GitHub mvittorio-dev)"})
            r.raise_for_status()
            return r.json()
        except Exception:
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))


def list_codes() -> list[dict]:
    """All activations from the list endpoint (handles plain lists and paginated pages)."""
    url, params, items = f"{BASE}/public-activations-info/", {"limit": 200, "offset": 0}, []
    while url:
        data = get_json(url, params)
        if isinstance(data, list):
            items += data
            break
        items += data.get("results", [])
        url, params = data.get("next"), None
        time.sleep(PAUSE_S)
    return items


def details(code: str) -> dict:
    path = RAW / f"{code}.json"
    if path.exists():
        return json.loads(path.read_text())
    data = get_json(f"{BASE}/public-activations/", {"code": code})
    if isinstance(data, dict) and "results" in data:
        data = data["results"][0] if data["results"] else {}
    elif isinstance(data, list):
        data = data[0] if data else {}
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False))
    time.sleep(PAUSE_S)
    return data


def _hazard(act: dict) -> str:
    cat = act.get("category")
    if isinstance(cat, dict):
        return cat.get("slug") or cat.get("name") or ""
    return str(cat or act.get("eventType") or "")


SENTINEL_12 = re.compile(r"sentinel[\s_-]*[12]", re.I)


def _maybe(v):
    """Some fields arrive as Python-literal strings; parse them when they do."""
    if isinstance(v, str) and v[:1] in "{[":
        try:
            return ast.literal_eval(v)
        except Exception:
            return v
    return v


def _observed_json(prod: dict) -> str:
    for layer in _maybe(prod.get("layers")) or []:
        if isinstance(layer, dict) and "observedEvent" in str(layer.get("name", "")):
            return layer.get("json", "") or ""
    return ""


def rows(act: dict):
    countries = act.get("countries") or []
    names = ";".join((c.get("short_name") or c.get("name") or str(c)) if isinstance(c, dict) else str(c)
                     for c in countries)
    for aoi in act.get("aois") or []:
        for prod in aoi.get("products") or []:
            imgs = _maybe(prod.get("images")) or []
            # "After" by acquisition time, not the API's "new" flag (which is
            # unreliable: e.g. EMSR664's post-event radar image is new=False)
            event = str(act.get("eventTime") or "")[:19]
            post = [i for i in imgs if event and str(i.get("acquisitionTime", ""))[:19] >= event]
            pre = [i for i in imgs if i not in post]
            sensors = {str(i.get("sensorName", "")) for i in imgs}
            version = _maybe(prod.get("version")) or {}
            yield {
                "code": act.get("code", ""),
                "hazard": _hazard(act),
                "event_time": act.get("eventTime", ""),
                "activation_time": act.get("activationTime", ""),
                "countries": names,
                "aoi_number": aoi.get("number", ""),
                "aoi_name": aoi.get("name", ""),
                "aoi_extent_wkt": aoi.get("extent", ""),
                "product_type": prod.get("type", ""),
                "status_code": version.get("statusCode", "") if isinstance(version, dict) else "",
                "monitoring": prod.get("monitoring", ""),
                "monitoring_number": prod.get("monitoringNumber", ""),
                "observed_event_json": _observed_json(prod),
                "download_path": prod.get("downloadPath", ""),
                "sensors_post": ";".join(sorted({str(i.get("sensorName", "")) for i in post})),
                "sensors_pre": ";".join(sorted({str(i.get("sensorName", "")) for i in pre})),
                "first_post_image": min((str(i.get("acquisitionTime", "")) for i in post), default=""),
                # Only Sentinel-1/2 matter: they are this tool's own evidence
                "uses_sentinel": any(SENTINEL_12.search(s) for s in sensors),
            }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2015-01-01", help="keep activations from this date")
    ap.add_argument("--limit", type=int, default=0, help="stop after N activations (testing)")
    ap.add_argument("--offline", action="store_true",
                    help="rebuild the table from saved raw records only (no network)")
    a = ap.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)

    if a.offline:
        listing = json.loads((RAW / "_list.json").read_text())
    else:
        listing = list_codes()
        (RAW / "_list.json").write_text(json.dumps(listing, indent=1, ensure_ascii=False))
    codes = []
    for it in listing:
        code = it.get("code") if isinstance(it, dict) else str(it)
        when = (it.get("activationTime") or it.get("eventTime") or "") if isinstance(it, dict) else ""
        if code and (not when or when[:10] >= a.since):
            codes.append(code)
    codes = sorted(set(codes))
    if a.limit:
        codes = codes[: a.limit]
    print(f"{len(listing)} activations listed, {len(codes)} from {a.since}", flush=True)

    out_rows, failed = [], []
    for i, code in enumerate(codes, 1):
        try:
            out_rows += list(rows(details(code)))
        except Exception as exc:
            failed.append(f"{code}: {type(exc).__name__}: {exc}")
        if i % 50 == 0:
            print(f"{i}/{len(codes)} activations, {len(out_rows)} product rows", flush=True)

    fields = ["code", "hazard", "event_time", "activation_time", "countries", "aoi_number",
              "aoi_name", "aoi_extent_wkt", "product_type", "status_code", "monitoring",
              "monitoring_number", "sensors_post", "sensors_pre", "first_post_image",
              "uses_sentinel", "observed_event_json", "download_path"]
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(out_rows)
    old = json.loads(PROVENANCE.read_text()) if (a.offline and PROVENANCE.exists()) else {}
    PROVENANCE.write_text(json.dumps({
        "retrieved_utc": old.get("retrieved_utc") or datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "table_rebuilt_offline": date.today().isoformat() if a.offline else None,
        "list_url": f"{BASE}/public-activations-info/",
        "details_url": f"{BASE}/public-activations/?code=<code>",
        "activations": len(codes), "product_rows": len(out_rows), "failed": failed,
        "csv_sha256": hashlib.sha256(OUT.read_bytes()).hexdigest(),
        "since": a.since, "run_date": date.today().isoformat(),
    }, indent=1))
    print(f"wrote {OUT}: {len(out_rows)} rows; {len(failed)} activations failed", flush=True)
    for f in failed[:20]:
        print("  failed:", f)


if __name__ == "__main__":
    main()
