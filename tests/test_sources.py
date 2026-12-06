"""Evidence modules on synthetic arrays (no network)."""

import numpy as np

from satcheck.claims import ChangeType
from satcheck.evidence import alphaearth, firms, sentinel1, sentinel2


def masks(n=80):
    site = np.zeros((n, n), bool); site[35:45, 35:45] = True
    ring = np.zeros((n, n), bool); ring[:12, :] = True; ring[-12:, :] = True
    return site, ring


def s1_stacks(rng, n, shift_site=0.0, n_pre=20, n_post=4):
    site, _ = masks(n)
    pre = {p: rng.normal(-10, 1, (n_pre, n, n)) for p in ("vv", "vh")}
    post = {p: rng.normal(-10, 1, (n_post, n, n)) for p in ("vv", "vh")}
    for p in post:
        post[p][:, site] += shift_site
    return pre, post


def test_sentinel1_destroyed_site_stands_out():
    rng = np.random.default_rng(0)
    site, ring = masks()
    e = sentinel1.from_arrays([s1_stacks(rng, 80, shift_site=-4)], ChangeType.DESTROYED, site, ring)
    assert e.usable and e.z > 3 and e.absolute > 3.3


def test_sentinel1_quiet_site():
    rng = np.random.default_rng(1)
    site, ring = masks()
    e = sentinel1.from_arrays([s1_stacks(rng, 80)], ChangeType.DESTROYED, site, ring)
    assert e.usable and e.z < 3


def test_sentinel1_flood_orientation():
    rng = np.random.default_rng(2)
    site, ring = masks()
    darker = sentinel1.from_arrays([s1_stacks(rng, 80, shift_site=-6)], ChangeType.FLOODED, site, ring)
    brighter = sentinel1.from_arrays([s1_stacks(rng, 80, shift_site=+6)], ChangeType.FLOODED, site, ring)
    assert darker.z > 3 and brighter.z < -3


def test_sentinel1_too_few_acquisitions():
    rng = np.random.default_rng(3)
    site, ring = masks()
    e = sentinel1.from_arrays([s1_stacks(rng, 80, n_pre=5)], ChangeType.DESTROYED, site, ring)
    assert not e.usable and e.reason == "too_few_acquisitions"


def _refl(rng, n, val):
    return {b: rng.normal(val[b], 0.01, (n, n)) for b in sentinel2.BANDS}


def test_sentinel2_burn_scar():
    rng = np.random.default_rng(4)
    site, ring = masks()
    healthy = {"blue": .04, "green": .07, "red": .05, "nir": .35, "swir22": .12}
    before, after = _refl(rng, 80, healthy), _refl(rng, 80, healthy)
    after["nir"][site] = 0.12
    after["swir22"][site] = 0.25
    e = sentinel2.from_arrays(before, after, ChangeType.BURNED, site, ring)
    assert e.usable and e.z > 3 and e.absolute > 0.3


def test_sentinel2_cloudy_site_unusable():
    rng = np.random.default_rng(5)
    site, ring = masks()
    v = {"blue": .04, "green": .07, "red": .05, "nir": .35, "swir22": .12}
    before, after = _refl(rng, 80, v), _refl(rng, 80, v)
    after["green"][site] = np.nan
    e = sentinel2.from_arrays(before, after, ChangeType.FLOODED, site, ring)
    assert not e.usable and e.reason == "cloud_over_site"


def test_sentinel2_composite_ignores_clouds():
    stack = {"red": np.array([[[0.1]], [[0.9]], [[0.2]]])}
    clear = np.array([[[True]], [[False]], [[True]]])
    assert np.isclose(sentinel2.composite(stack, clear)["red"][0, 0], 0.15)


def test_alphaearth_change():
    rng = np.random.default_rng(6)
    site, ring = masks()
    def unit(a):
        return a / np.linalg.norm(a, axis=0, keepdims=True)
    before = unit(rng.normal(size=(64, 80, 80)))
    after = unit(before + rng.normal(0, 0.05, before.shape))
    after[:, site] = unit(rng.normal(size=(64, site.sum())))
    e = alphaearth.from_arrays(before, after, site, ring)
    assert e.usable and e.z > 3


def test_firms_counts():
    e = firms.from_counts(12, [0, 1, 0])
    assert e.z > 3 and e.absolute == 12
    q = firms.from_counts(0, [0, 0, 0])
    assert q.z <= 0 and q.absolute == 0
