import numpy as np
import pandas as pd

from wikiattention.volatility import (daily_variance, evaluate, fit_garch, garch_filter, qlike,
                                      rolling_forecast)


def _px(close, adj, open_, high=None, low=None):
    n = len(close)
    return pd.DataFrame({"symbol": "A", "close": close, "adj_close": adj, "open": open_,
                         "high": high if high is not None else np.maximum(close, open_),
                         "low": low if low is not None else np.minimum(close, open_)})


def test_daily_variance_removes_special_dividend_gap():
    # 100 -> ex-dividend of 28: unadjusted open/close drop to 72, adjusted price flat
    px = _px(close=[100.0, 72.0], adj=[50.0, 50.0], open_=[100.0, 72.0])
    v = daily_variance(px)
    assert v.iloc[1] < 1e-6                       # no fake 33% overnight move


def test_daily_variance_ignores_bad_adjustment():
    # adjusted series jumps +61% (bad spin-off factor), unadjusted +1%: keep the unadjusted gap
    px = _px(close=[100.0, 101.0], adj=[50.0, 80.5], open_=[100.0, 101.0])
    v = daily_variance(px)
    assert np.isclose(v.iloc[1], np.log(1.01) ** 2)


def test_qlike_zero_at_perfect_forecast_and_asymmetric():
    assert qlike(np.array([2.0]), np.array([2.0]))[0] == 0
    under = qlike(np.array([2.0]), np.array([1.0]))[0]
    over = qlike(np.array([1.0]), np.array([2.0]))[0]
    assert under > over > 0                       # under-prediction is punished more


def test_rolling_forecast_is_out_of_sample():
    rng = np.random.default_rng(0)
    n = 300
    x = rng.normal(size=n)
    y = np.exp(0.5 * x + 0.1 * rng.normal(size=n))
    X = np.column_stack([np.ones(n), x])
    f = rolling_forecast(y, X, window=100, refit=50)
    assert np.isnan(f[:100]).all() and np.isfinite(f[100:]).all()
    # changing future targets must not change earlier forecasts
    y2 = y.copy()
    y2[200:] *= 50
    f2 = rolling_forecast(y2, X, window=100, refit=50)
    assert np.allclose(f[100:200], f2[100:200])


def test_garch_filter_matches_loop_and_recovers_params():
    rng = np.random.default_rng(1)
    w, a, b, g = 0.05, 0.08, 0.85, 0.02
    n = 4000
    x = np.exp(rng.normal(scale=0.5, size=(n, 1)))
    e, h = np.zeros(n), np.zeros(n)
    h_prev, e_prev = 1.0, 1.0
    for t in range(n):
        h[t] = w + a * e_prev ** 2 + b * h_prev + g * x[t, 0]
        e[t] = np.sqrt(h[t]) * rng.normal()
        h_prev, e_prev = h[t], e[t]
    assert np.allclose(garch_filter(np.array([w, a, b, g]), e, x, 1.0), h)
    p = fit_garch(e, x)
    assert abs(p[1] - a) < 0.04 and abs(p[2] - b) < 0.08 and p[3] >= 0


def test_evaluate_flags_jump_days_and_signs():
    days = pd.bdate_range("2020-01-01", periods=150)
    f = pd.DataFrame({"symbol": "A", "next_date": days, "sp_index": "sp500",
                      "lv_m": np.log(1.0), "target": 1.0, "good": 1.0, "bad": 2.0})
    f.loc[5, "target"] = 100.0                    # one jump day
    loss, dm = evaluate(f, ["good", "bad"], {"all": ("2020-01-01", "2021-01-01")},
                        {"S&P 500": ["sp500"]}, [("good", "bad")])
    assert set(loss["sample"]) == {"all days", "excl. jump days"}
    assert loss.loc[loss["sample"] == "excl. jump days", "stock_days"].iloc[0] == 149
    ex = dm[(dm["sample"] == "excl. jump days") & (dm["loss"] == "QLIKE")].iloc[0]
    assert ex["loss_change_%"] < 0 and ex["stocks_improved_%"] == 100
