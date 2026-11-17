"""Does Wikipedia attention improve daily volatility forecasts? (risk-management application)

Target: daily variance of stock i on trading day t+1, proxied without intraday data by
    v = (log open_t+1 - log close_t)^2 + Garman-Klass(t+1)
    GK = 0.5 (log H/L)^2 - (2 log 2 - 1) (log C/O)^2          (Garman & Klass 1980)
i.e. overnight gap plus a range-based open-to-close estimator, floored at 1e-7.

Models (log-HAR, Corsi 2009), estimated per stock:
    log v_t+1 = b0 + bd log v_t + bw log mean(v_t-4..t) + bm log mean(v_t-21..t) [+ g' x_t] + e
  HAR         no x
  HAR-V       x = abnormal log volume on day t
  HAR-VW      x = abnormal log volume + abnormal Wikipedia views
Timing: the forecast for day t+1 is made overnight. Prices and volume through the close of t;
Wikipedia views through UTC calendar day t+1 minus one day (it ends 19-20h ET, before the next
open). For a Monday that is Sunday's views, so weekend attention is used.

Estimation: rolling 750-day window, refit every 21 trading days; forecasts are out of sample.
Variance forecast = exp(fitted log v + residual variance / 2).

Evaluation on identical stock-days for all models, index members only:
  QLIKE = v/h - log(v/h) - 1 (robust to a noisy proxy, Patton 2011) and MSE of log variance.
  Diebold-Mariano: daily cross-sectional mean loss difference, Newey-West t-stat over time.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.signal import lfilter
from tqdm import tqdm

from .config import PROCESSED

DAILY = PROCESSED / "vol_daily.parquet"
FORECASTS = PROCESSED / "vol_forecasts.parquet"
GARCH_FORECASTS = PROCESSED / "garch_forecasts.parquet"
WINDOW = 750
REFIT = 21
MIN_BASE_VIEWS = 10
CAP = 3.0
JUMP = 25.0          # jump day: target > 25x trailing 22-day mean variance (a 5-sigma day)
MODELS = {"HAR": [], "HAR-V": ["avol"], "HAR-VW": ["avol", "awiki"]}


# --------------------------------------------------------------------------------------
# daily features
# --------------------------------------------------------------------------------------

def daily_variance(px: pd.DataFrame) -> pd.Series:
    """Overnight squared log gap + Garman-Klass open-to-close variance (rows sorted by symbol, date).

    The overnight gap is corrected for distributions: on an ex-dividend day the unadjusted open
    drops by the dividend, which is not volatility (special dividends at the KDP 2018 and GEN 2020
    mergers looked like 28% and 53% moves). The correction is the gap between the adjusted and
    unadjusted close-to-close log returns. Yahoo's adjustment is occasionally wrong around spin-offs
    (DHR 2016: adjusted +61%), so the correction is applied only when it shrinks the day's move,
    i.e. when the adjusted return is smaller in magnitude than the unadjusted one.
    """
    g = px.groupby("symbol")
    prev_close = g["close"].shift(1)
    r_cls = np.log(px["close"] / prev_close)
    r_adj = np.log(px["adj_close"] / g["adj_close"].shift(1))
    dist = (r_adj - r_cls).where(r_adj.abs() < r_cls.abs(), 0).fillna(0)
    on = (np.log(px["open"] / prev_close) + dist) ** 2
    hl = np.log(px["high"] / px["low"])
    co = np.log(px["close"] / px["open"])
    gk = 0.5 * hl ** 2 - (2 * np.log(2) - 1) * co ** 2
    return (on.fillna(0) + gk.clip(lower=0)).clip(lower=1e-7)


def build_daily() -> pd.DataFrame:
    """One row per (symbol, trading day t): today's variance, HAR terms, attention and the target."""
    from .panel import PANEL, return_week
    from .prices import daily_returns
    from .wiki import PAGE_VIEWS

    px = daily_returns().sort_values(["symbol", "date"]).reset_index(drop=True)
    px = px[(px["open"] > 0) & (px["high"] >= px["low"]) & (px["low"] > 0)].reset_index(drop=True)
    px["v"] = daily_variance(px)
    g = px.groupby("symbol")
    px["lv_d"] = np.log(px["v"])
    px["lv_w"] = np.log(g["v"].transform(lambda s: s.rolling(5, min_periods=5).mean()))
    px["lv_m"] = np.log(g["v"].transform(lambda s: s.rolling(22, min_periods=22).mean()))
    lvol = np.log1p(px["volume"])
    px["avol"] = lvol - lvol.groupby(px["symbol"]).transform(
        lambda s: s.shift(1).rolling(60, min_periods=40).mean())
    px["target"] = g["v"].shift(-1)                    # variance of the next trading day
    px["r_next"] = np.log1p(g["ret"].shift(-1))         # log total return of the next day (GARCH)
    px["next_date"] = g["date"].shift(-1)

    # Wikipedia: views on the calendar day before the target day, vs median of the 60 days before
    panel = pd.read_parquet(PANEL, columns=["week", "symbol", "page", "sp_index"])
    page_of = panel.drop_duplicates("symbol", keep="last").set_index("symbol")["page"]
    pv = pd.read_parquet(PAGE_VIEWS)
    V = pv.pivot(index="date", columns="page", values="views").asfreq("D")
    first = V.notna().idxmax()
    V = V.where(V.index.to_numpy()[:, None] >= first.to_numpy()[None, :])
    base = V.rolling(60, min_periods=40).median().shift(1)
    A = np.log1p(V) - np.log1p(base)
    A = A.where(base >= MIN_BASE_VIEWS)
    day = px["next_date"] - pd.Timedelta(days=1)
    r = A.index.get_indexer(day)
    c = A.columns.get_indexer(px["symbol"].map(page_of))
    ok = (r >= 0) & (c >= 0)
    px["awiki"] = np.where(ok, A.to_numpy()[np.where(ok, r, 0), np.where(ok, c, 0)], np.nan)

    # index membership of the target day (members only are evaluated)
    px["week"] = return_week(px["next_date"])
    px = px.merge(panel[["week", "symbol", "sp_index"]], on=["week", "symbol"], how="left")
    # Cap regressors at +-3 log points (~20x normal; beyond the 0.01% tails) so a single bad
    # print or bot burst cannot dominate a stock's rolling regression.
    px["avol"] = px["avol"].clip(-CAP, CAP)
    px["awiki"] = px["awiki"].clip(-CAP, CAP)
    cols = ["symbol", "date", "next_date", "sp_index", "v", "lv_d", "lv_w", "lv_m", "avol", "awiki", "target", "r_next"]
    out = px[cols].dropna(subset=["target", "lv_m"])
    out.to_parquet(DAILY, index=False)
    return out


