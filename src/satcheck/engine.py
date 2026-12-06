"""Run the evidence sources for each claim and cache what they return.

Evidence is fetched once and stored as JSON, so verdicts can be recomputed
with different thresholds (on the development set only) without fetching
imagery again.
"""

from __future__ import annotations

import json
import math
import traceback
from dataclasses import asdict
from pathlib import Path

from . import evidence as ev_mod
from .claims import APPLICABLE, Claim
from .verdict import Evidence, Result, Thresholds, decide


def _ev_to_json(e: Evidence) -> dict:
    d = asdict(e)
    for k in ("z", "absolute"):
        if isinstance(d[k], float) and math.isnan(d[k]):
            d[k] = None
    return d


def _ev_from_json(d: dict) -> Evidence:
    d = dict(d)
    for k in ("z", "absolute"):
        d[k] = math.nan if d.get(k) is None else float(d[k])
    return Evidence(**d)


def cache_path(root: Path, claim_id: str, source: str) -> Path:
    return root / claim_id / f"{source}.json"


def gather(claim: Claim, root: Path, sources: tuple[str, ...] | None = None,
           refresh: bool = False) -> list[Evidence]:
    """Evidence for one claim from every applicable source, using the cache."""
    out = []
    for name in APPLICABLE[claim.change]:
        if sources and name not in sources:
            continue
        path = cache_path(root, claim.claim_id, name)
        if path.exists() and not refresh:
            cached = _ev_from_json(json.loads(path.read_text()))
            if not cached.reason.startswith("error:"):   # failures are retried
                out.append(cached)
                continue
        try:
            e = ev_mod.get(name).evidence(claim)
        except Exception as exc:  # record the failure as unusable evidence
            e = Evidence(name, usable=False, reason=f"error:{type(exc).__name__}",
                         details={"message": str(exc)[:500],
                                  "trace": traceback.format_exc(limit=3)[-1500:]})
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(_ev_to_json(e), indent=1, default=str))
        out.append(e)
    return out


def load_cached(claim: Claim, root: Path) -> list[Evidence]:
    out = []
    for name in APPLICABLE[claim.change]:
        p = cache_path(root, claim.claim_id, name)
        if p.exists():
            out.append(_ev_from_json(json.loads(p.read_text())))
    return out


def verdicts(claims: list[Claim], root: Path, th: Thresholds,
             only: tuple[str, ...] | None = None) -> list[Result]:
    """Verdicts from cached evidence. ``only`` restricts sources (e.g. Sentinel-2
    alone for question Q4)."""
    res = []
    for c in claims:
        evs = load_cached(c, root)
        if only:
            evs = [e for e in evs if e.source in only]
        res.append(decide(c, evs, th))
    return res
