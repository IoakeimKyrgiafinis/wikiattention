"""First tests on the weekly panel.

1. Portfolio sorts (Pyun 2024 style): each Friday sort stocks on an attention measure, go long the
   top group and short the bottom group, hold one week. Equal- and value-weighted, gross and net of
   costs, with factor alphas (FF5 + momentum + short-term reversal, Newey-West errors).
2. Fama-MacBeth horse race: weekly cross-sectional regressions of next-week outcomes on the
   attention measures and controls; time-series mean of coefficients with Newey-West t-stats.
3. Moat et al. (2013) market timing: per article, short SPY next week if views rose vs the previous
   3-week average, else long; compared with random strategies.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm

from .panel import MARKET, PANEL

NW_LAGS = 4
FACTOR_COLS = ["MKT_RF", "SMB", "HML", "RMW", "CMA", "MOM", "STREV"]
PERIODS = {
    "full": ("2015-07-01", "2026-12-31"),
    "pyun (2016-10..2023-12)": ("2016-10-01", "2023-12-31"),
    "holdout (2024..2026)": ("2024-01-01", "2026-12-31"),
}


# --------------------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------------------

def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    p = pd.read_parquet(PANEL)
    p = p.sort_values(["page", "week"])
    # Pyun's signal: raw week-over-week change in views (not normalised).
    prev = p.groupby("page")["views"].shift(1)
    gap = p.groupby("page")["week"].diff() != pd.Timedelta(weeks=1)
    p["dviews"] = (p["views"] - prev).where(~gap)
    return p.sort_values(["week", "symbol"]).reset_index(drop=True), pd.read_parquet(MARKET)


def nw_mean(x: pd.Series, lags: int = NW_LAGS) -> tuple[float, float]:
    """Mean and Newey-West t-stat of a series."""
    x = x.dropna()
    if len(x) < 10:
        return np.nan, np.nan
    res = sm.OLS(x.values, np.ones(len(x))).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    return float(res.params[0]), float(res.tvalues[0])


def winsorize_xs(df: pd.DataFrame, cols: list[str], by: str = "week", q: float = 0.01) -> pd.DataFrame:
    df = df.copy()
    g = df.groupby(by)[cols]
    lo = g.quantile(q).reindex(df[by]).set_axis(df.index)
    hi = g.quantile(1 - q).reindex(df[by]).set_axis(df.index)
    df[cols] = df[cols].clip(lo, hi, axis=1)
    return df


def zscore_xs(df: pd.DataFrame, cols: list[str], by: str = "week") -> pd.DataFrame:
    df = df.copy()
    for c in cols:
        g = df.groupby(by)[c]
        df[c] = (df[c] - g.transform("mean")) / g.transform("std")
    return df


# --------------------------------------------------------------------------------------
# 1. portfolio sorts
# --------------------------------------------------------------------------------------

def sort_weights(p: pd.DataFrame, signal: str, n_groups: int = 3, weighting: str = "ew") -> pd.DataFrame:
    """Long-short weights per (week, symbol): +top group, -bottom group; each leg sums to 1."""
    d = p.dropna(subset=[signal, "ret_fwd"]).copy()
    if weighting == "vw":
        d = d.dropna(subset=["mcap"])
    pct = d.groupby("week")[signal].rank(method="first", pct=True)
    d["grp"] = np.minimum((pct * n_groups).apply(np.ceil).astype(int) - 1, n_groups - 1)
    d = d[d["grp"].isin([0, n_groups - 1])]
    d["side"] = np.where(d["grp"] == n_groups - 1, 1.0, -1.0)
    base = d["mcap"] if weighting == "vw" else pd.Series(1.0, index=d.index)
    d["w"] = d["side"] * base / base.groupby([d["week"], d["side"]]).transform("sum")
    return d[["week", "symbol", "side", "w", "ret_fwd"]]


def long_short_returns(w: pd.DataFrame, cost_bps: float = 10.0) -> pd.DataFrame:
    """Weekly gross/net long-short returns, long-leg return and one-way turnover."""
    gross = (w["w"] * w["ret_fwd"]).groupby(w["week"]).sum()
    long_leg = (w.loc[w.side > 0, "w"] * w.loc[w.side > 0, "ret_fwd"]).groupby(w.loc[w.side > 0, "week"]).sum()
    wide = w.pivot_table(index="week", columns="symbol", values="w", fill_value=0.0)
    turnover = wide.diff().abs().sum(axis=1)  # traded weight per week, both legs (2.0 = full rebalance of one leg)
    turnover.iloc[0] = wide.iloc[0].abs().sum()
    out = pd.DataFrame({"gross": gross, "long": long_leg, "turnover": turnover})
    out["net"] = out["gross"] - out["turnover"] * cost_bps / 1e4
    return out


def perf(r: pd.Series) -> dict:
    r = r.dropna()
    m, t = nw_mean(r)
    cum = np.exp(np.log1p(r).cumsum())
    dd = (cum / cum.cummax() - 1).min()
    return {"weeks": len(r), "mean_wk_%": 100 * m, "t": t, "ann_ret_%": 100 * ((1 + m) ** 52 - 1),
            "ann_vol_%": 100 * r.std() * np.sqrt(52), "sharpe": m / r.std() * np.sqrt(52),
            "max_dd_%": 100 * dd}


def factor_alpha(r: pd.Series, mkt: pd.DataFrame, factors: list[str] = FACTOR_COLS) -> dict:
    """Weekly alpha (in %) of a zero-cost long-short return on factor returns, NW errors."""
    d = pd.concat([r.rename("y"), mkt.set_index("week")[factors]], axis=1, join="inner").dropna()
    if len(d) < 30:
        return {"alpha_wk_%": np.nan, "alpha_t": np.nan}
    res = sm.OLS(d["y"], sm.add_constant(d[factors])).fit(cov_type="HAC", cov_kwds={"maxlags": NW_LAGS})
    out = {"alpha_wk_%": 100 * res.params["const"], "alpha_t": res.tvalues["const"], "n": len(d)}
    out.update({f"b_{f}": res.params[f] for f in factors})
    out.update({f"t_{f}": res.tvalues[f] for f in factors})
    return out


def run_sorts(p: pd.DataFrame, mkt: pd.DataFrame) -> pd.DataFrame:
    specs = [
        ("dviews (Pyun raw change)", "dviews", 3, "vw"),
        ("dviews (Pyun raw change)", "dviews", 3, "ew"),
        ("abn_wiki", "abn_wiki", 3, "vw"),
        ("abn_wiki", "abn_wiki", 3, "ew"),
        ("abn_wiki", "abn_wiki", 5, "ew"),
        ("abn_vol", "abn_vol", 3, "vw"),
        ("abn_vol", "abn_vol", 3, "ew"),
        ("abn_vol", "abn_vol", 5, "ew"),
        ("abn_google", "abn_google", 3, "vw"),
        ("abn_google", "abn_google", 3, "ew"),
        ("abn_google", "abn_google", 5, "ew"),
    ]
    if p["abn_google"].notna().sum() == 0:
        specs = [s for s in specs if s[1] != "abn_google"]
    rows = []
    for name, sig, k, wt in specs:
        ls = long_short_returns(sort_weights(p, sig, k, wt))
        for per, (a, b) in PERIODS.items():
            x = ls.loc[a:b]
            if len(x) < 30:
                continue
            g, n = perf(x["gross"]), perf(x["net"])
            al = factor_alpha(x["gross"], mkt)
            # Pyun's H-M-S&P: long top group minus SPY.
            hms = (x["long"] - mkt.set_index("week")["spy_ret_fwd"]).dropna()
            rows.append({
                "signal": name, "groups": k, "weight": wt, "period": per, "weeks": g["weeks"],
                "LS_mean_wk_%": g["mean_wk_%"], "LS_t": g["t"], "LS_ann_%": g["ann_ret_%"],
                "LS_sharpe": g["sharpe"], "LS_maxdd_%": g["max_dd_%"],
                "turnover_wk": x["turnover"].mean(), "net10bp_ann_%": n["ann_ret_%"],
                "net10bp_t": n["t"], "alpha7f_wk_%": al["alpha_wk_%"], "alpha7f_t": al["alpha_t"],
                "b_STREV": al.get("b_STREV"), "t_STREV": al.get("t_STREV"),
                "HmSPY_ann_%": perf(hms)["ann_ret_%"], "HmSPY_t": perf(hms)["t"],
            })
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------------------
# 2. Fama-MacBeth
# --------------------------------------------------------------------------------------

CONTROLS = ["ret", "mom", "rv_past4", "log_mcap"]


def fama_macbeth(p: pd.DataFrame, y: str, xs: list[str], min_obs: int = 100,
                 interactions: list[tuple[str, str]] | None = None) -> pd.DataFrame:
    """Weekly cross-sectional OLS of y on standardized xs; NW t-stats of mean coefficients.

    Regressors are winsorized (1/99%) and z-scored within each week, so coefficients are the effect
    of a one-cross-sectional-standard-deviation change. y is winsorized (1/99%) per week.
    `interactions` adds products of the z-scored regressors, named "a x b": its coefficient is how
    much the slope on `a` changes per one-SD increase in `b`.
    """
    d = p.dropna(subset=[y] + xs)
    d = winsorize_xs(d, xs + [y])
    d = zscore_xs(d, xs)
    for a, b in interactions or []:
        name = f"{a} x {b}"
        d[name] = d[a] * d[b]
        xs = xs + [name]
    coefs, r2 = [], []
    for wk, g in d.groupby("week"):
        if len(g) < min_obs:
            continue
        X = np.column_stack([np.ones(len(g))] + [g[x].values for x in xs])
        b, *_ = np.linalg.lstsq(X, g[y].values, rcond=None)
        resid = g[y].values - X @ b
        r2.append(1 - resid.var() / g[y].values.var())
        coefs.append(pd.Series(b, index=["const"] + xs, name=wk))
    C = pd.DataFrame(coefs)
    out = pd.DataFrame([{"var": c, "coef": nw_mean(C[c])[0], "t": nw_mean(C[c])[1]} for c in C.columns])
    out["weeks"] = len(C)
    out["avg_R2"] = float(np.mean(r2))
    return out


def run_fama_macbeth(p: pd.DataFrame) -> pd.DataFrame:
    p = p.copy()
    p["log_rv_fwd"] = np.log(p["rv_fwd"].where(p["rv_fwd"] > 0))
    p["log_rv"] = np.log(p["rv"].where(p["rv"] > 0))
    has_google = p["abn_google"].notna().any()
    three = ["abn_wiki", "abn_vol", "abn_google"] if has_google else ["abn_wiki", "abn_vol"]
    # Common sample: stock-weeks where every attention measure exists, so the horse race compares
    # measures on identical observations. "excl. ambiguous" drops word-like/short tickers.
    common = p.dropna(subset=three)
    samples = {"common": common}
    if has_google:
        samples["common excl. ambiguous"] = common[~common["google_ambiguous"].astype(bool)]
    specs = {
        "ret_fwd": [["abn_wiki"], ["abn_vol"]] + ([["abn_google"]] if has_google else [])
                   + [three, three + CONTROLS],
        "abn_vol_fwd": [three, three + CONTROLS],
        "log_rv_fwd": [three, three + ["log_rv"] + CONTROLS],
    }
    rows = []
    for sname, s in samples.items():
        for y, xsets in specs.items():
            for xs in xsets:
                for per, (a, b) in PERIODS.items():
                    sub = s[(s["week"] >= a) & (s["week"] <= b)]
                    res = fama_macbeth(sub, y, xs)
                    for r in res.itertuples(index=False):
                        if r.var in ("abn_wiki", "abn_vol", "abn_google", "ret"):
                            rows.append({"sample": sname, "y": y, "spec": " + ".join(xs), "period": per,
                                         "var": r.var, "coef": r.coef, "t": r.t, "weeks": r.weeks,
                                         "avg_R2": r.avg_R2})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------------------
# 2b. Does attention change how reversal and momentum work? (interactions)
# --------------------------------------------------------------------------------------

def run_interactions(p: pd.DataFrame) -> pd.DataFrame:
    """Fama-MacBeth with signal x attention interactions.

    ret_fwd ~ ret + mom + attention + (ret x attention) + (mom x attention) + controls.
    A negative `ret` slope is short-term reversal; a positive `ret x abn_wiki` means reversal is
    weaker for stocks with an attention spike (moves on news continue, moves without news revert).
    Volume is run the same way as a comparison attention measure.
    """
    controls = ["rv_past4", "log_mcap"]
    specs = {
        "wiki": (["ret", "mom", "abn_wiki", "abn_vol"] + controls,
                 [("ret", "abn_wiki"), ("mom", "abn_wiki")]),
        "volume": (["ret", "mom", "abn_wiki", "abn_vol"] + controls,
                   [("ret", "abn_vol"), ("mom", "abn_vol")]),
        "both": (["ret", "mom", "abn_wiki", "abn_vol"] + controls,
                 [("ret", "abn_wiki"), ("mom", "abn_wiki"), ("ret", "abn_vol"), ("mom", "abn_vol")]),
    }
    show = {"ret", "mom", "abn_wiki", "abn_vol", "ret x abn_wiki", "mom x abn_wiki",
            "ret x abn_vol", "mom x abn_vol"}
    rows = []
    for name, (xs, inter) in specs.items():
        for per, (a, b) in PERIODS.items():
            sub = p[(p["week"] >= a) & (p["week"] <= b)]
            res = fama_macbeth(sub, "ret_fwd", xs, interactions=inter)
            for r in res.itertuples(index=False):
                if r.var in show:
                    rows.append({"spec": name, "period": per, "var": r.var, "coef_bp": 1e4 * r.coef,
                                 "t": r.t, "weeks": r.weeks})
    return pd.DataFrame(rows)


def double_sort(p: pd.DataFrame, base: str, cond: str, n_base: int = 5, n_cond: int = 3,
                direction: int = -1) -> pd.DataFrame:
    """Weekly returns of a `base` long-short strategy within each tercile of `cond`.

    Independent sorts each week: `base` into n_base groups, `cond` into n_cond groups.
    direction=-1 buys the lowest `base` group and shorts the highest (reversal on past return);
    +1 buys the highest (momentum). Equal-weighted, gross. Returns one column per `cond` group
    plus 'high-low' (strategy in high-attention stocks minus in low-attention stocks).
    """
    d = p.dropna(subset=[base, cond, "ret_fwd"]).copy()
    for c, n in ((base, n_base), (cond, n_cond)):
        pct = d.groupby("week")[c].rank(method="first", pct=True)
        d[f"{c}_g"] = np.minimum(np.ceil(pct * n).astype(int) - 1, n - 1)
    m = d.groupby(["week", f"{cond}_g", f"{base}_g"])["ret_fwd"].mean().unstack(f"{base}_g")
    ls = direction * (m[n_base - 1] - m[0])
    out = ls.unstack(f"{cond}_g")
    out.columns = [f"{cond} T{int(c) + 1}" for c in out.columns]
    out["high-low"] = out.iloc[:, -1] - out.iloc[:, 0]
    return out


def run_double_sorts(p: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for base, label, direction in (("ret", "reversal (buy last week's losers)", -1),
                                   ("mom", "momentum (buy 12-1m winners)", 1)):
        for cond in ("abn_wiki", "abn_vol"):
            ds = double_sort(p, base, cond, direction=direction)
            for per, (a, b) in PERIODS.items():
                x = ds.loc[a:b]
                for col in x.columns:
                    m, t = nw_mean(x[col])
                    rows.append({"strategy": label, "conditioned on": cond, "period": per,
                                 "attention group": col, "ann_%": 100 * ((1 + m) ** 52 - 1),
                                 "mean_wk_bp": 1e4 * m, "t": t})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------------------
# 2d. News vs no-news attention (SEC 8-K filings)
# --------------------------------------------------------------------------------------

def news_overlap(p: pd.DataFrame) -> pd.DataFrame:
    """How often an attention spike comes with an 8-K filing, by abn_wiki / abn_vol decile."""
    d = p.dropna(subset=["n_8k"]).copy()
    d["news"] = d["n_8k"] > 0
    d["earn"] = d["earn_8k"] > 0
    rows = []
    for m in ("abn_wiki", "abn_vol"):
        x = d.dropna(subset=[m]).copy()
        x["dec"] = np.minimum(np.ceil(x.groupby("week")[m].rank(pct=True) * 10), 10).astype(int)
        g = x.groupby("dec")[["news", "earn"]].mean()
        for dec, r in g.iterrows():
            rows.append({"measure": m, "decile": dec, "share_with_8K_%": 100 * r["news"],
                         "share_with_earnings_8K_%": 100 * r["earn"]})
    return pd.DataFrame(rows)


def run_news(p: pd.DataFrame, min_obs: int = 30) -> pd.DataFrame:
    """Fama-MacBeth within news weeks (any 8-K in the window) and no-news weeks.

    Theory (e.g. Chan 2003; Da, Engelberg & Gao 2011): attention without news reflects noise
    trading. Price pressure then reverses (negative abn_wiki slope, stronger reversal). Attention
    with news reflects information, so prices continue (weaker reversal, `ret x abn_wiki` > 0).
    """
    d = p.dropna(subset=["n_8k"])
    samples = {"news week (8-K filed)": d[d["n_8k"] > 0],
               "earnings week (8-K item 2.02)": d[d["earn_8k"] > 0],
               "no-news week": d[d["n_8k"] == 0]}
    xs = ["ret", "mom", "abn_wiki", "abn_vol", "rv_past4", "log_mcap"]
    show = {"ret", "abn_wiki", "abn_vol", "ret x abn_wiki"}
    rows = []
    for sname, s in samples.items():
        for y, inter in (("ret_fwd", [("ret", "abn_wiki")]), ("abn_vol_fwd", None)):
            for per, (a, b) in PERIODS.items():
                sub = s[(s["week"] >= a) & (s["week"] <= b)]
                if sub["week"].nunique() < 30:
                    continue
                res = fama_macbeth(sub, y, xs, min_obs=min_obs, interactions=inter)
                if res.empty or "coef" not in res:
                    continue
                for r in res.itertuples(index=False):
                    if r.var in show:
                        scale = 1e4 if y == "ret_fwd" else 1.0
                        rows.append({"sample": sname, "y": y, "period": per, "var": r.var,
                                     "coef": scale * r.coef, "t": r.t, "weeks": r.weeks})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------------------
# 3. Moat et al. (2013) market timing
# --------------------------------------------------------------------------------------

def moat_signal(views: pd.Series, dt: int = 3) -> pd.Series:
    """+1 if views rose vs the mean of the previous dt weeks (Moat: then *sell*), else -1 (buy)."""
    base = views.shift(1).rolling(dt, min_periods=dt).mean()
    return np.sign(views - base).where(base.notna())


def run_moat(p: pd.DataFrame, mkt: pd.DataFrame, dt: int = 3, n_random: int = 10_000,
             seed: int = 0) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Per-article strategies on SPY (short after an increase, long otherwise), plus the aggregate.

    Cumulative log return R per strategy, expressed (as in Moat et al.) in standard deviations of
    the cumulative returns of random 50/50 long/short strategies over the same weeks.
    """
    spy = mkt.set_index("week")["spy_ret_fwd"].dropna()
    lr = np.log1p(spy)
    rng = np.random.default_rng(seed)

    out = []
    for per, (a, b) in PERIODS.items():
        weeks = lr.loc[a:b].index
        lrp = lr.loc[weeks]
        rand = (rng.choice([-1.0, 1.0], size=(n_random, len(weeks))) * lrp.values).sum(axis=1)
        mu, sd = rand.mean(), rand.std()

        # per-article strategies
        v = p.pivot_table(index="week", columns="page", values="views").reindex(weeks.union(p["week"].unique()))
        sig = v.apply(lambda s: moat_signal(s, dt)).loc[weeks]
        pos = -sig  # increase -> short
        R = (pos.mul(lrp, axis=0)).sum(min_count=26)
        R = R.dropna()
        z = (R - mu) / sd

        # aggregate: total views of all S&P 500 articles that week (members only)
        tot = p.groupby("week")["views"].sum()
        # Wikipedia-wide traffic trends: use log total, sign of change vs previous dt weeks is local.
        agg_pos = -moat_signal(np.log(tot), dt).reindex(weeks)
        agg_R = float((agg_pos * lrp).sum())
        agg_hits = agg_pos * lrp
        out.append({
            "period": per, "weeks": len(weeks), "articles": len(R),
            "per_article_mean_z": z.mean(), "per_article_median_z": z.median(),
            "share_z_pos": (z > 0).mean(),
            # Wilcoxon-style rank test vs random distribution is in the report; here a simple
            # binomial-type check: t-stat of z across articles (they are strongly correlated!)
            "aggregate_R": agg_R, "aggregate_z": (agg_R - mu) / sd,
            "aggregate_ann_%": 100 * (np.exp(agg_hits.mean() * 52) - 1),
            "aggregate_t": nw_mean(agg_hits)[1],
            "spy_buyhold_ann_%": 100 * (np.exp(lrp.mean() * 52) - 1),
        })
        if per == "full":
            zfull = z
    return pd.DataFrame(out), zfull.rename("z").reset_index()


