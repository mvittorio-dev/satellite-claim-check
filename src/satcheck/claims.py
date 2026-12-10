"""Claims: what is said to have happened, where and when.

A claim is hand-structured for the benchmark (place, window, type) and can
also be produced by an extractor. Geocoding uncertainty is kept, not hidden.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import date
from enum import Enum
from pathlib import Path


class ChangeType(str, Enum):
    DESTROYED = "destroyed"
    BURNED = "burned"
    FLOODED = "flooded"
    BUILT = "built"
    UNTOUCHED = "untouched"


class Truth(str, Enum):
    TRUE = "true"
    FALSE = "false"
    UNRESOLVED = "unresolved"


# Which sources can carry a signal for each claim type (protocol section 4).
# "untouched" uses every source: it is supported by the absence of change.
APPLICABLE: dict[ChangeType, tuple[str, ...]] = {
    # AlphaEarth is not used for destroyed or untouched claims: annual embeddings
    # do not show a single destroyed building, and their raw distance reads
    # "quiet" at real destruction (docs/alphaearth_check.md, 11 Dec 2026).
    ChangeType.DESTROYED: ("sentinel1", "sentinel2"),
    ChangeType.BURNED: ("firms", "sentinel2"),
    ChangeType.FLOODED: ("sentinel1", "sentinel2"),
    ChangeType.BUILT: ("sentinel1", "sentinel2", "alphaearth"),
    ChangeType.UNTOUCHED: ("sentinel1", "sentinel2", "firms"),
}

# Days added after the claim window when looking for "after" images.
# Floods drain within days, so their window hugs the event.
POST_EXTRA_DAYS: dict[ChangeType, int] = {
    ChangeType.DESTROYED: 30, ChangeType.BURNED: 30, ChangeType.FLOODED: 6,
    ChangeType.BUILT: 30, ChangeType.UNTOUCHED: 30,
}

def after_window(claim: "Claim") -> tuple[date, date]:
    """Dates whose images count as "after" the claimed event.

    Floods: from the start of the window (the peak is during it). Everything
    else: from the last day of the window, so images taken while a fire was
    still spreading or before a strike are not counted as "after".
    """
    from datetime import timedelta
    first = claim.start if claim.change is ChangeType.FLOODED else claim.end
    return first, claim.end + timedelta(days=POST_EXTRA_DAYS[claim.change])


MAX_RADIUS_KM = 5.0          # protocol: vaguer places are "can't tell"
MAX_WINDOW_DAYS = 31         # protocol inclusion rule
MIN_OBJECT_M2 = 400.0        # four Sentinel-2 pixels
SENTINEL1_START = date(2014, 10, 3)


@dataclass
class Claim:
    claim_id: str
    text: str                       # short paraphrase, not a copy of the source
    change: ChangeType
    lat: float
    lon: float
    radius_km: float                # geocoding uncertainty
    start: date
    end: date
    object_m2: float | None = None  # size of the claimed object, if known
    truth: Truth = Truth.UNRESOLVED
    truth_source: str = ""
    source_url: str = ""
    pool: str = ""                  # disinfo / true_event / factcheck
    circular: bool = False          # truth label rests on Sentinel imagery (report apart)
    notes: str = ""
    tags: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.change = ChangeType(self.change)
        self.truth = Truth(self.truth)
        if isinstance(self.start, str):
            self.start = date.fromisoformat(self.start)
        if isinstance(self.end, str):
            self.end = date.fromisoformat(self.end)
        if self.end < self.start:
            raise ValueError(f"{self.claim_id}: end before start")
        if not (-90 <= self.lat <= 90 and -180 <= self.lon <= 180):
            raise ValueError(f"{self.claim_id}: coordinates out of range")
        if self.radius_km < 0:
            raise ValueError(f"{self.claim_id}: negative radius")

    @property
    def window_days(self) -> int:
        return (self.end - self.start).days + 1

    def inclusion_problems(self) -> list[str]:
        """Reasons this claim fails the protocol's inclusion rules (empty if none)."""
        problems = []
        if self.window_days > MAX_WINDOW_DAYS:
            problems.append("window_too_long")
        if self.start < SENTINEL1_START:
            problems.append("before_sentinel1")
        return problems

    def to_dict(self) -> dict:
        d = asdict(self)
        d["change"] = self.change.value
        d["truth"] = self.truth.value
        d["start"] = self.start.isoformat()
        d["end"] = self.end.isoformat()
        return d


def load_claims(path: str | Path) -> list[Claim]:
    """Read claims from a JSON Lines file (one claim per line)."""
    claims = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                claims.append(Claim(**json.loads(line)))
    ids = [c.claim_id for c in claims]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate claim_id in file")
    return claims


def save_claims(claims: list[Claim], path: str | Path) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        for c in claims:
            fh.write(json.dumps(c.to_dict(), ensure_ascii=False) + "\n")
