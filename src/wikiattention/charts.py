"""Static charts for the risk write-up (PNG, light background, from the v6 CSVs in reports/).

    uv run python -m wikiattention charts
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK2 = "#52514e"
GRID = "#e4e3df"
S1, S2 = "#2a78d6", "#eb6834"          # categorical slots 1-2 (validated pair)
UNIVERSES = ["S&P 500", "S&P 400+600"]

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "text.color": INK, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "font.size": 9,
    "axes.titlesize": 10, "axes.axisbelow": True, "axes.titleweight": "bold", "legend.frameon": False,
})


def _save(fig, path: Path) -> Path:
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return path


def irf_chart(rep: Path) -> Path:
    """Responses of volume and volatility to a one-SD Wikipedia shock, both Cholesky orderings."""
    ir = pd.read_csv(rep / "panel_var_irf_v6.csv")
    ir = ir[ir["shock"] == "abn_wiki"]
    resp = {"abn_vol": "Abnormal volume (SD)", "lrv": "Log realised volatility"}
    fig, axes = plt.subplots(2, 2, figsize=(8, 5.2), sharex=True)
    for i, u in enumerate(UNIVERSES):
        for j, (r, lab) in enumerate(resp.items()):
            ax = axes[i, j]
            for o, c in (("attention first", S1), ("attention last", S2)):
                s = ir[(ir["universe"] == u) & (ir["response"] == r) & (ir["ordering"] == o)].sort_values("week")
                ax.fill_between(s["week"], s["lo90"], s["hi90"], color=c, alpha=0.15, linewidth=0)
                ax.plot(s["week"], s["irf"], color=c, linewidth=2, marker="o", markersize=4,
                        markeredgecolor=SURFACE, markeredgewidth=1, label=o)
            ax.axhline(0, color=INK2, linewidth=0.8)
            ax.set_title(f"{u}: {lab}", loc="left")
            if i == 1:
                ax.set_xlabel("Weeks after the shock")
    axes[0, 0].legend(loc="upper right")
    fig.suptitle("Response to a one-SD Wikipedia attention shock (panel VAR, 90% bootstrap bands)",
                 x=0.01, ha="left", fontsize=11, fontweight="bold")
    fig.tight_layout()
    return _save(fig, rep / "fig_irf.png")


def vol_dm_chart(rep: Path) -> Path:
    """QLIKE change from adding volume to HAR, and Wikipedia on top, by period and sample."""
    dm = pd.read_csv(rep / "vol_dm_v6.csv")
    dm = dm[dm["loss"] == "QLIKE"]
    periods = ["2018-2023", "holdout 2024-2026"]
    comps = {"HAR-V vs HAR": "Adding volume to HAR", "HAR-VW vs HAR-V": "Adding Wikipedia on top of volume"}
    fig, axes = plt.subplots(2, 2, figsize=(8, 5.2), sharey="row")
    w = 0.36
    for i, (cmp_, title) in enumerate(comps.items()):
        for j, u in enumerate(UNIVERSES):
            ax = axes[i, j]
            for k, (smp, c) in enumerate((("all days", S1), ("excl. jump days", S2))):
                s = dm[(dm["comparison"] == cmp_) & (dm["universe"] == u) & (dm["sample"] == smp)]
                s = s.set_index("period").loc[periods]
                x = [p + (k - 0.5) * (w + 0.03) for p in range(len(periods))]
                ax.bar(x, s["loss_change_%"], width=w, color=c, label=smp, edgecolor=SURFACE, linewidth=1)
                for xi, (v, t) in zip(x, zip(s["loss_change_%"], s["DM_t"])):
                    ax.annotate(f"t={t:.1f}", (xi, v), xytext=(0, 3 if v >= 0 else -3),
                                textcoords="offset points", ha="center",
                                va="bottom" if v >= 0 else "top", fontsize=7, color=INK2)
            ax.axhline(0, color=INK2, linewidth=0.8)
            ax.grid(axis="x", visible=False)
            ax.set_xticks(range(len(periods)), ["2018–2023", "Holdout 2024–26"])
            ax.set_title(f"{title}\n{u}", loc="left")
            ax.margins(y=0.25)
            if j == 0:
                ax.set_ylabel("QLIKE change, % (below 0 = better)")
    axes[0, 0].legend(loc="lower left")
    fig.tight_layout()
    return _save(fig, rep / "fig_vol_dm.png")


def var_backtest_chart(rep: Path, alpha: float = 0.01) -> Path:
    """Share of stocks failing Christoffersen conditional coverage at 1% VaR, full OOS period."""
    bt = pd.read_csv(rep / "var_backtests_v6.csv")
    bt = bt[(bt["period"] == "OOS 2018-2026") & (bt["alpha"].round(4) == alpha)]
    order = ["HAR", "HAR-V", "HAR-VW", "GARCH", "GARCH-V", "GARCH-VW", "HS"]
    fig, axes = plt.subplots(1, 2, figsize=(8, 3.2), sharey=True, sharex=True)
    for ax, u in zip(axes, UNIVERSES):
        s = bt[bt["universe"] == u].set_index("model").loc[order]
        ax.barh(range(len(order)), s["reject_cc_%"], color=S1, height=0.6)
        for y, v in enumerate(s["reject_cc_%"]):
            ax.annotate(f"{v:.0f}%", (v, y), xytext=(3, 0), textcoords="offset points",
                        va="center", fontsize=7, color=INK2)
        ax.axvline(5, color=INK2, linewidth=1, linestyle="--")
        ax.set_yticks(range(len(order)), order)
        ax.grid(axis="y", visible=False)
        ax.set_title(u, loc="left")
        ax.set_xlabel("Stocks rejected, %")
    axes[0].invert_yaxis()                            # shared y: invert once, HAR on top
    fig.suptitle(f"{alpha:.0%} VaR: share of stocks failing the conditional-coverage backtest, 2018–2026"
                 + "\n(dashed line: 5% expected for a correct model)",
                 x=0.01, ha="left", fontsize=11, fontweight="bold")
    fig.tight_layout()
    return _save(fig, rep / "fig_var_backtest.png")


def build(rep: Path) -> list[Path]:
    return [irf_chart(rep), vol_dm_chart(rep), var_backtest_chart(rep)]
