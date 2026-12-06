"""Change statistics shared by the evidence sources.

All functions work on plain NumPy arrays so they can be tested without
downloading imagery.
"""

from __future__ import annotations

import warnings

import numpy as np


def welch_t(pre: np.ndarray, post: np.ndarray, axis: int = 0) -> np.ndarray:
    """Pixel-wise Welch t statistic of post minus pre along the time axis.

    In the style of the Pixel-Wise T-Test of Ballinger (2024, arXiv:2405.06323),
    re-implemented here. NaNs (missing acquisitions) are ignored per pixel.
    Pixels with fewer than two valid values on either side return NaN.
    """
    pre = np.asarray(pre, dtype=float)
    post = np.asarray(post, dtype=float)
    n1 = np.sum(~np.isnan(pre), axis=axis)
    n2 = np.sum(~np.isnan(post), axis=axis)
    with np.errstate(invalid="ignore", divide="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)   # all-NaN or n < 2 pixels
        m1 = np.nanmean(pre, axis=axis)
        m2 = np.nanmean(post, axis=axis)
        v1 = np.nanvar(pre, axis=axis, ddof=1)
        v2 = np.nanvar(post, axis=axis, ddof=1)
        se = np.sqrt(v1 / n1 + v2 / n2)
        t = (m2 - m1) / se
    t = np.where((n1 < 2) | (n2 < 2), np.nan, t)
    return t


def site_value(values: np.ndarray, site_mask: np.ndarray, q: float = 90.0) -> float:
    """Summarise a per-pixel statistic over the site (default: 90th percentile)."""
    v = np.asarray(values, dtype=float)[np.asarray(site_mask, dtype=bool)]
    v = v[~np.isnan(v)]
    return float(np.percentile(v, q)) if v.size else float("nan")


def site_z(values: np.ndarray, site_mask: np.ndarray, ring_mask: np.ndarray,
           q: float = 90.0, n_draws: int = 500, seed: int = 0) -> float:
    """How unusual the site is compared with its surroundings.

    The site summary (q-th percentile of the per-pixel statistic) is compared
    with the same summary computed on ``n_draws`` random pixel sets drawn from
    the ring, each the size of the site. Comparing like with like avoids the
    upward bias of setting a site percentile against the ring's typical pixel.

    Returns (site - mean(null)) / sd(null), or NaN if the ring has too few
    valid pixels (< 30 or < site size) or the null has no spread.
    """
    v = np.asarray(values, dtype=float)
    site = v[np.asarray(site_mask, dtype=bool)]
    site = site[~np.isnan(site)]
    ring = v[np.asarray(ring_mask, dtype=bool)]
    ring = ring[~np.isnan(ring)]
    k = site.size
    if k == 0 or ring.size < max(30, k):
        return float("nan")
    rng = np.random.default_rng(seed)
    null = np.array([np.percentile(rng.choice(ring, k, replace=False), q)
                     for _ in range(n_draws)])
    sd = null.std(ddof=1)
    if not np.isfinite(sd) or sd == 0:
        return float("nan")
    return float((np.percentile(site, q) - null.mean()) / sd)


def cosine_distance(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Cosine distance between embedding vectors along the last axis."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    num = np.sum(a * b, axis=-1)
    den = np.linalg.norm(a, axis=-1) * np.linalg.norm(b, axis=-1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return 1.0 - num / den


def nbr(nir: np.ndarray, swir2: np.ndarray) -> np.ndarray:
    """Normalised Burn Ratio (Sentinel-2 B8 and B12)."""
    with np.errstate(invalid="ignore", divide="ignore"):
        return (nir - swir2) / (nir + swir2)


def ndwi(green: np.ndarray, nir: np.ndarray) -> np.ndarray:
    """Normalised Difference Water Index (McFeeters; Sentinel-2 B3 and B8)."""
    with np.errstate(invalid="ignore", divide="ignore"):
        return (green - nir) / (green + nir)
