"""Triage report: claims ranked for a fact-checker, with pictures and reasons.

Order: contradicted first (the satellites show no sign of the claimed change,
so these are the claims most worth checking), then supported, then area
changed, then can't tell. Within a group, the clearest evidence comes first.

Writes ``report.md`` (displayed by GitHub, pictures as files next to it) and
``report.html`` (one self-contained file with the pictures embedded, to share).
"""

from __future__ import annotations

import base64
import html
import math
from datetime import date
from pathlib import Path

from .claims import Claim, Truth
from .verdict import SOURCE_NAMES, _UNUSABLE, Result, Thresholds, Verdict, explain, explain_sources, limit

ORDER = {Verdict.CONTRADICTED: 0, Verdict.SUPPORTED: 1, Verdict.AREA_CHANGED: 2,
         Verdict.CANT_TELL: 3}

# Text and symbol for each verdict: never colour alone
BADGE = {
    Verdict.CONTRADICTED: ("\u2717", "Contradicted"),
    Verdict.SUPPORTED: ("\u2713", "Supported"),
    Verdict.AREA_CHANGED: ("\u25d0", "Area changed, site not confirmed"),
    Verdict.CANT_TELL: ("?", "Can't tell"),
}
SECTION = {
    Verdict.CONTRADICTED: "Check first: no sign of the claimed change",
    Verdict.SUPPORTED: "The claimed change is visible at the site",
    Verdict.AREA_CHANGED: "The area changed; this site cannot be confirmed",
    Verdict.CANT_TELL: "Free satellite data cannot decide",
}
# Verdicts decided before any imagery is looked at: no source table
NO_IMAGERY = ("below_resolution", "location_too_vague")
CHANGE_WORD = {"destroyed": "destroyed", "burned": "burned", "flooded": "flooded",
               "built": "built", "untouched": "untouched"}


def _strength(r: Result) -> float:
    zs = [e.z for e in r.evidence if e.usable and not math.isnan(e.z)]
    if not zs:
        return 0.0
    # Supported/area: strongest change first; contradicted: quietest first
    return -min(zs) if r.verdict is Verdict.CONTRADICTED else max(zs)


def rank(claims: list[Claim], results: list[Result]) -> list[tuple[Claim, Result]]:
    by_id = {c.claim_id: c for c in claims}
    pairs = [(by_id[r.claim_id], r) for r in results]
    return sorted(pairs, key=lambda p: (ORDER[p[1].verdict], -_strength(p[1]), p[0].claim_id))


def _source_rows(r: Result, th: Thresholds, change=None) -> list[tuple[str, str, str, str]]:
    rows = []
    for e in r.evidence:
        name = SOURCE_NAMES.get(e.source, e.source)
        if not e.usable:
            code = e.reason.split(":")[0]
            rows.append((name, "not available", "", _UNUSABLE.get(code, code.replace("_", " "))))
            continue
        z = "" if math.isnan(e.z) else f"{round(e.z, 1) + 0.0:.1f}"   # no "-0.0"
        raw = f"{e.absolute:.3g}" if not math.isnan(e.absolute) else ""
        if not math.isnan(e.z) and e.z > th.t_hi:
            state = "site stands out"
        elif change is not None and not math.isnan(e.absolute) and e.absolute >= limit(th.abs_hi, e.source, change):
            state = "large change in the area"
        elif (change is not None and not math.isnan(e.z) and e.z < th.t_lo
              and not math.isnan(e.absolute) and e.absolute < limit(th.abs_lo, e.source, change)):
            state = "quiet"
        else:
            state = "within normal range"
        rows.append((name, state, z, raw))
    return rows


def _meta(c: Claim) -> str:
    when = c.start.isoformat() if c.start == c.end else f"{c.start.isoformat()} to {c.end.isoformat()}"
    return (f"{c.lat:.4f}, {c.lon:.4f} (within {c.radius_km:g} km) \u00b7 {when} \u00b7 "
            f"claimed: {CHANGE_WORD[c.change.value]}")


