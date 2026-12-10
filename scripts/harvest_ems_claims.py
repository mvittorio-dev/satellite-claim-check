"""Build the true-event claims from harvested Copernicus EMS maps (protocol 2.2).

Rules, applied in this order (counts after each step go to the flow table):
1. Floods and wildfires only.
2. The first delineation map of an area (product DEL, monitoring number 0),
   finished (status F), with a link to its observed-event polygons.
3. Independent of this tool's evidence: at least one post-event image listed
   (by acquisition time) and no Sentinel-1/2 image used for the map.
4. Event between 1 March 2023 (start of this API's coverage) and the data
   cut-off of 31 October 2026, so every after-window has closed.
5. One area per activation: the activation's areas are tried in a fixed
   random order (seed below) and the first whose largest mapped polygon can
   hold the site circle is used. Activations with no such area are excluded.
   The site is a 250 m circle; its centre is the point of that polygon
   farthest from any edge or hole (25 m grid), at least 275 m from the edge.
6. Period by event date: development before 1 January 2025, held-out after.
7. At most 40 claims per hazard and period, chosen at random (same seed).

Claim window: from the event date to the first post-event image of the map
(at most 31 days). Truth: true (the change was mapped from independent
imagery). Writes data/claims/ems_dev.jsonl, data/claims/ems_heldout.jsonl and
data/claims/ems_flow.json (with SHA-256 of both claim files).

Usage (GitHub Actions): python scripts/harvest_ems_claims.py
"""

from __future__ import annotations

import csv
import sys
import hashlib
import json
import random
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import requests

csv.field_size_limit(sys.maxsize)   # AOI outlines can be very long

SEED = 20261209
SITE_M = 250.0
GRID_M = 25.0
PER_CELL = 40
START = date(2023, 3, 1)
CUTOFF = date(2026, 10, 31)   # after-windows (<= 30 days) must have closed before scoring
SPLIT = date(2025, 1, 1)
HAZARDS = {"Flood": "flooded", "Wildfire": "burned"}
SRC = Path("data/screening/ems_products.csv")
RAW = Path("data/raw/ems/observed")          # not committed (large)
MANIFEST = Path("data/raw/ems/observed_manifest.csv")
OUT = Path("data/claims")


def _date(s: str) -> date | None:
    try:
        return datetime.fromisoformat(s.replace("Z", "")).date()
    except Exception:
        return None


def largest_polygons(path: Path, top: int = 5) -> list:
    """The ``top`` largest polygons of a GeoJSON file, read one feature at a time.

    Flood maps can be hundreds of megabytes with tens of thousands of
    polygons; streaming keeps memory small. Areas are compared in degrees
    scaled by latitude, which is enough to rank them.
    """
    import heapq
    import math

    import ijson
    from shapely.geometry import shape

    heap: list = []
    k = None
    with path.open("rb") as fh:
        for i, feat in enumerate(ijson.items(fh, "features.item", use_float=True)):
            try:
                g = shape(feat["geometry"])
            except Exception:
                continue
            for p in getattr(g, "geoms", [g]):
                if p.geom_type != "Polygon" or p.is_empty:
                    continue
                if k is None:
                    k = math.cos(math.radians(p.representative_point().y))
                item = (p.area * k, i, id(p), p)
                if len(heap) < top:
                    heapq.heappush(heap, item)
                elif item[0] > heap[0][0]:
                    heapq.heapreplace(heap, item)
    return [it[3] for it in sorted(heap, reverse=True)]


