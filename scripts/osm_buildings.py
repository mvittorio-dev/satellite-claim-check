"""Building footprints from OpenStreetMap around a point (geolocation aid).

Writes data/screening/osm_<name>.geojson and prints, for each building and
garage polygon within RADIUS_M, its centroid, size, tags and distance from the
point. Data (c) OpenStreetMap contributors, ODbL.

Usage: python scripts/osm_buildings.py NAME LAT LON [RADIUS_M]
"""
import json
import math
import sys
from pathlib import Path

import requests

OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
            "https://overpass.private.coffee/api/interpreter"]


def main(name: str, lat: float, lon: float, radius: float = 250) -> None:
    q = f"""[out:json][timeout:60];
(way["building"](around:{radius},{lat},{lon});
 way["landuse"="garages"](around:{radius},{lat},{lon});
 way["amenity"~"college|school|university"](around:{radius},{lat},{lon}););
out tags geom;"""
    import time
    for attempt in range(6):
        url = OVERPASS[attempt % len(OVERPASS)]
        try:
            r = requests.post(url, data={"data": q}, timeout=120,
                              headers={"User-Agent": "satellite-claim-check (geolocation aid)"})
            r.raise_for_status()
            break
        except requests.RequestException as exc:
            print(f"{url}: {exc}; retrying", flush=True)
            time.sleep(10)
    else:
        raise SystemExit("all Overpass servers failed")
    feats = []
    for el in r.json()["elements"]:
        pts = [(g["lon"], g["lat"]) for g in el.get("geometry", [])]
        if len(pts) < 3:
            continue
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        k = 111320 * math.cos(math.radians(cy))
        xs = [(p[0] - cx) * k for p in pts]
        ys = [(p[1] - cy) * 111320 for p in pts]
        dist = math.hypot((cx - lon) * k, (cy - lat) * 111320)
        feats.append({"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [pts]},
                      "properties": {"osm_id": el["id"], "cx": round(cx, 6), "cy": round(cy, 6),
                                     "dist_m": round(dist), "w_m": round(max(xs) - min(xs)),
                                     "h_m": round(max(ys) - min(ys)), **el.get("tags", {})}})
    feats.sort(key=lambda f: f["properties"]["dist_m"])
    out = Path(f"data/screening/osm_{name}.geojson")
    out.write_text(json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False))
    for f in feats:
        p = f["properties"]
        tags = {k: v for k, v in p.items() if k in ("building", "building:levels", "name", "addr:street",
                                                   "addr:housenumber", "landuse", "amenity")}
        print(f"{p['dist_m']:4d} m  {p['cy']:.6f},{p['cx']:.6f}  {p['w_m']}x{p['h_m']} m  {tags}")


if __name__ == "__main__":
    a = sys.argv
    main(a[1], float(a[2]), float(a[3]), float(a[4]) if len(a) > 4 else 250)