def _embeddable(png: Path, max_width: int = 1400) -> tuple[str, bytes]:
    """JPEG copy of a figure for embedding (keeps the HTML small enough to email)."""
    try:
        import io

        from PIL import Image
        im = Image.open(png).convert("RGB")
        if im.width > max_width:
            im = im.resize((max_width, round(im.height * max_width / im.width)))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=80, optimize=True)
        return "image/jpeg", buf.getvalue()
    except Exception:   # not a readable image (or no Pillow): embed as is
        return "image/png", png.read_bytes()


def _md_cell(s: str) -> str:
    return s.replace("|", "\\|").replace("\n", " ")


def write(claims: list[Claim], results: list[Result], out_dir: str | Path,
          figures: dict[str, Path] | None = None, title: str = "Satellite claim check",
          th: Thresholds | None = None, today: date | None = None) -> tuple[Path, Path]:
    """Write ``report.md`` and ``report.html`` into ``out_dir``; return their paths.

    ``figures`` maps claim id to a PNG (paths inside ``out_dir`` keep the
    Markdown links relative).
    """
    th = th or Thresholds()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    figures = figures or {}
    today = today or date.today()
    ranked = rank(claims, results)
    counts = {v: sum(1 for _, r in ranked if r.verdict is v) for v in ORDER}

    intro = (f"{len(ranked)} claims checked against free satellite data "
             "(Sentinel-1 radar, Sentinel-2 optical, NASA FIRMS fires, AlphaEarth yearly change). "
             "Claims the satellites contradict come first: they are the ones most worth a "
             "closer look. A verdict is evidence to weigh, not proof; confirm before publishing.")
    caveat = ("Thresholds are provisional until set on the benchmark. \"Contradicted\" means no "
              "change of the claimed kind is visible at 10 m in the open data; it does not prove "
              "the claim false. \"Area changed\" never confirms the specific site.")

    # ---------- Markdown ----------
    md = [f"# {title}", "", f"*Generated {today.isoformat()} with "
          "[satellite-claim-check](https://github.com/mvittorio-dev/satellite-claim-check).*", "",
          intro, "", "| Verdict | Claims |", "|---|---|"]
    for v in ORDER:
        sym, label = BADGE[v]
        md.append(f"| {sym} {label} | {counts[v]} |")
    md += ["", f"> {caveat}", ""]
    n = 0
    for v in ORDER:
        group = [(c, r) for c, r in ranked if r.verdict is v]
        if not group:
            continue
        sym, label = BADGE[v]
        md += [f"## {sym} {SECTION[v]}", ""]
        for c, r in group:
            n += 1
            md += [f"### {n}. {_md_cell(c.text)}", "",
                   f"**{sym} {explain(r)}**", "", explain_sources(r, th, c.change), "", _meta(c)]
            links = []
            if c.source_url:
                links.append(f"[source]({c.source_url})")
            if c.truth is not Truth.UNRESOLVED:
                links.append(f"known outcome: {c.truth.value}"
                             + (f" \u2014 {_md_cell(c.truth_source)}" if c.truth_source else ""))
            if links:
                md += ["", " \u00b7 ".join(links)]
            fig = figures.get(c.claim_id)
            if fig and Path(fig).exists():
                rel = Path(fig).resolve().relative_to(out.resolve())
                md += ["", f"![Evidence pictures for {_md_cell(c.claim_id)}]({rel.as_posix()})"]
            if r.reason not in NO_IMAGERY:
                md += ["", "| Source | Result | How unusual (z) | Raw change |",
                       "|---|---|---|---|"]
                for row in _source_rows(r, th, c.change):
                    md.append("| " + " | ".join(_md_cell(x) for x in row) + " |")
            md.append("")
    md += ["---", "", "How to read this: *z* says how far the site stands out from same-size "
           "patches around it (for fires: from the same weeks of earlier years); above 3 = "
           "stands out. *Raw change* is the size of the change on "
           "each source's own scale. Method: [protocol](https://github.com/mvittorio-dev/"
           "satellite-claim-check/blob/main/docs/protocol.md). Contains modified Copernicus "
           "Sentinel data; NASA FIRMS; AlphaEarth Foundations embeddings by Google and Google "
           "DeepMind (CC BY 4.0).", ""]
    md_path = out / "report.md"
    md_path.write_text("\n".join(md), encoding="utf-8")

    # ---------- HTML (self-contained) ----------
    e = html.escape
    css = """
body{font:15px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#191919;
max-width:1100px;margin:2rem auto;padding:0 1rem;background:#fff}
h1{font-size:1.6rem;margin-bottom:.2rem}h2{margin-top:2.2rem;border-bottom:1px solid #ddd;
padding-bottom:.3rem}h3{margin:1.6rem 0 .3rem;font-size:1.05rem}.muted{color:#666}
.badge{display:inline-block;border:2px solid #191919;border-radius:6px;padding:.1rem .5rem;
font-weight:600;margin-right:.4rem}.card{border:1px solid #ddd;border-radius:8px;
padding:.8rem 1rem;margin:1rem 0}table{border-collapse:collapse;margin:.6rem 0;font-size:.92rem}
th,td{border-bottom:1px solid #e5e5e5;padding:.3rem .7rem;text-align:left}
img{max-width:100%;height:auto;margin:.6rem 0}.note{background:#f6f6f6;border-left:4px solid
#999;padding:.5rem .8rem}"""
    h = [f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' "
         f"content='width=device-width,initial-scale=1'><title>{e(title)}</title>"
         f"<style>{css}</style></head><body>",
         f"<h1>{e(title)}</h1><p class='muted'>Generated {today.isoformat()} with "
         "<a href='https://github.com/mvittorio-dev/satellite-claim-check'>satellite-claim-check"
         "</a>.</p>", f"<p>{e(intro)}</p><table><tr><th>Verdict</th><th>Claims</th></tr>"]
    for v in ORDER:
        sym, label = BADGE[v]
        h.append(f"<tr><td>{e(sym)} {e(label)}</td><td>{counts[v]}</td></tr>")
    h.append(f"</table><p class='note'>{e(caveat)}</p>")
    n = 0
    for v in ORDER:
        group = [(c, r) for c, r in ranked if r.verdict is v]
        if not group:
            continue
        sym, _ = BADGE[v]
        h.append(f"<h2>{e(sym)} {e(SECTION[v])}</h2>")
        for c, r in group:
            n += 1
            h.append(f"<div class='card'><h3>{n}. {e(c.text)}</h3>"
                     f"<p><span class='badge'>{e(sym)} {e(BADGE[r.verdict][1])}</span>"
                     f"{e(explain(r).split('. ', 1)[1] if '. ' in explain(r) else explain(r))}</p>"
                     f"<p>{e(explain_sources(r, th, c.change))}</p>"
                     f"<p class='muted'>{e(_meta(c))}")
            if c.source_url:
                h.append(f" \u00b7 <a href='{e(c.source_url, quote=True)}'>source</a>")
            if c.truth is not Truth.UNRESOLVED:
                h.append(f" \u00b7 known outcome: {e(c.truth.value)}"
                         + (f" \u2014 {e(c.truth_source)}" if c.truth_source else ""))
            h.append("</p>")
            fig = figures.get(c.claim_id)
            if fig and Path(fig).exists():
                mime, data = _embeddable(Path(fig))
                b64 = base64.b64encode(data).decode()
                h.append(f"<img alt='Evidence pictures for {e(c.claim_id)}' "
                         f"src='data:{mime};base64,{b64}'>")
            if r.reason not in NO_IMAGERY:
                h.append("<table><tr><th>Source</th><th>Result</th><th>How unusual (z)</th>"
                         "<th>Raw change</th></tr>")
                for row in _source_rows(r, th, c.change):
                    h.append("<tr>" + "".join(f"<td>{e(x)}</td>" for x in row) + "</tr>")
                h.append("</table>")
            h.append("</div>")
    h.append("<p class='muted'>z: how far the site stands out from same-size patches around it "
             "(for fires: from the same weeks of earlier years); above 3 = stands out. Raw change: size of the change on each source's own scale. "
             "Contains modified Copernicus Sentinel data; NASA FIRMS; AlphaEarth Foundations "
             "embeddings by Google and Google DeepMind (CC BY 4.0).</p></body></html>")
    html_path = out / "report.html"
    html_path.write_text("".join(h), encoding="utf-8")
    return md_path, html_path