# --------------------------------------------------------------------------------------
# rolling HAR forecasts
# --------------------------------------------------------------------------------------

def rolling_forecast(y: np.ndarray, X: np.ndarray, window: int = WINDOW, refit: int = REFIT) -> np.ndarray:
    """Out-of-sample variance forecasts: OLS of log target on X over the previous `window` rows,
    re-estimated every `refit` rows; returns exp(fit + s2/2) (NaN where no forecast)."""
    n = len(y)
    out = np.full(n, np.nan)
    ly = np.log(y)
    for start in range(window, n, refit):
        tr = slice(start - window, start)
        Xt, yt = X[tr], ly[tr]
        ok = np.isfinite(yt) & np.isfinite(Xt).all(axis=1)
        if ok.sum() < 0.8 * window:
            continue
        b, *_ = np.linalg.lstsq(Xt[ok], yt[ok], rcond=None)
        s2 = np.mean((yt[ok] - Xt[ok] @ b) ** 2)
        te = slice(start, min(start + refit, n))
        out[te] = np.exp(X[te] @ b + s2 / 2)
    return out


def forecast_all() -> pd.DataFrame:
    d = pd.read_parquet(DAILY)
    # Common sample for estimation: rows where every model's regressors exist, so all three
    # models are estimated and evaluated on identical observations.
    d = d.dropna(subset=["avol", "awiki"]).sort_values(["symbol", "date"]).reset_index(drop=True)
    frames = []
    for sym, g in tqdm(d.groupby("symbol", sort=False), desc="HAR forecasts", mininterval=10):
        if len(g) < WINDOW + REFIT:
            continue
        base = np.column_stack([np.ones(len(g)), g["lv_d"], g["lv_w"], g["lv_m"]])
        f = g[["symbol", "date", "next_date", "sp_index", "lv_m", "target"]].copy()
        for name, xs in MODELS.items():
            X = np.column_stack([base] + [g[x].to_numpy() for x in xs]) if xs else base
            f[name] = rolling_forecast(g["target"].to_numpy(), X)
        frames.append(f)
    out = pd.concat(frames, ignore_index=True).dropna(subset=list(MODELS))
    out.to_parquet(FORECASTS, index=False)
    return out


