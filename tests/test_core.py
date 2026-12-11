import math
from datetime import date

import numpy as np
import pytest

from satcheck.claims import ChangeType, Claim, Truth, load_claims, save_claims
from satcheck.controls import haversine_km, shift_date, shift_place
from satcheck.geometry import footprint, masks_xy
from satcheck.scoring import score, wilson
from satcheck.stats import site_z, welch_t
from satcheck.verdict import Evidence, Thresholds, Verdict, decide


def claim(change="destroyed", truth="true", **kw):
    base = dict(claim_id="c1", text="x", change=change, lat=47.8, lon=35.2,
                radius_km=0.5, start=date(2023, 6, 1), end=date(2023, 6, 6), truth=truth)
    base.update(kw)
    return Claim(**base)


def ev(source, z, absolute=0.0, usable=True):
    return Evidence(source, z=z, absolute=absolute, usable=usable)


# --- claims ---------------------------------------------------------------

def test_claim_roundtrip(tmp_path):
    cs = [claim(), claim(claim_id="c2", change="flooded", truth="false")]
    p = tmp_path / "c.jsonl"
    save_claims(cs, p)
    back = load_claims(p)
    assert [c.claim_id for c in back] == ["c1", "c2"]
    assert back[1].change is ChangeType.FLOODED and back[1].truth is Truth.FALSE
    assert back[0].start == date(2023, 6, 1)


def test_claim_validation():
    with pytest.raises(ValueError):
        claim(start=date(2023, 6, 6), end=date(2023, 6, 1))
    assert claim(start=date(2014, 1, 1), end=date(2014, 1, 2)).inclusion_problems() == ["before_sentinel1"]


# --- verdict rules --------------------------------------------------------

def test_vague_place_and_small_object_cant_tell():
    assert decide(claim(radius_km=8), [ev("sentinel1", 9)]).reason == "location_too_vague"
    assert decide(claim(object_m2=100), [ev("sentinel1", 9)]).reason == "below_resolution"


def test_supported_when_one_source_changes():
    r = decide(claim(), [ev("sentinel1", 5, 6), ev("sentinel2", 0.5, 0.05)])
    assert r.verdict is Verdict.SUPPORTED


def test_contradiction_needs_two_quiet_sources():
    one = decide(claim(), [ev("sentinel1", 0.2, 1.0)])
    assert one.verdict is Verdict.CANT_TELL
    two = decide(claim(), [ev("sentinel1", 0.2, 1.0), ev("sentinel2", 0.1, 0.02)])
    assert two.verdict is Verdict.CONTRADICTED


def test_widespread_damage_gives_area_level_verdict():
    # Site looks normal next to surroundings that were also hit (low z), but
    # the raw change is large: area changed, site not confirmed; never contradicted.
    r = decide(claim(), [ev("sentinel1", 0.3, 8.0), ev("sentinel2", 0.2, 0.3)])
    assert r.verdict is Verdict.AREA_CHANGED
    # For "untouched" claims, area-wide change cannot say whether the site was hit
    u = decide(claim("untouched"), [ev("sentinel1", 0.3, 8.0), ev("sentinel2", 0.2, 0.3)])
    assert u.verdict is Verdict.CANT_TELL


def test_explanations_are_plain_sentences():
    from satcheck.verdict import explain
    r = decide(claim(), [ev("sentinel1", 0.3, 8.0), ev("sentinel2", 0.2, 0.02)])
    text = explain(r)
    assert text.startswith("Area changed, site not confirmed.") and "radar (Sentinel-1)" in text
    assert explain(decide(claim(object_m2=15), [])).startswith("Can't tell. The object is too small")
    q = explain(decide(claim(), [ev("sentinel1", 0.1, 1.0), ev("sentinel2", 0.1, 0.01)]))
    assert q.startswith("Contradicted. In radar (Sentinel-1) and optical images (Sentinel-2), no sign")


def test_untouched_swaps():
    quiet = [ev("sentinel1", 0.1, 1.0), ev("sentinel2", 0.1, 0.02)]
    assert decide(claim("untouched"), quiet).verdict is Verdict.SUPPORTED
    hit = [ev("sentinel1", 6.0, 7.0), ev("sentinel2", 0.1, 0.02)]
    assert decide(claim("untouched"), hit).verdict is Verdict.CONTRADICTED


def test_opposite_signal_alone_is_not_contradiction():
    r = decide(claim("flooded"), [ev("sentinel1", -5, -5), ev("sentinel2", 0.5, 0.05)])
    assert r.verdict is Verdict.CANT_TELL


