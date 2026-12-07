"""Turn per-source evidence into one verdict per claim (protocol section 4)."""

from __future__ import annotations

import math
import tomllib
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from .claims import APPLICABLE, MAX_RADIUS_KM, MIN_OBJECT_M2, ChangeType, Claim


class Verdict(str, Enum):
    SUPPORTED = "supported"
    CONTRADICTED = "contradicted"
    CANT_TELL = "cant_tell"


@dataclass
class Evidence:
    """What one source says about one claim.

    ``z`` is oriented so that positive means "the change the claim describes"
    (for ``untouched`` claims the orientation is that of any change; the
    verdict rules swap the outcome). ``absolute`` is the same signal on a
    fixed scale, used to stop a widely changed area from hiding a changed site,
    and to tell a real opposite change from merely less change than nearby.
    """

    source: str
    z: float = math.nan
    absolute: float = math.nan
    usable: bool = False
    reason: str = ""                  # why not usable, if so
    details: dict = field(default_factory=dict)


@dataclass
class Thresholds:
    t_hi: float = 3.0                 # z above this = clear change
    t_lo: float = 1.0                 # z below this = no sign of change
    # Absolute ceilings per source for "no change" (contradiction needs both)
    abs_lo: dict[str, float] = field(default_factory=lambda: {
        "sentinel1": 3.3, "sentinel2": 0.10, "firms": 0.5, "alphaearth": 0.15})
    min_sources_to_contradict: int = 2

    @classmethod
    def from_toml(cls, path: str | Path) -> "Thresholds":
        with open(path, "rb") as fh:
            d = tomllib.load(fh)
        return cls(**d)


@dataclass
class Result:
    claim_id: str
    verdict: Verdict
    reason: str
    evidence: list[Evidence]


def _quiet(e: Evidence, th: Thresholds) -> bool:
    """No sign of change, relative to the comparison patches AND on the absolute scale."""
    ceiling = th.abs_lo.get(e.source, math.inf)
    return (not math.isnan(e.z) and e.z < th.t_lo
            and not math.isnan(e.absolute) and e.absolute < ceiling)


def decide(claim: Claim, evidence: list[Evidence],
           th: Thresholds | None = None) -> Result:
    th = th or Thresholds()

    if claim.radius_km > MAX_RADIUS_KM:
        return Result(claim.claim_id, Verdict.CANT_TELL, "location_too_vague", evidence)
    if claim.object_m2 is not None and claim.object_m2 < MIN_OBJECT_M2:
        return Result(claim.claim_id, Verdict.CANT_TELL, "below_resolution", evidence)

    applicable = APPLICABLE[claim.change]
    usable = [e for e in evidence
              if e.source in applicable and e.usable and not math.isnan(e.z)]
    if not usable:
        reasons = sorted({e.reason for e in evidence if e.source in applicable and e.reason})
        return Result(claim.claim_id, Verdict.CANT_TELL,
                      "no_usable_source" + (":" + ",".join(reasons) if reasons else ""),
                      evidence)

    changed = [e for e in usable if e.z > th.t_hi]
    # "Opposite" needs the raw signal to go the other way, not just less change
    # than the surroundings (e.g. a flooded town inside an even wetter plain).
    opposite = [e for e in usable if e.z < -th.t_hi
                and not math.isnan(e.absolute) and e.absolute < 0]
    quiet = [e for e in usable if _quiet(e, th)]

    # "Change happened" vs "nothing happened", before applying claim polarity
    if changed and not opposite:
        state, why = "change", "change_in:" + ",".join(e.source for e in changed)
    elif opposite and not changed:
        state, why = "opposite", "opposite_in:" + ",".join(e.source for e in opposite)
    elif changed and opposite:
        state, why = "mixed", "sources_disagree"
    elif len(quiet) == len(usable) and len(quiet) >= th.min_sources_to_contradict:
        state, why = "nothing", "quiet_in:" + ",".join(e.source for e in quiet)
    elif len(quiet) == len(usable):
        state, why = "weak_nothing", "only_one_quiet_source"
    else:
        state, why = "unclear", "between_thresholds"

    if claim.change is ChangeType.UNTOUCHED:
        # Change of any kind contradicts "untouched"; quiet sources support it.
        mapping = {"change": Verdict.CONTRADICTED, "opposite": Verdict.CONTRADICTED,
                   "nothing": Verdict.SUPPORTED}
    else:
        # An opposite signal (e.g. less water after a "flood") counts as no
        # support but is not enough on its own to contradict: it could be a
        # recession after an earlier peak.
        mapping = {"change": Verdict.SUPPORTED, "nothing": Verdict.CONTRADICTED}

    return Result(claim.claim_id, mapping.get(state, Verdict.CANT_TELL), why, evidence)
