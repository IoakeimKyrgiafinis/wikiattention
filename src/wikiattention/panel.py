"""Weekly stock panel with attention measures and forward outcomes.

Timing (no look-ahead). Each row is a (stock, Friday F) pair; F is the trade date.
  * Attention window of week F: calendar days Fri(F-7) .. Thu(F-1).
      - Wikipedia views: sum of daily views (UTC days) in the window.
      - Volume: sum of share volume on trading days in the window.
    Everything is known before Friday's close, so a position can be opened at the close of F.
  * Return of week F ("ret"): close of the previous Friday -> close of F (known at F; control).
  * Forward outcomes: next week, close F -> close F+7 ("ret_fwd", "rv_fwd", "logvol_fwd").
    If Friday is a holiday the last trading day of the week stands in for it.

Abnormal attention (Da, Engelberg & Gao 2011): abn_x = log(1 + x_F) - median of log(1 + x)
over the previous 8 weeks (at least 6 available). Forward abnormal volume uses the same baseline.

Richer volume history (a stronger baseline for "does Wikipedia add anything beyond volume?"):
  * abn_vol_l1..l3: abnormal volume of the three previous attention windows.
  * vol_lastday: log(1 + volume on the window's last trading day, usually Thursday) minus
    log(1 + mean daily volume in the window). Captures a volume spike late in the window that the
    weekly sum dilutes.

Wikipedia days before an article's first recorded view are missing (article did not exist yet),
not zero attention. One row per article per week: for multiple share classes of one company
(GOOG/GOOGL, FOX/FOXA, ...) the class with the higher dollar volume is kept.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import MANUAL, PROCESSED, SAMPLE_START
from .factors import FACTORS
from .prices import SHARES, SPELL_SYMBOLS, daily_returns
from .wiki import PAGE_VIEWS

PANEL = PROCESSED / "panel_weekly.parquet"
MARKET = PROCESSED / "market_weekly.parquet"
BREAKS = MANUAL / "wiki_breaks.csv"
BASELINE_WEEKS = 8
MIN_BASELINE = 6
# Abnormal views need a meaningful baseline: below ~10 views/day the article barely existed
# (new articles, stray redirect hits) and log ratios explode.
MIN_BASE_VIEWS_PER_WEEK = 70
INDEX_PRIORITY = {"sp500": 0, "sp400": 1, "sp600": 2}


def attention_week(dates: pd.Series) -> pd.Series:
    """Friday that a calendar day's attention counts toward: the first Friday strictly after it."""
    wd = dates.dt.weekday
    return dates + pd.to_timedelta(((4 - wd) % 7).replace(0, 7), unit="D")


def return_week(dates: pd.Series) -> pd.Series:
    """Friday that a trading day's return belongs to: the same day if Friday, else the next Friday."""
    wd = dates.dt.weekday
    return dates + pd.to_timedelta((4 - wd) % 7, unit="D")


def abnormal(df: pd.DataFrame, key: str, col: str) -> pd.Series:
    """log(1+x) minus the median of the previous BASELINE_WEEKS values, per key (rows sorted by key, week)."""
    lx = np.log1p(df[col])
    base = (lx.groupby(df[key]).transform(
        lambda s: s.shift(1).rolling(BASELINE_WEEKS, min_periods=MIN_BASELINE).median()))
    return lx - base, base


