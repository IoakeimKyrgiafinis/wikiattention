"""Value-at-Risk and Expected Shortfall from the volatility forecasts, with and without attention.

For each variance model m (volatility.MODELS and GARCH_MODELS) and stock:
    z_t = r_t / sqrt(h_t)                 out-of-sample standardised next-day log return
    VaR_t(a) = sqrt(h_t) * q_a(z)          q, ES of z over the previous FHS_WINDOW days,
    ES_t(a)  = sqrt(h_t) * mean(z | z <= q_a(z))     updated every FHS_REFIT days
i.e. filtered historical simulation (Barone-Adesi et al. 1999): the variance model scales, the empirical
distribution of past standardised returns supplies fat tails and skew, and also absorbs the gap
between the range-based variance target and close-to-close returns. Benchmark "HS": plain historical
simulation on raw returns over the same window (what many banks run).
VaR and ES are return quantiles (negative numbers); a hit is r_t < VaR_t.

Backtests per stock, evaluation days only:
  Kupiec (1995) unconditional coverage  LR_uc ~ chi2(1)
  Christoffersen (1998) independence    LR_ind ~ chi2(1), conditional coverage LR_cc ~ chi2(2)
  McNeil & Frey (2000) ES: standardised exceedance residuals (r - ES)/sqrt(h) have mean zero (t-test)
Model comparison (consistent scoring functions, Diebold-Mariano as in volatility.evaluate):
  tick loss for VaR, FZ0 loss for (VaR, ES) jointly (Fissler & Ziegel 2016; Patton, Ziegel & Chen 2019).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import chi2
from scipy.stats import t as student_t
from tqdm import tqdm

from .config import PROCESSED

VAR_FORECASTS = PROCESSED / "var_forecasts.parquet"
ALPHAS = (0.01, 0.025, 0.05)
FHS_WINDOW = 500
FHS_MIN = 250
FHS_REFIT = 21
SIG = 0.05


# --------------------------------------------------------------------------------------
# forecasts
# --------------------------------------------------------------------------------------

def fhs(r: np.ndarray, scale: np.ndarray, alphas=ALPHAS, window: int = FHS_WINDOW,
        min_obs: int = FHS_MIN, refit: int = FHS_REFIT) -> dict[float, tuple[np.ndarray, np.ndarray]]:
    """Filtered historical simulation. Returns {alpha: (VaR, ES)} arrays (NaN where no forecast).
    `scale` = forecast standard deviation for each day (ones for plain historical simulation)."""
    n = len(r)
    z = r / scale
    out = {a: (np.full(n, np.nan), np.full(n, np.nan)) for a in alphas}
    for s in range(min_obs, n, refit):
        past = z[max(0, s - window):s]
        past = past[np.isfinite(past)]
        if len(past) < min_obs:
            continue
        te = slice(s, min(s + refit, n))
        for a in alphas:
            q = np.quantile(past, a)
            es = past[past <= q].mean()
            out[a][0][te] = q * scale[te]
            out[a][1][te] = es * scale[te]
    return out


def build(models: list[str] | None = None) -> pd.DataFrame:
    """VaR/ES forecasts for every variance model and the HS benchmark, long format by alpha."""
    from .volatility import DAILY, GARCH_MODELS, MODELS, combined

    models = models or list(MODELS) + list(GARCH_MODELS)
    f = combined()
    r = pd.read_parquet(DAILY, columns=["symbol", "date", "r_next"])
    f = f.merge(r, on=["symbol", "date"], how="inner").dropna(subset=["r_next"])
    f = f.sort_values(["symbol", "date"]).reset_index(drop=True)
    frames = []
    for sym, g in tqdm(f.groupby("symbol", sort=False), desc="VaR/ES", mininterval=10):
        rr = g["r_next"].to_numpy()
        base = g[["symbol", "next_date", "sp_index", "r_next"]]
        res = {m: fhs(rr, np.sqrt(g[m].to_numpy())) for m in models}
        res["HS"] = fhs(rr, np.ones(len(g)))
        for a in ALPHAS:
            x = base.copy()
            x["alpha"] = a
            for m, d in res.items():
                x[f"VaR {m}"], x[f"ES {m}"] = d[a]
                x[f"sd {m}"] = np.sqrt(g[m].to_numpy()) if m != "HS" else np.nan
            frames.append(x)
    out = pd.concat(frames, ignore_index=True)
    out = out.dropna(subset=[f"VaR {m}" for m in models + ["HS"]])
    out.to_parquet(VAR_FORECASTS, index=False)
    return out


# --------------------------------------------------------------------------------------
# backtests
# --------------------------------------------------------------------------------------

def _xlogy(x, y):
    return 0.0 if x == 0 else x * np.log(y)


def kupiec(hits: np.ndarray, alpha: float) -> float:
    """LR statistic of unconditional coverage."""
    n, x = len(hits), int(hits.sum())
    pi = x / n
    l0 = _xlogy(n - x, 1 - alpha) + _xlogy(x, alpha)
    l1 = _xlogy(n - x, 1 - pi) + _xlogy(x, pi)
    return -2 * (l0 - l1)


def christoffersen(hits: np.ndarray) -> float:
    """LR statistic of independence (first-order Markov alternative)."""
    h = hits.astype(int)
    a, b = h[:-1], h[1:]
    n00 = int(((a == 0) & (b == 0)).sum()); n01 = int(((a == 0) & (b == 1)).sum())
    n10 = int(((a == 1) & (b == 0)).sum()); n11 = int(((a == 1) & (b == 1)).sum())
    p01 = n01 / max(n00 + n01, 1)
    p11 = n11 / max(n10 + n11, 1)
    p = (n01 + n11) / max(n00 + n01 + n10 + n11, 1)
    l0 = _xlogy(n00 + n10, 1 - p) + _xlogy(n01 + n11, p)
    l1 = _xlogy(n00, 1 - p01) + _xlogy(n01, p01) + _xlogy(n10, 1 - p11) + _xlogy(n11, p11)
    return -2 * (l0 - l1)


def mcneil_frey_p(r: np.ndarray, es: np.ndarray, sd: np.ndarray, hits: np.ndarray) -> float:
    """Two-sided p-value of mean zero of (r - ES)/sd over exceedances (NaN if < 5 exceedances)."""
    e = ((r - es) / sd)[hits]
    if len(e) < 5 or e.std(ddof=1) == 0:
        return np.nan
    t = e.mean() / (e.std(ddof=1) / np.sqrt(len(e)))
    return 2 * student_t.sf(abs(t), len(e) - 1)


def backtest(v: pd.DataFrame, models: list[str]) -> pd.DataFrame:
    """Per-stock backtests, summarised per model: pooled hit rate and share of stocks rejected at 5%."""
    rows = []
    for m in models:
        hit = v["r_next"] < v[f"VaR {m}"]
        per = []
        for sym, idx in v.groupby("symbol").indices.items():
            h = hit.to_numpy()[idx]
            if len(h) < 250:
                continue
            a = v["alpha"].iat[idx[0]]
            uc, ind = kupiec(h, a), christoffersen(h)
            sd = v[f"sd {m}"].to_numpy()[idx] if m != "HS" else np.ones(len(idx))
            per.append({"uc": chi2.sf(uc, 1), "ind": chi2.sf(ind, 1), "cc": chi2.sf(uc + ind, 2),
                        "es": mcneil_frey_p(v["r_next"].to_numpy()[idx], v[f"ES {m}"].to_numpy()[idx], sd, h)})
        p = pd.DataFrame(per)
        rows.append({"model": m, "stocks": len(p), "hit_rate_%": 100 * hit.mean(),
                     "reject_kupiec_%": 100 * (p["uc"] < SIG).mean(),
                     "reject_indep_%": 100 * (p["ind"] < SIG).mean(),
                     "reject_cc_%": 100 * (p["cc"] < SIG).mean(),
                     "reject_es_%": 100 * (p["es"].dropna() < SIG).mean()})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------------------
# scoring functions and model comparison
# --------------------------------------------------------------------------------------

def tick_loss(r, var, alpha):
    return ((r < var).astype(float) - alpha) * (var - r)


def fz0_loss(r, var, es, alpha):
    """FZ0 loss of Patton, Ziegel & Chen (2019); requires es < 0 (es <= var)."""
    hit = (r <= var).astype(float)
    return -hit * (var - r) / (alpha * es) + var / es + np.log(-es) - 1


def compare(v: pd.DataFrame, pairs: list[tuple[str, str]]) -> pd.DataFrame:
    from .analysis import nw_mean

    rows = []
    for x, y in pairs:
        for name, fn in (("tick", lambda m: tick_loss(v["r_next"], v[f"VaR {m}"], v["alpha"])),
                         ("FZ0", lambda m: fz0_loss(v["r_next"], v[f"VaR {m}"], v[f"ES {m}"], v["alpha"]))):
            lx, ly = fn(x), fn(y)
            d = lx - ly
            mu, t = nw_mean(d.groupby(v["next_date"]).mean(), lags=10)
            per_stock = d.groupby(v["symbol"]).mean()
            # FZ0 can be negative, so the change is reported relative to |mean loss|
            rows.append({"comparison": f"{x} vs {y}", "loss": name,
                         "loss_change_%": 100 * d.mean() / abs(ly.mean()), "DM_t": t,
                         "stocks_improved_%": 100 * (per_stock < 0).mean()})
    return pd.DataFrame(rows)


PAIRS = [("HAR", "HS"), ("HAR-V", "HAR"), ("HAR-VW", "HAR-V"), ("GARCH-V", "GARCH"),
         ("GARCH-VW", "GARCH-V"), ("HAR-V", "GARCH-V")]


def evaluate(v: pd.DataFrame, periods: dict, groups: dict, models: list[str],
             pairs=PAIRS) -> tuple[pd.DataFrame, pd.DataFrame]:
    bt, cmp_ = [], []
    v = v[v["sp_index"].notna()]
    for gname, ixs in groups.items():
        for per, (a, b) in periods.items():
            s0 = v[v["sp_index"].isin(ixs) & (v["next_date"] >= a) & (v["next_date"] <= b)]
            for alpha, s in s0.groupby("alpha"):
                if s["next_date"].nunique() < 100:
                    continue
                key = {"universe": gname, "period": per, "alpha": alpha}
                bt.append(backtest(s, models).assign(**key))
                cmp_.append(compare(s, pairs).assign(**key))
    lead = ["universe", "period", "alpha"]
    bt, cmp_ = pd.concat(bt, ignore_index=True), pd.concat(cmp_, ignore_index=True)
    return bt[lead + [c for c in bt if c not in lead]], cmp_[lead + [c for c in cmp_ if c not in lead]]


# --------------------------------------------------------------------------------------
# report
# --------------------------------------------------------------------------------------

def append_report(path) -> dict[str, pd.DataFrame]:
    """Run the backtests and append the VaR/ES sections to the volatility report at `path`."""
    from .volatility import GARCH_MODELS, GROUPS, MODELS, PERIODS

    v = pd.read_parquet(VAR_FORECASTS)
    models = list(MODELS) + list(GARCH_MODELS) + ["HS"]
    bt, cm = evaluate(v, PERIODS, GROUPS, models)
    out = path.parent
    bt.to_csv(out / "var_backtests_v6.csv", index=False)
    cm.to_csv(out / "var_compare_v6.csv", index=False)

    def md(df):
        return df.to_markdown(index=False, floatfmt=".2f")

    btv = bt.copy()
    btv["alpha"] = (100 * btv["alpha"]).map("{:g}%".format)
    cmv = cm.copy()
    cmv["alpha"] = (100 * cmv["alpha"]).map("{:g}%".format)
    lines = [
        "",
        "# Value-at-Risk and Expected Shortfall (v6)",
        "",
        f"One-day VaR/ES of long positions, {v['next_date'].min():%Y-%m-%d}..{v['next_date'].max():%Y-%m-%d}, "
        f"{v['symbol'].nunique()} stocks. Each variance model is turned into VaR/ES by filtered historical "
        f"simulation (empirical quantile and tail mean of the previous {FHS_WINDOW} standardised returns, "
        f"updated every {FHS_REFIT} days). HS = plain historical simulation on raw returns (benchmark).",
        "",
        "- `hit_rate_%`: share of days with a loss beyond VaR (should equal alpha).",
        f"- Per-stock backtests, share of stocks rejected at {SIG:.0%} (about 5% expected for a correct model): "
        "Kupiec unconditional coverage, Christoffersen independence and conditional coverage, "
        "McNeil-Frey ES test (exceedance residuals mean zero).",
        "- Model comparison: tick loss (VaR) and FZ0 loss (VaR and ES jointly), Diebold-Mariano t over "
        "days; negative = first model better.",
        "",
        "## 5. Backtests",
        "", md(btv), "",
        "## 6. Model comparison, tick and FZ0 loss",
        "", md(cmv), "",
    ]
    with open(path, "a", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    return {"backtests": bt, "compare": cm}
