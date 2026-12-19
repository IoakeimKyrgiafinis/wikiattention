# Does investor attention improve equity risk forecasts? Evidence from Wikipedia page views

*Working paper draft, November 2026. All numbers come from `reports/risk_v6.md` and its CSV files,
reproducible with `uv run python -m wikiattention volatility` and `... risk`.*

## Abstract

Risk models for single stocks are built from market data: past returns, ranges and trading volume.
Alternative attention data are cheap and available before the market opens, which makes them a
natural candidate input. I test whether abnormal Wikipedia page views of a company improve
one-day-ahead volatility, Value-at-Risk and Expected Shortfall forecasts for S&P 500, 400 and 600
stocks (2015–2026, holdout 2024–2026). Results:

- **Volume helps.** Adding abnormal trading volume to a HAR model reduces out-of-sample QLIKE loss by
  1–3.5% (Diebold-Mariano t up to −7). It improves forecasts for 80–93% of stocks.
- **Wikipedia does not help average volatility forecasts once volume is included.** Average loss
  changes by less than ±1%, and fewer than half of the stocks improve in most samples.
- **It helps slightly in the tail, recently.** In the 2024–26 holdout, Wikipedia improves 1% VaR
  forecasts significantly (t ≈ −3.5) but by only about 0.2%. The effect is absent in 2018–23.
- **Attention follows risk more than it leads it.** In a weekly panel VAR, high volatility Granger-causes
  Wikipedia attention (p < 0.001), and attention Granger-causes trading volume (p < 0.001). Attention
  does not Granger-cause volatility or returns.
- **Its lead on volume is statistically robust but economically negligible.** Beyond a volume
  baseline with three lags and last-day volume, one SD of abnormal views predicts about 0.5% more
  volume next week (t ≈ 6) and adds about 0.02 percentage points of out-of-sample R² (22.00% →
  22.02% for the S&P 500).

For a risk manager the practical message is that market-based models with volume already absorb
almost all the information in public-attention data. Attention is at most a possible tail-event
flag; even as a volume signal it adds little once recent volume is modelled well.

---

## 1. Motivation

Attention-driven trading should raise turnover and, through order imbalance, price variability.
Earlier work used Wikipedia views to time the market (Moat et al. 2013) and to sort stocks on
attention (Pyun 2024). The risk-management question is different and practical:

> Given a standard market-data risk model, does adding attention data lower forecast error, and do
> the resulting VaR/ES numbers pass regulatory-style backtests at least as well?

This puts attention data through the tests a model-validation team would apply: out-of-sample
forecast comparison with formal tests (Diebold & Mariano 1995), coverage backtests (Kupiec 1995;
Christoffersen 1998), an Expected Shortfall backtest (McNeil & Frey 2000), and consistent scoring
functions for VaR and ES (Fissler & Ziegel 2016; Patton, Ziegel & Chen 2019).

## 2. Data

| Component | Source | Notes |
|---|---|---|
| Index membership | S&P 500: fja05680 historical constituents; S&P 400/600: monthly revisions of the Wikipedia list pages | Point-in-time. S&P 600 usable from 2021-03 |
| Ticker → article | Links on the list pages, resolved through redirects and page moves; name matching checked against exchange tickers in the article | Manual overrides version-controlled |
| Page views | Wikimedia REST API, `agent=user`, article plus all redirects | Known bot episodes excluded |
| Prices and volume | Yahoo Finance daily OHLCV, adjusted closes | Survivorship bias: about 77% of 2015 members have prices, about 99% by 2026 |
| Company news | SEC EDGAR 8-K filings (item 2.02 = earnings) | After-close filings dated the next day |

The daily volatility dataset has 3.87 million stock-days for 1,424 stocks (2015-02..2026-11). The
model comparison uses 1.88 million out-of-sample stock-days for 1,286 index-member stocks
(2018-06..2026-11) where all six models have a forecast. The weekly panel has 548,466 stock-weeks
(2015-07..2026-11).

## 3. Measures

**Variance proxy (target).** There are no intraday data, so day t+1's variance is the squared
overnight log gap plus the Garman & Klass (1980) range estimator:

v = (log O_t+1 − log C_t + d)² + ½(log H/L)² − (2 log 2 − 1)(log C/O)²

Here d corrects the overnight gap for distributions. Without it, special dividends would show up as
fake crashes, for example GEN's $12 dividend in 2020. The correction is applied only when it shrinks
the move, which guards against Yahoo's occasional bad spin-off adjustments.