def site_point_from_polygons(polys: list) -> tuple[float, float] | None:
    """Centre of a 500 m circle wholly inside the largest of ``polys``.

    The largest polygon is drawn on a 25 m grid (holes included) and the grid
    cell farthest from any edge or hole is taken. It is kept only if it is at
    least 525 m from the nearest edge (500 m circle plus one grid cell), so the
    circle lies wholly inside the mapped area. Memory and time stay bounded
    however complex the outline.
    """
    import numpy as np
    from pyproj import Transformer
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    from scipy.ndimage import distance_transform_edt
    from shapely import transform as shp_transform

    if not polys:
        return None
    lon0, lat0 = polys[0].representative_point().coords[0]
    epsg = (32600 if lat0 >= 0 else 32700) + int((lon0 + 180) // 6) + 1
    fwd = Transformer.from_crs(4326, epsg, always_xy=True)
    back = Transformer.from_crs(epsg, 4326, always_xy=True)

    def to_m(coords):
        x, y = fwd.transform(coords[:, 0], coords[:, 1])
        return np.column_stack([x, y])

    proj = [shp_transform(p, to_m) for p in polys]
    largest = max(proj, key=lambda p: p.area)
    minx, miny, maxx, maxy = largest.bounds
    pad = GRID_M * 2
    width = int(np.ceil((maxx - minx + 2 * pad) / GRID_M))
    height = int(np.ceil((maxy - miny + 2 * pad) / GRID_M))
    if width * height > 60_000_000:          # > 60 million cells: coarser grid
        return None
    tr = from_origin(minx - pad, maxy + pad, GRID_M, GRID_M)
    inside = rasterize([(largest, 1)], out_shape=(height, width), transform=tr,
                       fill=0, dtype="uint8").astype(bool)
    dist = distance_transform_edt(inside) * GRID_M
    i, j = np.unravel_index(np.argmax(dist), dist.shape)
    if dist[i, j] < SITE_M + GRID_M:
        return None
    x = minx - pad + (j + 0.5) * GRID_M
    y = maxy + pad - (i + 0.5) * GRID_M
    lon, lat = back.transform(x, y)
    return round(lat, 6), round(lon, 6)


def site_point(geojson: dict) -> tuple[float, float] | None:
    """Same rule for an in-memory GeoJSON (used in tests)."""
    import json as _json
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".geojson", delete=False) as fh:
        _json.dump(geojson, fh)
    return site_point_from_polygons(largest_polygons(Path(fh.name)))


def download(url: str, dest: Path) -> int:
    """Stream a file to disk; returns its size in bytes."""
    tmp = dest.with_suffix(".part")
    with requests.get(url, timeout=300, stream=True) as r:
        r.raise_for_status()
        with tmp.open("wb") as fh:
            for chunk in r.iter_content(1 << 20):
                fh.write(chunk)
    tmp.rename(dest)
    return dest.stat().st_size


