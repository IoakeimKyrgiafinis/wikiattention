import numpy as np
import pandas as pd

from wikiattention.panel_models import cluster_cov, demean_2way, fit_var, granger_f, irf, var_data


def test_demean_2way_removes_both_effects_unbalanced():
    rng = np.random.default_rng(0)
    g1 = rng.integers(0, 30, 2000)
    g2 = rng.integers(0, 50, 2000)
    a, d = rng.normal(size=30), rng.normal(size=50)
    x = rng.normal(size=2000)
    y = 2 * x + a[g1] + d[g2]
    Z = demean_2way(np.column_stack([y, x]), g1, g2)
    b = np.linalg.lstsq(Z[:, 1:], Z[:, 0], rcond=None)[0]
    assert abs(b[0] - 2) < 1e-6


def test_cluster_cov_one_way_matches_statsmodels():
    import statsmodels.api as sm
    rng = np.random.default_rng(1)
    g = np.repeat(np.arange(40), 25)
    X = np.column_stack([np.ones(1000), rng.normal(size=1000)])
    e = rng.normal(size=1000) + rng.normal(size=40)[g]
    y = X @ [1, 0.5] + e
    r = sm.OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": g, "use_correction": False})
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    V = cluster_cov(X, y - X @ b, g)
    assert np.allclose(np.sqrt(np.diag(V)), r.bse * np.sqrt(40 / 39), rtol=1e-6)   # + G/(G-1)


def test_var_recovers_dynamics_and_irf():
    rng = np.random.default_rng(2)
    A = np.array([[0.5, 0.0], [0.3, 0.2]])           # x1 -> x2, not the reverse
    T, n = 300, 40
    frames = []
    for s in range(n):
        y = np.zeros((T, 2))
        for t in range(1, T):
            y[t] = A @ y[t - 1] + rng.normal(size=2)
        frames.append(pd.DataFrame({"symbol": s, "week": pd.date_range("2020-01-03", periods=T, freq="7D"),
                                    "a": y[:, 0], "b": y[:, 1]}))
    d = pd.concat(frames, ignore_index=True)
    Y, X, g1, g2 = var_data(d, ["a", "b"], lags=1)
    B, E, S = fit_var(Y, X)
    assert np.allclose(B.T, A, atol=0.03)
    resp = irf(B, S, horizon=2)
    assert np.allclose(resp[1], B.T @ resp[0], atol=1e-10)
    # Granger: a causes b, b does not cause a (single stock, constant included)
    one = d[d.symbol == 0]
    Y1, X1 = one[["a", "b"]].to_numpy()[1:], one[["a", "b"]].to_numpy()[:-1]
    assert granger_f(Y1, X1, eff=1, cause=0, k=2) < 0.01


def test_var_data_skips_gaps():
    d = pd.DataFrame({"symbol": "A", "week": pd.to_datetime(["2020-01-03", "2020-01-10", "2020-01-24", "2020-01-31"]),
                      "a": [1.0, 2.0, 3.0, 4.0]})
    Y, X, _, _ = var_data(d, ["a"], lags=1)
    assert len(Y) == 2                                # 01-10 (lag 01-03) and 01-31 (lag 01-24)


def test_fe_regression_reports_wikipedia_r2_gain():
    from wikiattention.panel_models import fe_regression
    rng = np.random.default_rng(3)
    n_s, n_w = 50, 60
    d = pd.DataFrame({"symbol": np.repeat(np.arange(n_s), n_w),
                      "week": np.tile(pd.date_range("2020-01-03", periods=n_w, freq="7D"), n_s)})
    d["abn_vol"] = rng.normal(size=len(d))
    d["abn_wiki"] = rng.normal(size=len(d))
    d["y_noise"] = d["abn_vol"] + rng.normal(size=len(d))
    d["y_wiki"] = d["abn_vol"] + 0.5 * d["abn_wiki"] + rng.normal(size=len(d))
    g0 = fe_regression(d, "y_noise", ["abn_wiki", "abn_vol"])["r2_gain_wiki"].iloc[0]
    g1 = fe_regression(d, "y_wiki", ["abn_wiki", "abn_vol"])["r2_gain_wiki"].iloc[0]
    assert abs(g0) < 0.005 and g1 > 0.1
    assert np.isnan(fe_regression(d, "y_noise", ["abn_vol"])["r2_gain_wiki"].iloc[0])