**Abnormal attention, daily.** Abnormal Wikipedia views are log(1 + views on the calendar day before
t+1) minus log(1 + the median of the previous 60 days). Views are counted in UTC, so the day ends
before the US open and the measure is known overnight; for a Monday it is Sunday's views. Abnormal
volume is today's log volume minus its previous 60-day mean. Both are capped at ±3 log points.

**Abnormal attention, weekly.** Views and volume are counted Fri–Thu and compared with the median of
the previous 8 weeks. Trades happen at the Friday close.

## 4. Methods

### 4.1 Volatility models

| Model | Specification |
|---|---|
| HAR | log v_t+1 = b0 + b_d log v_t + b_w log v̄_t−4..t + b_m log v̄_t−21..t + e (Corsi 2009) |
| HAR-V | + abnormal volume_t |
| HAR-VW | + abnormal volume_t + abnormal Wikipedia views_t |
| GARCH | h_t+1 = ω + α e_t² + β h_t, on close-to-close returns, Gaussian quasi-ML |
| GARCH-V / -VW | + γ′ exp(x_t), γ ≥ 0 (in the spirit of Lamoureux & Lastrapes 1990) |

The HAR models are estimated per stock on a rolling 750-day window and refitted every 21 days. The
forecast is exp(fit + s²/2). The GARCH models use a 1,000-day window and are refitted every 126 days.
All forecasts are strictly out of sample.

**Losses.** QLIKE, v/h − log(v/h) − 1, is robust to noise in the variance proxy (Patton 2011); MSE of
log variance is reported as a check. Diebold-Mariano tests use the daily cross-sectional mean loss
difference with Newey-West errors (10 lags). The share of stocks whose own mean loss falls is
reported as a robustness check that no few stocks can dominate.

**Jump days.** A jump day is a target above 25 times the stock's trailing 22-day variance: 0.18–0.33%
of stock-days, mostly earnings crashes and takeovers. QLIKE punishes under-prediction without bound,
so a handful of such days can decide an average. Results are shown with and without them.

### 4.2 VaR and Expected Shortfall

Each variance forecast is turned into a one-day VaR and ES for a long position at α = 1%, 2.5% and
5% by filtered historical simulation (Barone-Adesi et al. 1999). The empirical α-quantile and tail
mean of the previous 500 standardised returns r/√h are rescaled by today's √h, and updated every 21
days. This also calibrates the gap between the range-based target and close-to-close returns. The
benchmark, HS, is plain historical simulation on the previous 500 raw returns, still common in
practice.

**Backtests, per stock.**
- Kupiec unconditional coverage.
- Christoffersen independence and conditional coverage.
- McNeil-Frey ES test: standardised exceedance residuals have mean zero.

The summary statistic is the share of stocks rejected at 5%; about 5% is expected for a correct model.

**Comparison.** Tick loss for VaR and FZ0 loss for VaR and ES jointly, with Diebold-Mariano tests as
above.

### 4.3 Panel econometrics (weekly)

**Two-way fixed effects.** Next-week outcomes are regressed on this week's attention and controls,
with stock and week fixed effects. Standard errors are clustered by stock and week (Cameron, Gelbach
& Miller 2011; Petersen 2009). Week effects remove all market-wide shocks.

**Panel VAR(2).** The variables are [abnormal Wikipedia, abnormal volume, log realised volatility,
return], with stock and week effects removed. Granger tests are two-way clustered Wald tests.
Orthogonalised impulse responses are reported with 90% stock-cluster bootstrap bands under two
Cholesky orderings.

**Per-stock Granger tests.** The same VAR is estimated for each stock, and I count the share that
reject.

## 5. Results

### 5.1 Volatility forecasts

Average QLIKE, out of sample 2018–2026 (lower is better):

| Universe | Sample | HAR | HAR-V | HAR-VW | GARCH | GARCH-V | GARCH-VW |
|---|---|---|---|---|---|---|---|
| S&P 500 | all days | 0.460 | 0.447 | 0.447 | 0.525 | 0.546 | 0.547 |
| S&P 500 | excl. jumps | 0.360 | 0.355 | 0.356 | 0.437 | 0.470 | 0.471 |
| S&P 400+600 | all days | 0.485 | 0.475 | 0.479 | 0.550 | 0.559 | 0.559 |
| S&P 400+600 | excl. jumps | 0.358 | 0.355 | 0.355 | 0.441 | 0.465 | 0.466 |

Diebold-Mariano tests, QLIKE (negative t: first model better; "stocks" = share of stocks improved):

