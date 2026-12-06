"""Evidence sources. Each module exposes ``evidence(claim) -> Evidence``.

Sentinel-1, Sentinel-2 and FIRMS need network access to catalogues that the
project runs from GitHub Actions; AlphaEarth reads from Source Cooperative.
"""

SOURCES = ("sentinel1", "sentinel2", "firms", "alphaearth")


def get(name: str):
    if name not in SOURCES:
        raise ValueError(f"unknown source {name!r}")
    from importlib import import_module
    return import_module(f"satcheck.evidence.{name}")
