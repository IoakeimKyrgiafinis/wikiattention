"""Command line: `uv run python -m wikiattention <step>`.

Steps: universe | mapping | pageviews | prices | factors | shares | google | edgar | liquidity | panel | earnings | analysis | volatility | risk | charts | all
"""

from __future__ import annotations

import argparse


def main() -> None:
    ap = argparse.ArgumentParser(prog="wikiattention")
    ap.add_argument("step", choices=["universe", "mapping", "pageviews", "prices", "factors",
                                     "shares", "google", "edgar", "liquidity", "panel", "earnings", "analysis",
                                     "volatility", "risk", "charts", "all"])
    ap.add_argument("--refresh", action="store_true", help="re-download sources instead of using cache")
    args = ap.parse_args()

    if args.step in ("universe", "all"):
        from . import universe
        iv = universe.build_all(force=args.refresh)
        for ix, g in iv.groupby("sp_index"):
            print(f"universe {ix}: {g['ticker'].nunique()} tickers, {len(g)} membership intervals")
    if args.step in ("mapping", "all"):
        from . import mapping
        m = mapping.build(force_harvest=args.refresh)
        print("mapping:", m["source"].value_counts().to_dict())
        print(f"  {(m['agreement'] < 1).sum()} intervals where snapshots disagree (see 'alternatives')")
    if args.step in ("pageviews", "all"):
        from . import wiki
        pv = wiki.fetch_all(refresh=args.refresh)
        print(f"pageviews: {pv['page'].nunique()} pages, {pv['date'].min():%Y-%m-%d}..{pv['date'].max():%Y-%m-%d}")
    if args.step in ("prices", "all"):
        from . import prices
        px, ss = prices.build(refresh=args.refresh)
        print(f"prices: {px['symbol'].nunique()} symbols; spells with usable prices "
              f"{ss['symbol'].notna().sum()}/{len(ss)}")
    if args.step in ("factors", "all"):
        from . import factors
        f = factors.build()
        print(f"factors: {list(f.columns)} {f.index.min():%Y-%m-%d}..{f.index.max():%Y-%m-%d}")
    if args.step in ("shares", "all"):
        from . import prices
        s = prices.fetch_shares()
        print(f"shares: {s['shares'].notna().sum()}/{len(s)} symbols")
    if args.step in ("google", "all"):
        from . import google
        g = google.fetch()
        a = google.abnormal()
        print(f"google: {g['keyword'].nunique()} keywords cached, {a['abn_google'].notna().sum()} abnormal obs")
    if args.step in ("edgar", "all"):
        from . import edgar
        f = edgar.fetch(refresh=args.refresh)
        w = edgar.weekly()
        print(f"edgar: {len(f)} 8-K filings, {f['symbol'].nunique()} symbols, "
              f"{int(w['earn_8k'].sum())} earnings 8-Ks")
    if args.step in ("liquidity", "all"):
        from . import liquidity
        lq = liquidity.build()
        print(f"liquidity: {len(lq)} symbol-weeks")
    if args.step in ("panel", "all"):
        from . import panel
        p = panel.build()
        print(f"panel: {len(p)} stock-weeks, {p['week'].min():%Y-%m-%d}..{p['week'].max():%Y-%m-%d}")
    if args.step in ("earnings", "all"):
        from . import earnings
        ev = earnings.build()
        print(f"earnings: {len(ev)} announcements, {ev['symbol'].nunique()} companies")
    if args.step in ("analysis", "all"):
        from . import analysis
        from .config import ROOT
        out = ROOT / "reports" / "results_v5.md"
        analysis.report(out)
        print(f"analysis: report written to {out}")
    if args.step in ("volatility", "all"):
        from . import volatility
        d = volatility.build_daily()
        h = volatility.forecast_all()
        g = volatility.garch_all()
        print(f"volatility: {len(d)} stock-days; {len(h)} HAR and {len(g)} GARCH out-of-sample forecasts")
        from . import risk
        v = risk.build()
        print(f"VaR/ES: {len(v)} stock-day-alpha forecasts")
    if args.step in ("risk", "all"):
        from . import volatility
        from .config import ROOT
        out = ROOT / "reports" / "risk_v6.md"
        volatility.report(out)
        from . import risk
        risk.append_report(out)
        from . import panel_models
        panel_models.append_report(out)
        print(f"risk: report written to {out}")
    if args.step in ("charts", "all"):
        from . import charts
        from .config import ROOT
        for f in charts.build(ROOT / "reports"):
            print(f"chart: {f}")


if __name__ == "__main__":
    main()
