# Wikipedia attention, trading and risk forecasting

**Does public attention to a company, measured by visits to its Wikipedia article, help predict
its stock's returns, trading volume, volatility or risk of large losses?**

This project tests that question on S&P 500, S&P 400 (mid cap) and S&P 600 (small cap) stocks
from 2015 to 2026, using only free data. It approaches it from two sides:

- **Trading:** can attention be turned into a profitable strategy?
- **Risk management:** does attention make volatility, Value-at-Risk (VaR) and Expected Shortfall
  (ES) forecasts more accurate?

Wikipedia is always compared with **abnormal trading volume**, the classic attention measure, and
controlled for **company news** (SEC 8-K filings). The years 2024–2026 are kept as an
out-of-sample **holdout**.

📄 **[Draft paper](reports/writeup_risk.md)** · 📘 **[Full methodology guide](docs/methodology.md)** ·
📊 **[All result tables](reports/risk_v6.md)**

---

## Key findings

1. **Attention adds almost nothing beyond trading volume, and does not predict returns.** On its
   own, Wikipedia predicts next week's volume strongly (t ≈ 19). Once recent volume is controlled
   for, about 85% of that effect disappears. The remainder is statistically robust (t ≈ 5–7, also
   with three volume lags and last-day volume) but economically negligible: one SD of abnormal
   views means about 0.5% more volume next week. It raises the out-of-sample R² of a volume
   forecast by about 0.02 percentage points (22.00% → 22.02%). Wikipedia does not robustly
   predict returns, and the best gross strategy (+5.8% a year in mid and small caps) turns into
   about −9.5% a year after realistic trading costs.
2. **Volume improves volatility forecasts; Wikipedia adds little beyond it.** A HAR model with
   abnormal volume beats the plain model for 80–93% of stocks (Diebold-Mariano t up to −7).
   Adding Wikipedia on top changes forecast error by less than ±1% on average.
3. **Volume-based VaR is well calibrated; plain historical simulation is not.** HAR-based VaR via
   filtered historical simulation passes the coverage backtests for most stocks. Plain historical
   simulation fails the conditional-coverage test for 39–69% of stocks.
4. **Risk leads attention more than attention leads risk.** In a weekly panel VAR, high volatility
   predicts later Wikipedia attention, and attention predicts later trading volume. Attention does
   not predict volatility or returns. Most of the link is same-week co-movement around the same
   events.
5. **A possible niche:** in the 2024–26 holdout, Wikipedia slightly improves 1% VaR forecasts
   (about 0.2%, t ≈ −3.5). This was absent in 2018–23, so it is a hypothesis, not a finding.

**In one sentence:** Wikipedia views are a noisy record of the same news shocks that drive trading
volume and volatility. The useful part is already in volume, so free Wikipedia data neither makes
money nor meaningfully improves volume or risk forecasts.

This is a careful negative result: the project tests a popular claim (Moat et al. 2013) under
point-in-time data, a holdout, trading costs and a strong volume baseline, and finds that it does
not survive.

---

## Results in pictures

### Volatility forecasts: volume helps, Wikipedia does not

![QLIKE change from adding volume to HAR, and Wikipedia on top of volume](reports/fig_vol_dm.png)

Out-of-sample change in forecast loss (QLIKE). Bars below zero mean the richer model is better;
labels are Diebold-Mariano t-statistics. Top row: adding abnormal volume to HAR. Bottom row: adding
Wikipedia views on top of volume. "Excl. jump days" removes the 0.2–0.3% of days with extreme moves
(earnings crashes, takeovers).

### VaR backtests: volatility-scaled models vs plain historical simulation

![Share of stocks failing the conditional-coverage backtest at 1% VaR](reports/fig_var_backtest.png)

Share of stocks whose 1% VaR fails Christoffersen's conditional-coverage test, 2018–2026. A correct
model would fail for about 5% of stocks by chance. Historical simulation's breaches cluster after
volatility jumps.

### Who leads whom: impulse responses from the panel VAR

![Impulse responses of volume and volatility to a Wikipedia shock](reports/fig_irf.png)

Response to a one-standard-deviation surprise in Wikipedia attention, with 90% bootstrap bands.
With attention ordered first, it raises volume for several weeks. With attention ordered last (no
same-week credit), the lagged effect is small, so most of the link happens within the same week.
Volatility responds only in the same week.

---

## Main numbers

**Next-week volume forecasts** (out of sample, cross-sectional R², same stock-weeks for all models):

| Universe | Volume this week | + Wikipedia | Rich volume (this week, 3 lags, last day) | + Wikipedia |
|---|---|---|---|---|
| S&P 500 | 19.54% | 19.57% | **22.00%** | 22.02% |
| S&P 400+600 | 20.03% | 20.05% | **22.77%** | 22.79% |

