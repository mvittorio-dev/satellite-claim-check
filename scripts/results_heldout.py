"""Held-out results (docs/results_heldout.md), registered analysis.

Run once, after OSF registration (https://doi.org/10.17605/OSF.IO/FGKMY) with the
code at tag protocol-v1. Prints Markdown computed from the cached evidence and
config/thresholds.toml. Do not change thresholds or rerun to look for a better result.
"""
from pathlib import Path

import pandas as pd

from satcheck.claims import load_claims
from satcheck.engine import load_cached, verdicts
from satcheck.scoring import wilson
from satcheck.verdict import Thresholds

CACHE = Path("data/evidence")
SETS = [  # file, set, claim kind, tags that name the group
    ("data/claims/ukr_heldout.jsonl", "ukraine", "true", ("kharkiv", "mariupol")),
    ("data/claims/ukr_heldout_controls.jsonl", "ukraine", "control: one year earlier", ("kharkiv", "mariupol")),
    ("data/claims/ukr_heldout_abroad.jsonl", "ukraine", "control: same dates abroad", ("kharkiv", "mariupol")),
    ("data/claims/ems_heldout.jsonl", "ems", "true", ("wildfire", "flood")),
    ("data/claims/ems_heldout_controls.jsonl", "ems", "control: one year earlier", ("wildfire", "flood")),
]
ORDER = ["supported", "area_changed", "contradicted", "cant_tell"]


def rate(k: int, n: int) -> str:
    lo, hi = wilson(k, n)
    return f"{k}/{n} ({k / n:.0%}; 95% CI {lo:.0%} to {hi:.0%})"


def main() -> None:
    th = Thresholds.from_toml("config/thresholds.toml")
    rows, ev = [], []
    for f, st, kind, groups in SETS:
        claims = load_claims(f)
        for c, r in zip(claims, verdicts(claims, CACHE, th)):
            assert c.claim_id == r.claim_id
            g = next(t for t in c.tags if t in groups)
            rows.append(dict(set=st, kind=kind, group=g, claim=c.claim_id, verdict=r.verdict.value,
                             reason=getattr(r, "reason", "")))
            for e in load_cached(c, CACHE):
                ev.append(dict(set=st, kind=kind, group=g, source=e.source, usable=e.usable,
                               reason=e.reason, z=e.z, raw=e.absolute))
    d, e = pd.DataFrame(rows), pd.DataFrame(ev)
    d.to_csv("data/results/heldout_verdicts.csv", index=False)
    for st in ("ukraine", "ems"):
        x = d[d.set == st]
        print(f"## {st}: verdicts by group\n")
        t = pd.crosstab([x.kind, x.group], x.verdict).reindex(columns=ORDER, fill_value=0)
        t["total"] = t.sum(axis=1)
        print(t.to_markdown(), "\n")
        print(f"## {st}: registered outcomes\n")
        for kind in x.kind.unique():
            for grp in [None, *sorted(x[x.kind == kind].group.unique())]:
                y = x[(x.kind == kind) & ((x.group == grp) if grp else True)]
                n, lab = len(y), f"{kind}, {grp or 'pooled'}"
                if kind == "true":
                    print(f"- {lab}: contradicted (Q1, primary) {rate(int((y.verdict == 'contradicted').sum()), n)}")
                    print(f"- {lab}: site level, supported or contradicted (Q2) "
                          f"{rate(int(y.verdict.isin(['supported', 'contradicted']).sum()), n)}")
                    print(f"- {lab}: change at or around the site "
                          f"{rate(int(y.verdict.isin(['supported', 'area_changed']).sum()), n)}")
                else:
                    print(f"- {lab}: supported (Q3, false support) {rate(int((y.verdict == 'supported').sum()), n)}")
                    print(f"- {lab}: area changed {rate(int((y.verdict == 'area_changed').sum()), n)}")
        print()
        ct = x[x.verdict == "cant_tell"]
        if not ct.empty:
            print(f"## {st}: reasons for can't tell\n")
            print(ct.groupby(["kind", "reason"]).size().to_markdown(), "\n")
        u = e[(e.set == st) & ~e.usable]
        if not u.empty:
            print(f"## {st}: unusable readings\n")
            print(u.groupby(["kind", "source", "reason"]).size().to_markdown(), "\n")


if __name__ == "__main__":
    main()
