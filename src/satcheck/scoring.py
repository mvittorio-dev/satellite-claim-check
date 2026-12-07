"""Benchmark scores (protocol section 6), each with a Wilson 95% interval."""

from __future__ import annotations

import math
from dataclasses import dataclass

import pandas as pd

from .claims import Claim, Truth
from .verdict import Result, Verdict


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    """Wilson score interval for k successes out of n."""
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


@dataclass
class Rate:
    name: str
    k: int
    n: int

    @property
    def value(self) -> float:
        return self.k / self.n if self.n else math.nan

    @property
    def ci(self) -> tuple[float, float]:
        return wilson(self.k, self.n)

    def plain(self) -> str:
        """'3 of 60 (5%, 95% interval 2% to 14%)'."""
        if not self.n:
            return f"{self.name}: no claims"
        lo, hi = self.ci
        return (f"{self.name}: {self.k} of {self.n} ({self.value:.0%}, "
                f"95% interval {lo:.0%} to {hi:.0%})")


def table(claims: list[Claim], results: list[Result]) -> pd.DataFrame:
    by_id = {r.claim_id: r for r in results}
    rows = []
    for c in claims:
        r = by_id[c.claim_id]
        rows.append({"claim_id": c.claim_id, "change": c.change.value,
                     "truth": c.truth.value, "pool": c.pool, "circular": c.circular,
                     "verdict": r.verdict.value, "reason": r.reason})
    return pd.DataFrame(rows)


def score(claims: list[Claim], results: list[Result],
          include_circular: bool = False) -> dict[str, Rate]:
    """Main rates. Claims whose truth label is circular are left out unless asked."""
    df = table(claims, results)
    if not include_circular:
        df = df[~df.circular]
    resolved = df[df.truth != Truth.UNRESOLVED.value]
    true_ = resolved[resolved.truth == Truth.TRUE.value]
    false_ = resolved[resolved.truth == Truth.FALSE.value]
    decided = resolved[resolved.verdict.isin([Verdict.SUPPORTED.value, Verdict.CONTRADICTED.value])]
    correct = (((decided.truth == "true") & (decided.verdict == "supported"))
               | ((decided.truth == "false") & (decided.verdict == "contradicted")))
    return {
        "coverage": Rate("Decided at site level (supported or contradicted)",
                         int(df.verdict.isin(["supported", "contradicted"]).sum()), len(df)),
        "area_level": Rate("Area changed, site not confirmed",
                           int((df.verdict == Verdict.AREA_CHANGED.value).sum()), len(df)),
        "false_area": Rate("False claims with area change",
                           int((false_.verdict == "area_changed").sum()), len(false_)),
        "false_contradiction": Rate("True claims marked contradicted",
                                    int((true_.verdict == "contradicted").sum()), len(true_)),
        "false_support": Rate("False claims marked supported",
                              int((false_.verdict == "supported").sum()), len(false_)),
        "accuracy_decided": Rate("Correct among decided", int(correct.sum()), len(decided)),
    }


def score_by_pool(claims: list[Claim], results: list[Result]) -> dict[str, dict[str, Rate]]:
    pools = sorted({c.pool for c in claims})
    ids = {p: {c.claim_id for c in claims if c.pool == p} for p in pools}
    return {p: score([c for c in claims if c.claim_id in ids[p]],
                     [r for r in results if r.claim_id in ids[p]]) for p in pools}


def cant_tell_reasons(claims: list[Claim], results: list[Result]) -> pd.DataFrame:
    df = table(claims, results)
    ct = df[df.verdict == Verdict.CANT_TELL.value].copy()
    ct["reason"] = ct.reason.str.split(":").str[0]
    return ct.groupby(["change", "reason"]).size().rename("claims").reset_index()
