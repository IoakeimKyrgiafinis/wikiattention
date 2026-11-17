import numpy as np
import pandas as pd
import pytest

from wikiattention.analysis import (
    double_sort,
    fama_macbeth,
    long_short_returns,
    moat_signal,
    sort_weights,
)


def _panel(n_weeks=30, n_stocks=300, beta=0.01, seed=0):
    rng = np.random.default_rng(seed)
    weeks = pd.date_range("2020-01-03", periods=n_weeks, freq="W-FRI")
    rows = []
    for w in weeks:
        s = rng.normal(size=n_stocks)
        rows.append(pd.DataFrame({
            "week": w, "symbol": [f"S{i}" for i in range(n_stocks)], "sig": s,
            "mcap": rng.uniform(1, 10, n_stocks),
            "ret_fwd": beta * s + rng.normal(scale=0.001, size=n_stocks),
        }))
    return pd.concat(rows, ignore_index=True)


def test_sort_weights_legs_sum_to_one():
    w = sort_weights(_panel(), "sig", n_groups=3, weighting="vw")
    legs = w.groupby(["week", "side"])["w"].sum()
    assert np.allclose(legs.xs(1.0, level="side"), 1.0)
    assert np.allclose(legs.xs(-1.0, level="side"), -1.0)


def test_long_short_positive_when_signal_predicts():
    ls = long_short_returns(sort_weights(_panel(), "sig", 3, "ew"), cost_bps=0)
    assert (ls["gross"] > 0).all()
    assert (ls["net"] == ls["gross"]).all()


def test_costs_reduce_net_return():
    ls = long_short_returns(sort_weights(_panel(), "sig", 3, "ew"), cost_bps=10)
    assert (ls["net"] < ls["gross"]).all()
    assert ls["turnover"].iloc[1:].between(0, 4).all()


def test_fama_macbeth_recovers_sign():
    p = _panel(beta=0.01).rename(columns={"sig": "x"})
    res = fama_macbeth(p, "ret_fwd", ["x"], min_obs=50).set_index("var")
    assert res.loc["x", "coef"] > 0
    assert res.loc["x", "t"] > 10


def _reversal_panel(n_weeks=40, n_stocks=400, seed=1):
    """Reversal that is strong for low-attention stocks and absent for high-attention ones."""
    rng = np.random.default_rng(seed)
    weeks = pd.date_range("2020-01-03", periods=n_weeks, freq="W-FRI")
    rows = []
    for w in weeks:
        r, a = rng.normal(size=n_stocks), rng.normal(size=n_stocks)
        rows.append(pd.DataFrame({
            "week": w, "symbol": [f"S{i}" for i in range(n_stocks)], "ret": r, "att": a,
            "ret_fwd": -0.02 * r * (a < 0) + rng.normal(scale=0.002, size=n_stocks),
        }))
    return pd.concat(rows, ignore_index=True)


def test_fama_macbeth_interaction_sign():
    res = fama_macbeth(_reversal_panel(), "ret_fwd", ["ret", "att"], min_obs=50,
                       interactions=[("ret", "att")]).set_index("var")
    assert res.loc["ret", "coef"] < 0           # reversal on average
    assert res.loc["ret x att", "coef"] > 0     # weaker reversal with more attention
    assert res.loc["ret x att", "t"] > 5


def test_double_sort_reversal_only_in_low_attention():
    ds = double_sort(_reversal_panel(), "ret", "att", n_base=5, n_cond=3, direction=-1)
    assert ds["att T1"].mean() > 0.01           # low attention: buying losers pays
    assert abs(ds["att T3"].mean()) < 0.005     # high attention: no reversal
    assert ds["high-low"].mean() < 0


def test_moat_signal():
    v = pd.Series([10, 10, 10, 20, 5, np.nan])
    s = moat_signal(v, dt=3)
    assert np.isnan(s.iloc[2])  # not enough history
    assert s.iloc[3] == 1.0     # increase vs previous 3-week mean
    assert s.iloc[4] == -1.0    # decrease
