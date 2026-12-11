"""Run the evidence sources for each claim and cache what they return.

Evidence is fetched once and stored as JSON, so verdicts can be recomputed
with different thresholds (on the development set only) without fetching
imagery again.
"""

from __future__ import annotations

import hashlib
import json
import math
import traceback
from dataclasses import asdict
from pathlib import Path

from . import evidence as ev_mod
from .claims import APPLICABLE, MAX_RADIUS_KM, MIN_OBJECT_M2, Claim
from .verdict import Evidence, Result, Thresholds, decide


# Bump when a source's method changes, so cached evidence is refetched.
METHOD_VERSION = "2026-12-08c"
# Per-source overrides, so a change to one source refetches only that source
SOURCE_VERSION = {"firms": "2026-12-10", "sentinel1": "2026-12-11b"}


def fingerprint(claim: Claim, source: str) -> str:
    """Short hash of everything that determines a source's evidence for a claim."""
    key = json.dumps([SOURCE_VERSION.get(source, METHOD_VERSION), source, claim.change.value, round(claim.lat, 6),
                      round(claim.lon, 6), claim.radius_km, claim.object_m2,
                      claim.start.isoformat(), claim.end.isoformat()])
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def _ev_to_json(e: Evidence, fp: str = "") -> dict:
    d = asdict(e)
    d["fingerprint"] = fp
    for k in ("z", "absolute"):
        if isinstance(d[k], float) and math.isnan(d[k]):
            d[k] = None
    return d


def _ev_from_json(d: dict) -> Evidence:
    d = dict(d)
    d.pop("fingerprint", None)
    for k in ("z", "absolute"):
        d[k] = math.nan if d.get(k) is None else float(d[k])
    return Evidence(**d)


def cache_path(root: Path, claim_id: str, source: str) -> Path:
    return root / claim_id / f"{source}.json"


def gather(claim: Claim, root: Path, sources: tuple[str, ...] | None = None,
           refresh: bool = False, log=None) -> list[Evidence]:
    """Evidence for one claim from every applicable source, using the cache.

    ``log`` (e.g. ``print``) is called after each source with its outcome and
    time, so slow or failing sources show up in workflow logs."""
    import time
    # Claims the verdict rules reject before looking at imagery need no downloads
    if claim.radius_km > MAX_RADIUS_KM or (claim.object_m2 is not None
                                          and claim.object_m2 < MIN_OBJECT_M2):
        if log:
            log(f"{claim.claim_id}: skipped (place too vague or object too small)")
        return []
    out = []
    for name in APPLICABLE[claim.change]:
        if sources and name not in sources:
            continue
        path = cache_path(root, claim.claim_id, name)
        fp = fingerprint(claim, name)
        if path.exists() and not refresh:
            raw = json.loads(path.read_text())
            cached = _ev_from_json(raw)
            # Reuse only if the claim and method are unchanged; failures are retried
            if raw.get("fingerprint") == fp and not cached.reason.startswith("error:"):
                out.append(cached)
                continue
        t0 = time.time()
        try:
            e = ev_mod.get(name).evidence(claim)
        except Exception as exc:  # record the failure as unusable evidence
            e = Evidence(name, usable=False, reason=f"error:{type(exc).__name__}",
                         details={"message": str(exc)[:500],
                                  "trace": traceback.format_exc(limit=3)[-1500:]})
        if log:
            state = f"z={e.z:.2f} raw={e.absolute:.3g}" if e.usable else e.reason
            log(f"{claim.claim_id} {name}: {state} ({time.time() - t0:.0f} s)")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(_ev_to_json(e, fp), indent=1, default=str))
        out.append(e)
    return out


def load_cached(claim: Claim, root: Path) -> list[Evidence]:
    """Cached evidence that still matches the claim and method.

    Stale entries (claim edited, or method changed since) come back as unusable
    with reason ``stale_cache``, so scoring never silently uses old results.
    """
    out = []
    for name in APPLICABLE[claim.change]:
        p = cache_path(root, claim.claim_id, name)
        if p.exists():
            raw = json.loads(p.read_text())
            if raw.get("fingerprint") != fingerprint(claim, name):
                out.append(Evidence(name, usable=False, reason="stale_cache"))
            else:
                out.append(_ev_from_json(raw))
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