| Comparison | Universe | 2018–2023 | Holdout 2024–2026 | Holdout, excl. jumps |
|---|---|---|---|---|
| HAR-V vs HAR | S&P 500 | −2.1%, t −4.1, 89% | −3.5%, t −6.2, 93% | −1.3%, t −4.5, 79% |
| | S&P 400+600 | −1.3%, t −1.8, 80% | −2.7%, t −3.9, 87% | −1.3%, t −4.4, 76% |
| HAR-VW vs HAR-V | S&P 500 | +0.2%, t 0.7, 35% | −0.5%, t −2.8, 55% | +0.1%, t 0.4, 41% |
| | S&P 400+600 | +0.6%, t 1.4, 37% | +1.1%, t 0.7, 51% | +0.1%, t 0.5, 39% |
| HAR-V vs GARCH-V | S&P 500 | −25%, t −3.4, 96% | −6.3%, t −2.9, 81% | −13%, t −6.5, 97% |

![QLIKE change from adding volume to HAR, and Wikipedia on top of volume](fig_vol_dm.png)

*Figure 1. Out-of-sample QLIKE change, %. Bars below zero mean the richer model forecasts better; labels are Diebold-Mariano t-statistics.*

What these tables show:

1. **HAR beats GARCH by a wide margin.** The main reason is information: HAR uses the daily range,
   GARCH only close-to-close returns. Putting volume into GARCH additively usually hurts out of sample.
2. **Volume is a robust volatility predictor.** It holds in both universes and in the holdout, with
   and without jump days, and for most individual stocks.
3. **Wikipedia adds nothing on average once volume is in.** The one significant gain (S&P 500 holdout,
   t = −2.8) disappears when jump days are removed. Whatever Wikipedia contributes is concentrated
   in rare large moves.
4. **The full-sample fit tells the same story.** Wikipedia's coefficient is positive and significant
   (|t| > 1.96) for 19% of S&P 500 stocks and 9% of S&P 400/600 stocks, against about 2.5% by chance.
   The effect is small: the median coefficient is 0.04 in the S&P 500 (0.02 in the S&P 400/600), so twice the normal views means about 3% higher next-day variance.

### 5.2 VaR and ES backtests

Out of sample 2018-07..2026-11, share of stocks rejected at 5%. The S&P 500 has 512 stocks and the
S&P 400+600 has 724.

| Model | α | S&P 500 hit rate | Kupiec | Cond. coverage | ES (McNeil-Frey) | S&P 400+600 hit rate | Kupiec | Cond. coverage |
|---|---|---|---|---|---|---|---|---|
| HAR-V | 1% | 1.3% | 8.4% | 13.3% | 2.8% | 1.2% | 5.9% | 10.9% |
| HAR-VW | 1% | 1.3% | 8.0% | 12.9% | 3.4% | 1.2% | 6.6% | 11.0% |
| GARCH-V | 1% | 1.3% | 11.5% | 19.9% | 3.8% | 1.2% | 10.4% | 15.7% |
| HS | 1% | 1.5% | 39.6% | 68.6% | 20.5% | 1.3% | 19.9% | 39.2% |
| HAR-V | 2.5% | 2.7% | 2.1% | 7.4% | 2.5% | 2.7% | 3.2% | 9.4% |
| HS | 2.5% | 3.0% | 20.5% | 68.8% | 6.2% | 2.8% | 19.9% | 44.5% |

![Share of stocks failing the conditional-coverage backtest at 1% VaR](fig_var_backtest.png)

*Figure 2. 1% VaR, 2018–2026: share of stocks rejected by Christoffersen's conditional-coverage test at 5%.*

- **HAR-based VaR is close to correctly calibrated.** Kupiec rejections are near the nominal 5%.
  Breaches at 1% are about 25% too frequent (1.2–1.3% instead of 1%), a mild failing common at the
  extreme tail.
- **HS fails badly.** Its breaches cluster, with up to 69% of stocks rejecting conditional coverage,
  because it adapts slowly to volatility regimes. This is the textbook weakness of historical
  simulation.
- **Attention does not change calibration.** The HAR, HAR-V and HAR-VW rows are almost identical.

Model comparison with tick loss for VaR and FZ0 loss for VaR and ES jointly; S&P 500 shown, mid and
small caps similar:

| Comparison | α | 2018–2023 | Holdout 2024–2026 |
|---|---|---|---|
| HAR vs HS | 1% | tick −25.5%, t −1.6 | tick −5.2%, t −1.8 |
| HAR-V vs HAR | 1% | tick −0.7%, t −2.0 | tick −0.7%, t −4.1 |
| HAR-VW vs HAR-V | 1% | tick +0.2%, t 0.7 | tick −0.2%, t −3.6; FZ0 t −4.2 |
| HAR-VW vs HAR-V (S&P 400+600) | 1% | tick +0.05%, t 0.1 | tick −0.2%, t −3.5 |