def main() -> None:
    rows = list(csv.DictReader(SRC.open(encoding="utf-8")))
    flow = {"products_harvested": len(rows)}

    rows = [r for r in rows if r["hazard"] in HAZARDS]
    flow["1_flood_or_wildfire"] = len(rows)
    rows = [r for r in rows if r["product_type"] == "DEL" and str(r["monitoring_number"]) == "0"
            and r["status_code"] == "F" and r["observed_event_json"]]
    flow["2_first_finished_delineation_with_polygons"] = len(rows)
    rows = [r for r in rows if r["sensors_post"]]
    flow["3a_post_event_image_listed"] = len(rows)
    rows = [r for r in rows if str(r["uses_sentinel"]).lower() != "true"]
    flow["3b_independent_of_sentinel_1_2"] = len(rows)
    rows = [r for r in rows if START <= (_date(r["event_time"]) or date.min) <= CUTOFF]
    flow["4_event_2023_03_01_to_2026_10_31"] = len(rows)

    rng = random.Random(SEED)
    by_act: dict[str, list[dict]] = {}
    for r in rows:
        by_act.setdefault(r["code"], []).append(r)
    flow["5a_activations"] = len(by_act)

    RAW.mkdir(parents=True, exist_ok=True)
    manifest, failed, chosen = [], [], []
    for n, (code, areas) in enumerate(sorted(by_act.items()), 1):
        order = sorted(areas, key=lambda r: int(r["aoi_number"] or 0))
        rng.shuffle(order)
        for r in order:
            cache = RAW / f"{r['code']}_AOI{int(r['aoi_number']):02d}.geojson"
            try:
                if not cache.exists():
                    download(r["observed_event_json"], cache)
                    time.sleep(0.3)
                    manifest.append({"code": r["code"], "aoi": r["aoi_number"],
                                     "url": r["observed_event_json"],
                                     "bytes": cache.stat().st_size,
                                     "sha256": hashlib.sha256(cache.read_bytes()).hexdigest()})
                pt = site_point_from_polygons(largest_polygons(cache))
            except Exception as exc:
                failed.append(f"{r['code']} AOI{r['aoi_number']}: {type(exc).__name__}: {exc}")
                continue
            if pt is not None:
                chosen.append((r, pt))
                break
        print(f"[{n}/{len(by_act)}] {code}: "
              f"{'area ' + chosen[-1][0]['aoi_number'] if chosen and chosen[-1][0]['code'] == code else 'no area fits'}",
              flush=True)
    flow["5b_activations_with_an_area_that_fits"] = len(chosen)
    flow["5_failed_download"] = failed

    cells: dict[tuple[str, str], list] = {}
    for r, pt in chosen:
        period = "dev" if _date(r["event_time"]) < SPLIT else "heldout"
        cells.setdefault((r["hazard"], period), []).append((r, pt))
    flow["6_by_hazard_and_period"] = {f"{h}/{p}": len(v) for (h, p), v in sorted(cells.items())}
    sampled = []
    for key in sorted(cells):
        v = sorted(cells[key], key=lambda t: t[0]["code"])
        sampled += [(key[1], t) for t in (rng.sample(v, PER_CELL) if len(v) > PER_CELL else v)]
    flow["7_sampled_at_most_40_per_cell"] = len(sampled)

    claims = {"dev": [], "heldout": []}
    for period, (r, pt) in sampled:
        start = _date(r["event_time"])
        post = _date(r["first_post_image"]) or start
        end = min(max(post, start), start + timedelta(days=30))
        change = HAZARDS[r["hazard"]]
        claims[period].append({
            "claim_id": f"ems-{r['code'].lower()}-aoi{int(r['aoi_number']):02d}",
            "text": f"{r['hazard']} affected {r['aoi_name']}, {r['countries']} "
                    f"(Copernicus EMS {r['code']}, area {r['aoi_number']})",
            "change": change, "lat": pt[0], "lon": pt[1], "radius_km": SITE_M / 1000,
            "start": start.isoformat(), "end": end.isoformat(), "object_m2": None,
            "truth": "true",
            "truth_source": f"Copernicus EMS {r['code']} AOI {r['aoi_number']}: first delineation "
                            f"map from {r['sensors_post']}",
            "source_url": r["download_path"] or r["observed_event_json"],
            "pool": "true_event", "circular": False,
            "notes": f"site: {SITE_M:.0f} m circle inside the largest mapped polygon, farthest "
                     f"from its edges; window ends at the map's first post-event image "
                     f"({r['first_post_image'][:10]})",
            "tags": ["ems", period, r["hazard"].lower()],
        })
    with (MANIFEST).open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["code", "aoi", "url", "bytes", "sha256"])
        w.writeheader()
        w.writerows(manifest)
    for period, cl in claims.items():
        path = OUT / f"ems_{period}.jsonl"
        with path.open("w", encoding="utf-8") as fh:
            for c in sorted(cl, key=lambda c: c["claim_id"]):
                fh.write(json.dumps(c, ensure_ascii=False) + "\n")
        flow[f"final_{period}"] = {
            "claims": len(cl),
            "by_hazard": {h: sum(1 for c in cl if c["change"] == v) for h, v in HAZARDS.items()},
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    flow.update({"seed": SEED, "site_radius_m": SITE_M, "grid_m": GRID_M, "per_cell_cap": PER_CELL,
                 "split_date": SPLIT.isoformat(), "built": date.today().isoformat()})
    (OUT / "ems_flow.json").write_text(json.dumps(flow, indent=1))
    print(json.dumps(flow, indent=1))


if __name__ == "__main__":
    main()
