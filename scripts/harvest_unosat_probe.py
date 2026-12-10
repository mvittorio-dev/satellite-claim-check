"""Look inside UNOSAT damage datasets: layers, fields, damage classes, dates.

Downloads each named HDX dataset's files to data/raw/unosat/files/ (not
committed) and writes data/screening/unosat_probe.md with, per vector layer:
number of features, geometry type, field names, value counts of damage-like
fields and the range of date-like fields.

Usage (GitHub Actions): python scripts/harvest_unosat_probe.py NAME [NAME ...]
"""

from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path

import requests

FILES = Path("data/raw/unosat/files")
OUT = Path("data/screening/unosat_probe.md")
PKG = "https://data.humdata.org/api/3/action/package_show"


def download(url: str, dest: Path) -> Path:
    if dest.exists():
        return dest
    with requests.get(url, timeout=600, stream=True,
                      headers={"User-Agent": "satellite-claim-check (research)"}) as r:
        r.raise_for_status()
        with dest.open("wb") as fh:
            for chunk in r.iter_content(1 << 20):
                fh.write(chunk)
    return dest


def vector_paths(folder: Path) -> list[Path]:
    out = []
    for p in folder.rglob("*"):
        if p.suffix.lower() in (".shp", ".geojson", ".gpkg") or (p.is_dir() and p.suffix.lower() == ".gdb"):
            out.append(p)
    return sorted(set(out))


def describe(path: Path) -> list[str]:
    import pyogrio
    lines = []
    for layer, geom in pyogrio.list_layers(path):
        try:
            df = pyogrio.read_dataframe(path, layer=layer, read_geometry=False)
        except Exception as exc:
            lines.append(f"- layer `{layer}`: could not read ({type(exc).__name__})")
            continue
        lines.append(f"- layer `{layer}` ({geom}): {len(df)} features")
        lines.append(f"  - fields: {', '.join(map(str, df.columns))}")
        for col in df.columns:
            lc = str(col).lower()
            if re.search(r"dam|class|stat|grade|sts|cat", lc):
                vc = df[col].astype(str).value_counts().head(8).to_dict()
                lines.append(f"  - `{col}` values: {vc}")
            if re.search(r"date|sensor|time|img", lc):
                s = df[col].dropna().astype(str)
                if len(s):
                    lines.append(f"  - `{col}`: {s.min()[:19]} .. {s.max()[:19]} ({s.nunique()} distinct)")
    return lines


def main(names: list[str]) -> None:
    FILES.mkdir(parents=True, exist_ok=True)
    report = ["# UNOSAT dataset probe", ""]
    for name in names:
        r = requests.get(PKG, params={"id": name}, timeout=120)
        r.raise_for_status()
        pkg = r.json()["result"]
        report += [f"## {pkg['title']}", "", f"`{name}`", ""]
        notes = re.sub(r"\s+", " ", pkg.get("notes") or "")[:800]
        report += [f"> {notes}", ""]
        folder = FILES / name
        folder.mkdir(exist_ok=True)
        for res in pkg.get("resources") or []:
            url = res.get("url", "")
            fname = url.split("/")[-1].split("?")[0] or res.get("id", "file")
            if not re.search(r"\.(zip|geojson|gpkg)$", fname, re.I):
                report.append(f"- skipped resource `{fname}` ({res.get('format')})")
                continue
            try:
                f = download(url, folder / fname)
                report.append(f"- downloaded `{fname}` ({f.stat().st_size / 1e6:.1f} MB)")
                if f.suffix.lower() == ".zip":
                    with zipfile.ZipFile(f) as z:
                        z.extractall(folder / f.stem)
            except Exception as exc:
                report.append(f"- failed `{fname}`: {type(exc).__name__}: {exc}")
        for vp in vector_paths(folder):
            report.append(f"### `{vp.relative_to(folder)}`")
            try:
                report += describe(vp)
            except Exception as exc:
                report.append(f"- could not open: {type(exc).__name__}: {exc}")
        report.append("")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(report), encoding="utf-8")
    print("\n".join(report))


if __name__ == "__main__":
    main(sys.argv[1:])