# --------------------------------------------------------------------------------------
# GARCH(1,1) and GARCH-X
# --------------------------------------------------------------------------------------
# Per stock, on daily log returns e (in %), with x the attention ratios known the night before:
#     h_t+1 = w + a e_t^2 + b h_t + g' exp(x_t)          (Lamoureux & Lastrapes 1990 style)
# exp(x) = attention relative to normal (1 = normal), so g >= 0 keeps h positive; g = 0 is GARCH.
# Gaussian quasi-ML, rolling window, refit every GARCH_REFIT days; the variance recursion is a
# first-order linear filter, so it runs in C via scipy.signal.lfilter.
GARCH_WINDOW = 1000
GARCH_REFIT = 126
GARCH_MODELS = {"GARCH": [], "GARCH-V": ["avol"], "GARCH-VW": ["avol", "awiki"]}


def garch_filter(params: np.ndarray, e: np.ndarray, X: np.ndarray, h0: float) -> np.ndarray:
    """Conditional variances h_t (variance of e_t, given information through t-1)."""
    w, a, b = params[:3]
    g = params[3:]
    e2_prev = np.concatenate([[h0], e[:-1] ** 2])
    u = w + a * e2_prev + (X @ g if len(g) else 0.0)
    return lfilter([1.0], [1.0, -b], u, zi=[b * h0])[0]


def garch_nll(params: np.ndarray, e: np.ndarray, X: np.ndarray, h0: float) -> float:
    if params[1] + params[2] >= 0.9999:
        return 1e10
    h = garch_filter(params, e, X, h0)
    if not np.all(h > 0):
        return 1e10
    return 0.5 * np.sum(np.log(h) + e ** 2 / h)


def fit_garch(e: np.ndarray, X: np.ndarray, start: np.ndarray | None = None) -> np.ndarray:
    """Quasi-ML estimates (w, a, b, g...) with a, b in [0, 1), g >= 0."""
    var = np.var(e)
    k = X.shape[1]
    x0 = np.r_[0.05 * var, 0.05, 0.90, np.zeros(k)] if start is None else start
    bounds = [(1e-6 * var, 10 * var), (0.0, 0.5), (0.0, 0.9999)] + [(0.0, 10 * var)] * k
    res = minimize(garch_nll, x0, args=(e, X, var), method="L-BFGS-B", bounds=bounds)
    return res.x


def rolling_garch(e: np.ndarray, X: np.ndarray, window: int = GARCH_WINDOW,
                  refit: int = GARCH_REFIT) -> np.ndarray:
    """Out-of-sample variance forecasts of e_t: parameters from the previous `window` days,
    variance filtered from the window start through each forecast day."""
    n = len(e)
    out = np.full(n, np.nan)
    prev = None
    for start in range(window, n, refit):
        tr = slice(start - window, start)
        p = fit_garch(e[tr], X[tr], prev)
        prev = p
        stop = min(start + refit, n)
        h = garch_filter(p, e[start - window:stop], X[start - window:stop], np.var(e[tr]))
        out[start:stop] = h[window:]
    return out


def garch_all() -> pd.DataFrame:
    """GARCH forecasts on every stock-day with returns and volume; awiki missing -> 0 (normal)."""
    d = pd.read_parquet(DAILY).dropna(subset=["r_next", "avol"]).sort_values(["symbol", "date"])
    d = d.reset_index(drop=True)
    frames = []
    for sym, g in tqdm(d.groupby("symbol", sort=False), desc="GARCH forecasts", mininterval=10):
        if len(g) < GARCH_WINDOW + GARCH_REFIT:
            continue
        e = 100 * (g["r_next"] - g["r_next"].mean()).to_numpy()
        f = g[["symbol", "date", "next_date"]].copy()
        for name, xs in GARCH_MODELS.items():
            X = np.exp(g[xs].fillna(0).to_numpy()) if xs else np.empty((len(g), 0))
            f[name] = rolling_garch(e, X) / 1e4          # back to (log return)^2 units
        frames.append(f)
    out = pd.concat(frames, ignore_index=True).dropna(subset=list(GARCH_MODELS))
    out.to_parquet(GARCH_FORECASTS, index=False)
    return out