Against HS, the average loss reductions are large (up to −25%) but the t-statistics are modest:
the gain varies strongly over time. The clustered breaches in the backtests suggest it comes mainly
from periods after volatility jumps, when HS adapts too slowly. I have not tested this directly.

The Wikipedia gain in the 2024–26 holdout appears at the 1% level in both universes and fades at
5%. Combined with section 5.1, this suggests attention carries a little information about extreme
moves but not about normal-day variance. It did not appear in 2018–23, so it should be read as
suggestive.

### 5.3 Weekly panel: who leads whom?

Two-way fixed effects, coefficient per one-SD attention shock:

| Next week's outcome | Wikipedia only | Adding volume and controls | Adding rich volume and controls | Wikipedia × 8-K news |
|---|---|---|---|---|
| Abnormal volume, S&P 500 | 0.027 (t 19.2) | 0.004 (t 4.9) | 0.005 (t 5.7) | −0.007 (t −4.5) |
| Abnormal volume, S&P 400+600 | 0.029 (t 18.3) | 0.005 (t 6.0) | 0.006 (t 6.7) | −0.008 (t −4.2) |
| Log realised volatility | n.s. in both | n.s. | | −0.007 to −0.011 (t −2.9 to −4.0) |
| Return | n.s. in both | n.s. | | n.s. |

"Rich volume" adds three lags of abnormal volume and the window's last-day volume. **Size of the
volume effect.** The outcome is in log points, so 0.005 means about 0.5% more volume for a one-SD
attention shock. Dropping Wikipedia from the rich-volume regression lowers the within R² by 0.02
percentage points (out of a within R² of 21.6% for the S&P 500 and 23.0% for the S&P 400+600). In
out-of-sample volume forecasts, Wikipedia raises the cross-sectional R² from 22.00% to 22.02% (S&P
500) and from 22.77% to 22.79% (S&P 400+600). Last-day volume and volume lags add about 2.5
points. The lead is real but economically negligible.

Panel VAR Granger tests, two-way clustered p-values for S&P 500 / S&P 400+600:

| Cause → effect | p-values | Share of stocks rejecting individually |
|---|---|---|
| Wikipedia → volume | < 0.001 / < 0.001 | 25% / 15% |
| Wikipedia → volatility | 0.071 / 0.668 | 7% / 7% |
| Wikipedia → return | 0.240 / 0.191 | 5% / 8% |
| Volatility → Wikipedia | < 0.001 / < 0.001 | 20% / 11% |
| Volume → volatility | < 0.001 / < 0.001 | 52% / 29% |

**Impulse responses.** With attention ordered first:
- A one-SD Wikipedia shock raises abnormal volume by about 0.06 SD a week later. The effect fades
  over about 4 weeks.
- It moves log volatility in the same week (+0.03 to +0.04) and essentially not afterwards.
- Return responses are small and change sign between universes.

The ordering matters. With attention ordered last, Wikipedia gets no credit for co-movement within
the same week, and the week-1 volume response shrinks to about 0.01 SD, still positive for 4 weeks.
So most of the link runs through the same week's trading, and the part that clearly leads is small.
This matches the fixed-effects result (0.004–0.005 after controls).

![Impulse responses of volume and volatility to a Wikipedia shock](fig_irf.png)

*Figure 3. Responses to a one-SD Wikipedia shock in the panel VAR, under both Cholesky orderings, with 90% stock-bootstrap bands.*

**What it means.** Attention is partly a consequence of risk: turbulent weeks draw readers. Its
forward-looking content is about trading activity, especially in weeks without company news (the
negative interaction), but it is very small next to what recent volume already tells you.

## 6. Robustness and limitations

- **Variance proxy.** Daily range plus overnight gap is noisier than realised variance from intraday
  data. QLIKE is robust to that noise for ranking models, but noise lowers the power to detect
  small gains.
- **Jump days and data errors.** A few events dominate average QLIKE. One residual Yahoo error remains
  (KDP 2018-01-29 merger, a 28% opening gap in both price series); the "excluding jump days" results
  remove it.
- **Survivorship.** Yahoo has no history for most delisted firms, so the early sample over-represents
  survivors. That probably makes all models look slightly better, not one model relative to another.
