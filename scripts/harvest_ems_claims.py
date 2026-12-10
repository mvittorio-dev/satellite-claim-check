"""Build the true-event claims from harvested Copernicus EMS maps (protocol 2.2).

Rules, applied in this order (counts after each step go to the flow table):
1. Floods and wildfires only.
2. The first delineation map of an area (product DEL, monitoring number 0),
   finished (status F), with a link to its observed-event polygons.
3. Independent of this tool's evidence: at least one post-event image listed
   (by acquisition time) and no Sentinel-1/2 image used for the map.
4. Event on or after 1 March 2023 (start of this API's coverage).
5. One area per activation, chosen at random (seed below), so one large event
   cannot dominate.
6. Period by event date: development before 1 January 2025, held-out after.
7. At most 40 claims per hazard and period, chosen at random (same seed).
8. The claimed site is a 500 m circle wholly inside the largest mapped
   polygon: its centre is the point of that polygon farthest from any edge or
   hole (on a 25 m grid), kept if at least 525 m from the nearest edge.
   Areas whose largest polygon cannot hold such a circle are excluded.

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
SITE_M = 500.0
GRID_M = 25.0
PER_CELL = 40
START = date(2023, 3, 1)
SPLIT = date(2025, 1, 1)
HAZARDS = {"Flood": "flooded", "Wildfire": "burned"}
SRC = Path("data/screening/ems_products.csv")
RAW = Path("data/raw/ems/observed")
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
    rows = [r for r in rows if (_date(r["event_time"]) or date.min) >= START]
    flow["4_event_from_2023_03_01"] = len(rows)

    rng = random.Random(SEED)
    by_act: dict[str, list[dict]] = {}
    for r in rows:
        by_act.setdefault(r["code"], []).append(r)
    chosen = [rng.choice(sorted(v, key=lambda r: int(r["aoi_number"] or 0)))
              for _, v in sorted(by_act.items())]
    flow["5_one_area_per_activation"] = len(chosen)

    cells: dict[tuple[str, str], list[dict]] = {}
    for r in chosen:
        period = "dev" if _date(r["event_time"]) < SPLIT else "heldout"
        cells.setdefault((r["hazard"], period), []).append(r)
    flow["6_by_hazard_and_period"] = {f"{h}/{p}": len(v) for (h, p), v in sorted(cells.items())}
    sampled = []
    for key in sorted(cells):
        v = sorted(cells[key], key=lambda r: r["code"])
        sampled += [(key[1], r) for r in (rng.sample(v, PER_CELL) if len(v) > PER_CELL else v)]
    flow["7_sampled_at_most_40_per_cell"] = len(sampled)

    RAW.mkdir(parents=True, exist_ok=True)
    claims = {"dev": [], "heldout": []}
    too_small, failed = 0, []
    for n, (period, r) in enumerate(sampled, 1):
        print(f"[{n}/{len(sampled)}] {r['code']} AOI{r['aoi_number']} ({r['hazard']}, {period})",
              flush=True)
        cache = RAW / f"{r['code']}_AOI{int(r['aoi_number']):02d}.geojson"
        try:
            if not cache.exists():
                size = download(r["observed_event_json"], cache)
                print(f"    downloaded {size / 1e6:.1f} MB", flush=True)
                time.sleep(0.3)
            t0 = time.time()
            pt = site_point_from_polygons(largest_polygons(cache))
            print(f"    site in {time.time() - t0:.0f} s: {pt}", flush=True)
        except Exception as exc:
            failed.append(f"{r['code']} AOI{r['aoi_number']}: {type(exc).__name__}: {exc}")
            continue
        if pt is None:
            too_small += 1
            continue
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
                            f"map from {r['sensors_post'] or 'unlisted imagery'}",
            "source_url": r["download_path"] or r["observed_event_json"],
            "pool": "true_event", "circular": False,
            "notes": f"site: 500 m circle inside the largest mapped polygon; window ends at the "
                     f"map's first post-event image ({r['first_post_image'][:10] or 'n/a'})",
            "tags": ["ems", period, r["hazard"].lower()],
        })
    flow["8_excluded_polygon_too_small_for_500m_site"] = too_small
    flow["8_failed_download"] = failed
    for period, cl in claims.items():
        path = OUT / f"ems_{period}.jsonl"
        with path.open("w", encoding="utf-8") as fh:
            for c in sorted(cl, key=lambda c: c["claim_id"]):
                fh.write(json.dumps(c, ensure_ascii=False) + "\n")
        flow[f"final_{period}"] = {
            "claims": len(cl),
            "by_hazard": {h: sum(1 for c in cl if c["change"] == v) for h, v in HAZARDS.items()},
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    flow.update({"seed": SEED, "site_radius_m": SITE_M, "per_cell_cap": PER_CELL,
                 "split_date": SPLIT.isoformat(), "built": date.today().isoformat()})
    (OUT / "ems_flow.json").write_text(json.dumps(flow, indent=1))
    print(json.dumps(flow, indent=1))


if __name__ == "__main__":
    main()
