import numpy as np
import pandas as pd

from wikiattention.earnings import _window, actual_week, expected_announcers, load_events, quarter_breaks


def test_load_events_after_close_and_dedup():
    f = pd.DataFrame({
        "symbol": ["A", "A", "A", "B"],
        "form": ["8-K", "8-K", "8-K", "8-K"],
        "items": ["2.02,9.01", "2.02", "7.01", "2.02"],
        "filingDate": ["2024-01-25", "2024-02-05", "2024-03-01", "2024-01-26"],
        "acceptanceDateTime": ["2024-01-25T21:05:00.000Z",   # 16:05 NY, after close -> 01-26
                               "2024-02-05T13:00:00.000Z",   # within 30 days -> dropped
                               "2024-03-01T13:00:00.000Z",   # not earnings
                               "2024-01-26T12:00:00.000Z"],  # 07:00 NY pre-open -> 01-26
    })
    ev = load_events(f)
    assert list(zip(ev["symbol"], ev["date"].dt.strftime("%Y-%m-%d"))) == [("A", "2024-01-26"), ("B", "2024-01-26")]


def test_window_sums_and_requires_coverage():
    daily = np.array([[0.01], [0.02], [np.nan], [0.03], [0.04]])
    cum = np.nan_to_num(daily).cumsum(axis=0)
    cnt = (~np.isnan(daily)).cumsum(axis=0).astype(float)
    rows, cols = np.array([1]), np.array([0])
    assert np.isclose(_window(cum, cnt, rows, cols, -1, 0)[0], 0.03)        # days 0..1
    assert np.isnan(_window(cum, cnt, rows, cols, 1, 2, min_share=1.0)[0])  # day 2 missing
    assert np.isnan(_window(cum, cnt, rows, cols, 2, 10)[0])                # beyond the data


def test_quarter_breaks_use_previous_quarter_only():
    t0 = pd.to_datetime(["2020-02-01"] * 4 + ["2020-05-01"] * 4)
    df = pd.DataFrame({"t0": t0, "grp": "g", "x": [1, 2, 3, 4, 100, 200, 300, 400]})
    g = quarter_breaks(df, "x", [0.5])
    assert g.iloc[:4].isna().all()              # first quarter: no earlier breakpoints
    assert (g.iloc[4:] == 2).all()              # Q2 values all above Q1's median (2.5)


def test_expected_announcer_week_is_before_expected_day():
    ev = pd.DataFrame({"symbol": ["A"], "t0": [pd.Timestamp("2023-01-25")],  # a Wednesday
                       "abn_wiki_ann": [0.1], "abn_vol_ann": [0.5], "wiki_t": [2.0], "vol_t": [2.0]})
    e = expected_announcers(ev)
    exp_day = pd.Timestamp("2024-01-24")        # +364 days, also a Wednesday
    assert e["expected"].iloc[0] == exp_day
    f = e["week"].iloc[0]
    assert f.weekday() == 4 and f < exp_day <= f + pd.Timedelta(days=7)
    # a Monday reaction day belongs to the week after the previous Friday
    assert actual_week(pd.DataFrame({"t0": [pd.Timestamp("2024-01-29")]})).iloc[0] == pd.Timestamp("2024-01-26")
