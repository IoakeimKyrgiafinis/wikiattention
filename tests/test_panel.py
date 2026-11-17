import numpy as np
import pandas as pd
import pytest

from wikiattention.panel import abnormal, attention_week, return_week


def _d(*days):
    return pd.Series(pd.to_datetime(list(days)))


def test_attention_window_is_friday_to_thursday():
    # 2024-03-08 is a Friday (trade date). Window: Fri 03-01 .. Thu 03-07.
    days = _d("2024-03-01", "2024-03-03", "2024-03-07", "2024-03-08")
    weeks = attention_week(days).dt.strftime("%Y-%m-%d").tolist()
    assert weeks == ["2024-03-08", "2024-03-08", "2024-03-08", "2024-03-15"]


def test_return_week_ends_on_friday_inclusive():
    days = _d("2024-03-04", "2024-03-08", "2024-03-11")  # Mon, Fri, next Mon
    weeks = return_week(days).dt.strftime("%Y-%m-%d").tolist()
    assert weeks == ["2024-03-08", "2024-03-08", "2024-03-15"]


def test_signal_window_never_includes_trade_day():
    # No day mapped to trade week F may be on or after F.
    days = pd.Series(pd.date_range("2024-01-01", "2024-12-31", freq="D"))
    assert (attention_week(days) > days).all()


def test_abnormal_uses_only_previous_weeks():
    df = pd.DataFrame({"k": "A", "x": [100] * 8 + [1000]})
    abn, base = abnormal(df, "k", "x")
    assert np.isnan(abn.iloc[5])                      # fewer than 6 prior weeks
    assert abn.iloc[7] == pytest.approx(0.0)          # flat history
    assert abn.iloc[8] == pytest.approx(np.log1p(1000) - np.log1p(100))
    assert base.iloc[8] == pytest.approx(np.log1p(100))  # spike not in its own baseline
