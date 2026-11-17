import numpy as np
import pandas as pd

from wikiattention.liquidity import costed_long_short, predict_volume, trade_costs


def _liq(week, sym, dvol, rv=0.02, ndays=5):
    return pd.DataFrame({"symbol": [sym], "week": [week], "dvol_fwd": [dvol],
                         "ndays_fwd": [ndays], "rv_fwd": [rv]})


def test_costs_lower_for_liquid_stock_and_grow_with_capital():
    wk = pd.Timestamp("2020-01-03")
    liq = pd.concat([_liq(wk, "LIQ", 5e9), _liq(wk, "ILL", 5e7)])
    dw = pd.DataFrame({"week": wk, "symbol": ["LIQ", "ILL"], "dw": [0.5, 0.5],
                       "sp_index": ["sp500", "sp600"]})
    c0 = trade_costs(dw, liq, capital=0).set_index("symbol")["cost"]
    assert np.isclose(c0["LIQ"], 0.5 * 0.0002) and np.isclose(c0["ILL"], 0.5 * 0.0010)
    c1 = trade_costs(dw, liq, capital=1e8).set_index("symbol")["cost"]
    assert (c1 > c0).all() and c1["ILL"] / c0["ILL"] > c1["LIQ"] / c0["LIQ"]


def test_costed_long_short_charges_only_changes():
    weeks = pd.date_range("2020-01-03", periods=3, freq="W-FRI")
    w = pd.DataFrame({"week": np.repeat(weeks, 2), "symbol": ["A", "B"] * 3,
                      "w": [1.0, -1.0] * 3, "ret_fwd": [0.01, 0.0] * 3})
    liq = pd.concat([_liq(wk, s, 1e9) for wk in weeks for s in "AB"])
    ls = costed_long_short(w, liq, capital=0, index_of={"A": "sp400", "B": "sp400"})
    assert np.isclose(ls["cost"].iloc[0], 2 * 0.0005)  # opening both legs at 5bp
    assert (ls["cost"].iloc[1:] == 0).all()            # unchanged positions: no cost
    assert np.allclose(ls["net"].iloc[1:], 0.01)


def test_predict_volume_uses_only_past_weeks():
    rng = np.random.default_rng(0)
    weeks = pd.date_range("2020-01-03", periods=80, freq="W-FRI")
    rows = []
    for i, wk in enumerate(weeks):
        x = rng.normal(size=100)
        beta = 0.5 if i < 70 else 5.0      # relationship changes in the last 10 weeks
        rows.append(pd.DataFrame({"week": wk, "x": x, "y": beta * x}))
    p = pd.concat(rows, ignore_index=True)
    pred = predict_volume(p, ["x"], y="y", min_weeks=52, lag=2)
    assert pred[p["week"] < weeks[53]].isna().all()       # not enough history yet
    late = p["week"] == weeks[75]
    slope = np.polyfit(p.loc[late, "x"], pred[late], 1)[0]
    assert slope < 1.0                                    # the future beta=5 is not seen