# --------------------------------------------------------------------------------------
# evaluation
# --------------------------------------------------------------------------------------

def qlike(v: np.ndarray, h: np.ndarray) -> np.ndarray:
    r = v / h
    return r - np.log(r) - 1


def evaluate(f: pd.DataFrame, models: list[str], periods: dict, groups: dict,
             pairs: list[tuple[str, str]], col_group: str = "sp_index",
             jump: float = JUMP) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Average losses per model, and Diebold-Mariano tests for model pairs (a vs b: a - b < 0 = a better).

    Each comparison is run on all days and excluding jump days (target > `jump` x the stock's
    trailing 22-day mean variance, e.g. a 40% earnings crash). Jump days are well under 1% of
    stock-days but can dominate average QLIKE, which punishes under-prediction without bound.
    `stocks_improved_%` (share of stocks whose own average loss falls) is a further robust check.
    """
    from .analysis import nw_mean

    f = f[f[col_group].notna()].copy()
    f["jump"] = f["target"] > jump * np.exp(f["lv_m"])
    for m in models:
        f[f"ql_{m}"] = qlike(f["target"].to_numpy(), f[m].to_numpy())
        f[f"se_{m}"] = (np.log(f["target"]) - np.log(f[m])) ** 2
    loss_rows, dm_rows = [], []
    for gname, ixs in groups.items():
        for per, (a, b) in periods.items():
            s0 = f[f[col_group].isin(ixs) & (f["next_date"] >= a) & (f["next_date"] <= b)]
            if s0["next_date"].nunique() < 100:
                continue
            for sample, s in (("all days", s0), ("excl. jump days", s0[~s0["jump"]])):
                row = {"universe": gname, "period": per, "sample": sample, "stock_days": len(s),
                       "stocks": s["symbol"].nunique(), "jump_days_%": 100 * s0["jump"].mean()}
                for m in models:
                    row[f"QLIKE {m}"] = s[f"ql_{m}"].mean()
                    row[f"MSE-log {m}"] = s[f"se_{m}"].mean()
                loss_rows.append(row)
                for x, y in pairs:
                    for loss in ("ql", "se"):
                        d = s[f"{loss}_{x}"] - s[f"{loss}_{y}"]
                        mu, t = nw_mean(d.groupby(s["next_date"]).mean(), lags=10)
                        per_stock = d.groupby(s["symbol"]).mean()
                        dm_rows.append({
                            "universe": gname, "period": per, "sample": sample,
                            "comparison": f"{x} vs {y}", "loss": "QLIKE" if loss == "ql" else "MSE-log",
                            "loss_change_%": 100 * d.mean() / s[f"{loss}_{y}"].mean(),
                            "DM_t": t, "stocks_improved_%": 100 * (per_stock < 0).mean()})
    return pd.DataFrame(loss_rows), pd.DataFrame(dm_rows)


def coefficients(sample_symbols: int = 0) -> pd.DataFrame:
    """Full-sample HAR-VW coefficients per stock (descriptive): median and share significant."""
    import statsmodels.api as sm

    d = pd.read_parquet(DAILY).dropna(subset=["avol", "awiki"])
    rows = []
    for sym, g in d.groupby("symbol"):
        if len(g) < WINDOW:
            continue
        X = sm.add_constant(g[["lv_d", "lv_w", "lv_m", "avol", "awiki"]])
        r = sm.OLS(np.log(g["target"]), X).fit(cov_type="HAC", cov_kwds={"maxlags": 5})
        rows.append({"symbol": sym, "sp_index": g["sp_index"].dropna().iloc[-1] if g["sp_index"].notna().any() else None,
                     **{f"b_{k}": v for k, v in r.params.items()}, **{f"t_{k}": v for k, v in r.tvalues.items()}})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------------------
# report
# --------------------------------------------------------------------------------------

PERIODS = {"OOS 2018-2026": ("2018-01-01", "2026-12-31"), "2018-2023": ("2018-01-01", "2023-12-31"),
           "holdout 2024-2026": ("2024-01-01", "2026-12-31")}
GROUPS = {"S&P 500": ["sp500"], "S&P 400+600": ["sp400", "sp600"]}
PAIRS = [("HAR-V", "HAR"), ("HAR-VW", "HAR-V"), ("GARCH-V", "GARCH"), ("GARCH-VW", "GARCH-V"),
         ("HAR-V", "GARCH-V")]


def combined() -> pd.DataFrame:
    """HAR and GARCH forecasts on the stock-days where all six exist."""
    h = pd.read_parquet(FORECASTS)
    g = pd.read_parquet(GARCH_FORECASTS)
    return h.merge(g.drop(columns=["next_date"]), on=["symbol", "date"], how="inner")


def report(path) -> dict[str, pd.DataFrame]:
    f = combined()
    models = list(MODELS) + list(GARCH_MODELS)
    loss, dm = evaluate(f, models, PERIODS, GROUPS, PAIRS)
    co = coefficients()
    co["universe"] = np.where(co["sp_index"] == "sp500", "S&P 500", "S&P 400+600")
    coef = co.groupby("universe").agg(
        stocks=("symbol", "size"),
        median_b_avol=("b_avol", "median"), share_t_avol_gt2=("t_avol", lambda t: (t > 1.96).mean()),
        median_b_awiki=("b_awiki", "median"), share_t_awiki_gt2=("t_awiki", lambda t: (t > 1.96).mean()),
        share_t_awiki_lt_m2=("t_awiki", lambda t: (t < -1.96).mean())).reset_index()

    out = path.parent
    loss.to_csv(out / "vol_losses_v6.csv", index=False)
    dm.to_csv(out / "vol_dm_v6.csv", index=False)
    coef.to_csv(out / "vol_coefficients_v6.csv", index=False)

    def md(df):
        return df.to_markdown(index=False, floatfmt=".3f")

    lt = loss[["universe", "period", "sample", "stock_days", "stocks", "jump_days_%"]
              + [f"QLIKE {m}" for m in models]]
    dmt = dm[dm["loss"] == "QLIKE"].drop(columns="loss")
    dme = dm[dm["loss"] == "MSE-log"].drop(columns="loss")
    lines = [
        "# Does attention improve daily volatility forecasts? (v6)",
        "",
        f"Out-of-sample one-day-ahead variance forecasts, {f['next_date'].min():%Y-%m-%d}.."
        f"{f['next_date'].max():%Y-%m-%d}, {f['symbol'].nunique()} stocks, index members only, identical "
        "stock-days for all six models.",
        "",
        "- Target: overnight squared gap (dividend-corrected) + Garman-Klass range variance of day t+1.",
        "- HAR family: log-HAR (Corsi 2009) per stock, 750-day rolling window, refit every 21 days.",
        "- GARCH family: GARCH(1,1)-X per stock, h = w + a e^2 + b h + g' exp(x), g >= 0, quasi-ML, "
        "1000-day window, refit every 126 days.",
        "- x: abnormal log volume of day t (V) and abnormal Wikipedia views of the day before t+1 (W), "
        "both capped at +-3.",
        "- Losses: QLIKE (robust to proxy noise, Patton 2011) and MSE of log variance. "
        "Diebold-Mariano t: daily cross-sectional mean loss difference, Newey-West (10 lags); "
        "negative = first model better. `stocks_improved_%`: share of stocks whose own mean loss falls.",
        f"- Jump days: target > {JUMP:.0f}x the stock's trailing 22-day mean variance (earnings crashes, "
        "takeovers); reported with and without them because QLIKE punishes under-prediction without bound.",
        "",
        "## 1. Average QLIKE",
        "", md(lt), "",
        "## 2. Diebold-Mariano tests, QLIKE",
        "", md(dmt), "",
        "## 3. Diebold-Mariano tests, MSE of log variance",
        "", md(dme), "",
        "## 4. Full-sample HAR-VW coefficients per stock (descriptive, HAC t)",
        "", md(coef), "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")
    return {"loss": loss, "dm": dm, "coef": coef}