def _complete_weeks(df: pd.DataFrame, key: str, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
    """Reindex to every Friday per key so shifts/rollings are by calendar week, not by row."""
    fridays = pd.date_range(start, end, freq="W-FRI")
    idx = pd.MultiIndex.from_product([df[key].unique(), fridays], names=[key, "week"])
    return df.set_index([key, "week"]).reindex(idx).reset_index()


def build() -> pd.DataFrame:
    # ---------------- daily inputs ----------------
    px = daily_returns()
    px["dollar_vol"] = px["close"] * px["volume"]
    pv = pd.read_parquet(PAGE_VIEWS)
    first_seen = pv[pv["views"] > 0].groupby("page")["date"].min()
    pv = pv[pv["date"] >= pv["page"].map(first_seen)]  # drop pre-creation zeros

    start = pd.Timestamp(SAMPLE_START)
    last_trade = px["date"].max()
    last_friday = return_week(pd.Series([last_trade])).iloc[0]
    if last_friday > last_trade:  # current week incomplete
        last_friday -= pd.Timedelta(days=7)

    # ---------------- weekly aggregates ----------------
    pv["week"] = attention_week(pv["date"])
    wiki = (pv.groupby(["page", "week"]).agg(views=("views", "sum"), wiki_days=("views", "size"))
              .reset_index())
    wiki = wiki[wiki["wiki_days"] == 7].drop(columns="wiki_days")  # complete windows only
    wiki = _complete_weeks(wiki, "page", start, last_friday).sort_values(["page", "week"])
    wiki["abn_wiki"], wiki["base_wiki"] = abnormal(wiki, "page", "views")
    wiki.loc[wiki["base_wiki"] < np.log1p(MIN_BASE_VIEWS_PER_WEEK), "abn_wiki"] = np.nan
    if BREAKS.exists():
        br = pd.read_csv(BREAKS, comment="#", parse_dates=["start", "end"])
        for b in br.itertuples(index=False):
            m = ((wiki["page"] == b.page) & (wiki["week"] >= b.start)
                 & (wiki["week"] < b.end + pd.Timedelta(weeks=BASELINE_WEEKS)))
            wiki.loc[m, "abn_wiki"] = np.nan

    px["att_week"] = attention_week(px["date"])
    px["ret_week"] = return_week(px["date"])
    vol = (px.sort_values(["symbol", "date"]).groupby(["symbol", "att_week"])
             .agg(volume=("volume", "sum"), dollar_vol=("dollar_vol", "sum"),
                  last_volume=("volume", "last"), mean_volume=("volume", "mean"))
             .reset_index().rename(columns={"att_week": "week"}))
    vol["vol_lastday"] = np.log1p(vol["last_volume"]) - np.log1p(vol["mean_volume"])
    vol = vol.drop(columns=["last_volume", "mean_volume"])
    vol = _complete_weeks(vol, "symbol", start - pd.Timedelta(weeks=60), last_friday)
    vol = vol.sort_values(["symbol", "week"])
    vol["abn_vol"], vol["base_vol"] = abnormal(vol, "symbol", "volume")
    for lag in (1, 2, 3):  # rows are complete calendar weeks per symbol, so shift = calendar lag
        vol[f"abn_vol_l{lag}"] = vol.groupby("symbol")["abn_vol"].shift(lag)

    lr = np.log1p(px["ret"])
    rets = (px.assign(lr=lr, r2=px["ret"] ** 2)
              .groupby(["symbol", "ret_week"])
              .agg(lr=("lr", "sum"), r2=("r2", "sum"), ndays=("ret", "size"),
                   close=("close", "last"), fwd_volume=("volume", "sum"))
              .reset_index().rename(columns={"ret_week": "week"}))
    rets = _complete_weeks(rets, "symbol", start - pd.Timedelta(weeks=60), last_friday)
    rets = rets.sort_values(["symbol", "week"])
    g = rets.groupby("symbol")
    rets["ret"] = np.expm1(rets["lr"])
    rets["rv"] = np.sqrt(rets["r2"])
    # Momentum: weeks t-52 .. t-5 (12-1 month analogue), needs 40 of 48 weeks.
    rets["mom"] = np.expm1(g["lr"].transform(lambda s: s.shift(5).rolling(48, min_periods=40).sum()))
    rets["rv_past4"] = np.sqrt(g["r2"].transform(lambda s: s.rolling(4, min_periods=3).sum() / 4))
    # Forward outcomes (next calendar week).
    rets["ret_fwd"] = g["ret"].shift(-1)
    rets["rv_fwd"] = g["rv"].shift(-1)
    rets["ndays_fwd"] = g["ndays"].shift(-1)
    rets["volume_fwd_raw"] = g["fwd_volume"].shift(-1)

    # ---------------- membership skeleton ----------------
    ss = pd.read_parquet(SPELL_SYMBOLS).dropna(subset=["symbol"])
    fridays = pd.date_range(start, last_friday, freq="W-FRI")
    rows = []
    for r in ss.itertuples(index=False):
        end = r.end if pd.notna(r.end) else last_friday + pd.Timedelta(days=1)
        wk = fridays[(fridays >= r.start) & (fridays < end)]
        rows.append(pd.DataFrame({"week": wk, "sp_index": r.sp_index, "ticker": r.ticker,
                                  "symbol": r.symbol, "page": r.page}))
    panel = pd.concat(rows, ignore_index=True)

    panel = (panel
             .merge(wiki[["page", "week", "views", "abn_wiki"]], on=["page", "week"], how="left")
             .merge(vol[["symbol", "week", "volume", "dollar_vol", "abn_vol", "base_vol", "abn_vol_l1",
                         "abn_vol_l2", "abn_vol_l3", "vol_lastday"]],
                    on=["symbol", "week"], how="left")
             .merge(rets[["symbol", "week", "ret", "rv", "mom", "rv_past4", "close", "ret_fwd",
                          "rv_fwd", "ndays_fwd", "volume_fwd_raw"]], on=["symbol", "week"], how="left"))

    # Forward abnormal volume vs the same pre-signal baseline. Note: forward volume is measured
    # over Mon-Fri trading days (close F -> close F+7), the attention window is Fri-Thu.
    panel["abn_vol_fwd"] = np.log1p(panel["volume_fwd_raw"]) - panel["base_vol"]
    panel.loc[panel["ndays_fwd"] < 3, ["ret_fwd", "rv_fwd", "abn_vol_fwd"]] = np.nan

    # Google searches for the ticker as it was at the time (lagged one extra week, see google.py).
    from . import google
    panel["google_ambiguous"] = panel["ticker"].map(google.is_ambiguous)
    if google.ABN.exists():
        ga = pd.read_parquet(google.ABN)
        panel["keyword"] = panel["ticker"].map(google.search_term)
        panel = panel.merge(ga.rename(columns={"svi": "google_svi"}), on=["keyword", "week"], how="left")
    else:
        panel["google_svi"] = np.nan
        panel["abn_google"] = np.nan

    # Company news: 8-K filings in the same Fri..Thu window (0 = covered by EDGAR, no filing).
    from . import edgar
    if edgar.WEEKLY.exists():
        ew = pd.read_parquet(edgar.WEEKLY)
        covered = set(pd.read_parquet(edgar.FILINGS, columns=["symbol"])["symbol"])
        panel = panel.merge(ew, on=["symbol", "week"], how="left")
        cov = panel["symbol"].isin(covered)
        for c in ("n_8k", "earn_8k", "other_8k"):
            panel[c] = panel[c].where(~cov | panel[c].notna(), 0).where(cov)
    else:
        panel[["n_8k", "earn_8k", "other_8k"]] = np.nan

    shares = pd.read_parquet(SHARES).set_index("symbol")["shares"]
    panel["mcap"] = panel["close"] * panel["symbol"].map(shares)
    panel["log_mcap"] = np.log(panel["mcap"])

    # One row per article per week. Share classes: keep the most traded class. A company listed in
    # two indexes in the same week (month-precision 400/600 membership around a migration): keep
    # the larger index, whose membership dates are exact for the S&P 500.
    panel["_prio"] = panel["sp_index"].map(INDEX_PRIORITY)
    panel = (panel.sort_values(["page", "week", "_prio", "dollar_vol"], ascending=[True, True, True, False])
                  .drop_duplicates(["page", "week"]).sort_values(["week", "symbol"]))

    keep = ["week", "sp_index", "ticker", "symbol", "page", "views", "abn_wiki", "volume", "dollar_vol",
            "abn_vol", "abn_vol_l1", "abn_vol_l2", "abn_vol_l3", "vol_lastday", "google_svi", "abn_google", "google_ambiguous", "ret", "rv", "mom", "rv_past4", "mcap", "log_mcap",
            "n_8k", "earn_8k", "other_8k", "ret_fwd", "rv_fwd", "abn_vol_fwd"]
    panel = panel[keep].reset_index(drop=True)
    panel.to_parquet(PANEL, index=False)

    build_market(rets, last_friday)
    return panel


def build_market(rets: pd.DataFrame, last_friday: pd.Timestamp) -> pd.DataFrame:
    """Weekly SPY return and compounded factor returns, aligned to the same Friday weeks."""
    spy = rets[rets["symbol"] == "SPY"][["week", "ret", "ret_fwd"]].rename(
        columns={"ret": "spy_ret", "ret_fwd": "spy_ret_fwd"})
    f = pd.read_parquet(FACTORS)
    f["week"] = return_week(f["date"])
    fw = f.drop(columns="date").groupby("week").apply(lambda d: (1 + d).prod() - 1)
    # Only weeks where factors cover every trading day (French's data ends mid-week otherwise).
    spy_days = rets[rets["symbol"] == "SPY"].set_index("week")["ndays"]
    fac_days = f.groupby("week").size()
    complete = fac_days.reindex(spy_days.index) >= spy_days
    fw = fw[fw.index.isin(complete[complete].index)]
    mkt = spy.merge(fw.reset_index(), on="week", how="left")
    mkt = mkt[mkt["week"] <= last_friday]
    mkt.to_parquet(MARKET, index=False)
    return mkt
