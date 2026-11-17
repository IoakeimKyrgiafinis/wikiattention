# wikiattention

Does investor attention, measured by **Wikipedia page views** or **abnormal trading volume**, predict
next-week returns, volume and volatility of S&P 500 stocks, and of mid and small caps (S&P 400 / 600)?
And does Wikipedia add anything beyond volume? (Google searches were planned as a third measure but dropped; see limitations.)

Builds on Moat et al. (2013, *Sci. Rep.* 3:1801) and Pyun (2024, SSRN 5172055); see the plan below.

## Setup

```bash
uv sync
```

Optionally tell Wikimedia how to reach you (recommended by their API policy):

```bash
export WIKI_CONTACT="https://github.com/<you>"   # PowerShell: $env:WIKI_CONTACT="..."
```

## Data pipeline

```bash
uv run python -m wikiattention universe    # point-in-time membership: S&P 500 (fja05680/sp500), S&P 400/600 (list-page revisions)
uv run python -m wikiattention mapping     # ticker -> Wikipedia article, from monthly revisions of each list page
uv run python -m wikiattention pageviews   # daily views per article incl. redirects (incremental)
uv run python -m wikiattention prices      # daily OHLCV from Yahoo, old tickers resolved to current symbols
uv run python -m wikiattention factors     # daily Fama-French 5 + momentum + short-term reversal
uv run python -m wikiattention shares      # current shares outstanding (approximate size)
uv run python -m wikiattention edgar       # SEC 8-K filings per company (news control; item 2.02 = earnings)
uv run python -m wikiattention liquidity   # weekly dollar volume / volatility for the trading-cost model
uv run python -m wikiattention panel       # weekly stock panel + weekly market/factor returns
uv run python -m wikiattention earnings    # earnings events (8-K item 2.02) with announcement returns and attention
uv run python -m wikiattention volatility  # daily variance proxy, rolling HAR and GARCH(-X) forecasts with/without attention, VaR/ES by filtered historical simulation
uv run python -m wikiattention risk        # volatility DM tests + VaR/ES backtests (Kupiec, Christoffersen, McNeil-Frey),
                                           # two-way FE panel regressions, panel VAR (Granger, IRFs) -> reports/risk_v6.md
uv run python -m wikiattention charts      # figures for reports/writeup_risk.md
```

### Weekly panel (`data/processed/panel_weekly.parquet`)

One row per company article per Friday `week` (the trade date), for members of the S&P 500, 400
or 600 that week; `sp_index` says which (a company in two indexes in one week keeps the larger).

| Column | Meaning |
|---|---|
| `views`, `abn_wiki` | Wikipedia views Fri..Thu before the trade date; abnormal = log(1+x) - median of previous 8 weeks |
| `volume`, `dollar_vol`, `abn_vol` | Share volume over the same Fri..Thu window; abnormal as above |
| `ret`, `rv` | Return / realized volatility of the week ending at the trade date (known at trade time) |
| `mom`, `rv_past4`, `log_mcap` | Controls: weeks t-52..t-5 return, 4-week realized vol, approx. log market cap |
| `n_8k`, `earn_8k`, `other_8k` | 8-K filings in the same Fri..Thu window (all / earnings item 2.02 / other); after-close filings count from the next day |
| `ret_fwd`, `rv_fwd`, `abn_vol_fwd` | Next week's return, realized vol and abnormal volume (outcomes) |

`abn_wiki` is missing when the baseline is below ~10 views/day (new articles) and around the breaks
listed in `data/manual/wiki_breaks.csv` (article splits such as Facebook -> Meta Platforms, and F5's
bot plateau). `market_weekly.parquet` holds SPY and compounded factor returns on the same weeks.

Wikimedia throttles clients without contact details: put an email or URL in a git-ignored
`.wikicontact` file in the project root (or set `WIKI_CONTACT`). SEC EDGAR requires a contact in the
User-Agent too: it is read from `SEC_CONTACT`, a git-ignored `.seccontact`, or else `.wikicontact`.

Outputs (git-ignored, all re-creatable):

| File | Contents |
|---|---|
| `data/processed/sp500_intervals.parquet` | ticker, start, end of each membership spell |
| `data/processed/ticker_page_map.parquet` | ticker spell -> canonical article, source, agreement |
| `data/raw/title_views.parquet` | daily views per exact title (article and each redirect) |
| `data/processed/page_views.parquet` | daily views per article (sum over article + redirects) |

`data/manual/mapping_overrides.csv` (`ticker,title`) fixes any mapping by hand and is version-controlled.

## Design choices

- **Ticker -> page**: taken from what Wikipedia editors linked on *List of S&P 500 companies* each
  month since 2015, then resolved to today's article title. The most recent link during the
  ticker's membership wins; disagreements are kept in `alternatives` for review.
- **Renames**: views via redirects (including former titles after page moves) are summed, so e.g.
  `Facebook, Inc.` -> `Meta Platforms` is one continuous series. Per-title series are kept for audits.
- **Bots**: `agent=user` excludes known spiders and (since 2020) automated traffic.

## Plan

1. Data: membership, mapping, pageviews, prices/volume (yfinance), Fama-French factors.
   (Google Trends dropped, see limitations.)
2. Signals: abnormal log attention = log(week) - median log(previous 8 weeks), lagged; for Wikipedia
   and volume.
3. Tests: Pyun-style weekly long-short sorts with factor alphas (incl. short-term reversal);
   Fama-MacBeth horse race of the three measures; attention -> next-week volume and volatility;
   Moat-style aggregate-views market timing on SPY. Holdout 2024-2026.

## Known limitations

- Yahoo keeps no history for delisted/acquired firms: ~77% of 2015 members have prices, rising to
  ~99% by 2026 (survivorship bias, strongest early in the sample). Old tickers are matched to current
  symbols via the article mapping (FB -> META etc.) only when the history covers >= 90% of the spell.
- Yahoo's adjusted prices are occasionally wrong around spin-offs; `prices.daily_returns` falls back to
  the unadjusted return when the two differ by > 2 pp (this also drops special dividends > 2%).
- Bot traffic: `agent=user` misses some automated traffic (e.g. F5, Inc. 2018-08..2022-08 at ~100x
  normal levels; excluded via `wiki_breaks.csv`). Shorter bursts (e.g. Diamondback, Ventas in 2024Q3)
  remain; analyses winsorize `abn_wiki`. A desktop/mobile split would detect bots systematically.
- Overall Wikipedia traffic declines after 2021; aggregate (market-timing) signals must be detrended.
- Size uses current share counts.
- S&P 400/600 membership is rebuilt from the constituents table of the first revision of each month
  of *List of S&P 400 companies* / *List of S&P 600 companies*: one-month precision, only as accurate
  as editors kept the lists. Snapshots listing < 90% or > 110% of the expected count are dropped;
  one-month absences are bridged. The S&P 600 page (created 2018-08) listed ~990 companies until
  2021-02, so the S&P 600 sample starts 2021-03.
- **Google Trends was dropped** (2026-11-16): the unofficial `pytrends` client was throttled after
  ~23 of ~1,600 requests and stayed blocked for over an hour. `google.py` is kept (cached, resumable,
  saves after every request) in case access improves, e.g. via Google's official Trends API; the
  panel and analysis run without it (`abn_google` is empty).
