"""Liquidity-dependent trading costs, and whether attention-predicted volume makes trading cheaper.

Question: our strategies earn positive gross returns but die on costs. Costs depend on liquidity,
and Wikipedia attention predicts next week's volume. Can a strategy use that prediction to trade
where execution will be cheap, and keep more of its gross return?

Cost model (per unit of weight traded, one way), for a trade executed during the holding week:
    cost_i = half_spread(index) + k * sigma_i * sqrt(trade_$ / ADV_i)
  * half_spread: a fixed assumption per index (HALF_SPREAD). Daily-data spread estimators were
    tried and rejected: Corwin & Schultz (2012) gives a ~50bp median for the S&P 500 (true
    effective spreads are a few bp) and rises with volatility and volume; Abdi & Ranaldo (2017)
    is zero in half of the stock-weeks and unrelated to size or dollar volume. Weekly spread
    variation in liquid stocks needs intraday quotes (TAQ), which are not free.
  * second term: square-root market impact (Almgren et al. 2005; Frazzini, Israel & Moskowitz
    2018), sigma = daily volatility, ADV = average daily dollar volume, trade_$ = |dw| x capital.
    This is the channel through which volume lowers costs.
Volatility and dollar volume are *realized* over the holding week: they measure what the trade
actually cost; they are never used to choose positions.

Strategy: weekly short-term reversal (buy last week's losers, short the winners, quintiles,
equal-weighted), on four sets of stocks each week:
  (a) all stocks;
  (b) top half by next-week volume predicted from volume alone;
  (c) top half by next-week volume predicted from volume + Wikipedia attention (+ no-news term);
  (d) top half by *realized* next-week abnormal volume (oracle: the best any forecast can do).
Forecasts are out of sample: weekly cross-sectional regressions, coefficients averaged over
earlier weeks only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import PROCESSED

LIQ = PROCESSED / "liquidity_weekly.parquet"  # symbol, week, dvol, ndays, rv + *_fwd
# Assumed one-way cost = half of the effective spread, by index (large / mid / small caps).
HALF_SPREAD = {"sp500": 0.0002, "sp400": 0.0005, "sp600": 0.0010}


# --------------------------------------------------------------------------------------
# weekly liquidity table
# --------------------------------------------------------------------------------------

def build() -> pd.DataFrame:
    """Weekly dollar volume and volatility per symbol, for the return week and the next."""
    from .panel import _complete_weeks, return_week
    from .prices import daily_returns

    px = daily_returns().sort_values(["symbol", "date"]).reset_index(drop=True)
    px["dv"] = px["close"] * px["volume"]
    px["week"] = return_week(px["date"])
    w = (px.assign(r2=px["ret"] ** 2)
           .groupby(["symbol", "week"])
           .agg(dvol=("dv", "sum"), ndays=("ret", "size"), r2=("r2", "sum"))
           .reset_index())
    w = _complete_weeks(w, "symbol", w["week"].min(), w["week"].max()).sort_values(["symbol", "week"])
    w["rv"] = np.sqrt(w["r2"])
    g = w.groupby("symbol")
    for c in ("dvol", "ndays", "rv"):
        w[f"{c}_fwd"] = g[c].shift(-1)
    w = w.dropna(subset=["dvol", "dvol_fwd"], how="all").drop(columns="r2")
    w.to_parquet(LIQ, index=False)
    return w


# --------------------------------------------------------------------------------------
# costs
# --------------------------------------------------------------------------------------

def trade_costs(dw: pd.DataFrame, liq: pd.DataFrame, capital: float, k: float = 1.0,
                half_spread: dict[str, float] | None = None) -> pd.DataFrame:
    """Cost of each trade (week, symbol, dw[, sp_index]) as a fraction of capital per leg.

    Missing liquidity (e.g. a stock that stops trading) gets the week's cross-sectional median.
    """
    half_spread = HALF_SPREAD if half_spread is None else half_spread
    d = dw.merge(liq[["symbol", "week", "dvol_fwd", "ndays_fwd", "rv_fwd"]],
                 on=["symbol", "week"], how="left")
    d["hs"] = d["sp_index"].map(half_spread) if "sp_index" in d else np.nan
    d["sig"] = d["rv_fwd"] / np.sqrt(d["ndays_fwd"])
    d["adv"] = d["dvol_fwd"] / d["ndays_fwd"]
    for c in ("hs", "sig", "adv"):
        d[c] = d[c].fillna(d.groupby("week")[c].transform("median"))
    a = d["dw"].abs()
    impact = k * d["sig"] * np.sqrt(a * capital / d["adv"]) if capital > 0 else 0.0
    d["spread_cost"] = a * d["hs"]
    d["impact_cost"] = a * impact
    d["cost"] = d["spread_cost"] + d["impact_cost"]
    return d


def costed_long_short(w: pd.DataFrame, liq: pd.DataFrame, capital: float, k: float = 1.0,
                      index_of: dict[str, str] | None = None) -> pd.DataFrame:
    """Weekly gross/net returns of a weight table (week, symbol, w, ret_fwd) under liquidity costs.

    `index_of` maps symbol -> sp_index for the spread assumption (exits included).
    """
    gross = (w["w"] * w["ret_fwd"]).groupby(w["week"]).sum()
    wide = w.pivot_table(index="week", columns="symbol", values="w", fill_value=0.0)
    delta = wide.diff()
    delta.iloc[0] = wide.iloc[0]
    dw = delta.stack().rename("dw").reset_index()
    dw = dw[dw["dw"] != 0]
    if index_of is not None:
        dw["sp_index"] = dw["symbol"].map(index_of)
    c = trade_costs(dw, liq, capital, k)
    by = c.groupby("week")[["cost", "spread_cost", "impact_cost"]].sum()
    out = pd.DataFrame({"gross": gross}).join(by).fillna(0.0)
    out["turnover"] = dw.groupby("week")["dw"].apply(lambda x: x.abs().sum()).reindex(out.index).fillna(0)
    out["net"] = out["gross"] - out["cost"]
    return out


# --------------------------------------------------------------------------------------
# out-of-sample volume forecasts
# --------------------------------------------------------------------------------------

RICH_VOLUME = ["abn_vol", "abn_vol_l1", "abn_vol_l2", "abn_vol_l3", "vol_lastday"]


def predict_volume(p: pd.DataFrame, xs: list[str], y: str = "abn_vol_fwd",
                   min_weeks: int = 52, lag: int = 2) -> pd.Series:
    """Out-of-sample forecast of next week's abnormal volume.

    Each week: cross-sectional OLS of y on xs. The forecast for week t uses the mean coefficients
    of weeks up to t - lag (week t-1's outcome is only known at t's close, so lag=2 is safe).
    """
    d = p.dropna(subset=xs + [y])
    coefs = {}
    for wk, g in d.groupby("week"):
        if len(g) < 30:
            continue
        X = np.column_stack([np.ones(len(g))] + [g[x].values for x in xs])
        coefs[wk], *_ = np.linalg.lstsq(X, g[y].values, rcond=None)
    B = pd.DataFrame.from_dict(coefs, orient="index", columns=["const"] + xs).sort_index()
    Bhat = B.expanding(min_periods=min_weeks).mean().shift(lag)
    b = Bhat.reindex(p["week"]).set_axis(p.index)
    pred = b["const"] + sum(b[x] * p[x] for x in xs)
    return pred


def add_forecasts(p: pd.DataFrame) -> pd.DataFrame:
    p = p.copy()
    p["wiki_nonews"] = p["abn_wiki"] * (p["n_8k"] == 0)
    p["pred_vol_only"] = predict_volume(p, ["abn_vol"])
    p["pred_vol_wiki"] = predict_volume(p, ["abn_vol", "abn_wiki", "wiki_nonews"])
    if all(c in p for c in RICH_VOLUME):  # stronger volume baseline (forecast-quality table only)
        p["pred_rich_vol"] = predict_volume(p, RICH_VOLUME)
        p["pred_rich_vol_wiki"] = predict_volume(p, RICH_VOLUME + ["abn_wiki", "wiki_nonews"])
    return p


def forecast_quality(p: pd.DataFrame) -> pd.DataFrame:
    """Out-of-sample R2 (pooled, within-week demeaned) of each forecast for abn_vol_fwd.
    All forecasts are scored on the same observations."""
    fc = [c for c in ("pred_vol_only", "pred_vol_wiki", "pred_rich_vol", "pred_rich_vol_wiki") if c in p]
    d = p.dropna(subset=fc + ["abn_vol_fwd"])
    y = d["abn_vol_fwd"] - d.groupby("week")["abn_vol_fwd"].transform("mean")
    rows = []
    for c in fc:
        f = d[c] - d.groupby("week")[c].transform("mean")
        rows.append({"forecast": c, "oos_R2_xs_%": 100 * (1 - ((y - f) ** 2).sum() / (y ** 2).sum()),
                     "corr": float(np.corrcoef(y, f)[0, 1]), "obs": len(d)})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------------------
# strategy comparison
# --------------------------------------------------------------------------------------

FILTERS = {
    "(a) all stocks": None,
    "(b) high predicted volume, volume-only model": "pred_vol_only",
    "(c) high predicted volume, volume + Wikipedia model": "pred_vol_wiki",
    "(d) oracle: high realized next-week volume": "abn_vol_fwd",
}
CAPITAL = {"spread only": 0.0, "$10m per leg": 1e7, "$100m per leg": 1e8, "$1bn per leg": 1e9}


def reversal_weights(d: pd.DataFrame, n_groups: int = 5) -> pd.DataFrame:
    from .analysis import sort_weights
    d = d.assign(loser=-d["ret"])  # top group = biggest losers -> long
    return sort_weights(d, "loser", n_groups, "ew")


def run_cost_test(p: pd.DataFrame, liq: pd.DataFrame, periods: dict) -> pd.DataFrame:
    from .analysis import nw_mean

    # Common sample: every forecast available, so variants differ only in the filter.
    base = p.dropna(subset=["ret", "ret_fwd", "pred_vol_only", "pred_vol_wiki", "abn_vol_fwd"])
    index_of = p.drop_duplicates("symbol", keep="last").set_index("symbol")["sp_index"].to_dict()
    rows = []
    for fname, col in FILTERS.items():
        d = base
        if col:
            d = base[base[col] >= base.groupby("week")[col].transform("median")]
        w = reversal_weights(d)
        for cname, cap in CAPITAL.items():
            ls = costed_long_short(w, liq, cap, index_of=index_of)
            for per, (a, b) in periods.items():
                x = ls.loc[a:b]
                if len(x) < 30:
                    continue
                gm, gt = nw_mean(x["gross"])
                nm, nt = nw_mean(x["net"])
                rows.append({"strategy": fname, "costs": cname, "period": per, "weeks": len(x),
                             "gross_ann_%": 100 * ((1 + gm) ** 52 - 1), "gross_t": gt,
                             "cost_bp_wk": 1e4 * x["cost"].mean(),
                             "spread_bp_wk": 1e4 * x["spread_cost"].mean(),
                             "impact_bp_wk": 1e4 * x["impact_cost"].mean(),
                             "turnover_wk": x["turnover"].mean(),
                             "net_ann_%": 100 * ((1 + nm) ** 52 - 1), "net_t": nt})
    return pd.DataFrame(rows)


def filter_difference(p: pd.DataFrame, liq: pd.DataFrame, periods: dict) -> pd.DataFrame:
    """(c) minus (b): does adding Wikipedia to the volume forecast change what is traded and what
    it costs? Both filters keep the same number of stocks, so the comparison is like for like."""
    from .analysis import nw_mean

    base = p.dropna(subset=["ret", "ret_fwd", "pred_vol_only", "pred_vol_wiki", "abn_vol_fwd"])
    index_of = p.drop_duplicates("symbol", keep="last").set_index("symbol")["sp_index"].to_dict()
    sel = {k: base[c] >= base.groupby("week")[c].transform("median")
           for k, c in (("b", "pred_vol_only"), ("c", "pred_vol_wiki"))}
    overlap = 100 * (sel["b"] & sel["c"]).sum() / sel["b"].sum()
    rows = []
    for cname, cap in CAPITAL.items():
        ls = {k: costed_long_short(reversal_weights(base[s]), liq, cap, index_of=index_of)
              for k, s in sel.items()}
        for per, (a, b) in periods.items():
            d = (ls["c"]["net"] - ls["b"]["net"]).loc[a:b]
            if len(d) < 30:
                continue
            m, t = nw_mean(d)
            rows.append({"costs": cname, "period": per, "same_stocks_%": overlap,
                         "c_minus_b_net_bp_wk": 1e4 * m, "t": t,
                         "c_minus_b_cost_bp_wk": 1e4 * (ls["c"]["cost"] - ls["b"]["cost"]).loc[a:b].mean()})
    return pd.DataFrame(rows)


def cost_report(p: pd.DataFrame, liq: pd.DataFrame, periods: dict,
                universes: dict[str, list[str]]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    fq, res, diff = [], [], []
    for name, ixs in universes.items():
        s = add_forecasts(p[p["sp_index"].isin(ixs)])
        fq.append(forecast_quality(s).assign(universe=name))
        res.append(run_cost_test(s, liq, periods).assign(universe=name))
        diff.append(filter_difference(s, liq, periods).assign(universe=name))
    first = lambda d: d[["universe"] + [c for c in d.columns if c != "universe"]]
    return tuple(first(pd.concat(x, ignore_index=True)) for x in (fq, res, diff))
