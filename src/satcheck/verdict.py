"""Turn per-source evidence into one verdict per claim (protocol section 4)."""

from __future__ import annotations

import math
import tomllib
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from .claims import APPLICABLE, MAX_RADIUS_KM, MIN_OBJECT_M2, ChangeType, Claim


class Verdict(str, Enum):
    SUPPORTED = "supported"            # the site itself stands out as claimed
    AREA_CHANGED = "area_changed"      # large change in the area; site not singled out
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
    """Provisional values; tuned on the development set, then frozen."""
    t_hi: float = 3.0                 # z above this = site stands out
    t_lo: float = 1.0                 # z below this = site does not stand out
    # Raw change below these = "quiet" (contradiction needs quiet in z AND raw)
    abs_lo: dict[str, float] = field(default_factory=lambda: {
        "sentinel1": 2.0, "sentinel2": 0.05, "firms": 0.5, "alphaearth": 0.10})
    # Raw change above these = clear change in the area (sentinel1: 3.3 is
    # the PWTT default damage threshold, Ballinger 2024)
    abs_hi: dict[str, float] = field(default_factory=lambda: {
        "sentinel1": 3.3, "sentinel2": 0.10, "firms": 3.0, "alphaearth": 0.20})
    min_sources_to_contradict: int = 2

    @classmethod
    def from_toml(cls, path: str | Path) -> "Thresholds":
        """Read thresholds; per-source tables are merged over the defaults, so a
        file that lists only some sources keeps the others."""
        with open(path, "rb") as fh:
            d = tomllib.load(fh)
        base = cls()
        for k in ("abs_lo", "abs_hi"):
            if k in d:
                d[k] = {**getattr(base, k), **d[k]}
        unknown = set(d) - set(cls.__dataclass_fields__)
        if unknown:
            raise ValueError(f"unknown threshold keys: {sorted(unknown)}")
        return cls(**d)


@dataclass
class Result:
    claim_id: str
    verdict: Verdict
    reason: str
    evidence: list[Evidence]


def limit(table: dict, source: str, change: ChangeType) -> float:
    """Threshold for a source, using a claim-type entry ("sentinel2.burned") if
    there is one: Sentinel-2 uses a different index for each claim type."""
    return table.get(f"{source}.{change.value}", table.get(source, math.inf))


def _quiet(e: Evidence, th: Thresholds, change: ChangeType) -> bool:
    """No sign of change, relative to the comparison patches AND on the absolute scale."""
    ceiling = limit(th.abs_lo, e.source, change)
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
    quiet = [e for e in usable if _quiet(e, th, claim.change)]
    # Large raw change in the claimed direction, whether or not the site stands out
    area = [e for e in usable if not math.isnan(e.absolute)
            and e.absolute >= limit(th.abs_hi, e.source, claim.change)]

    names = lambda es: ",".join(e.source for e in es)  # noqa: E731
    if changed and not opposite:
        state, why = "change", "change_in:" + names(changed)
    elif opposite and not changed:
        state, why = "opposite", "opposite_in:" + names(opposite)
    elif changed and opposite:
        state, why = "mixed", "sources_disagree"
    elif area:
        state, why = "area", "area_change_in:" + names(area)
    elif len(quiet) == len(usable) and len(quiet) >= th.min_sources_to_contradict:
        state, why = "nothing", "quiet_in:" + names(quiet)
    elif len(quiet) == len(usable):
        state, why = "weak_nothing", "only_one_quiet_source"
    else:
        state, why = "unclear", "between_thresholds"

    if claim.change is ChangeType.UNTOUCHED:
        # Change at the site contradicts "untouched"; quiet sources support it.
        # Change only in the wider area cannot say whether the site was hit.
        mapping = {"change": Verdict.CONTRADICTED, "opposite": Verdict.CONTRADICTED,
                   "nothing": Verdict.SUPPORTED}
    else:
        # An opposite signal alone is not enough to contradict: it could be a
        # recession after an earlier peak.
        mapping = {"change": Verdict.SUPPORTED, "area": Verdict.AREA_CHANGED,
                   "nothing": Verdict.CONTRADICTED}

    return Result(claim.claim_id, mapping.get(state, Verdict.CANT_TELL), why, evidence)


SOURCE_NAMES = {"sentinel1": "radar (Sentinel-1)", "sentinel2": "optical images (Sentinel-2)",
                "firms": "fire detections (NASA FIRMS)", "alphaearth": "yearly change (AlphaEarth)"}