- **S&P 400/600 membership** is rebuilt from Wikipedia list pages at monthly precision. The S&P 600
  starts in 2021-03.
- **Wikipedia traffic declines after 2021**, and bot traffic is imperfectly filtered. Abnormal measures
  are relative to each article's own recent median, which handles the trend; known bot episodes are
  excluded.
- **Multiple testing.** Many comparisons are reported. The robust conclusions (volume helps, Wikipedia
  does not help average forecasts, volatility leads attention) hold across universes, periods, losses
  and the per-stock checks. The holdout tail gain from Wikipedia does not, and should be treated as
  a hypothesis.
- **GARCH-X specification.** Exogenous terms enter additively with γ ≥ 0. A multiplicative or
  realised-GARCH specification might use volume better. This does not change the HAR results.

## 7. Conclusions for risk management

1. **Use range-based HAR models with abnormal volume** for single-stock daily volatility. They beat
   GARCH and produce well-calibrated VaR/ES by filtered historical simulation.
2. **Plain historical simulation is a poor benchmark** at the single-stock level: its breaches
   cluster, and it fails conditional-coverage tests for 40–70% of stocks.
3. **Free attention data add essentially nothing to these models on average**, because trading
   volume already reflects the attention that matters for prices.
4. **Possible niche use for attention data:** a flag for tail events at the 1% level (recent sample
   only, a hypothesis). Its lead on trading volume is too small to matter for liquidity or
   execution-cost planning once recent volume is modelled.

## Appendix A. Earlier tests on returns (summary)

The project first tested attention as a return signal: weekly long-short sorts, Fama-MacBeth
regressions, factor alphas, news splits, trading costs, the earnings announcement premium and
post-earnings drift. None gave robust after-cost returns:
- Wikipedia predicts next-week abnormal volume beyond this week's volume (Fama-MacBeth t = 3.7 for
  the S&P 500, 5.1 for the S&P 400/600; two-way fixed effects t = 4.9 / 6.0 in section 5.3), but
  the effect is economically tiny.
- It does not predict returns.
- Gross mid/small-cap effects disappear after realistic trading costs.

Details are in `reports/results_v5.md`. That negative result motivated the shift to risk forecasting,
where the volume channel is directly useful.

## Appendix B. Reproduction

```bash
uv run python -m wikiattention all          # data, panel, analyses (several hours, mostly downloads)
uv run python -m wikiattention volatility   # daily data, HAR, GARCH, VaR/ES forecasts (tens of minutes)
uv run python -m wikiattention risk         # tests and tables -> reports/risk_v6.md + CSVs
uv run python -m wikiattention charts       # figures 1-3 -> reports/fig_*.png
uv run pytest                               # 51 unit tests
```

## References

- Barone-Adesi, G., Giannopoulos, K. & Vosper, L. (1999). VaR without correlations for portfolios of
  derivative securities. *Journal of Futures Markets*.
- Cameron, A. C., Gelbach, J. & Miller, D. (2011). Robust inference with multiway clustering. *JBES*.
- Christoffersen, P. (1998). Evaluating interval forecasts. *International Economic Review*.
- Corsi, F. (2009). A simple approximate long-memory model of realized volatility. *J. Financial Econometrics*.
- Diebold, F. X. & Mariano, R. (1995). Comparing predictive accuracy. *JBES*.
- Fissler, T. & Ziegel, J. (2016). Higher order elicitability and Osband's principle. *Annals of Statistics*.
- Garman, M. & Klass, M. (1980). On the estimation of security price volatilities from historical data. *Journal of Business*.
- Kupiec, P. (1995). Techniques for verifying the accuracy of risk measurement models. *Journal of Derivatives*.
- Lamoureux, C. & Lastrapes, W. (1990). Heteroskedasticity in stock return data: volume versus GARCH effects. *Journal of Finance*.
- McNeil, A. & Frey, R. (2000). Estimation of tail-related risk measures for heteroscedastic financial time series. *Journal of Empirical Finance*.
- Moat, H. S. et al. (2013). Quantifying Wikipedia usage patterns before stock market moves. *Scientific Reports* 3:1801.
- Patton, A. (2011). Volatility forecast comparison using imperfect volatility proxies. *Journal of Econometrics*.
- Patton, A., Ziegel, J. & Chen, R. (2019). Dynamic semiparametric models for expected shortfall (and value-at-risk). *Journal of Econometrics*.
- Petersen, M. (2009). Estimating standard errors in finance panel data sets. *Review of Financial Studies*.
- Pyun, S. (2024). SSRN working paper 5172055.
