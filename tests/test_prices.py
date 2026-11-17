import pandas as pd
import pytest

from wikiattention.prices import daily_returns, yahoo_symbol


def _px(rows):
    return pd.DataFrame(rows, columns=["symbol", "date", "close", "adj_close", "volume"]).assign(
        date=lambda d: pd.to_datetime(d["date"]))


def test_yahoo_symbol():
    assert yahoo_symbol("BRK.B") == "BRK-B"
    assert yahoo_symbol("AAPL") == "AAPL"


def test_uses_adjusted_return_normally():
    r = daily_returns(_px([
        ("X", "2020-01-02", 100, 50, 1000),
        ("X", "2020-01-03", 101, 50.5, 1000),
    ]))
    assert r["ret"].iloc[0] == pytest.approx(0.01)
    assert not r["adj_fixed"].iloc[0]


def test_falls_back_to_close_on_bad_adjustment():
    # adj_close jumps 61% while close rises 3.6% (Yahoo spin-off adjustment error)
    r = daily_returns(_px([
        ("X", "2016-07-01", 68.77, 41.94, 1000),
        ("X", "2016-07-05", 71.25, 67.52, 1000),
    ]))
    assert r["ret"].iloc[0] == pytest.approx(71.25 / 68.77 - 1)
    assert r["adj_fixed"].iloc[0]


def test_drops_zero_volume_rows():
    r = daily_returns(_px([
        ("X", "2020-01-02", 10, 10, 0),      # back-filled, pre-listing
        ("X", "2020-01-03", 10, 10, 500),
        ("X", "2020-01-06", 11, 11, 500),
    ]))
    assert list(r["date"].dt.day) == [6]