A better use of free market data (last-day volume and volume lags) adds about 2.5 points of R²;
Wikipedia adds about 0.02.

**Volatility forecasting** (out of sample, 2018–2026, 1.88 million stock-days, 1,286 stocks).
Average QLIKE, lower is better:

| Universe | HAR | HAR + volume | HAR + volume + Wikipedia | GARCH | GARCH + volume | GARCH + volume + Wikipedia |
|---|---|---|---|---|---|---|
| S&P 500 | 0.460 | **0.447** | **0.447** | 0.525 | 0.546 | 0.547 |
| S&P 400+600 | 0.485 | **0.475** | 0.479 | 0.550 | 0.559 | 0.559 |

**1% VaR backtests** (2018–2026), share of stocks rejected at 5%:

| Model | S&P 500 breach rate | Kupiec | Cond. coverage | S&P 400+600 breach rate | Kupiec | Cond. coverage |
|---|---|---|---|---|---|---|
| HAR + volume | 1.3% | 8.4% | 13.3% | 1.2% | 5.9% | 10.9% |
| GARCH + volume | 1.3% | 11.5% | 19.9% | 1.2% | 10.4% | 15.7% |
| Historical simulation | 1.5% | 39.6% | 68.6% | 1.3% | 19.9% | 39.2% |

**Panel Granger tests** (weekly, stock and week effects removed, two-way clustered p-values,
S&P 500 / S&P 400+600):

| Direction | p-value | Meaning |
|---|---|---|
| Wikipedia → volume | < 0.001 / < 0.001 | Significant but tiny (see volume forecasts above) |
| Wikipedia → volatility | 0.07 / 0.67 | No effect |
| Wikipedia → return | 0.24 / 0.19 | No effect |
| Volatility → Wikipedia | < 0.001 / < 0.001 | Turbulence draws readers |

---

## What was done

The project ran in four phases. Each is explained in detail in the
[methodology guide](docs/methodology.md).

| Phase | Question | Methods |
|---|---|---|
| 1. Data | Build a clean, point-in-time dataset from free sources | Index membership reconstruction, ticker-to-article mapping, redirect-aware page views, bot and break filtering, 8-K news timing |
| 2. Returns | Does attention predict returns? | Long-short portfolio sorts, factor alphas (FF5 + momentum + reversal), Fama-MacBeth regressions, interactions, double sorts, news split, Moat et al. (2013) market timing |
| 3. Profitability | Can it be made to pay? | Trading-cost model (spread + square-root impact), out-of-sample volume forecasts, earnings announcement premium, post-earnings drift |
| 4. Risk | Does attention improve risk forecasts? | HAR and GARCH-X volatility models, QLIKE and Diebold-Mariano tests, VaR/ES by filtered historical simulation, Kupiec / Christoffersen / McNeil-Frey backtests, tick and FZ0 scoring, two-way fixed effects, panel VAR with Granger tests and impulse responses |

**Safeguards:** strict timing so no information is used before it was available, point-in-time
index membership, a 2024–26 holdout, results checked across universes, periods and loss functions,
share-of-stocks statistics so a few stocks can't drive results, Newey-West and two-way clustered
standard errors, and 51 unit tests.

---

## Data

