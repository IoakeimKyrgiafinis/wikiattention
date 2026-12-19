# Methodology guide

A complete, plain-language explanation of everything this project does: what each step is, why it
was done, exactly how it was done, how to read the result, and what came out. It follows the order
in which the work was done.

Contents

0. [The research question and the plan](#0-the-research-question-and-the-plan)
1. [Data](#1-data)
2. [Measuring attention](#2-measuring-attention)
3. [Statistical toolkit used throughout](#3-statistical-toolkit-used-throughout)
4. [Phase 2: does attention predict returns?](#4-phase-2-does-attention-predict-returns)
5. [Phase 3: can it be made to pay?](#5-phase-3-can-it-be-made-to-pay)
6. [Phase 4a: volatility forecasting](#6-phase-4a-volatility-forecasting)
7. [Phase 4b: Value-at-Risk and Expected Shortfall](#7-phase-4b-value-at-risk-and-expected-shortfall)
8. [Phase 4c: panel econometrics](#8-phase-4c-panel-econometrics)
9. [Safeguards against fooling ourselves](#9-safeguards-against-fooling-ourselves)
10. [How everything connects](#10-how-everything-connects)
11. [Glossary](#11-glossary)

---

## 0. The research question and the plan

**Question.** When the public suddenly pays more attention to a company, measured by visits to its
Wikipedia article, does that tell us anything about the company's stock next week or tomorrow:
its return, its trading volume, its volatility, its risk of a large loss?

**Why it might.** The "attention" literature argues that investors can only follow a few stocks at
a time. When attention arrives, people trade. That can push prices temporarily (and later reverse),
raise trading volume, and make prices move more. Wikipedia views are a free, daily, public measure of
that attention, available before the market opens.

**Two ways to use attention**, which are the two halves of the project:

| | Return side (phases 2-3) | Risk side (phase 4) |
|---|---|---|
| Question | Can attention predict *which way* prices go, profitably? | Can attention predict *how much* prices move? |
| Users | Traders, portfolio managers | Risk managers, model validators |
| Tools | Portfolio sorts, factor models, trading costs | Volatility models, VaR/ES backtests, panel VAR |

**Comparison measures.** Wikipedia is never tested alone. It is always compared with
**abnormal trading volume** (the classic attention proxy, already used by every risk model) and
controlled for **company news** (SEC 8-K filings). The core question is always: *does Wikipedia add
anything beyond what volume and news already say?*

**Out-of-sample discipline.** 2024-2026 was set aside as a **holdout**: a period looked at only to
confirm results found earlier, not to search for them.

---

## 1. Data

All sources are free. Every step is a command (`uv run python -m wikiattention <step>`), and every
downloaded file can be recreated.

### 1.1 Which stocks: point-in-time index membership (`universe`)

**Problem.** If you study today's S&P 500 members back to 2015, you only include firms that
survived and grew. That is **survivorship bias**, and it makes the past look better than it was.

**What we did.** We rebuilt, for every week, which stocks were actually in each index then.
- **S&P 500:** a public dataset (fja05680 on GitHub) that lists the constituents after every index
  change since 1996.
- **S&P 400 (mid caps) and S&P 600 (small caps):** no free list exists, so we reconstructed them
  from the monthly history of the Wikipedia pages *List of S&P 400 companies* and *List of S&P 600
  companies*. We read the constituents table of the first revision in each month.
  - Snapshots listing fewer than 90% or more than 110% of the expected count (400 or 600) were
    dropped as editing errors.
  - A stock missing for a single month and then back again was treated as a member throughout
    (one-month gaps bridged).
  - The S&P 600 page listed about 990 companies until 2021-02, so the S&P 600 sample starts 2021-03.

### 1.2 Which Wikipedia article belongs to which ticker (`mapping`)

**Problem.** Tickers change (FB became META), companies rename (Anthem became Elevance), and
article titles move.

**What we did.**
- Took the article each ticker links to on the index list pages, month by month, so an old ticker
  is mapped to the article editors linked *at that time*.
- Resolved every link to the article's current title by following redirects and page moves, so each
  company is one continuous article.
- For companies without a link, matched names, accepting a match only if the article's text
  contained the exchange and ticker (for example "NYSE: TRMK"). This added 19 companies; most
  unlinked companies simply have no article.
- Kept a hand-edited override file (`data/manual/mapping_overrides.csv`) for cases the rules get
  wrong, for example when a link pointed to a disambiguation page.

### 1.3 Page views (`pageviews`)

- Daily views from the Wikimedia API from 2015-07, with `agent=user`, which excludes known
  crawlers and, since 2020, detected automated traffic.
- **Redirects are added in.** A reader who types "Facebook, Inc." after the article moved is counted
  under the old title. Summing the article and all its redirects gives one continuous series.
- **Known breaks are cut out** (`data/manual/wiki_breaks.csv`): article splits (Meta, Netflix), a
  title becoming a disambiguation page (EQT), and a bot plateau at about 100 times normal traffic
  (F5, 2018-2022). Attention is set to missing across each break and for 8 weeks after it, so the
  "normal level" is never computed from contaminated data.

### 1.4 Prices, volume, factors, size (`prices`, `factors`, `shares`)

- **Daily open, high, low, close, adjusted close and volume** from Yahoo Finance.
  - Yahoo keeps history only under current symbols, so for each membership spell we tried the
    ticker itself, then other tickers mapped to the same article (FB → META), and accepted one only
    if it covered at least 90% of the spell.
  - Days with zero volume were dropped (Yahoo fills pre-listing days with stale prices).
  - Returns come from the adjusted close (which includes dividends and splits). Yahoo's adjustment is
    sometimes wrong at spin-offs, so if adjusted and unadjusted returns differ by more than 2
    percentage points, the unadjusted return is used.
- **Factor returns** from Ken French's data library: the five Fama-French factors (market, size,
  value, profitability, investment), momentum and short-term reversal.
- **Size:** current shares outstanding times price (an approximation; historical share counts are
  not free).

### 1.5 Company news (`edgar`)

- Every **8-K filing** since 2014 from the SEC's EDGAR system. An 8-K is the form US companies must
  file for material events: earnings, mergers, executive changes and so on.
- **Item 2.02** marks an earnings release.
- **Timing rule:** a filing accepted at or after 16:00 New York time counts from the next day,
  because the market had already closed. EDGAR's acceptance times are UTC (earnings 8-Ks cluster at
  20:00 UTC in summer and 21:00 UTC in winter, both 16:00 in New York), so they are converted to New
  York time, daylight saving included, before the rule is applied.

### 1.6 The weekly panel (`panel`)

One row per company per week, for index members only. **Timing is the most important design
choice**, because any use of information that was not yet known (look-ahead) makes results
worthless.

```
 Fri .. Thu  (attention window: views and volume)    Fri close         next Fri close
 ─────────────────────────────────────────────────── ┃ ───────────────── ┃
                                                  trade here     outcome measured here
```

- Attention is counted from Friday to Thursday, so it is fully known before Friday's close.
- A position is opened at Friday's close and the outcome is next week's return, volatility or
  volume (Friday close to Friday close).
- Controls known at the trade: this week's return, momentum (return over weeks t-52 to t-5),
  4-week past volatility, approximate market cap, and the number of 8-Ks in the window.
- If two share classes of one company are in the index (GOOG/GOOGL), the one with the higher dollar
  volume is kept.

Final size: 548,466 stock-weeks, 2015-07 to 2026-11.

---

## 2. Measuring attention

**Raw views are not comparable across companies.** Apple gets hundreds of thousands of views a
week, a small bank a few hundred. What matters is a company's attention *relative to its own normal
level*.

**Abnormal attention (weekly)**, following Da, Engelberg & Gao (2011):

  abn_wiki = log(1 + views this week) − median of log(1 + views) over the previous 8 weeks

- **Logs** make it a percentage-like change: 0.69 means roughly double the normal level.
- The **median** of past weeks is robust to a single past spike.
- At least 6 of the 8 baseline weeks are required, and the baseline must be at least about 10 views a
  day, otherwise tiny numbers create huge fake jumps.

**Abnormal volume** (`abn_vol`) is built the same way from share volume.

**Daily versions** (used in phase 4):
- **Wikipedia:** views on the calendar day before the forecast day, compared with the median of the
  previous 60 days. Wikipedia days are UTC days, which end at about 7-8pm New York time, so the
  value is known before the next open. For a Monday forecast it is Sunday's views.
- **Volume:** today's log volume minus its average over the previous 60 trading days.
- Both are capped at ±3 log points (about 20 times normal) so one bad data point cannot dominate.

**Pyun's raw measure** (`dviews`): the plain change in views from last week. Used only to replicate
Pyun (2024).

---

## 3. Statistical toolkit used throughout

These tools appear in several places, so they are explained once here.

### 3.1 t-statistics and Newey-West standard errors
A **t-statistic** is an estimate divided by its standard error: how many "noise units" away from
zero it is. Roughly, |t| > 2 means significant at 5%.

Weekly or daily returns from overlapping strategies are **autocorrelated** (this week's value is
related to last week's), which makes ordinary standard errors too small. **Newey-West** standard
errors correct for autocorrelation and changing variance. We used 4 lags for weekly series and 10
for daily series.

### 3.2 Winsorizing and z-scoring
- **Winsorizing at 1/99%:** values beyond the 1st and 99th percentiles are set to those percentiles,
  limiting the influence of extreme observations without deleting them.
- **z-scoring:** subtract the mean and divide by the standard deviation, so a coefficient means "the
  effect of a one-standard-deviation change", comparable across variables.

### 3.3 Periods
- **Full sample:** 2015-07 to 2026-11.
- **Pyun period:** 2016-10 to 2023-12, to compare with the paper we replicate.
- **Holdout:** 2024-2026, untouched until the end, to confirm findings.
- **Out-of-sample forecasting** (phase 4): models are always estimated on past data only and judged
  on data they have not seen.

---

## 4. Phase 2: does attention predict returns?

### 4.1 Portfolio sorts (Pyun 2024 style)
**Idea.** If attention predicts returns, a portfolio that buys high-attention stocks and sells
low-attention stocks should make money.

**How.**
- Every Friday, rank stocks by an attention measure and split them into 3 (terciles) or 5
  (quintiles) groups.
- Buy the top group and short the bottom group, hold one week, repeat (a **long-short** portfolio,
  which costs nothing net and is insulated from the overall market direction).
- **Equal-weighted** (each stock the same weight, dominated by small stocks) and **value-weighted**
  (weighted by market cap, dominated by large stocks).
- Measures: average weekly return and its Newey-West t, annualised return, volatility, Sharpe ratio,
  maximum drawdown, and turnover (how much is traded each week).

**Factor alpha.** A strategy can look profitable only because it is exposed to known return
sources (small stocks, value stocks, recent losers). We regress its weekly returns on seven factor
returns (five Fama-French factors, momentum, short-term reversal). The intercept, **alpha**, is the
return not explained by those factors. Short-term reversal matters especially: attention spikes come
with large price moves, and stocks with large moves tend to partly reverse the next week anyway.

### 4.2 Fama-MacBeth regressions: a "horse race"
**Idea.** Sorting looks at one variable at a time. Regressions can test several together and ask
which one carries the information.

**How (Fama & MacBeth 1973).**
1. Each week, run one cross-sectional regression across all stocks: next week's outcome on this
   week's abnormal Wikipedia views, abnormal volume and controls (all winsorized and z-scored that
   week).
2. This gives one coefficient per variable per week, about 590 weeks.
3. The final estimate is the average of the weekly coefficients, with a Newey-West t-statistic.

Outcomes tested: next week's return, abnormal volume and log realised volatility. All attention
measures are compared on the same stock-weeks.

### 4.3 Interactions: does attention change reversal and momentum?
**Idea.** Theory says moves without news (pure attention) should reverse, and moves with real news
should continue. So the reversal effect might be weaker or stronger for high-attention stocks.

**How.** Fama-MacBeth with products of variables, for example (last week's return × abnormal
Wikipedia). A positive coefficient on that product means reversal is weaker when attention is high.

### 4.4 Double sorts
The same question done with portfolios: sort stocks independently by last week's return (5 groups)
and by attention (3 groups), run the reversal strategy separately within low-, medium- and
high-attention stocks, and test the difference. Also done for 12-month momentum.

### 4.5 News split
- **Overlap:** for each decile of attention spikes, what share came with an 8-K filing?
- **Split regressions:** Fama-MacBeth separately in weeks with and without an 8-K.

### 4.6 Moat et al. (2013) market timing
**Idea.** Moat and co-authors reported that rising Wikipedia views of company articles predict
falling markets.

**How.** For each article, each week: if views rose compared with the previous 3 weeks, short the
S&P 500 ETF (SPY) next week, otherwise go long. Each strategy's cumulative return is compared with
10,000 random long/short strategies (z-score). An aggregate version uses all articles' views
together.

### Phase 2 results
- **Volume:** abnormal Wikipedia views robustly predict next week's abnormal trading volume (t = 3.7
  in the S&P 500 and 5.1 in the S&P 400/600, and 3.4 in the holdout).
- **Returns:** no robust return predictability. Effects appear in some samples or weightings and
  not others, and they don't survive factor adjustment or the holdout. The best result was Pyun's
  raw change in views in mid and small caps: about 5.8% a year value-weighted (t = 3.1), weak in
  regressions.
- **News:** about 70% of the largest Wikipedia spikes have no 8-K filing. The volume prediction
  comes from no-news weeks.
- **Moat timing:** not significant (aggregate z ≈ 1.0, t ≈ 0.9) and earns far less than simply
  holding SPY (5.3% vs 13.8% a year).

---

## 5. Phase 3: can it be made to pay?

### 5.1 Trading-cost model
**Idea.** A strategy that trades every week pays costs every week. Phase 2's returns were gross.

**Cost of trading one unit of weight, one way:**

  cost = half-spread + k · σ · √(trade size / average daily dollar volume)

- **Half-spread:** the cost of crossing the bid-ask spread, fixed by index at 2, 5 and 10 basis
  points (S&P 500, 400, 600). Two estimators that infer spreads from daily prices (Corwin-Schultz,
  Abdi-Ranaldo) were tried and rejected. On these stocks they gave about 50 basis points for the
  S&P 500, where real spreads are a few, and moved with volatility rather than with spreads.
- **Market impact (square-root law):** large trades move the price against you, more so in volatile
  (σ) and thinly traded stocks. k = 1. This depends on portfolio size, so it was run as spread only
  and at $10 million, $100 million and $1 billion.

### 5.2 Can predicted volume make trading cheaper?
**Idea.** Wikipedia predicts next week's volume, and high volume means cheaper trading. Could a
strategy trade only where volume will be high and keep more of its return?

**How.**
- The strategy is weekly short-term reversal (buy last week's losers, short winners; quintiles).
- Each week it runs on four sets of stocks: (a) all; (b) the top half by next-week volume predicted
  from volume alone; (c) the top half predicted from volume plus Wikipedia; (d) an "oracle" using
  the actual future volume, the best any forecast could do.
- Volume forecasts are strictly out of sample: weekly regressions, using only coefficients from
  weeks at least 2 weeks earlier.

### 5.3 Earnings strategies
Earnings announcements are when attention should matter most.

- **Events:** 8-K item 2.02 filings, one per company per quarter.
- **Earnings announcement premium** (Frazzini & Lamont 2007): stocks tend to earn more in weeks they
  announce. Expected announcement date = last year's date + 364 days, known a year ahead. Each
  Friday, buy expected announcers and short the rest, split by the attention they drew last year.
- **Post-earnings announcement drift (PEAD):** prices keep drifting in the direction of the
  earnings surprise, more when investors are inattentive (DellaVigna & Pollet 2009).
  - Surprise = market-adjusted return over days −1 to +1 (no analyst forecasts are free).
  - Drift = cumulative return over days +2 to +61.
  - Attention at the announcement = abnormal Wikipedia views and volume around it.
  - Group breakpoints come from the previous quarter's events, so there is no look-ahead.
  - Strategy: long the best-surprise quintile, short the worst, enter at the first Friday close
    after day +1, hold 8 weeks.

### Phase 3 results
- **Costs:** Pyun's mid/small-cap strategy goes from about +5.8% a year gross to about −9.5% net.
- **Volume filter:** Wikipedia adds almost nothing to volume forecasts (R² rises by 0.02-0.03
  percentage points, also on top of a rich volume baseline with lags and last-day volume), and the
  two filters pick 99% of the same stocks.
- **Earnings:** no announcement premium and no overall drift. A low-attention (low abnormal volume)
  mid/small-cap drift strategy earns 11.7% a year gross (t = 1.6), not significant, and costs remove
  it at $10 million.

**Conclusion of the return side:** attention is real and predicts trading activity, but there's no
robust profit in it after costs. That pointed to the risk side.

---

## 6. Phase 4a: volatility forecasting

**Question.** Does adding attention to standard volatility models make tomorrow's volatility
forecast more accurate, out of sample?

### 6.1 What we forecast: the variance proxy
True daily variance can't be observed, and the best estimates need intraday data, which is not free.
We used a standard daily approximation:

  v(t+1) = (overnight gap)² + Garman-Klass(t+1)

- **Overnight gap:** log(open of t+1) − log(close of t). Captures news between sessions.
- **Garman-Klass (1980):** an estimate of the open-to-close variance from the day's high, low, open
  and close: 0.5·(log H/L)² − (2 log 2 − 1)·(log C/O)². Much more precise than one squared return.
- **Dividend correction:** on an ex-dividend day the price drops by the dividend. That is not
  volatility, but it looked like one (GEN's $12 special dividend in 2020 looked like a 50% crash).
  The gap is corrected using the adjusted price series, but only when that makes the move smaller,
  which guards against Yahoo's occasional bad adjustments.
- Floored at a tiny positive number so logs are defined.

### 6.2 The models
Six models, in two families, each with three versions: no attention, + volume (V), + volume and
Wikipedia (VW).

**HAR (Heterogeneous Autoregressive model, Corsi 2009).** The standard model for realised volatility.
It says tomorrow's (log) variance depends on today's, the past week's average and the past month's
average:

  log v(t+1) = b0 + b_d·log v(t) + b_w·log v̄(last 5 days) + b_m·log v̄(last 22 days) [+ g·attention] + error

The three horizons stand for traders with different horizons (daily, weekly, monthly). It's simple,
linear and hard to beat. We estimate it in logs, which handles skewness and keeps forecasts
positive. The forecast is converted back with exp(fit + s²/2), the correction for going from log to
level.

**GARCH(1,1) (Bollerslev 1986).** The classic model on returns:

  h(t+1) = ω + α·e(t)² + β·h(t)

Tomorrow's variance h is a baseline, plus a reaction to today's surprise e², plus persistence. It
uses only close-to-close returns.

**GARCH-X.** Attention enters the variance equation, in the style of Lamoureux & Lastrapes (1990):
+ γ·exp(attention). exp(attention) is the ratio to normal (1 = normal), and γ ≥ 0 keeps the variance
positive. We wrote this ourselves, because the standard Python package doesn't allow outside
variables in the variance equation. It's estimated by **quasi-maximum likelihood**: choose the
parameters that make the observed returns most likely under a normal distribution. This gives
consistent estimates even when returns are not normal.

**Estimation is rolling and per stock.**
- HAR: estimated on the previous 750 trading days (about 3 years) and re-estimated every 21 days
  (monthly).
- GARCH: previous 1,000 days, re-estimated every 126 days (6 months), because it's slower to fit.
- Each forecast uses only data before the forecast day: strictly out of sample.
- All six models are judged on exactly the same stock-days: 1.88 million forecasts, 1,286 stocks,
  2018-06 to 2026-11.

### 6.3 How forecasts are judged
**QLIKE loss** (Patton 2011): v/h − log(v/h) − 1, where v is the realised proxy and h the forecast.
- Zero for a perfect forecast; larger is worse.
- It punishes under-predicting volatility more than over-predicting, which suits risk management.
- Key property: it ranks models correctly even when the "truth" v is a noisy estimate. That's
  exactly our case.

**MSE of log variance:** squared error of logs, as a second check.

**Diebold-Mariano test (1995).** Is model A really better than B, or is it noise?
1. Each day, average the loss difference (A − B) across stocks.
2. Test whether the average of that daily series is zero, with a Newey-West t-statistic.
3. Negative t means A is better.

**Share of stocks improved.** A robustness check: for how many individual stocks is A's average
loss lower? This protects against a result driven by a few stocks.

**Jump days.** A target more than 25 times a stock's normal (trailing 22-day) variance: about 0.2-0.3%
of stock-days, mostly earnings crashes and takeovers. QLIKE explodes when a model predicts a calm
day and gets a crash, so a handful of such days can decide the average. Every comparison is
reported with and without them.

### 6.4 Results
- **HAR beats GARCH** by 6-30% in QLIKE, depending on period and sample: it uses the daily range, GARCH only closing prices.
- **Volume improves HAR:** 1-3.5% lower QLIKE, t up to −7, better for 80-93% of stocks, in both
  universes, in the holdout, and without jump days.
- **Wikipedia on top of volume adds nothing on average:** changes within ±1%, mostly slightly
  worse, and fewer than half the stocks improve. The one significant gain (S&P 500 holdout) disappears
  without jump days, so whatever Wikipedia adds is in rare large moves.
- **Full-sample fit:** Wikipedia's coefficient is significant for 19% of S&P 500 stocks (9% for mid
  and small caps), against 2.5% expected by chance, but small: twice normal views means about 3%
  higher variance.

---

## 7. Phase 4b: Value-at-Risk and Expected Shortfall

### 7.1 What they are
- **Value-at-Risk (VaR) at 1%:** the loss that should be exceeded on only 1% of days. "Our 1-day 99%
  VaR is 4%" means a loss larger than 4% should happen about 1 day in 100.
- **Expected Shortfall (ES) at 2.5%:** the average loss on the worst 2.5% of days. It says how bad
  the bad days are, not just where they start. Banking rules (Basel FRTB) use ES at 97.5%.

We forecast both for a long position in each stock, one day ahead, at 1%, 2.5% and 5%.

### 7.2 Turning a volatility forecast into VaR/ES: filtered historical simulation
**Problem.** A volatility forecast says how big moves will be, not what shape the tail is. Stock
returns have fatter tails and more skew than a normal distribution.

**Filtered historical simulation (Barone-Adesi et al. 1999):**
1. **Standardise:** divide each past return by the volatility forecast for that day: z = r/√h.
   These are "returns per unit of risk".
2. **Take the tail:** the 1% quantile of the last 500 z values, and the average of z below it.
3. **Rescale:** multiply by today's √h to get today's VaR and ES.

The volatility model sets how risky today is, and history sets the shape of the tail. It also
automatically fixes any scale mismatch between the range-based target and close-to-close returns.
The quantiles are updated every 21 days, using past data only.

**Benchmark: plain historical simulation (HS).** VaR = the 1% quantile of the last 500 raw returns,
with no adjustment for current conditions. It's simple and common in practice, and it's slow to
react: after a calm year it underestimates risk right when markets turn.

### 7.3 Backtests: is the VaR right?
For each stock, a **hit** is a day when the loss exceeded VaR.

- **Kupiec (1995), unconditional coverage:** is the hit rate equal to the promised 1%? A likelihood
  ratio test.
- **Christoffersen (1998), independence:** are hits spread out, or do they cluster? Clustering means
  the model keeps underestimating risk for days after a shock, which is the dangerous failure.
  **Conditional coverage** combines both tests.
- **McNeil & Frey (2000), ES test:** on hit days, is the actual loss on average as large as the ES
  predicted? It tests whether standardised "excess losses" average zero.

**How to read them:** the share of stocks failing each test at 5%. A perfect model would still fail
for about 5% of stocks by chance.

### 7.4 Comparing models: scoring functions
Backtests say whether a model passes, not which is better. For that we used losses that reward the
true VaR/ES (consistent scoring functions):
- **Tick (quantile) loss** for VaR alone.
- **FZ0 loss** (Fissler & Ziegel 2016; Patton, Ziegel & Chen 2019) for VaR and ES together.

These are then compared with Diebold-Mariano tests as in 6.3.

### 7.5 Results
- **HAR-based VaR is close to calibrated:** 1% VaR is breached on 1.2-1.3% of days, and Kupiec
  rejects about 5-8% of stocks, near the 5% chance level.
- **HS fails:** conditional coverage is rejected for 39-69% of stocks because its breaches cluster.
- **Volume** improves VaR slightly but significantly (losses 0.2-0.9% lower, t −2.4 to −5.2 in the
  holdout).
- **Wikipedia:** nothing in 2018-23. In the 2024-26 holdout it helps the 1% VaR (t ≈ −3.5 in both
  universes), but the gain is only about 0.2%. This is suggestive, not established.

---

## 8. Phase 4c: panel econometrics

Phases 4a-b asked "does it help forecast?". This phase asks "how are attention, volume, volatility
and returns related over time, and which leads which?". It uses the weekly panel.

### 8.1 Two-way fixed effects
**Model:** next week's outcome = b · this week's attention + controls + stock effect + week effect +
error.

- **Stock fixed effects** absorb everything permanent about a company (size, industry, fame). The
  question becomes: when *this* company gets more attention than usual, what happens?
- **Week fixed effects** absorb everything that hits all stocks in a week (market crashes, Fed
  meetings). The question becomes: relative to other stocks *that week*.
- Implemented by subtracting stock and week averages repeatedly until both are removed
  (alternating projections, which handles an unbalanced panel).

**Two-way clustered standard errors** (Cameron, Gelbach & Miller 2011; Petersen 2009). Errors of
the same stock are correlated over time, and errors of different stocks in the same week are
correlated with each other. Clustering by both stock and week gives honest standard errors; ignoring
either makes t-statistics too large.

**Specifications:** Wikipedia alone; plus volume, volatility, return, momentum and a news dummy;
plus a Wikipedia × news interaction; and a "rich volume" version that adds three lags of abnormal
volume and the last-day volume of the window (a volume spike on Thursday is diluted in the weekly
sum). For each specification the table also reports how much within R² is lost when Wikipedia is
dropped. Outcomes: next week's abnormal volume, log volatility, return.

**Results:**
- Wikipedia's coefficient on next week's volume is 0.027 (t ≈ 19) alone, and 0.004-0.006 (t ≈ 5-7)
  once this week's volume (or the rich volume history) is in: still significant, about a sixth of
  the size. In economic terms it is negligible: about 0.5% more volume per one-SD attention shock,
  and 0.02 percentage points of R². Last-day volume alone matters far more (t ≈ 48).
- Nothing for volatility or returns.
- The Wikipedia × news term is negative: Wikipedia predicts volume mainly in no-news weeks.

### 8.2 Panel VAR, Granger causality, impulse responses
**Vector autoregression (VAR).** Instead of one equation, each variable (Wikipedia, volume, log
volatility, return) is explained by the last 2 weeks of *all four*. That captures feedback in every
direction.
- Stock and week effects removed first.
- Estimated by pooled OLS across stocks, using only consecutive weeks. With about 500 weeks per stock,
  the usual small-sample bias of dynamic panels (Nickell bias) is negligible.

**Granger causality.** "X Granger-causes Y" means past X helps predict Y after accounting for past
Y. It is a test of *predictive* order, not true cause and effect. Tested with Wald tests using
two-way clustered standard errors.

**Impulse responses.** How a one-standard-deviation surprise in Wikipedia attention ripples through
volume, volatility and returns over the next 8 weeks.
- **Cholesky ordering:** shocks that happen in the same week can't be separated by the data, so an
  order must be assumed. "Attention first" lets attention affect the others in the same week;
  "attention last" gives it no same-week effect. We report both.
- **Bootstrap bands:** re-estimate on random resamples of whole stocks 200 times; the middle 90% gives
  the uncertainty band.

### 8.3 Per-stock Granger tests
The same VAR is estimated separately for each stock, counting the share of stocks that reject "no
causality" at 5%. About 5% would reject by chance.

### 8.4 Results
- **Wikipedia → volume:** strong (p < 0.001; 15-25% of stocks individually).
- **Wikipedia → volatility or returns:** no (p = 0.07-0.67; about 5-7% of stocks, chance level).
- **Volatility → Wikipedia:** strong (p < 0.001; 11-20% of stocks). Turbulent weeks draw readers.
- **Ordering matters:** with attention first, a shock raises volume 0.06 SD a week later; with
  attention last, about 0.01 SD. Most of the link is same-week co-movement.
- **Interpretation:** attention, volume and volatility mostly react together to the same events. The
  part of attention that genuinely leads is small and concerns trading activity, not risk.

---

## 9. Safeguards against fooling ourselves

| Risk | Safeguard |
|---|---|
| Look-ahead bias | Strict timing: attention known before the trade; after-close filings dated the next day; forecasts use past data only; breakpoints from earlier quarters |
| Survivorship bias | Point-in-time index membership (partly limited by Yahoo's missing delisted firms) |
| Data errors | Redirect summing, break list, bot exclusion, adjusted-price checks, dividend correction, capped regressors |
| Data mining | 2024-26 holdout; the same tests across universes, periods and losses; results reported whether positive or negative |
| Few stocks or days driving results | Share-of-stocks-improved statistic; per-stock tests; results with and without jump days; winsorizing |
| Overconfident standard errors | Newey-West, two-way clustering, cluster bootstrap |
| Mistaking a known effect for attention | Controls for volume, past returns, momentum, volatility, size and news; factor alphas including short-term reversal |
| Unrealistic profits | Explicit trading-cost model at several portfolio sizes |
| Code errors | 51 unit tests (timing rules, estimators, backtests, tests against statsmodels) |

**Known limitations:** no intraday data (so a noisier volatility proxy), survivorship bias early in
the sample, S&P 400/600 membership at monthly precision, the S&P 600 only from 2021, imperfect bot
filtering, approximate market cap, and one unfixable Yahoo error (KDP 2018-01-29).

---

## 10. How everything connects

```
  Data: membership, articles, views, prices, 8-Ks
                     │
  Attention measures: abnormal Wikipedia, abnormal volume
                     │
     ┌───────────────┴────────────────┐
  Return side (phases 2-3)        Risk side (phase 4)
  Sorts, Fama-MacBeth, costs,     HAR/GARCH-X → VaR/ES → backtests
  earnings strategies             Panel FE, panel VAR
     │                                │
  No profit after costs.          Volume helps risk forecasts a lot;
  Robust finding: attention       Wikipedia adds little beyond volume.
  predicts volume.  ─────────────►  Volatility leads attention.
```

**One sentence:** public attention is real and shows up mainly in trading volume, which markets and
risk models already use, so Wikipedia neither makes money nor improves risk forecasts much. A
volume-based HAR model with filtered historical simulation, however, clearly beats plain historical
simulation for single-stock VaR.

---

## 11. Glossary

| Term | Meaning |
|---|---|
| Abnormal attention | Log attention minus its own recent median; 0 = normal, 0.69 ≈ double |
| Alpha | Return left after accounting for exposure to known factors |
| Backtest | Checking past forecasts against what actually happened |
| Basis point (bp) | 0.01% |
| Cholesky ordering | Assumed order in which same-period shocks affect each other in a VAR |
| Clustered standard errors | Standard errors allowing correlation within groups (stock, week) |
| Diebold-Mariano test | Test of whether two forecasts have equal accuracy |
| Expected Shortfall (ES) | Average loss beyond the VaR level |
| Fama-MacBeth | Weekly cross-sectional regressions averaged over time |
| Fixed effects | Separate intercept per stock and per week, removing permanent and market-wide influences |
| Filtered historical simulation | VaR from past standardised returns rescaled by today's volatility forecast |
| GARCH | Volatility model where variance reacts to past shocks and persists |
| Granger causality | Past X helps predict Y beyond Y's own past (predictive, not true causation) |
| HAR | Volatility model using daily, weekly and monthly past volatility |
| Holdout | Data set aside and used only to confirm findings |
| Impulse response | Effect of a one-time shock on variables over the following periods |
| Long-short portfolio | Buy one group, short another, equal money on each side |
| Newey-West | Standard errors robust to autocorrelation and changing variance |
| Out of sample | Evaluated on data not used to build the model |
| QLIKE | Volatility forecast loss that ranks models correctly with a noisy proxy |
| Quasi-maximum likelihood | Maximum likelihood under a normal assumption that stays consistent if returns aren't normal |
| Survivorship bias | Bias from studying only firms that survived to today |
| Value-at-Risk (VaR) | Loss exceeded with a given small probability (e.g. 1%) |
| VAR (vector autoregression) | System where each variable depends on past values of all variables |
| Winsorize | Cap extreme values at chosen percentiles |