def test_less_change_than_surroundings_is_not_opposite():
    # Flooded town inside an even wetter plain: optical z very negative but the
    # raw index still rose. Radar shows clear darkening: supported.
    r = decide(claim("flooded"), [ev("sentinel1", 6, 3.1), ev("sentinel2", -9, 0.17)])
    assert r.verdict is Verdict.SUPPORTED


def test_inapplicable_and_unusable_sources_ignored():
    r = decide(claim("burned"), [ev("sentinel1", 9, 9), ev("firms", 0, 0, usable=False)])
    assert r.verdict is Verdict.CANT_TELL and r.reason.startswith("no_usable_source")


def test_thresholds_from_toml(tmp_path):
    p = tmp_path / "t.toml"
    p.write_text('t_hi = 4.0\nt_lo = 0.5\nmin_sources_to_contradict = 2\n[abs_lo]\nsentinel1 = 2.0\n')
    th = Thresholds.from_toml(p)
    assert th.t_hi == 4.0 and th.abs_lo["sentinel1"] == 2.0 and "sentinel2" in th.abs_lo
    assert th.abs_hi["sentinel1"] == 3.3   # default kept when not in the file


# --- statistics -----------------------------------------------------------

def test_welch_t_matches_scipy():
    scipy_stats = pytest.importorskip("scipy.stats")
    rng = np.random.default_rng(1)
    a, b = rng.normal(0, 1, (12, 5)), rng.normal(1, 2, (4, 5))
    ours = welch_t(a, b)
    ref = scipy_stats.ttest_ind(b, a, equal_var=False, axis=0).statistic
    assert np.allclose(ours, ref)


def test_welch_t_needs_two_values():
    pre = np.array([[1.0], [np.nan], [np.nan]])
    assert np.isnan(welch_t(pre, np.array([[1.0], [2.0]]))[0])


def _grid_masks(site_m=100.0):
    from satcheck.geometry import Footprint
    fp = Footprint(site_m)
    x = np.arange(-fp.half_width_m, fp.half_width_m + 1, 20.0)
    return fp, x, masks_xy(x, x, 0.0, 0.0, fp)


def test_site_z_unbiased_on_patchy_noise():
    # Spatially smooth noise (patchy landscape): a site drawn from it should
    # get z near 0 with spread near 1, for a small and a large site. Random
    # scattered-pixel nulls fail this for large sites (spread far above 1).
    ndimage = pytest.importorskip("scipy.ndimage")
    rng = np.random.default_rng(2)
    for site_m in (100.0, 1500.0):
        fp, x, (site, copies) = _grid_masks(site_m)
        zs = []
        for _ in range(150):
            v = ndimage.gaussian_filter(rng.normal(size=(x.size, x.size)), 6)
            zs.append(site_z(v, site, copies))
        zs = np.array(zs)
        assert abs(zs.mean()) < 0.35, site_m
        assert 0.6 < zs.std() < 1.8, site_m


def test_site_z_detects_changed_site():
    rng = np.random.default_rng(3)
    fp, x, (site, copies) = _grid_masks()
    v = rng.normal(size=(x.size, x.size))
    v[site] += 3
    assert site_z(v, site, copies) > 5


# --- geometry and controls ------------------------------------------------

def test_footprint_and_masks():
    fp = footprint(claim(radius_km=0.05, object_m2=None))
    assert fp.site_m == 100 and fp.ring_in_m == 1100 and fp.ring_out_m == 1300
    assert fp.n_copies == 24
    big = footprint(claim(radius_km=1.5))
    assert big.n_copies == 8 and big.ring_out_m == 5500
    x = np.arange(-fp.half_width_m, fp.half_width_m + 1, 10.0)
    site, copies = masks_xy(x, x, 0, 0, fp)
    assert site.sum() > 0 and len(copies) == 24
    assert all(not (site & c).any() for c in copies)
    assert all(abs(int(c.sum()) - int(site.sum())) <= 0.15 * site.sum() for c in copies)


def test_controls():
    rng = np.random.default_rng(0)
    c = claim()
    moved = shift_place(c, rng)
    d = haversine_km(c.lat, c.lon, moved.lat, moved.lon)
    assert 5 <= d <= 20.001 and moved.claim_id == "c1__place"
    back = shift_date(claim(start=date(2024, 2, 29), end=date(2024, 3, 2)))
    assert back.start == date(2023, 2, 28) and back.end == date(2023, 3, 2)
    # controls never count as true claims in the scores
    assert back.truth is Truth.UNRESOLVED and back.pool == "control"
    assert moved.truth is Truth.UNRESOLVED and moved.pool == "control"


