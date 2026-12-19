"""Panel econometrics on the weekly panel: fixed-effects regressions and a panel VAR.

1. Two-way fixed effects (stock and week), standard errors clustered by stock and by week
   (Cameron, Gelbach & Miller 2011; Petersen 2009):
       y_i,t+1 = b' x_i,t + a_i + d_t + e
   y: next week's abnormal volume, log realised volatility, return (%). Week effects absorb every
   market-wide shock, so b is identified from a stock's attention relative to its own normal level
   and relative to other stocks in the same week.
   A "rich volume" specification adds three lags of abnormal volume and the window's last-day
   volume, so Wikipedia is compared with a strong volume baseline. For every specification that
   includes Wikipedia, `r2_gain_wiki` is the within R2 lost when the Wikipedia terms are dropped.
2. Panel VAR(P) in [abn_wiki, abn_vol, log rv, ret], two-way demeaned (stock and week effects),
   estimated by pooled OLS on consecutive weeks (T ~ 500 per stock, so Nickell bias is negligible).
   - Granger causality: Wald test that all lags of x are zero in y's equation, two-way clustered.
   - Orthogonalised impulse responses (Cholesky, attention ordered first, and last as a check),
     90% bands from a stock-cluster bootstrap.
3. Per-stock Granger F-tests on the same VAR: the share of stocks that reject at 5% (5% if no effect).

Regressors are winsorized at 1/99% (pooled) and the attention measures are scaled to unit standard
deviation, so coefficients are per one-SD attention shock.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import chi2
from scipy.stats import f as f_dist

from .config import PROCESSED

VARS = ["abn_wiki", "abn_vol", "lrv", "ret"]
LAGS = 2
HORIZON = 8
N_BOOT = 200
SIG = 0.05


# --------------------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------------------

def demean_2way(X: np.ndarray, g1: np.ndarray, g2: np.ndarray, tol: float = 1e-8,
                max_iter: int = 200) -> np.ndarray:
    """Remove two sets of fixed effects by alternating projections (unbalanced panels)."""
    X = np.asarray(X, float).copy()
    if X.ndim == 1:
        X = X[:, None]
    n1, n2 = g1.max() + 1, g2.max() + 1
    c1 = np.bincount(g1, minlength=n1)[:, None]
    c2 = np.bincount(g2, minlength=n2)[:, None]
    for _ in range(max_iter):
        m1 = np.stack([np.bincount(g1, X[:, k], n1) for k in range(X.shape[1])], 1) / c1
        X -= m1[g1]
        m2 = np.stack([np.bincount(g2, X[:, k], n2) for k in range(X.shape[1])], 1) / c2
        X -= m2[g2]
        if np.abs(m1).max() < tol and np.abs(m2).max() < tol:
            break
    return X


def _meat(Xe: np.ndarray, g: np.ndarray) -> tuple[np.ndarray, int]:
    """Sum over clusters of (X'e)(X'e)' and the number of clusters."""
    codes, gi = np.unique(g, return_inverse=True)
    S = np.zeros((len(codes), Xe.shape[1]))
    np.add.at(S, gi, Xe)
    return S.T @ S, len(codes)


def cluster_cov(X: np.ndarray, e: np.ndarray, g1: np.ndarray, g2: np.ndarray | None = None) -> np.ndarray:
    """One- or two-way cluster-robust covariance of OLS coefficients (CGM 2011, each with G/(G-1))."""
    XtXi = np.linalg.inv(X.T @ X)
    Xe = X * e[:, None]
    M1, G1 = _meat(Xe, g1)
    meat = M1 * G1 / (G1 - 1)
    if g2 is not None:
        M2, G2 = _meat(Xe, g2)
        M12 = Xe.T @ Xe                       # intersection = single observations here
        meat = meat + M2 * G2 / (G2 - 1) - M12
    V = XtXi @ meat @ XtXi
    # two-way can be non-PSD in small samples; clip negative eigenvalues (CGM 2011 sec. 2.3)
    w, Q = np.linalg.eigh((V + V.T) / 2)
    return Q @ np.diag(np.clip(w, 0, None)) @ Q.T


