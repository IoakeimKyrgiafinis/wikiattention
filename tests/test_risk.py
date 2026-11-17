import numpy as np
from scipy.stats import chi2

from wikiattention.risk import christoffersen, fhs, fz0_loss, kupiec, tick_loss


def test_kupiec_zero_at_nominal_rate_and_large_when_off():
    h = np.zeros(1000, bool)
    h[::100] = True                                  # exactly 1%
    assert abs(kupiec(h, 0.01)) < 1e-9
    h2 = np.zeros(1000, bool)
    h2[::25] = True                                  # 4%
    assert chi2.sf(kupiec(h2, 0.01), 1) < 0.001


def test_christoffersen_detects_clustering():
    spread = np.zeros(1000, bool)
    spread[::50] = True
    clustered = np.zeros(1000, bool)
    clustered[100:120] = True
    assert chi2.sf(christoffersen(spread), 1) > 0.05
    assert chi2.sf(christoffersen(clustered), 1) < 0.001


def test_fhs_uses_only_past_and_scales():
    rng = np.random.default_rng(0)
    r = rng.standard_t(5, size=2000) * 0.01
    out = fhs(r, np.full(2000, 0.01), alphas=(0.05,), window=500, min_obs=250, refit=21)
    var, es = out[0.05]
    assert np.isnan(var[:250]).all() and np.isfinite(var[250:]).all()
    assert (es[250:] <= var[250:]).all()
    assert abs(np.mean(r[250:] < var[250:]) - 0.05) < 0.015
    # future returns do not affect earlier forecasts
    r2 = r.copy()
    r2[1000:] *= 10
    var2, _ = fhs(r2, np.full(2000, 0.01), alphas=(0.05,), window=500, min_obs=250, refit=21)[0.05]
    assert np.allclose(var[:1000], var2[:1000], equal_nan=True)


def test_scoring_functions_prefer_true_quantile():
    rng = np.random.default_rng(1)
    r = rng.normal(size=200_000)
    q, es = -1.6449, -2.0627                         # N(0,1) 5% quantile and ES
    good_t = tick_loss(r, np.full_like(r, q), 0.05).mean()
    bad_t = tick_loss(r, np.full_like(r, 0.7 * q), 0.05).mean()
    good_f = fz0_loss(r, np.full_like(r, q), np.full_like(r, es), 0.05).mean()
    bad_f = fz0_loss(r, np.full_like(r, q), np.full_like(r, 0.7 * es), 0.05).mean()
    assert good_t < bad_t and good_f < bad_f
