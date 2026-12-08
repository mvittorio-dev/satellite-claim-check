"""Evidence modules on synthetic arrays (no network)."""

import numpy as np

from satcheck.claims import ChangeType
from satcheck.evidence import alphaearth, firms, sentinel1, sentinel2


from satcheck.geometry import Footprint, masks_xy

# 100 m site, comparison patches 1.2 km out; 10 m grid, 2.8 km wide
FP = Footprint(100.0)
X = np.arange(-1395, 1400, 10.0)
N = X.size


def masks(n=None):
    return masks_xy(X, X, 0.0, 0.0, FP)


def s1_stacks(rng, n, shift_site=0.0, n_pre=20, n_post=4):
    site, _ = masks(n)
    pre = {p: rng.normal(-10, 1, (n_pre, n, n)) for p in ("vv", "vh")}
    post = {p: rng.normal(-10, 1, (n_post, n, n)) for p in ("vv", "vh")}
    for p in post:
        post[p][:, site] += shift_site
    return pre, post


def test_sentinel1_destroyed_site_stands_out():
    rng = np.random.default_rng(0)
    site, copies = masks()
    e = sentinel1.from_arrays([s1_stacks(rng, N, shift_site=-4)], ChangeType.DESTROYED, site, copies)
    assert e.usable and e.z > 3 and e.absolute > 3.3


def test_sentinel1_quiet_site():
    rng = np.random.default_rng(1)
    site, copies = masks()
    e = sentinel1.from_arrays([s1_stacks(rng, N)], ChangeType.DESTROYED, site, copies)
    assert e.usable and e.z < 3


def test_sentinel1_flood_two_sided():
    rng = np.random.default_rng(2)
    site, copies = masks()
    darker = sentinel1.from_arrays([s1_stacks(rng, N, shift_site=-6)], ChangeType.FLOODED, site, copies)
    brighter = sentinel1.from_arrays([s1_stacks(rng, N, shift_site=+6)], ChangeType.FLOODED, site, copies)
    # Floods count both ways: open water darkens, flooded streets brighten
    assert darker.z > 3 and brighter.z > 3


def test_sentinel1_too_few_acquisitions():
    rng = np.random.default_rng(3)
    site, copies = masks()
    e = sentinel1.from_arrays([s1_stacks(rng, N, n_pre=5)], ChangeType.DESTROYED, site, copies)
    assert not e.usable and e.reason == "too_few_acquisitions"


def _refl(rng, n, val):
    return {b: rng.normal(val[b], 0.01, (n, n)) for b in sentinel2.BANDS}


def test_sentinel2_burn_scar():
    rng = np.random.default_rng(4)
    site, copies = masks()
    healthy = {"blue": .04, "green": .07, "red": .05, "nir": .35, "swir22": .12}
    before, after = _refl(rng, N, healthy), _refl(rng, N, healthy)
    after["nir"][site] = 0.12
    after["swir22"][site] = 0.25
    e = sentinel2.from_arrays(before, after, ChangeType.BURNED, site, copies)
    assert e.usable and e.z > 3 and e.absolute > 0.3


def test_sentinel2_cloudy_site_unusable():
    rng = np.random.default_rng(5)
    site, copies = masks()
    v = {"blue": .04, "green": .07, "red": .05, "nir": .35, "swir22": .12}
    before, after = _refl(rng, N, v), _refl(rng, N, v)
    after["green"][site] = np.nan
    e = sentinel2.from_arrays(before, after, ChangeType.FLOODED, site, copies)
    assert not e.usable and e.reason == "cloud_over_site"


def test_sentinel2_composite_ignores_clouds():
    stack = {"red": np.array([[[0.1]], [[0.9]], [[0.2]]])}
    clear = np.array([[[True]], [[False]], [[True]]])
    assert np.isclose(sentinel2.composite(stack, clear)["red"][0, 0], 0.15)


def test_alphaearth_change():
    rng = np.random.default_rng(6)
    site, copies = masks()
    def unit(a):
        return a / np.linalg.norm(a, axis=0, keepdims=True)
    before = unit(rng.normal(size=(64, N, N)))
    after = unit(before + rng.normal(0, 0.05, before.shape))
    after[:, site] = unit(rng.normal(size=(64, site.sum())))
    e = alphaearth.from_arrays(before, after, site, copies)
    assert e.usable and e.z > 3


def test_firms_counts():
    e = firms.from_counts(12, [0, 1, 0])
    assert e.z > 3 and e.absolute == 12
    q = firms.from_counts(0, [0, 0, 0])
    assert q.z <= 0 and q.absolute == 0


def test_sentinel1_flood_single_pass():
    rng = np.random.default_rng(7)
    site, copies = masks()
    pre, post = s1_stacks(rng, N, shift_site=-8, n_post=1)
    e = sentinel1.from_arrays([(pre, post)], ChangeType.FLOODED, site, copies)
    assert e.usable and e.z > 3
    e2 = sentinel1.from_arrays([s1_stacks(rng, N, shift_site=-8, n_post=1)], ChangeType.DESTROYED, site, copies)
    assert not e2.usable   # other types still need two after-passes


def test_alphaearth_years_for_late_events():
    from datetime import date
    from satcheck.claims import Claim
    def c(d):
        return Claim("x", "t", "destroyed", 47.1, 37.5, 0.1, d, d)
    yrs = list(range(2017, 2026))
    assert alphaearth.years_to_compare(c(date(2022, 3, 16)), yrs) == (2021, 2022)
    assert alphaearth.years_to_compare(c(date(2022, 11, 5)), yrs) == (2021, 2023)
    assert alphaearth.years_to_compare(c(date(2025, 11, 5)), yrs) == "late_in_year"
    assert alphaearth.years_to_compare(c(date(2017, 3, 1)), yrs) == "year_not_available"


def test_firms_rejects_non_csv_answers():
    import pytest
    with pytest.raises(firms.FirmsError):
        firms.parse_csv("Invalid MAP_KEY.")
    with pytest.raises(firms.FirmsError):
        firms.parse_csv("")
    df = firms.parse_csv("latitude,longitude,acq_date\n")
    assert len(df) == 0


def test_firms_uses_archive_then_near_real_time():
    from datetime import date
    avail = {"VIIRS_SNPP_SP": (date(2012, 1, 20), date(2026, 6, 30)),
             "VIIRS_SNPP_NRT": (date(2026, 5, 1), date(2026, 12, 7))}
    assert firms.product_for("VIIRS_SNPP", date(2023, 8, 1), avail) == "VIIRS_SNPP_SP"
    assert firms.product_for("VIIRS_SNPP", date(2026, 11, 1), avail) == "VIIRS_SNPP_NRT"
    assert firms.product_for("MODIS", date(2023, 8, 1), avail) is None