# --------------------------------------------------------------------------------------
# report
# --------------------------------------------------------------------------------------

UNIVERSES = {
    "S&P 500": ["sp500"],
    "S&P 400": ["sp400"],
    "S&P 600": ["sp600"],
    "S&P 400+600": ["sp400", "sp600"],
}


def by_universe(p: pd.DataFrame, fn, *args, **kw) -> pd.DataFrame:
    """Run `fn(panel, ...)` separately on each universe; stack results with a `universe` column."""
    out = []
    for name, ixs in UNIVERSES.items():
        sub = p[p["sp_index"].isin(ixs)]
        if sub["week"].nunique() < 30:
            continue
        r = fn(sub, *args, **kw)
        out.append(r.assign(universe=name)[["universe"] + list(r.columns)])
    return pd.concat(out, ignore_index=True)


def coverage_table(p: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name, ixs in UNIVERSES.items():
        s = p[p["sp_index"].isin(ixs)]
        if s.empty:
            continue
        per_wk = s.groupby("week").agg(stocks=("symbol", "size"), wiki=("abn_wiki", "count"),
                                       views=("views", "median"))
        rows.append({"universe": name, "first week": s["week"].min().date(), "stock-weeks": len(s),
                     "stocks/week": per_wk["stocks"].median(), "with abn_wiki/week": per_wk["wiki"].median(),
                     "median weekly views": s["views"].median(),
                     "median mcap $bn": s["mcap"].median() / 1e9})
    return pd.DataFrame(rows)


def report(path) -> dict[str, pd.DataFrame]:
    p, mkt = load()
    if "sp_index" not in p:
        p["sp_index"] = "sp500"
    cov = coverage_table(p)
    sorts = by_universe(p, run_sorts, mkt)
    fm = by_universe(p, run_fama_macbeth)
    inter = by_universe(p, run_interactions)
    dsorts = by_universe(p, run_double_sorts)
    moat, _ = run_moat(p[p["sp_index"] == "sp500"], mkt)
    has_news = "n_8k" in p and p["n_8k"].notna().any()
    if has_news:
        overlap = by_universe(p, news_overlap)
        news = by_universe(p, run_news)
    from . import liquidity
    has_cost = has_news and liquidity.LIQ.exists()
    if has_cost:
        fq, ctest, cdiff = liquidity.cost_report(
            p, pd.read_parquet(liquidity.LIQ), PERIODS,
            {"S&P 500": ["sp500"], "S&P 400+600": ["sp400", "sp600"]})

    from . import earnings
    has_earn = has_cost and earnings.EVENTS.exists()
    if has_earn:
        er = earnings.run(PERIODS)
        prem, dt, ds = er["premium"], er["drift_table"], er["drift_strategy"]

    def md(df: pd.DataFrame, cols: list[str]) -> str:
        return df[cols].to_markdown(index=False, floatfmt=".3f")

    fac_end = mkt.dropna(subset=["MKT_RF"])["week"].max().date()
    has_google = p["abn_google"].notna().any()
    measures = ["abn_wiki", "abn_vol"] + (["abn_google"] if has_google else [])
    n_common = len(p.dropna(subset=measures))
    timing = "Trade at Friday close. Wikipedia views and volume: Fri..Thu before."
    if has_google:
        timing += " Google: the Sun..Sat week ending the Saturday before (one week staler)."
    else:
        timing += " Google Trends not included (data access dropped; see README)."
    lines = [
        f"# Results {path.stem.split('_')[-1]}: attention and next-week outcomes, S&P 500 / 400 / 600",
        "",
        f"Panel: {p['week'].min().date()} .. {p['week'].max().date()}, {len(p):,} stock-weeks "
        f"({n_common:,} with all attention measures: {', '.join(measures)}). Factor alphas end "
        f"{fac_end} (Ken French data lag). Newey-West t-stats with {NW_LAGS} lags.",
        timing,
        "Every test is run separately per universe; signals are ranked / z-scored within the "
        "universe each week. S&P 400/600 membership comes from monthly Wikipedia list-page "
        "revisions (one-month precision); the S&P 600 list page starts in 2018-08.",
        "",
        "## 0. Coverage",
        "",
        md(cov, list(cov.columns)),
        "",
        "## 1. Long-short portfolio sorts (top minus bottom group)",
        "",
        "`net10bp` charges 10 bp per unit of weight traded (one-way). `alpha7f`: FF5 + momentum + "
        "short-term reversal. `HmSPY`: long top group minus SPY (Pyun's H-M-S&P).",
        "",
        md(sorts, ["universe", "signal", "groups", "weight", "period", "weeks", "LS_ann_%", "LS_t", "LS_sharpe",
                   "LS_maxdd_%", "turnover_wk", "net10bp_ann_%", "alpha7f_wk_%", "alpha7f_t",
                   "t_STREV", "HmSPY_ann_%", "HmSPY_t"]),
        "",
        "## 2. Fama-MacBeth: next-week outcomes on standardized attention",
        "",
        "Coefficients are per one cross-sectional SD of the regressor (weekly z-scores, winsorized "
        "1/99%). `ret_fwd` in decimal weekly return; `abn_vol_fwd` and `log_rv_fwd` in log points. "
        "Controls: past-week return, momentum, 4-week volatility, log size.",
        "",
        md(fm.assign(**{"coef (ret_fwd in bp/wk)": np.where(fm["y"] == "ret_fwd", fm["coef"] * 1e4, fm["coef"])}),
           ["universe", "sample", "y", "spec", "period", "var", "coef (ret_fwd in bp/wk)", "t", "weeks", "avg_R2"]),
        "",
        "## 2b. Does attention change reversal and momentum? Fama-MacBeth with interactions",
        "",
        "`ret_fwd ~ ret + mom + abn_wiki + abn_vol + rv_past4 + log_mcap + interactions`, all "
        "z-scored weekly; coefficients in bp of next-week return per SD. A negative `ret` slope is "
        "short-term reversal; a positive `ret x abn_wiki` means reversal is weaker after an "
        "attention spike (price moves on news continue, moves without news revert).",
        "",
        inter.to_markdown(index=False, floatfmt=".2f"),
        "",
        "## 2c. Double sorts: strategy return within attention terciles",
        "",
        "Each week, independent sorts on the base signal (quintiles) and attention (terciles); "
        "equal-weighted long-short within each attention tercile, gross of costs. T1 = lowest "
        "attention. `high-low` = strategy return in T3 minus T1.",
        "",
        dsorts.to_markdown(index=False, floatfmt=".2f"),
        "",
        *([
            "## 2d. News vs no-news attention (SEC 8-K filings)",
            "",
            "A stock-week is a *news week* if the company filed an 8-K in the same Fri..Thu window "
            "as the attention measures (earnings week: item 2.02). First: how often attention "
            "spikes come with news (by weekly decile, 10 = largest spike).",
            "",
            overlap.pivot_table(index=["universe", "decile"], columns="measure",
                                values="share_with_8K_%").reset_index()
                   .to_markdown(index=False, floatfmt=".1f"),
            "",
            "Fama-MacBeth within each sample (same specification as 2b; `ret_fwd` coefficients in "
            "bp per SD, `abn_vol_fwd` in log points). Noise-trading theory predicts a negative "
            "`abn_wiki` slope and strong reversal in no-news weeks, and continuation "
            "(`ret x abn_wiki` > 0) in news weeks.",
            "",
            news.to_markdown(index=False, floatfmt=".2f"),
            "",
        ] if has_news else []),
        "## 3. Moat et al. (2013) market timing on SPY (S&P 500 articles)",
        "",
        "Short SPY next week if views rose vs the previous 3-week mean, else long. `z` = cumulative "
        "log return in SDs of 10,000 random strategies. Per-article strategies are highly "
        "correlated (same SPY return each week), so their mean z is descriptive only.",
        "",
        md(moat, list(moat.columns)),
        "",
        *([
            "## 4. Can attention-predicted volume make trading cheaper?",
            "",
            "Weekly short-term reversal (buy last week's losers, short the winners; quintiles, "
            "equal-weighted) with liquidity-dependent costs: half-spread by index (2 / 5 / 10 bp "
            "for S&P 500 / 400 / 600) plus square-root market impact k*sigma*sqrt(trade/ADV), k=1, "
            "using realized next-week volatility and dollar volume. Daily-data spread estimators "
            "(Corwin-Schultz, Abdi-Ranaldo) were rejected: on these stocks they track volatility, "
            "not spreads. Filters keep the top half of stocks each week by (b) next-week abnormal "
            "volume forecast from volume alone, (c) from volume + Wikipedia (+ no-news term), "
            "(d) realized next-week volume (oracle). Forecasts are out of sample (expanding "
            "weekly regressions, 2-week lag).",
            "",
            "Out-of-sample forecast quality for next-week abnormal volume (within-week R2):",
            "",
            md(fq, list(fq.columns)),
            "",
            "Strategy results (full sample; all periods in `cost_test_v5.csv`):",
            "",
            md(ctest[ctest["period"] == "full"],
               ["universe", "strategy", "costs", "gross_ann_%", "gross_t", "cost_bp_wk",
                "impact_bp_wk", "turnover_wk", "net_ann_%", "net_t"]),
            "",
            "Like-for-like test, (c) minus (b): same number of stocks, so any difference comes from "
            "what Wikipedia adds to the volume forecast.",
            "",
            md(cdiff, list(cdiff.columns)),
            "",
        ] if has_cost else []),
        *([
            "## 5. Earnings announcements: announcement premium and post-earnings drift",
            "",
            "Events: 8-K item 2.02 filings (one per company-quarter), reaction day t0 = first "
            "trading day on/after public release (after 16:00 ET = next day). Surprise = market-"
            "adjusted return on days [-1,+1] (EAR). Attention at the announcement: abnormal "
            "Wikipedia views on days [-1,0] and abnormal volume on days [-1,0], each vs days "
            "[-60/-70,-11]. Quintile/tercile breakpoints from the previous calendar quarter. "
            "Costs as in section 4.",
            "",
            "**5a. Announcement premium.** Expected day = last year's event + 364 days. Each "
            "Friday: long stocks expected to announce next week, short stocks not expected to "
            "announce; variants split expected announcers by attention at last year's event.",
            "",
            md(er["accuracy"], list(er["accuracy"].columns)),
            "",
            md(prem, ["universe", "strategy", "costs", "period", "gross_ann_%", "gross_t", "alpha7f_t", "turnover_wk", "net_ann_%", "net_t"]),
            "",
            "**5b. Post-earnings drift by attention at the announcement.** Event level: mean "
            "CAR of top minus bottom EAR quintile, by attention tercile (T1 = lowest); t-stats "
            "from the quarterly series.",
            "",
            md(dt, list(dt.columns)),
            "",
            "Calendar-time strategy: enter at the first Friday close after day +1, hold 8 weeks, "
            "long top-EAR quintile, short bottom quintile (equal-weighted).",
            "",
            md(ds, ["universe", "strategy", "costs", "period", "gross_ann_%", "gross_t", "alpha7f_t", "turnover_wk", "net_ann_%", "net_t"]),
            "",
        ] if has_earn else []),
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    v = path.stem.split("_")[-1]
    sorts.to_csv(path.with_name(f"sorts_{v}.csv"), index=False)
    fm.to_csv(path.with_name(f"fama_macbeth_{v}.csv"), index=False)
    moat.to_csv(path.with_name(f"moat_{v}.csv"), index=False)
    inter.to_csv(path.with_name(f"interactions_{v}.csv"), index=False)
    dsorts.to_csv(path.with_name(f"double_sorts_{v}.csv"), index=False)
    cov.to_csv(path.with_name(f"coverage_{v}.csv"), index=False)
    if has_earn:
        for k, df in er.items():
            df.to_csv(path.with_name(f"earnings_{k}_{v}.csv"), index=False)
    if has_cost:
        fq.to_csv(path.with_name(f"volume_forecast_{v}.csv"), index=False)
        ctest.to_csv(path.with_name(f"cost_test_{v}.csv"), index=False)
        cdiff.to_csv(path.with_name(f"cost_test_diff_{v}.csv"), index=False)
    if has_news:
        overlap.to_csv(path.with_name(f"news_overlap_{v}.csv"), index=False)
        news.to_csv(path.with_name(f"news_split_{v}.csv"), index=False)
    return {"coverage": cov, "sorts": sorts, "fm": fm, "interactions": inter, "double_sorts": dsorts, "moat": moat}
