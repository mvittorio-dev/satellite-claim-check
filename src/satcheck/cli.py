"""Command line: ``satcheck gather|score|controls <claims.jsonl>``."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from .claims import Truth, load_claims, save_claims
from .controls import shift_date, shift_place
from .engine import gather, verdicts
from .scoring import cant_tell_reasons, score, score_by_pool, table
from .report import write as write_report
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
    g.add_argument("--shard", default="", help="I/N: only claims whose position modulo N is I")

    s = sub.add_parser("score", help="verdicts and scores from cached evidence")
    s.add_argument("claims")
    s.add_argument("--cache", default="data/evidence")
    s.add_argument("--thresholds")
    s.add_argument("--only", default="", help="restrict sources, e.g. sentinel2")
    s.add_argument("--out", default="")

    r = sub.add_parser("report", help="ranked triage report (Markdown + self-contained HTML)")
    r.add_argument("claims", nargs="+", help="one or more claims files")
    r.add_argument("--cache", default="data/evidence")
    r.add_argument("--thresholds")
    r.add_argument("--out", required=True, help="output folder, e.g. reports/demo")
    r.add_argument("--title", default="Satellite claim check")
    r.add_argument("--draw", action="store_true",
                   help="draw evidence pictures (needs the eo extra and network)")

    c = sub.add_parser("controls", help="write shifted-place and shifted-date controls")
    c.add_argument("claims")
    c.add_argument("--out", required=True)
    c.add_argument("--seed", type=int, default=20261206)
    c.add_argument("--kind", choices=["date", "place", "both"], default="date",
                   help="date: same place one year earlier (registered); place: moved 5-20 km")

    a = ap.parse_args(argv)
    if a.cmd == "report":
        claims = [c for f in a.claims for c in load_claims(f)]
        th = _thresholds(a.thresholds)
        res = verdicts(claims, Path(a.cache), th)
        out = Path(a.out)
        figs = {}
        no_imagery = {r.claim_id for r in res
                      if r.reason in ("below_resolution", "location_too_vague")}
        for cl in claims:
            png = out / "figures" / f"{cl.claim_id}.png"
            if a.draw and not png.exists() and cl.claim_id not in no_imagery:
                from .figures import case_figure
                try:
                    case_figure(cl, png, log=lambda m, i=cl.claim_id: print(f"[{i}] {m}", flush=True))
                except Exception as exc:  # pictures are a bonus; never lose the report
                    print(f"[{cl.claim_id}] figure failed: {type(exc).__name__}: {exc}", flush=True)
            if png.exists():
                figs[cl.claim_id] = png
        md, htm = write_report(claims, res, out, figs, a.title, th)
        print(f"wrote {md} and {htm} ({len(figs)} of {len(claims)} claims with pictures)")
        return
    claims = load_claims(a.claims)

    if a.cmd == "gather":
        srcs = tuple(x for x in a.sources.split(",") if x) or None
        if a.shard:
            i, n = (int(x) for x in a.shard.split("/"))
            claims = [c for k, c in enumerate(claims) if k % n == i]
            print(f"shard {i}/{n}: {len(claims)} claims", flush=True)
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
        ctrl = []
        if a.kind in ("place", "both"):
            ctrl += [shift_place(cl, rng) for cl in true_claims]
        if a.kind in ("date", "both"):
            ctrl += [shift_date(cl) for cl in true_claims]
        save_claims(ctrl, a.out)
        print(f"wrote {len(ctrl)} control claims to {a.out}")


if __name__ == "__main__":
    main()