_REASONS = {
    "location_too_vague": "The place is too vague (more than 5 km of uncertainty) to check from space.",
    "below_resolution": "The object is too small for free 10 m satellite images.",
    "no_usable_source": "No satellite source had usable images (cloud, too few passes or no data).",
    "change_in": "In {src}, the site changes more than the area around it.",
    "opposite_in": "{src} show the opposite of the claimed change at the site.",
    "sources_disagree": "The sources disagree about the site.",
    "area_change_in": "In {src}, the wider area clearly changed, but the site does not stand out "
                      "from its surroundings, so this specific place cannot be confirmed.",
    "quiet_in": "In {src}, no sign of the claimed change at the site, compared with the "
                "surroundings and in absolute terms.",
    "only_one_quiet_source": "Only one source could look, and it saw no change; one source is "
                             "not enough to contradict a claim.",
    "between_thresholds": "Nothing clear either way: the change at the site is within the normal range, "
                          "but not small enough to rule the claim out.",
}

VERDICT_LABEL = {
    Verdict.SUPPORTED: "Supported",
    Verdict.AREA_CHANGED: "Area changed, site not confirmed",
    Verdict.CONTRADICTED: "Contradicted",
    Verdict.CANT_TELL: "Can't tell",
}


_UNUSABLE = {
    "cloud_over_site": "cloud over the site", "no_scenes": "no images in the window",
    "too_few_acquisitions": "too few radar passes", "no_valid_pixels": "no valid pixels",
    "no_map_key": "no fire-data key", "stale_cache": "results out of date (run gather again)",
    "late_in_year": "the event is late in the year and the next yearly layer is not out yet",
    "year_not_available": "no yearly layer for that year",
}


def source_status(e: Evidence, th: Thresholds, change: ChangeType) -> str:
    """What one source saw, in plain words (independent of the verdict rules)."""
    name = SOURCE_NAMES.get(e.source, e.source)
    name = name[0].upper() + name[1:]
    if not e.usable:
        why = _UNUSABLE.get(e.reason.split(":")[0], e.reason.split(":")[0].replace("_", " "))
        return f"{name}: not available ({why})"
    if e.z > th.t_hi:
        return f"{name}: the site stands out from its surroundings"
    if e.absolute >= limit(th.abs_hi, e.source, change):
        return f"{name}: the wider area clearly changed, the site does not stand out"
    if _quiet(e, th, change):
        return f"{name}: no sign of change"
    return f"{name}: no unusual change at the site (within the range seen at places where nothing happened)"


def explain_sources(result: Result, th: Thresholds, change: ChangeType) -> str:
    """One line per source, and a note when only one source could look, e.g.
    'Radar ...: no unusual change at the site; Optical ...: not available (cloud
    over the site). Seen by radar only, not confirmed by a second source.'
    """
    lines = [source_status(e, th, change) for e in result.evidence]
    text = "; ".join(lines) + "."
    usable = [e for e in result.evidence if e.usable]
    if len(usable) == 1 and len(result.evidence) > 1:
        text += (f" Seen by {SOURCE_NAMES.get(usable[0].source, usable[0].source)} only, "
                 "not confirmed by a second source.")
    return text


def explain(result: Result) -> str:
    """One plain-language sentence for a verdict, e.g. for a triage list."""
    code, _, srcs = result.reason.partition(":")
    if code == "no_usable_source":
        why = sorted({_UNUSABLE.get(r.split(":")[0], r.split(":")[0].replace("_", " "))
                      for r in srcs.split(",") if r})
        tail = f" ({'; '.join(why)})" if why else ""
        return f"{VERDICT_LABEL[result.verdict]}. No satellite source had usable data{tail}."
    if code == "change_in":
        # FIRMS compares the site with earlier years; the others with nearby patches
        srcs_l = [x for x in srcs.split(",") if x]
        parts = []
        spatial = [x for x in srcs_l if x != "firms"]
        if spatial:
            names = [SOURCE_NAMES.get(x, x) for x in spatial]
            parts.append(f"in {' and '.join(names)}, the site changes more than the area around it")
        if "firms" in srcs_l:
            parts.append("far more fires were detected at the site than in the same weeks "
                         "of earlier years (NASA FIRMS)")
        text = "; ".join(parts)
        return f"{VERDICT_LABEL[result.verdict]}. {text[0].upper()}{text[1:]}."
    template = _REASONS.get(code, result.reason)
    if "{src}" in template:
        names = [SOURCE_NAMES.get(s, s) for s in srcs.split(",") if s]
        joined = " and ".join(names) if len(names) < 3 else ", ".join(names[:-1]) + " and " + names[-1]
        template = template.replace("{src}", joined)
        template = template[0].upper() + template[1:]
    return f"{VERDICT_LABEL[result.verdict]}. {template}"
