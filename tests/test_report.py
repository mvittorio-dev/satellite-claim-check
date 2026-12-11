from datetime import date

from satcheck.claims import Claim
from satcheck.report import rank, write
from satcheck.verdict import Evidence, Verdict, decide


def c(cid, change="destroyed", text=None, **kw):
    base = dict(claim_id=cid, text=text or f"claim {cid}", change=change, lat=47.0, lon=37.0,
                radius_km=0.1, start=date(2023, 6, 1), end=date(2023, 6, 2))
    base.update(kw)
    return Claim(**base)


def ev(src, z, raw, usable=True, reason=""):
    return Evidence(src, z=z, absolute=raw, usable=usable, reason=reason)


def results():
    claims = [c("sup-weak"), c("cant"), c("contra"), c("sup-strong"), c("area"),
              c("evil", text="A <b>bold</b> | piped claim", source_url="https://example.org/?a=1&b=2",
                truth="false", truth_source="fact-check")]
    evs = {
        "sup-weak": [ev("sentinel1", 3.5, 4.0)],
        "sup-strong": [ev("sentinel1", 9.0, 9.0)],
        "cant": [ev("sentinel2", 0, 0, usable=False, reason="cloud_over_site")],
        "contra": [ev("sentinel1", 0.1, 1.0), ev("sentinel2", 0.2, 0.01)],
        "area": [ev("sentinel1", 0.3, 8.0)],
        "evil": [ev("sentinel1", 0.1, 1.0), ev("sentinel2", 0.3, 0.02)],
    }
    return claims, [decide(x, evs[x.claim_id]) for x in claims]


def test_rank_order():
    claims, res = results()
    order = [cl.claim_id for cl, _ in rank(claims, res)]
    # contradicted first (quietest first), supported strongest first, then area, then can't tell
    assert order[:2] == ["contra", "evil"] or order[:2] == ["evil", "contra"]
    assert order[2:4] == ["sup-strong", "sup-weak"]
    assert order[4:] == ["area", "cant"]


def test_write_markdown_and_html(tmp_path):
    claims, res = results()
    fig = tmp_path / "out" / "figures" / "sup-strong.png"
    fig.parent.mkdir(parents=True)
    fig.write_bytes(b"\x89PNG\r\n\x1a\nfake")
    md, htm = write(claims, res, tmp_path / "out", {"sup-strong": fig}, today=date(2026, 12, 8))
    m = md.read_text()
    assert "| ✗ Contradicted | 2 |" in m and "| ? Can't tell | 1 |" in m
    assert m.index("Check first") < m.index("The claimed change is visible") < m.index("cannot decide")
    assert "![Evidence pictures for sup-strong](figures/sup-strong.png)" in m
    assert "A <b>bold</b> \\| piped claim" in m          # pipes escaped for tables/headings
    assert "known outcome: false \u2014 fact-check" in m
    assert "| radar (Sentinel-1) | site stands out | 9.0 | 9 |" in m
    assert "| optical images (Sentinel-2) | not available |  | cloud over the site |" in m
    assert "Optical images (Sentinel-2): not available (cloud over the site)" in m
    h = htm.read_text()
    assert "<b>bold</b>" not in h and "&lt;b&gt;bold&lt;/b&gt;" in h   # escaped
    assert "data:image/png;base64," in h and "a=1&amp;b=2" in h
    assert "Generated 2026-12-08" in h


def test_area_row_label():
    claims, res = results()
    from satcheck.report import _source_rows
    from satcheck.verdict import Thresholds
    area = [r for r in res if r.claim_id == "area"][0]
    assert area.verdict is Verdict.AREA_CHANGED
    cl = [x for x in claims if x.claim_id == "area"][0]
    assert _source_rows(area, Thresholds(), cl.change)[0][1] == "large change in the area"


def test_no_source_table_for_claims_rejected_before_imagery(tmp_path):
    small = c("small", object_m2=15)
    r = decide(small, [ev("sentinel1", 9, 9)])
    md, htm = write([small], [r], tmp_path, today=date(2026, 12, 8))
    assert "| Source |" not in md.read_text() and "<th>Source</th>" not in htm.read_text()
