"""Figures for the README examples (runs in the ``figures`` workflow).

For each example claim: gather evidence, decide, draw the pictures with
``satcheck.figures.case_figure`` and write the verdicts to ``cases.json``.

Usage: python examples/case_figures.py data/claims/examples.jsonl docs/img
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from satcheck.claims import load_claims
from satcheck.engine import gather
from satcheck.figures import case_figure
from satcheck.verdict import Thresholds, decide, explain

# Claims drawn in the README (the illustrative too-small claim needs no picture)
DRAW = {"example-mariupol-theatre", "example-oleshky-flood"}


def run(claims_path: str, out_dir: str) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    th = Thresholds.from_toml("config/thresholds.toml")
    summary = {}
    for c in load_claims(claims_path):
        log = lambda m, cid=c.claim_id: print(f"[{cid}] {m}", flush=True)  # noqa: E731
        evs = gather(c, Path("data/evidence"), refresh=True, log=log)
        res = decide(c, evs, th)
        summary[c.claim_id] = {
            "verdict": res.verdict.value, "reason": res.reason, "explanation": explain(res),
            "evidence": {e.source: {"z": None if math.isnan(e.z) else round(e.z, 2),
                                     "absolute": None if math.isnan(e.absolute) else round(e.absolute, 3),
                                     "usable": e.usable, "reason": e.reason,
                                     **{k: v for k, v in e.details.items() if k != "trace"}}
                         for e in evs}}
        log(f"verdict {res.verdict.value} ({res.reason})")
        if c.claim_id in DRAW:
            info = case_figure(c, out / f"{c.claim_id}.png", log)
            summary[c.claim_id].update(info)
    (out / "cases.json").write_text(json.dumps(summary, indent=1, default=str))


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
