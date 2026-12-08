"""Command line: ``satcheck gather|score|controls <claims.jsonl>``."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from .claims import Truth, load_claims, save_claims
from .controls import shift_date, shift_place
from .engine import gather, verdicts
from .scoring import cant_tell_reasons, score, score_by_pool, table
from .verdict import Thresholds, explain

DEFAULT_THRESHOLDS = Path("config/thresholds.toml")


def _thresholds(path: str | None) -> Thresholds:
    p = Path(path) if path else DEFAULT_THRESHOLDS
    return Thresholds.from_toml(p) if p.exists() else Thresholds()


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="satcheck")
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("gather", help="fetch and cache evidence for each claim")
    g.add_argument("claims")
    g.add_argument("--cache", default="data/evidence")
    g.add_argument("--sources", default="", help="comma list, default all applicable")
    g.add_argument("--refresh", action="store_true")

    s = sub.add_parser("score", help="verdicts and scores from cached evidence")
    s.add_argument("claims")
    s.add_argument("--cache", default="data/evidence")
    s.add_argument("--thresholds")
    s.add_argument("--only", default="", help="restrict sources, e.g. sentinel2")
    s.add_argument("--out", default="")

    c = sub.add_parser("controls", help="write shifted-place and shifted-date controls")
    c.add_argument("claims")
    c.add_argument("--out", required=True)
    c.add_argument("--seed", type=int, default=20261206)

    a = ap.parse_args(argv)
    claims = load_claims(a.claims)

    if a.cmd == "gather":
        srcs = tuple(x for x in a.sources.split(",") if x) or None
        for cl in claims:
            evs = gather(cl, Path(a.cache), srcs, a.refresh,
                         log=lambda m: print(m, flush=True))
            print(cl.claim_id, " ".join(f"{e.source}:{'ok' if e.usable else e.reason}" for e in evs))

    elif a.cmd == "score":
        only = tuple(x for x in a.only.split(",") if x) or None
        res = verdicts(claims, Path(a.cache), _thresholds(a.thresholds), only)
        for r in res:
            print(f"{r.claim_id}: {explain(r)}")
        print()
        for r in score(claims, res).values():
            print(r.plain())
        pools = score_by_pool(claims, res)
        if len(pools) > 1:
            for pool, rates in pools.items():
                print(f"\n[{pool}]")
                for r in rates.values():
                    print("  " + r.plain())
        print()
        reasons = cant_tell_reasons(claims, res)
        print("No can't-tell verdicts." if reasons.empty else
              "Can't tell, by reason:\n" + reasons.to_string(index=False))
        if a.out:
            table(claims, res).to_csv(a.out, index=False)

    elif a.cmd == "controls":
        rng = np.random.default_rng(a.seed)
        true_claims = [cl for cl in claims if cl.truth is Truth.TRUE]
        ctrl = [shift_place(cl, rng) for cl in true_claims] + [shift_date(cl) for cl in true_claims]
        save_claims(ctrl, a.out)
        print(f"wrote {len(ctrl)} control claims to {a.out}")


if __name__ == "__main__":
    main()