# --- scoring --------------------------------------------------------------

def test_wilson_known_value():
    lo, hi = wilson(3, 60)
    assert math.isclose(lo, 0.0171, abs_tol=5e-4) and math.isclose(hi, 0.1370, abs_tol=5e-4)


def test_score_counts():
    cs = [claim(claim_id=f"t{i}", truth="true") for i in range(4)] + \
         [claim(claim_id=f"f{i}", truth="false") for i in range(2)]
    th = Thresholds()
    evs = {
        "t0": [ev("sentinel1", 5, 6)],                                  # supported
        "t1": [ev("sentinel1", 0.1, 1), ev("sentinel2", 0.1, 0.01)],    # contradicted (harm)
        "t2": [],                                                       # can't tell
        "t3": [ev("sentinel1", 5, 6)],                                  # supported
        "f0": [ev("sentinel1", 0.1, 1), ev("sentinel2", 0.1, 0.01)],    # contradicted
        "f1": [ev("sentinel1", 5, 6)],                                  # supported (wrong)
    }
    res = [decide(c, evs[c.claim_id], th) for c in cs]
    s = score(cs, res)
    assert (s["false_contradiction"].k, s["false_contradiction"].n) == (1, 4)
    assert (s["false_support"].k, s["false_support"].n) == (1, 2)
    assert (s["coverage"].k, s["coverage"].n) == (5, 6)
    assert (s["accuracy_decided"].k, s["accuracy_decided"].n) == (3, 5)


def test_engine_retries_cached_errors(tmp_path, monkeypatch):
    import json
    from satcheck import engine
    c = claim("burned")
    p = engine.cache_path(tmp_path, c.claim_id, "firms")
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps({"source": "firms", "z": None, "absolute": None, "usable": False,
                             "reason": "error:Timeout", "details": {}}))

    class Fake:
        @staticmethod
        def evidence(cl):
            return Evidence("firms", z=5.0, absolute=7.0, usable=True)
    monkeypatch.setattr(engine.ev_mod, "get", lambda name: Fake)
    evs = engine.gather(c, tmp_path, sources=("firms",))
    assert evs[0].usable and evs[0].z == 5.0
    assert engine.load_cached(c, tmp_path)[0].z == 5.0


def test_circular_claims_left_out_and_pools():
    from satcheck.scoring import score_by_pool
    cs = [claim(claim_id="a", pool="true_event"), claim(claim_id="b", pool="true_event", circular=True),
          claim(claim_id="c", pool="disinfo", truth="false")]
    res = [decide(c, [ev("sentinel1", 5, 6)]) for c in cs]
    assert score(cs, res)["coverage"].n == 2
    assert score(cs, res, include_circular=True)["coverage"].n == 3
    assert set(score_by_pool(cs, res)) == {"true_event", "disinfo"}


def test_cache_is_invalidated_when_claim_changes(tmp_path, monkeypatch):
    from dataclasses import replace
    from satcheck import engine
    calls = []

    class Fake:
        @staticmethod
        def evidence(cl):
            calls.append(cl.lat)
            return Evidence("firms", z=5.0, absolute=7.0, usable=True)
    monkeypatch.setattr(engine.ev_mod, "get", lambda name: Fake)
    c = claim("burned")
    engine.gather(c, tmp_path, sources=("firms",))
    engine.gather(c, tmp_path, sources=("firms",))            # cached
    moved = replace(c, lat=c.lat + 0.01)
    assert engine.load_cached(moved, tmp_path)[0].reason == "stale_cache"
    engine.gather(moved, tmp_path, sources=("firms",))        # refetched
    assert len(calls) == 2


def test_partial_threshold_file_keeps_other_defaults(tmp_path):
    p = tmp_path / "t.toml"
    p.write_text("t_hi = 3.0\n[abs_lo]\nsentinel1 = 1.5\n")
    th = Thresholds.from_toml(p)
    assert th.abs_lo["sentinel1"] == 1.5 and th.abs_lo["sentinel2"] == 0.05
    p.write_text("t_hii = 3.0\n")
    with pytest.raises(ValueError):
        Thresholds.from_toml(p)


def test_explain_lists_why_no_source_was_usable():
    from satcheck.verdict import explain
    r = decide(claim(), [Evidence("sentinel2", usable=False, reason="cloud_over_site"),
                         Evidence("sentinel1", usable=False, reason="too_few_acquisitions")])
    assert explain(r) == ("Can't tell. No satellite source had usable data "
                          "(cloud over the site; too few radar passes).")