def _winsor(s: pd.Series, q: float = 0.01) -> pd.Series:
    lo, hi = s.quantile([q, 1 - q])
    return s.clip(lo, hi)


def load(universe: list[str]) -> pd.DataFrame:
    from .panel import PANEL

    p = pd.read_parquet(PANEL)
    p = p[p["sp_index"].isin(universe)].copy()
    p["lrv"] = np.log(p["rv"].where(p["rv"] > 0))
    p["lrv_fwd"] = np.log(p["rv_fwd"].where(p["rv_fwd"] > 0))
    p["ret"] = 100 * p["ret"]
    p["ret_fwd"] = 100 * p["ret_fwd"]
    p["news"] = (p["n_8k"] > 0).astype(float).where(p["n_8k"].notna())
    vol_lags = [c for c in ("abn_vol_l1", "abn_vol_l2", "abn_vol_l3") if c in p]
    extra = vol_lags + [c for c in ("vol_lastday",) if c in p]
    for c in ["abn_wiki", "abn_vol", "lrv", "ret", "mom", "abn_vol_fwd", "lrv_fwd", "ret_fwd"] + extra:
        p[c] = _winsor(p[c])
    sd_vol = p["abn_vol"].std()
    p["abn_wiki"] = p["abn_wiki"] / p["abn_wiki"].std()
    for c in ["abn_vol"] + vol_lags:  # lags on the same scale as abn_vol
        p[c] = p[c] / sd_vol
    return p.sort_values(["symbol", "week"]).reset_index(drop=True)


# --------------------------------------------------------------------------------------
# 1. fixed-effects regressions
# --------------------------------------------------------------------------------------

RICH_VOLUME = ["abn_vol", "abn_vol_l1", "abn_vol_l2", "abn_vol_l3", "vol_lastday"]
FE_SPECS = {
    "wiki only": ["abn_wiki"],
    "wiki + volume + controls": ["abn_wiki", "abn_vol", "lrv", "ret", "mom", "news"],
    "+ wiki x news": ["abn_wiki", "abn_vol", "lrv", "ret", "mom", "news", "wiki_x_news"],
    "wiki + rich volume + controls": ["abn_wiki"] + RICH_VOLUME + ["lrv", "ret", "mom", "news"],
}
WIKI_TERMS = ("abn_wiki", "wiki_x_news")
FE_OUTCOMES = {"abn_vol_fwd": "abnormal volume t+1", "lrv_fwd": "log realised vol t+1", "ret_fwd": "return t+1 (%)"}


def fe_regression(d: pd.DataFrame, y: str, xs: list[str]) -> pd.DataFrame:
    d = d.dropna(subset=[y] + xs)
    g1 = pd.factorize(d["symbol"])[0]
    g2 = pd.factorize(d["week"])[0]
    Z = demean_2way(d[[y] + xs].to_numpy(), g1, g2)
    yv, X = Z[:, 0], Z[:, 1:]
    b = np.linalg.lstsq(X, yv, rcond=None)[0]
    e = yv - X @ b
    se = np.sqrt(np.diag(cluster_cov(X, e, g1, g2)))
    r2 = 1 - (e @ e) / (yv @ yv)
    # Within R2 lost when the Wikipedia terms are dropped (same sample).
    keep = [i for i, x in enumerate(xs) if x not in WIKI_TERMS]
    if len(keep) < len(xs):
        if keep:
            e0 = yv - X[:, keep] @ np.linalg.lstsq(X[:, keep], yv, rcond=None)[0]
            r2_0 = 1 - (e0 @ e0) / (yv @ yv)
        else:
            r2_0 = 0.0
        gain = r2 - r2_0
    else:
        gain = np.nan
    return pd.DataFrame({"variable": xs, "coef": b, "se": se, "t": b / se, "n": len(d),
                         "stocks": g1.max() + 1, "weeks": g2.max() + 1, "within_r2": r2,
                         "r2_gain_wiki": gain})


