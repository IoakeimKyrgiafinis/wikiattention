import numpy as np
import pandas as pd

from wikiattention.analysis import news_overlap
from wikiattention.edgar import available_date
from wikiattention.panel import attention_week


def test_after_close_filing_moves_to_next_day_and_window():
    # EDGAR acceptance times are UTC. January = EST (UTC-5), July = EDT (UTC-4).
    acc = pd.Series(["2024-01-25T14:15:00.000Z",   # Thu 09:15 NY -> Thu -> window of Fri 01-26
                     "2024-01-25T18:30:00.000Z",   # Thu 13:30 NY (intraday) -> Thu -> Fri 01-26
                     "2024-01-25T21:05:00.000Z",   # Thu 16:05 NY after close -> Fri -> Fri 02-02
                     "2024-01-26T02:00:00.000Z",   # Thu 21:00 NY (Fri in UTC) -> Fri -> Fri 02-02
                     "2024-01-26T12:00:00.000Z"])  # Fri 07:00 NY pre-open -> Fri -> Fri 02-02
    d = available_date(acc)
    assert list(d.dt.strftime("%Y-%m-%d")) == ["2024-01-25", "2024-01-25", "2024-01-26",
                                               "2024-01-26", "2024-01-26"]
    wk = attention_week(d)
    assert list(wk.dt.strftime("%Y-%m-%d")) == ["2024-01-26", "2024-01-26", "2024-02-02",
                                                "2024-02-02", "2024-02-02"]


def test_available_date_handles_daylight_saving():
    # 20:05 UTC is 16:05 NY in summer (after close) but 15:05 NY in winter (before close).
    acc = pd.Series(["2024-07-25T20:05:00.000Z", "2024-01-25T20:05:00.000Z"])
    assert list(available_date(acc).dt.strftime("%Y-%m-%d")) == ["2024-07-26", "2024-01-25"]


def test_news_overlap_higher_in_top_decile():
    rng = np.random.default_rng(0)
    weeks = pd.date_range("2020-01-03", periods=20, freq="W-FRI")
    rows = []
    for w in weeks:
        a = rng.normal(size=500)
        news = (a > 1.2) | (rng.random(500) < 0.1)  # spikes usually come with a filing
        rows.append(pd.DataFrame({"week": w, "abn_wiki": a, "abn_vol": rng.normal(size=500),
                                  "n_8k": news.astype(float), "earn_8k": 0.0}))
    ov = news_overlap(pd.concat(rows)).query("measure == 'abn_wiki'").set_index("decile")
    assert ov.loc[10, "share_with_8K_%"] > 90
    assert ov.loc[1, "share_with_8K_%"] < 20
