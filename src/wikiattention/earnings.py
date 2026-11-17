"""Earnings announcements: where attention should matter for prices.

Events: 8-K filings with item 2.02 (results of operations), one per company per quarter (filings
within 30 days of the previous one are dropped as amendments / pre-announcements). The event day
t0 is the first trading day on or after the filing becomes public (after 16:00 ET = next day).

1. Earnings announcement premium (Frazzini & Lamont 2007; Barber et al. 2013): stocks earn high
   returns in weeks they announce, more so when the announcement draws heavy attention/volume.
   Expected date = last year's same-quarter event + 364 days (same weekday), known a year ahead.
   Strategy: each Friday, buy stocks expected to announce next week, short the other stocks.
   Split by *expected* attention: abnormal Wikipedia views (or volume) at last year's event.

2. Post-earnings-announcement drift (PEAD) and inattention (DellaVigna & Pollet 2009; Hirshleifer
   et al. 2009): prices keep moving in the direction of the surprise, more when attention is low.
   Surprise = earnings announcement return EAR, market-adjusted, days [-1, +1] (no analyst data).
   Attention at the announcement = abnormal Wikipedia views on days [-1, 0] (UTC days end 19-20h
   ET, so known before the trade at the close of day +1) vs the median of days [-70, -11].
   Drift = CAR over days [+2, +61]. Sorting breakpoints come from the previous calendar quarter's
   events (no look-ahead). Strategy: enter at the first Friday close after day +1, hold 8 weeks,
   long top-EAR quintile, short bottom quintile.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import PROCESSED

EVENTS = PROCESSED / "earnings_events.parquet"
MIN_GAP_DAYS = 30
MIN_BASE_VIEWS = 10   # per day, as in the weekly panel
HOLD_WEEKS = 8


# --------------------------------------------------------------------------------------
# events
# --------------------------------------------------------------------------------------

def load_events(filings: pd.DataFrame | None = None) -> pd.DataFrame:
    from . import edgar

    f = pd.read_parquet(edgar.FILINGS) if filings is None else filings
    f = f[(f["form"] == "8-K") & f["items"].fillna("").str.contains(edgar.EARNINGS_ITEM, regex=False)].copy()
    f["date"] = edgar.available_date(f["acceptanceDateTime"]).fillna(pd.to_datetime(f["filingDate"]))
    f = f.sort_values(["symbol", "date"]).drop_duplicates(["symbol", "date"])
    keep, last = [], {}
    for s, d in zip(f["symbol"], f["date"]):  # keep the first filing of each cluster
        ok = s not in last or (d - last[s]).days >= MIN_GAP_DAYS
        keep.append(ok)
        if ok:
            last[s] = d
    return f.loc[keep, ["symbol", "date"]].reset_index(drop=True)


def _window(cum: np.ndarray, cnt: np.ndarray, rows: np.ndarray, cols: np.ndarray,
            a: int, b: int, min_share: float = 0.8) -> np.ndarray:
    """Sum of daily values over trading days [t0+a, t0+b] from cumulative sums (NaN if too sparse)."""
    n = cum.shape[0]
    hi, lo = rows + b, rows + a - 1
    ok = (rows + a >= 0) & (hi < n)
    hi_c, lo_c = np.clip(hi, 0, n - 1), np.clip(lo, 0, n - 1)
    s = cum[hi_c, cols] - np.where(lo >= 0, cum[lo_c, cols], 0.0)
    k = cnt[hi_c, cols] - np.where(lo >= 0, cnt[lo_c, cols], 0.0)
    return np.where(ok & (k >= min_share * (b - a + 1)), s, np.nan)


def quarter_breaks(df: pd.DataFrame, col: str, qs: list[float], group: str = "grp") -> pd.Series:
    """Group number (1..len(qs)+1) of `col` using breakpoints from the *previous* calendar quarter."""
    q = df["t0"].dt.to_period("Q")
    bp = df.groupby([group, q])[col].quantile(qs).unstack()
    bp = bp.reset_index()
    bp["t0"] = bp["t0"] + 1  # apply each quarter's breakpoints to the next quarter
    m = df[[group]].assign(t0=q).merge(bp, on=[group, "t0"], how="left")
    vals = df[col].to_numpy()
    out = np.ones(len(df))
    for c in qs:
        out += (vals > m[c].to_numpy())
    out[np.isnan(vals) | m[qs[0]].isna().to_numpy()] = np.nan
    return pd.Series(out, index=df.index)


def build() -> pd.DataFrame:
    from .panel import PANEL, return_week
    from .prices import daily_returns
    from .wiki import PAGE_VIEWS

    px = daily_returns()[["symbol", "date", "ret", "volume"]]
    cal = pd.DatetimeIndex(sorted(px.loc[px["symbol"] == "SPY", "date"].unique()))
    R = px.pivot(index="date", columns="symbol", values="ret").reindex(cal)
    AR = R.sub(R["SPY"], axis=0)
    cum = AR.fillna(0).cumsum().to_numpy()
    cnt = AR.notna().cumsum().to_numpy(dtype=float)
    LV = np.log1p(px.pivot(index="date", columns="symbol", values="volume").reindex(cal))

    ev = load_events()
    ev = ev[ev["symbol"].isin(R.columns)].copy()
    pos = cal.searchsorted(ev["date"].to_numpy())
    ev = ev[pos < len(cal) - 1].copy()
    pos = pos[pos < len(cal) - 1]
    cols = R.columns.get_indexer(ev["symbol"])
    ev["t0"] = cal[pos]
    ev["t1"] = cal[pos + 1]
    ev["ear"] = _window(cum, cnt, pos, cols, -1, 1)
    ev["car_2_21"] = _window(cum, cnt, pos, cols, 2, 21)
    ev["car_2_61"] = _window(cum, cnt, pos, cols, 2, 61)

    # abnormal volume on days [-1, 0] vs median of days [-60, -11] (log)
    base_v = LV.rolling(50, min_periods=35).median().shift(11).to_numpy()
    win_v = LV.rolling(2, min_periods=2).mean().to_numpy()
    ev["abn_vol_ann"] = win_v[pos, cols] - base_v[pos, cols]

    # abnormal Wikipedia views on calendar days [-1, 0] vs median of days [-70, -11]
    panel = pd.read_parquet(PANEL, columns=["week", "symbol", "page", "sp_index", "log_mcap"])
    page_of = panel.drop_duplicates("symbol", keep="last").set_index("symbol")["page"]
    pv = pd.read_parquet(PAGE_VIEWS)
    V = pv.pivot(index="date", columns="page", values="views").asfreq("D")
    first = V.notna().idxmax()
    V = V.where(V.index.to_numpy()[:, None] >= first.to_numpy()[None, :])  # pre-creation = missing
    base_w = V.rolling(60, min_periods=40).median().shift(11)
    win_w = V.rolling(2, min_periods=2).mean()
    ev["page"] = ev["symbol"].map(page_of)
    r = V.index.get_indexer(ev["t0"])
    c = V.columns.get_indexer(ev["page"])
    ok = (r >= 0) & (c >= 0)
    b = np.where(ok, base_w.to_numpy()[r, c], np.nan)
    w = np.where(ok, win_w.to_numpy()[r, c], np.nan)
    ev["abn_wiki_ann"] = np.where(b >= MIN_BASE_VIEWS, np.log1p(w) - np.log1p(b), np.nan)

    # index membership and size: the panel week containing t0 (members only)
    ev["week"] = return_week(ev["t0"])
    ev = ev.merge(panel[["week", "symbol", "sp_index", "log_mcap"]], on=["week", "symbol"], how="inner")
    ev["grp"] = np.where(ev["sp_index"] == "sp500", "S&P 500", "S&P 400+600")
    ev["entry_week"] = return_week(ev["t1"])  # first Friday close on/after day +1

    ev = ev.sort_values("t0").reset_index(drop=True)
    ev["ear_q"] = quarter_breaks(ev, "ear", [0.2, 0.4, 0.6, 0.8])
    ev["wiki_t"] = quarter_breaks(ev, "abn_wiki_ann", [1 / 3, 2 / 3])
    ev["vol_t"] = quarter_breaks(ev, "abn_vol_ann", [1 / 3, 2 / 3])
    ev.to_parquet(EVENTS, index=False)
    return ev


# --------------------------------------------------------------------------------------
# 1. announcement premium
# --------------------------------------------------------------------------------------

def expected_announcers(ev: pd.DataFrame) -> pd.DataFrame:
    """(week F, symbol): announcement expected in the holding week after Friday F.

    Expected day = last year's event day + 364 days (same weekday). F is the Friday with
    F < expected day <= F + 7. Carries the attention measured at last year's event.
    """
    from .panel import attention_week

    e = ev[["symbol", "t0", "abn_wiki_ann", "abn_vol_ann", "wiki_t", "vol_t"]].copy()
    e["expected"] = e["t0"] + pd.Timedelta(days=364)
    e["week"] = attention_week(e["expected"] - pd.Timedelta(days=8))
    return e.drop(columns="t0").drop_duplicates(["week", "symbol"])


def actual_week(ev: pd.DataFrame) -> pd.Series:
    """Friday F with F < t0 <= F + 7 (the week the reaction day falls in, as seen from F)."""
    from .panel import attention_week
    return attention_week(ev["t0"] - pd.Timedelta(days=8))


def premium_weights(p: pd.DataFrame, exp: pd.DataFrame, which: pd.Series | None = None) -> pd.DataFrame:
    """Long expected announcers (optionally a subset), short all other stocks; EW legs."""
    d = p.dropna(subset=["ret_fwd"])[["week", "symbol", "ret_fwd"]]
    sub = exp if which is None else exp[which.fillna(False).to_numpy()]
    d = (d.merge(exp[["week", "symbol"]].assign(any_=True), on=["week", "symbol"], how="left")
          .merge(sub[["week", "symbol"]].assign(sel=True), on=["week", "symbol"], how="left"))
    sel, any_ = d["sel"].notna(), d["any_"].notna()
    # long: selected expected announcers; short: stocks not expected to announce at all
    d = d[sel | ~any_].copy()
    d["side"] = np.where(sel[d.index], 1.0, -1.0)
    n = d.groupby(["week", "side"])["symbol"].transform("size")
    d["w"] = d["side"] / n
    good = d.groupby("week")["side"].transform(lambda s: (s > 0).sum() >= 5)
    return d[good][["week", "symbol", "side", "w", "ret_fwd"]]


# --------------------------------------------------------------------------------------
# 2. post-earnings drift
# --------------------------------------------------------------------------------------

def drift_table(ev: pd.DataFrame, att: str, car: str = "car_2_61") -> pd.DataFrame:
    """Q5 - Q1 drift by attention tercile; t-stats from quarterly drift series (NW, 2 lags)."""
    from .analysis import nw_mean

    d = ev.dropna(subset=["ear_q", att, car]).copy()
    d["q"] = d["t0"].dt.to_period("Q")
    m = d.groupby(["q", att, "ear_q"])[car].mean().unstack("ear_q")
    spread = (m[5.0] - m[1.0]).unstack(att)
    spread.columns = [f"T{int(c)}" for c in spread.columns]
    spread["low-high"] = spread["T1"] - spread["T3"]
    rows = []
    for c in spread.columns:
        mu, t = nw_mean(spread[c], lags=2)
        rows.append({"attention group": c, "drift_Q5_minus_Q1_%": 100 * mu, "t": t,
                     "quarters": int(spread[c].notna().sum())})
    return pd.DataFrame(rows)


def drift_weights(p: pd.DataFrame, ev: pd.DataFrame, subset: pd.Series | None = None,
                  hold: int = HOLD_WEEKS) -> pd.DataFrame:
    """Calendar-time PEAD portfolio: long Q5, short Q1 events, held `hold` weeks from entry."""
    e = ev.dropna(subset=["ear_q"])
    if subset is not None:
        e = e[subset.reindex(e.index).fillna(False).to_numpy()]
    e = e[e["ear_q"].isin([1.0, 5.0])]
    rows = [pd.DataFrame({"week": e["entry_week"] + pd.Timedelta(weeks=h), "symbol": e["symbol"],
                          "side": np.where(e["ear_q"] == 5.0, 1.0, -1.0)}) for h in range(hold)]
    pos = pd.concat(rows, ignore_index=True)
    pos = pos.groupby(["week", "symbol"], as_index=False)["side"].sum()
    pos = pos[pos["side"] != 0]
    pos["side"] = np.sign(pos["side"])
    pos = pos.merge(p[["week", "symbol", "ret_fwd"]], on=["week", "symbol"], how="inner").dropna()
    n = pos.groupby(["week", "side"])["symbol"].transform("size")
    pos["w"] = pos["side"] / n
    good = pos.groupby("week")["side"].transform(lambda s: min((s > 0).sum(), (s < 0).sum()) >= 5)
    return pos[good][["week", "symbol", "side", "w", "ret_fwd"]]


# --------------------------------------------------------------------------------------
# run
# --------------------------------------------------------------------------------------

UNIVERSES = {"S&P 500": ["sp500"], "S&P 400+600": ["sp400", "sp600"]}
COSTS = {"spread only": 0.0, "$10m per leg": 1e7}


def _evaluate(w: pd.DataFrame, liq, index_of, mkt, periods, label: dict) -> list[dict]:
    from .analysis import factor_alpha, nw_mean
    from .liquidity import costed_long_short

    rows = []
    for cname, cap in COSTS.items():
        ls = costed_long_short(w, liq, cap, index_of=index_of)
        for per, (a, b) in periods.items():
            x = ls.loc[a:b]
            if len(x) < 30:
                continue
            gm, gt = nw_mean(x["gross"])
            nm, nt = nw_mean(x["net"])
            al = factor_alpha(x["gross"], mkt) if cname == "spread only" else {}
            rows.append({**label, "costs": cname, "period": per, "weeks": len(x),
                         "gross_ann_%": 100 * ((1 + gm) ** 52 - 1), "gross_t": gt,
                         "alpha7f_t": al.get("alpha_t", np.nan), "turnover_wk": x["turnover"].mean(),
                         "cost_bp_wk": 1e4 * x["cost"].mean(),
                         "net_ann_%": 100 * ((1 + nm) ** 52 - 1), "net_t": nt})
    return rows


def run(periods: dict) -> dict[str, pd.DataFrame]:
    from .analysis import load
    from .liquidity import LIQ

    p, mkt = load()
    ev = pd.read_parquet(EVENTS)
    liq = pd.read_parquet(LIQ)
    index_of = p.drop_duplicates("symbol", keep="last").set_index("symbol")["sp_index"].to_dict()

    acc, prem, drift, pead = [], [], [], []
    for uname, ixs in UNIVERSES.items():
        pu = p[p["sp_index"].isin(ixs)]
        eu = ev[ev["sp_index"].isin(ixs)]

        # --- announcement premium
        exp = expected_announcers(ev)   # last year's event may be in another index
        exp = exp.merge(pu[["week", "symbol"]], on=["week", "symbol"], how="inner").reset_index(drop=True)
        act = set(zip(actual_week(eu), eu["symbol"]))
        hit = np.mean([(w, s) in act for w, s in zip(exp["week"], exp["symbol"])])
        acc.append({"universe": uname, "expected announcer-weeks": len(exp),
                    "announced in expected week_%": 100 * hit})
        variants = {"all expected announcers": None,
                    "high expected Wikipedia attention (T3)": exp["wiki_t"] == 3,
                    "low expected Wikipedia attention (T1)": exp["wiki_t"] == 1,
                    "high expected volume (T3)": exp["vol_t"] == 3,
                    "low expected volume (T1)": exp["vol_t"] == 1}
        for vname, sub in variants.items():
            w = premium_weights(pu, exp, sub)
            prem += _evaluate(w, liq, index_of, mkt, periods, {"universe": uname, "strategy": vname})

        # --- drift: event-level table
        for att, aname in (("wiki_t", "Wikipedia attention"), ("vol_t", "volume")):
            for car in ("car_2_21", "car_2_61"):
                t = drift_table(eu, att, car)
                drift.append(t.assign(universe=uname, conditioned_on=aname, window=car))

        # --- drift: calendar-time strategy
        variants = {"all events": None,
                    "low Wikipedia attention (T1)": eu["wiki_t"] == 1,
                    "high Wikipedia attention (T3)": eu["wiki_t"] == 3,
                    "low volume (T1)": eu["vol_t"] == 1,
                    "high volume (T3)": eu["vol_t"] == 3}
        for vname, sub in variants.items():
            w = drift_weights(pu, eu.reset_index(drop=True),
                              None if sub is None else sub.reset_index(drop=True))
            pead += _evaluate(w, liq, index_of, mkt, periods, {"universe": uname, "strategy": vname})

    drift = pd.concat(drift, ignore_index=True)
    return {"accuracy": pd.DataFrame(acc), "premium": pd.DataFrame(prem),
            "drift_table": drift[["universe", "conditioned_on", "window", "attention group",
                                  "drift_Q5_minus_Q1_%", "t", "quarters"]],
            "drift_strategy": pd.DataFrame(pead)}