def run_fe(d: pd.DataFrame) -> pd.DataFrame:
    d = d.copy()
    d["wiki_x_news"] = d["abn_wiki"] * d["news"]
    rows = []
    for y, ylab in FE_OUTCOMES.items():
        for spec, xs in FE_SPECS.items():
            rows.append(fe_regression(d, y, xs).assign(outcome=ylab, spec=spec))
    return pd.concat(rows, ignore_index=True)


# --------------------------------------------------------------------------------------
# 2. panel VAR
# --------------------------------------------------------------------------------------

def var_data(d: pd.DataFrame, variables=VARS, lags: int = LAGS) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Two-way demeaned Y (n x k) and stacked lags X (n x k*lags), rows with all lags on
    consecutive weeks; also stock and week codes."""
    d = d.dropna(subset=variables).copy()
    g1 = pd.factorize(d["symbol"])[0]
    g2 = pd.factorize(d["week"])[0]
    d[variables] = demean_2way(d[variables].to_numpy(), g1, g2)
    grp = d.groupby("symbol")
    ok = pd.Series(True, index=d.index)
    lagged = []
    for L in range(1, lags + 1):
        ok &= (d["week"] - grp["week"].shift(L)) == pd.Timedelta(days=7 * L)
        lagged.append(grp[variables].shift(L).to_numpy())
    ok = ok.to_numpy()
    X = np.hstack(lagged)[ok]
    Y = d[variables].to_numpy()[ok]
    return Y, X, pd.factorize(d["symbol"])[0][ok], pd.factorize(d["week"])[0][ok]


def fit_var(Y: np.ndarray, X: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """OLS per equation (all share X). Returns B (k*lags x k), residuals, residual covariance."""
    B = np.linalg.lstsq(X, Y, rcond=None)[0]
    E = Y - X @ B
    return B, E, E.T @ E / len(E)


def irf(B: np.ndarray, sigma: np.ndarray, horizon: int = HORIZON, order: list[int] | None = None) -> np.ndarray:
    """Orthogonalised impulse responses: out[h, response, shock] for a one-SD shock.
    `order` = Cholesky ordering of the variables (default: as given)."""
    k = sigma.shape[0]
    lags = B.shape[0] // k
    A = [B[L * k:(L + 1) * k].T for L in range(lags)]        # y_t = sum A_L y_t-L
    order = list(range(k)) if order is None else order
    P = np.zeros((k, k))
    S = sigma[np.ix_(order, order)]
    P[np.ix_(order, order)] = np.linalg.cholesky(S)
    Psi = [np.eye(k)]
    for h in range(1, horizon + 1):
        Psi.append(sum(A[L - 1] @ Psi[h - L] for L in range(1, min(h, lags) + 1)))
    return np.stack([m @ P for m in Psi])


def granger(B: np.ndarray, X: np.ndarray, E: np.ndarray, g1, g2, variables=VARS) -> pd.DataFrame:
    """Wald tests (two-way clustered) that all lags of `cause` are zero in `effect`'s equation."""
    k = len(variables)
    lags = X.shape[1] // k
    rows = []
    for j, eff in enumerate(variables):
        V = cluster_cov(X, E[:, j], g1, g2)
        for i, cause in enumerate(variables):
            if i == j:
                continue
            idx = [L * k + i for L in range(lags)]
            b = B[idx, j]
            W = float(b @ np.linalg.pinv(V[np.ix_(idx, idx)]) @ b)
            rows.append({"cause": cause, "effect": eff, "lag1_coef": b[0], "sum_coef": b.sum(),
                         "wald": W, "p": chi2.sf(W, lags)})
    return pd.DataFrame(rows)


