"""Numbers for the Ukraine development results (docs/results_dev.md).

Prints Markdown tables computed from the cached evidence and config/thresholds.toml.
Never run on ukr_heldout.jsonl before the protocol is frozen.
"""
import json
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

from satcheck.claims import load_claims
from satcheck.engine import load_cached, verdicts
from satcheck.scoring import wilson
from satcheck.verdict import Thresholds

CACHE = Path("data/evidence")
SETS = [("data/claims/ukr_dev.jsonl", "true"), ("data/claims/ukr_dev_controls.jsonl", "control"),
        ("data/claims/ukr_dev_abroad.jsonl", "abroad")]
CLUSTERS = ("kyiv-west", "chernihiv", "borodyanka")


def auc(a, b):
    return sum((x > y) + 0.5 * (x == y) for x, y in product(a, b)) / (len(a) * len(b))


def main() -> None:
    th = Thresholds.from_toml("config/thresholds.toml")
    rows, ev = [], []
    for f, kind in SETS:
        claims = load_claims(f)
        for c, r in zip(claims, verdicts(claims, CACHE, th)):
            assert c.claim_id == r.claim_id
            cl = next(t for t in c.tags if t in CLUSTERS)
            rows.append(dict(kind=kind, cluster=cl, verdict=r.verdict.value, reason=getattr(r, "reason", "")))
            for e in load_cached(c, CACHE):
                ev.append(dict(kind=kind, source=e.source, usable=e.usable, reason=e.reason,
                               z=e.z, raw=e.absolute))
            ae = CACHE / c.claim_id / "alphaearth.json"   # stored, no longer used for verdicts
            if ae.exists():
                r = json.loads(ae.read_text())
                ev.append(dict(kind=kind, source="alphaearth", usable=r.get("usable", False),
                               reason=r.get("reason", ""), z=r.get("z", float("nan")),
                               raw=r.get("absolute", float("nan"))))
    d, e = pd.DataFrame(rows), pd.DataFrame(ev)
    order = ["supported", "area_changed", "contradicted", "cant_tell"]
    t = pd.crosstab([d.kind, d.cluster], d.verdict).reindex(columns=order, fill_value=0)
    print("## Verdicts by cluster\n")
    print(t.to_markdown())
    print()
    for kind in ("true", "control", "abroad"):
        x = d[d.kind == kind]
        n = len(x)
        for v in order:
            k = int((x.verdict == v).sum())
            lo, hi = wilson(k, n)
            print(f"- {kind}: {v} {k}/{n} ({k/n:.0%}; 95% CI {lo:.0%} to {hi:.0%})")
        k = int(x.verdict.isin(["supported", "area_changed"]).sum())
        lo, hi = wilson(k, n)
        print(f"- {kind}: clear change at or around the site {k}/{n} ({k/n:.0%}; 95% CI {lo:.0%} to {hi:.0%})")
    print("\n## Raw readings and separation (usable readings)\n")
    out = []
    for s in ("sentinel1", "sentinel2", "alphaearth"):
        u = e[(e.source == s) & e.usable]
        tr = u[u.kind == "true"]
        for ck in ("control", "abroad"):
            co = u[u.kind == ck]
            if co.empty:
                continue
            out.append(dict(source=s, controls=ck, n_true=len(tr), n_control=len(co),
                            raw_median_true=round(tr.raw.median(), 3), raw_median_control=round(co.raw.median(), 3),
                            raw_p90_control=round(np.percentile(co.raw, 90), 3),
                            auc_raw=round(auc(tr.raw.values, co.raw.values), 3),
                            z_gt3_true=int((tr.z > 3).sum()), z_gt3_control=int((co.z > 3).sum()),
                            auc_z=round(auc(tr.z.values, co.z.values), 3)))
    print(pd.DataFrame(out).to_markdown(index=False))
    print("\n## Unusable readings\n")
    print(e[~e.usable].groupby(["kind", "source", "reason"]).size().to_markdown())


if __name__ == "__main__":
    main()