| Component | Source | Notes |
|---|---|---|
| Index membership | S&P 500: [fja05680/sp500](https://github.com/fja05680/sp500); S&P 400/600: monthly revisions of Wikipedia list pages | Point in time; S&P 600 from 2021-03 |
| Ticker → article | Links on the list pages, resolved through redirects and page moves | Manual overrides in `data/manual/mapping_overrides.csv` |
| Page views | Wikimedia REST API, `agent=user`, article plus all redirects | Known breaks and bot episodes in `data/manual/wiki_breaks.csv` |
| Prices and volume | Yahoo Finance via `yfinance` | Old tickers resolved to current symbols |
| Factors | Ken French data library | FF5, momentum, short-term reversal |
| News | SEC EDGAR 8-K filings | Item 2.02 = earnings; after-close filings dated the next day |

Final datasets: 548,466 stock-weeks (weekly panel) and 3.87 million stock-days (daily volatility data).

---

## Reproducing the results

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

Wikimedia and SEC EDGAR ask clients to identify themselves. Put an email address or URL in a
git-ignored `.wikicontact` file in the project root (or set `WIKI_CONTACT`). For SEC requests it is
read from `SEC_CONTACT`, a git-ignored `.seccontact`, or else `.wikicontact`.

Run the steps in order (`all` runs everything; the downloads take several hours the first time and
are cached afterwards):

```bash
uv run python -m wikiattention universe    # point-in-time membership: S&P 500, 400, 600
uv run python -m wikiattention mapping     # ticker -> Wikipedia article
uv run python -m wikiattention pageviews   # daily views per article incl. redirects (incremental)
uv run python -m wikiattention prices      # daily OHLCV from Yahoo
uv run python -m wikiattention factors     # Fama-French 5 + momentum + short-term reversal
uv run python -m wikiattention shares      # current shares outstanding (approximate size)
uv run python -m wikiattention edgar       # SEC 8-K filings (news control)
uv run python -m wikiattention liquidity   # weekly liquidity measures for the trading-cost model
uv run python -m wikiattention panel       # weekly stock panel + market/factor returns
uv run python -m wikiattention earnings    # earnings events with announcement returns and attention
uv run python -m wikiattention analysis    # return-side tests -> reports/results_v5.md
uv run python -m wikiattention volatility  # HAR / GARCH-X forecasts and VaR/ES (tens of minutes)
uv run python -m wikiattention risk        # risk-side tests -> reports/risk_v6.md
uv run python -m wikiattention charts      # figures -> reports/fig_*.png
uv run pytest                              # 51 unit tests
```

Downloaded and processed data go to `data/` (git-ignored, all re-creatable). Hand-curated files in
`data/manual/` are version-controlled.

---

## Repository guide

| Path | Contents |
|---|---|
| `src/wikiattention/universe.py`, `mapping.py`, `wiki.py`, `prices.py`, `factors.py`, `edgar.py` | Data collection |
| `src/wikiattention/panel.py` | Weekly panel and attention measures |
| `src/wikiattention/analysis.py` | Return-side tests (sorts, Fama-MacBeth, news, Moat) |
| `src/wikiattention/liquidity.py`, `earnings.py` | Trading-cost model and earnings strategies |
| `src/wikiattention/volatility.py` | Variance proxy, HAR and GARCH-X forecasts, Diebold-Mariano evaluation |
| `src/wikiattention/risk.py` | VaR/ES, backtests, scoring functions |
| `src/wikiattention/panel_models.py` | Two-way fixed effects, panel VAR, Granger tests, impulse responses |
| `src/wikiattention/charts.py` | Figures |
| `reports/writeup_risk.md` | Draft paper |
| `reports/risk_v6.md` | Full risk-side tables (+ CSVs) |
| `reports/results_v1.md` … `results_v5.md` | Return-side results, in the order they were produced |
| `docs/methodology.md` | Plain-language explanation of every method |
| `tests/` | Unit tests |

---

## Limitations

- **No intraday data:** daily volatility is measured from the daily range plus the overnight gap,
  which is noisier than intraday realised variance.
- **Survivorship bias:** Yahoo has no history for most delisted firms. About 77% of 2015 S&P 500
  members have prices, rising to about 99% by 2026.
- **S&P 400/600 membership** is rebuilt from Wikipedia list pages at monthly precision; the S&P 600
  sample starts in 2021-03.
- **Bot traffic** is filtered with `agent=user` and a list of known episodes, but shorter bursts
  remain (analyses winsorize or cap attention).
- **Size** uses current share counts.
- **Yahoo's adjusted prices** are occasionally wrong around spin-offs; returns fall back to
  unadjusted prices when the two differ by more than 2 percentage points. One residual error remains
  (KDP 2018-01-29).
- **Google Trends was dropped:** the unofficial `pytrends` client was blocked after about 23 of 1,600
  requests. `google.py` is kept in case access improves.

---

## References

The main papers this project builds on and the methods it uses:

- Moat, H. S. et al. (2013). Quantifying Wikipedia usage patterns before stock market moves. *Scientific Reports* 3:1801.
- Pyun, S. (2024). SSRN working paper 5172055.
- Da, Z., Engelberg, J. & Gao, P. (2011). In search of attention. *Journal of Finance*.
- Corsi, F. (2009). A simple approximate long-memory model of realized volatility. *Journal of Financial Econometrics*.
- Patton, A. (2011). Volatility forecast comparison using imperfect volatility proxies. *Journal of Econometrics*.
- Diebold, F. X. & Mariano, R. (1995). Comparing predictive accuracy. *Journal of Business & Economic Statistics*.
- Barone-Adesi, G., Giannopoulos, K. & Vosper, L. (1999). VaR without correlations for portfolios of derivative securities. *Journal of Futures Markets*.
- Kupiec, P. (1995); Christoffersen, P. (1998); McNeil, A. & Frey, R. (2000): VaR and ES backtests.
- Patton, A., Ziegel, J. & Chen, R. (2019). Dynamic semiparametric models for expected shortfall (and value-at-risk). *Journal of Econometrics*.
- Cameron, A. C., Gelbach, J. & Miller, D. (2011). Robust inference with multiway clustering. *Journal of Business & Economic Statistics*.

The full reference list is in the [draft paper](reports/writeup_risk.md).