def bootstrap_irf(Y, X, g1, n_boot: int = N_BOOT, seed: int = 0, order=None) -> np.ndarray:
    """IRFs re-estimated on stock-cluster bootstrap samples: (n_boot, H+1, k, k)."""
    rng = np.random.default_rng(seed)
    idx_of = pd.Series(np.arange(len(g1))).groupby(g1).indices
    stocks = np.array(list(idx_of))
    out = []
    for _ in range(n_boot):
        pick = rng.choice(stocks, len(stocks), replace=True)
        rows = np.concatenate([idx_of[s] for s in pick])
        B, _, S = fit_var(Y[rows], X[rows])
        out.append(irf(B, S, order=order))
    return np.stack(out)


def run_var(d: pd.DataFrame, n_boot: int = N_BOOT) -> dict[str, pd.DataFrame]:
    Y, X, g1, g2 = var_data(d)
    B, E, S = fit_var(Y, X)
    gr = granger(B, X, E, g1, g2)
    k = len(VARS)
    irfs = []
    for oname, order in (("attention first", list(range(k))), ("attention last", [2, 3, 1, 0])):
        point = irf(B, S, order=order)
        boot = bootstrap_irf(Y, X, g1, n_boot, order=order)
        lo, hi = np.percentile(boot, [5, 95], axis=0)
        for s, shock in enumerate(VARS[:2]):                  # shocks to the two attention measures
            for r, resp in enumerate(VARS):
                for h in range(HORIZON + 1):
                    irfs.append({"ordering": oname, "shock": shock, "response": resp, "week": h,
                                 "irf": point[h, r, s], "lo90": lo[h, r, s], "hi90": hi[h, r, s]})
    return {"granger": gr.assign(n=len(Y), stocks=g1.max() + 1), "irf": pd.DataFrame(irfs)}


# --------------------------------------------------------------------------------------
# 3. per-stock Granger tests
# --------------------------------------------------------------------------------------

def granger_f(Y: np.ndarray, X: np.ndarray, eff: int, cause: int, k: int) -> float:
    """p-value of the F-test that all lags of `cause` are zero in `eff`'s equation (with constant)."""
    lags = X.shape[1] // k
    Xc = np.column_stack([np.ones(len(X)), X])
    drop = [1 + L * k + cause for L in range(lags)]
    keep = [c for c in range(Xc.shape[1]) if c not in drop]
    y = Y[:, eff]
    rss_u = np.sum((y - Xc @ np.linalg.lstsq(Xc, y, rcond=None)[0]) ** 2)
    Xr = Xc[:, keep]
    rss_r = np.sum((y - Xr @ np.linalg.lstsq(Xr, y, rcond=None)[0]) ** 2)
    df2 = len(y) - Xc.shape[1]
    F = ((rss_r - rss_u) / lags) / (rss_u / df2)
    return float(f_dist.sf(F, lags, df2))


GRANGER_PAIRS = [("abn_wiki", "lrv"), ("abn_wiki", "abn_vol"), ("abn_wiki", "ret"),
                 ("abn_vol", "lrv"), ("lrv", "abn_wiki"), ("ret", "abn_wiki"), ("abn_vol", "abn_wiki")]


def per_stock_granger(d: pd.DataFrame, min_weeks: int = 150) -> pd.DataFrame:
    """Each stock's own VAR (no week effects; market moves are left in). Share rejecting at 5%."""
    k = len(VARS)
    pv = {pair: [] for pair in GRANGER_PAIRS}
    for sym, g in d.dropna(subset=VARS).groupby("symbol"):
        g = g.sort_values("week")
        ok = np.ones(len(g), bool)
        lagged = []
        for L in range(1, LAGS + 1):
            ok &= ((g["week"] - g["week"].shift(L)) == pd.Timedelta(days=7 * L)).to_numpy()
            lagged.append(g[VARS].shift(L).to_numpy())
        if ok.sum() < min_weeks:
            continue
        Y, X = g[VARS].to_numpy()[ok], np.hstack(lagged)[ok]
        for c, e in GRANGER_PAIRS:
            pv[(c, e)].append(granger_f(Y, X, VARS.index(e), VARS.index(c), k))
    return pd.DataFrame([{"cause": c, "effect": e, "stocks": len(p),
                          "reject_5%_share": float(np.mean(np.array(p) < SIG)),
                          "median_p": float(np.median(p))} for (c, e), p in pv.items()])