def test_shipped_thresholds_file_loads():
    th = Thresholds.from_toml("config/thresholds.toml")
    assert th.abs_hi["sentinel1"] == 3.3 and th.abs_lo["sentinel1"] < th.abs_hi["sentinel1"]


def test_resolution_coarsens_only_for_large_sites():
    from satcheck.geometry import resolution_m
    assert resolution_m(footprint(claim(radius_km=0.05))) == 10
    assert resolution_m(footprint(claim(radius_km=1.5))) == 20
    assert resolution_m(footprint(claim(radius_km=5.0))) == 40


def test_explain_fire_compares_with_earlier_years():
    from satcheck.verdict import explain
    r = decide(claim("burned"), [ev("firms", 40, 433), ev("sentinel2", 0.6, 0.86)])
    assert explain(r) == ("Supported. Far more fires were detected at the site than in the "
                          "same weeks of earlier years (NASA FIRMS).")
    both = decide(claim("burned"), [ev("firms", 40, 433), ev("sentinel2", 4.0, 0.86)])
    assert explain(both).startswith("Supported. In optical images (Sentinel-2), the site changes")
    assert "earlier years (NASA FIRMS)." in explain(both)


def test_after_window_starts_after_the_event():
    from datetime import date as d
    from satcheck.claims import after_window
    fire = claim("burned", start=d(2021, 8, 3), end=d(2021, 8, 13))
    assert after_window(fire) == (d(2021, 8, 13), d(2021, 9, 12))
    flood = claim("flooded", start=d(2023, 6, 6), end=d(2023, 6, 10))
    assert after_window(flood) == (d(2023, 6, 6), d(2023, 6, 16))


def test_gather_skips_claims_rejected_before_imagery(tmp_path, monkeypatch):
    from satcheck import engine
    monkeypatch.setattr(engine.ev_mod, "get", lambda name: (_ for _ in ()).throw(AssertionError))
    assert engine.gather(claim(object_m2=15), tmp_path) == []
    assert engine.gather(claim(radius_km=8), tmp_path) == []


def test_claim_type_thresholds_for_sentinel2():
    th = Thresholds.from_toml("config/thresholds.toml")
    # dNBR 0.19: "low severity" in Key and Benson; not quiet, not a clear burn
    r = decide(claim("burned"), [ev("sentinel2", 0.2, 0.19), ev("firms", 0.0, 0.0)], th)
    assert r.verdict is Verdict.CANT_TELL
    # dNBR 0.30: moderate-low severity -> area changed
    r = decide(claim("burned"), [ev("sentinel2", 0.2, 0.30), ev("firms", 0.0, 0.0)], th)
    assert r.verdict is Verdict.AREA_CHANGED
    # destroyed claims have their own ceiling (development controls, 10 Dec 2026)
    r = decide(claim("destroyed"), [ev("sentinel2", 0.2, 0.12)], th)
    assert r.verdict is Verdict.CANT_TELL
    r = decide(claim("destroyed"), [ev("sentinel2", 0.2, 0.45)], th)
    assert r.verdict is Verdict.AREA_CHANGED
    # built claims keep the general-change ceiling
    r = decide(claim("built"), [ev("sentinel2", 0.2, 0.12)], th)
    assert r.verdict is Verdict.AREA_CHANGED


def test_radar_uses_sentinel1a_only_grouped_by_orbit():
    from types import SimpleNamespace
    from satcheck.evidence.sentinel1 import group_items
    items = [SimpleNamespace(properties={"sat:relative_orbit": 36, "platform": p})
             for p in ("SENTINEL-1A", "SENTINEL-1B", "SENTINEL-1A", "SENTINEL-1C")]
    items.append(SimpleNamespace(properties={"sat:relative_orbit": 7, "platform": "SENTINEL-1A"}))
    g = group_items(items)
    assert {k: len(v) for k, v in g.items()} == {36: 2, 7: 1}


def test_explain_sources_says_when_only_radar_could_look():
    from satcheck.verdict import Result, Verdict, explain_sources
    th = Thresholds()
    r = Result("x", Verdict.CANT_TELL, "between_thresholds",
               [ev("sentinel1", 0.5, 2.5), Evidence("sentinel2", float("nan"), float("nan"), False, "cloud_over_site")])
    text = explain_sources(r, th, ChangeType.DESTROYED)
    assert "Optical images (Sentinel-2): not available (cloud over the site)" in text
    assert "not confirmed by a second source" in text
    assert text.startswith("Radar (Sentinel-1):")
