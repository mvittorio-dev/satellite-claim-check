"""Destroyed-building claims for Ukraine, 2022, from UNOSAT structure assessments.

Input: data/screening/unosat_ukraine_structures.csv (scripts/harvest_unosat_ukraine.py).
Output: data/claims/ukr_dev.jsonl, data/claims/ukr_heldout.jsonl, data/claims/ukr_flow.json.

Rules (numbered as in the flow table):
 1. Structures UNOSAT classed as destroyed (class 1) in some imaging round.
 2. Confidence of that round Very High (1) or Medium (2); Uncertain (3) dropped.
 3. Image not from Sentinel-1/2/3 (codes 42, 44, 45), so the truth label does not
    rest on imagery the tool reads. All structures harvested use WorldView-2/3,
    Pleiades or Kompsat-2 (code 8 means WorldView-3 in one of UNOSAT's code tables
    and Kompsat-2 in the other; both are very-high-resolution optical satellites).
 4. Window: from 24 February 2022, or the previous UNOSAT image if there was
    one, to the image on which the structure was first seen destroyed; at most
    92 days long.
 5. Places grouped into clusters that share imagery and surroundings:
    Kyiv west (Bucha, Irpin, Hostomel, Vorzel), Borodyanka, Chernihiv, Kharkiv,
    Mariupol (incl. Azovstal). Within each cluster, structures drawn in a seeded
    random order and kept only if at least SPACING_M from every one already kept,
    up to PER_CLUSTER.
 6. Held-out set by cluster: clusters taken in a seeded random order into the
    held-out set until it holds at least 40% of the claims; the rest are the
    development set. The held-out set is scored once, after the development
    write-up.

A claim reads "a building at this point was destroyed between start and end";
the site is a 100 m circle (radius_km 0.1).
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 20261210
SITE_KM = 0.1
SPACING_M = 500.0
PER_CLUSTER = 30
MAX_WINDOW_D = 92
WAR_START = date(2022, 2, 24)
HELDOUT_SHARE = 0.40
SENTINEL_CODES = {"42", "44", "45"}
SRC = Path("data/screening/unosat_ukraine_structures.csv")
OUT = Path("data/claims")

LAYER_PLACE = {
    "Azovstal_25April2022_CDA": ("Mariupol", "Azovstal steel works, Mariupol"),
    "Mariupol_14March2021_CDA_All_No_Military_V2": ("Mariupol", "Mariupol"),
    "UNOSAT_Mariupol_Livoberezhyny_DA_12May2022": ("Mariupol", "Mariupol (Livoberezhnyi/Zhovtnevyi)"),
    "Bucha_31March2022_CDA": ("Kyiv west", "Bucha"),
    "Irpin_31March2022_CDA": ("Kyiv west", "Irpin"),
    "Hostomel_31March2022_CDA": ("Kyiv west", "Hostomel"),
    "Vorzel_20220331_CDA": ("Kyiv west", "Vorzel"),
    "Borodyanka_CDA_20220502": ("Borodyanka", "Borodyanka"),
    "Chernihiv_28April2022_CDA": ("Chernihiv", "Chernihiv"),
    "Kharkiv_CDA_20220424": ("Kharkiv", "Kharkiv"),
    "damage_assessment": ("Kremenchuk", "Kremenchuk"),
}
HDX = "https://data.humdata.org/dataset/"


def metres(a, b) -> float:
    dy = (a[1] - b[1]) * 111_320
    dx = (a[0] - b[0]) * 111_320 * math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot(dx, dy)


def code(s: str) -> str:
    return s.split(".")[0] if s else s


def main() -> None:
    rows = list(csv.DictReader(SRC.open(encoding="utf-8")))
    seen: dict[str, int] = {}
    for r in rows:                         # feature number within its layer (file order)
        seen[r["layer"]] = seen.get(r["layer"], 0) + 1
        r["_fid"] = seen[r["layer"]]
    flow: dict = {"0_structures_assessed": len(rows)}
    rows = [r for r in rows if r["first_destroyed_date"]]
    flow["1_destroyed"] = len(rows)

    kept = []
    for r in rows:
        prev = r["previous_date"]
        i = 1 if prev else 0              # index of the round that first showed it destroyed
        sensors = [code(s) for s in r["sensor_ids"].split(";")]
        confs = [code(s) for s in r["confidence_ids"].split(";")]
        r["_sensor"], r["_conf"] = sensors[min(i, len(sensors) - 1)], confs[min(i, len(confs) - 1)]
        kept.append(r)
    rows = [r for r in kept if r["_conf"] in {"1", "2"}]
    flow["2_confidence_very_high_or_medium"] = len(rows)
    rows = [r for r in rows if r["_sensor"] not in SENTINEL_CODES]
    flow["3_not_sentinel_imagery"] = len(rows)

    for r in rows:
        end = date.fromisoformat(r["first_destroyed_date"])
        start = max(WAR_START, date.fromisoformat(r["previous_date"]) + timedelta(days=1)
                    if r["previous_date"] else WAR_START)
        r["_start"], r["_end"] = start, end
    rows = [r for r in rows if (r["_end"] - r["_start"]).days <= MAX_WINDOW_D]
    flow["4_window_at_most_92_days"] = len(rows)

    rng = random.Random(SEED)
    clusters: dict[str, list] = {}
    for r in sorted(rows, key=lambda r: (r["layer"], r["_fid"])):
        clusters.setdefault(LAYER_PLACE[r["layer"]][0], []).append(r)
    flow["5a_destroyed_by_cluster"] = {k: len(v) for k, v in sorted(clusters.items())}
    sampled: dict[str, list] = {}
    for name in sorted(clusters):
        pool = clusters[name][:]
        rng.shuffle(pool)
        pick: list = []
        for r in pool:
            p = (float(r["lon"]), float(r["lat"]))
            if all(metres(p, (float(q["lon"]), float(q["lat"]))) >= SPACING_M for q in pick):
                pick.append(r)
            if len(pick) == PER_CLUSTER:
                break
        sampled[name] = pick
    flow["5b_sampled_by_cluster"] = {k: len(v) for k, v in sampled.items()}

    order = sorted(sampled)
    rng.shuffle(order)
    total = sum(len(v) for v in sampled.values())
    held: list[str] = []
    for name in order:
        if sum(len(sampled[n]) for n in held) >= HELDOUT_SHARE * total:
            break
        held.append(name)
    flow["6_heldout_clusters"] = sorted(held)
    flow["6_dev_clusters"] = sorted(n for n in sampled if n not in held)

    def claim(r, part):
        cluster, place = LAYER_PLACE[r["layer"]]
        sid = str(r["site_id"]).split(".")[0]      # UNOSAT SiteID = type of location code
        return {
            "claim_id": f"ukr-{r['layer'].split('_')[0].lower()}-{r['layer'][-8:].lower()}-{r['_fid']:05d}",
            "text": f"A building in {place}, Ukraine, was destroyed between "
                    f"{r['_start'].isoformat()} and {r['_end'].isoformat()}",
            "change": "destroyed", "lat": round(float(r["lat"]), 6), "lon": round(float(r["lon"]), 6),
            "radius_km": SITE_KM, "start": r["_start"].isoformat(), "end": r["_end"].isoformat(),
            "object_m2": None, "truth": "true",
            "truth_source": f"UNOSAT CE20220223UKR, layer {r['layer']}, feature {r['_fid']} (site type code {sid}): destroyed "
                            f"on {r['_end'].isoformat()} image (sensor code {r['_sensor']}, "
                            f"confidence code {r['_conf']})",
            "source_url": HDX + r["dataset"], "pool": "true_event", "circular": False,
            "notes": f"cluster {cluster}; window from "
                     f"{'previous UNOSAT image' if r['previous_date'] else '24 Feb 2022'} "
                     f"to first image showing it destroyed",
            "tags": ["unosat", "ukraine", part, cluster.lower().replace(' ', '-')],
        }

    OUT.mkdir(parents=True, exist_ok=True)
    for part, names in (("dev", flow["6_dev_clusters"]), ("heldout", held)):
        claims = [claim(r, part) for n in names for r in sampled[n]]
        ids = [c["claim_id"] for c in claims]
        assert len(ids) == len(set(ids)), "duplicate claim ids"
        path = OUT / f"ukr_{part}.jsonl"
        with path.open("w", encoding="utf-8") as fh:
            for c in claims:
                fh.write(json.dumps(c, ensure_ascii=False) + "\n")
        flow[f"final_{part}"] = {"claims": len(claims),
                                 "by_cluster": {n: len(sampled[n]) for n in names},
                                 "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    flow.update(seed=SEED, site_radius_m=SITE_KM * 1000, spacing_m=SPACING_M,
                per_cluster_cap=PER_CLUSTER, max_window_days=MAX_WINDOW_D,
                heldout_share=HELDOUT_SHARE,
                source_sha256=hashlib.sha256(SRC.read_bytes()).hexdigest())
    (OUT / "ukr_flow.json").write_text(json.dumps(flow, indent=1))
    print(json.dumps(flow, indent=1))


if __name__ == "__main__":
    main()