# --------------------------------------------------------------------------------------
# report
# --------------------------------------------------------------------------------------

def append_report(path, groups: dict | None = None, n_boot: int = N_BOOT) -> dict[str, pd.DataFrame]:
    from .volatility import GROUPS

    groups = groups or GROUPS
    fe, gr, ir, ps = [], [], [], []
    for name, u in groups.items():
        d = load(u)
        fe.append(run_fe(d).assign(universe=name))
        v = run_var(d, n_boot)
        gr.append(v["granger"].assign(universe=name))
        ir.append(v["irf"].assign(universe=name))
        ps.append(per_stock_granger(d).assign(universe=name))
    fe, gr, ir, ps = (pd.concat(x, ignore_index=True) for x in (fe, gr, ir, ps))
    out = path.parent
    fe.to_csv(out / "panel_fe_v6.csv", index=False)
    gr.to_csv(out / "panel_var_granger_v6.csv", index=False)
    ir.to_csv(out / "panel_var_irf_v6.csv", index=False)
    ps.to_csv(out / "per_stock_granger_v6.csv", index=False)

    def md(df):
        return df.to_markdown(index=False, floatfmt=".4f")

    fet = fe[fe["variable"].isin(["abn_wiki", "abn_vol", "vol_lastday", "wiki_x_news"])][
        ["universe", "outcome", "spec", "variable", "coef", "t", "n", "within_r2", "r2_gain_wiki"]]
    irt = ir[(ir["week"].isin([0, 1, 2, 4])) & (ir["shock"] == "abn_wiki")]
    lines = [
        "",
        "# Panel econometrics, weekly (v6)",
        "",
        "Weekly panel (Fri..Thu attention, trade at Friday close). Attention measures in units of one "
        "standard deviation; all variables winsorized 1/99%; `lrv` = log weekly realised volatility; "
        "`ret` in %; `news` = any 8-K in the attention window.",
        "",
        "## 7. Two-way fixed effects (stock + week), SE clustered by stock and week",
        "",
        "'rich volume' adds three lags of abnormal volume and the last-day volume of the window "
        "(`vol_lastday`). `r2_gain_wiki` = within R2 lost when the Wikipedia terms are dropped, "
        "i.e. what Wikipedia adds beyond the other regressors.",
        "", md(fet), "",
        f"## 8. Panel VAR({LAGS}) in [abn_wiki, abn_vol, lrv, ret], stock and week effects removed",
        "",
        "Granger Wald tests (two-way clustered), H0: all lags of `cause` are zero in `effect`'s equation.",
        "", md(gr[["universe", "cause", "effect", "lag1_coef", "sum_coef", "wald", "p", "n", "stocks"]]), "",
        f"Orthogonalised responses to a one-SD Wikipedia shock, 90% stock-bootstrap bands ({n_boot} draws). "
        "'attention first' lets attention move volume, volatility and returns in the same week; "
        "'attention last' attributes all same-week co-movement to the market variables, so its week-0 "
        "responses are zero by construction and only the later weeks are informative.",
        "", md(irt[["universe", "ordering", "response", "week", "irf", "lo90", "hi90"]]), "",
        "## 9. Per-stock Granger tests (each stock's own VAR, no week effects)",
        "",
        f"Share of stocks rejecting no-causality at {SIG:.0%}; about 5% expected if there is no effect.",
        "", md(ps[["universe", "cause", "effect", "stocks", "reject_5%_share", "median_p"]]), "",
    ]
    with open(path, "a", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    return {"fe": fe, "granger": gr, "irf": ir, "per_stock": ps}
