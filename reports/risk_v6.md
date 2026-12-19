# Does attention improve daily volatility forecasts? (v6)

Out-of-sample one-day-ahead variance forecasts, 2018-06-13..2026-11-16, 1293 stocks, index members only, identical stock-days for all six models.

- Target: overnight squared gap (dividend-corrected) + Garman-Klass range variance of day t+1.
- HAR family: log-HAR (Corsi 2009) per stock, 750-day rolling window, refit every 21 days.
- GARCH family: GARCH(1,1)-X per stock, h = w + a e^2 + b h + g' exp(x), g >= 0, quasi-ML, 1000-day window, refit every 126 days.
- x: abnormal log volume of day t (V) and abnormal Wikipedia views of the day before t+1 (W), both capped at +-3.
- Losses: QLIKE (robust to proxy noise, Patton 2011) and MSE of log variance. Diebold-Mariano t: daily cross-sectional mean loss difference, Newey-West (10 lags); negative = first model better. `stocks_improved_%`: share of stocks whose own mean loss falls.
- Jump days: target > 25x the stock's trailing 22-day mean variance (earnings crashes, takeovers); reported with and without them because QLIKE punishes under-prediction without bound.

## 1. Average QLIKE

| universe    | period            | sample          |   stock_days |   stocks |   jump_days_% |   QLIKE HAR |   QLIKE HAR-V |   QLIKE HAR-VW |   QLIKE GARCH |   QLIKE GARCH-V |   QLIKE GARCH-VW |
|:------------|:------------------|:----------------|-------------:|---------:|--------------:|------------:|--------------:|---------------:|--------------:|----------------:|-----------------:|
| S&P 500     | OOS 2018-2026     | all days        |       886486 |      556 |         0.224 |       0.460 |         0.447 |          0.447 |         0.525 |           0.546 |            0.547 |
| S&P 500     | OOS 2018-2026     | excl. jump days |       884500 |      556 |         0.224 |       0.360 |         0.355 |          0.356 |         0.437 |           0.470 |            0.471 |
| S&P 500     | 2018-2023         | all days        |       542896 |      510 |         0.183 |       0.426 |         0.417 |          0.418 |         0.513 |           0.557 |            0.558 |
| S&P 500     | 2018-2023         | excl. jump days |       541902 |      510 |         0.183 |       0.349 |         0.344 |          0.345 |         0.445 |           0.496 |            0.497 |
| S&P 500     | holdout 2024-2026 | all days        |       343590 |      514 |         0.289 |       0.513 |         0.495 |          0.493 |         0.544 |           0.528 |            0.530 |
| S&P 500     | holdout 2024-2026 | excl. jump days |       342598 |      514 |         0.289 |       0.377 |         0.372 |          0.372 |         0.424 |           0.430 |            0.432 |
| S&P 400+600 | OOS 2018-2026     | all days        |       989932 |      843 |         0.272 |       0.485 |         0.475 |          0.479 |         0.550 |           0.559 |            0.559 |
| S&P 400+600 | OOS 2018-2026     | excl. jump days |       987243 |      843 |         0.272 |       0.358 |         0.355 |          0.355 |         0.441 |           0.465 |            0.466 |
| S&P 400+600 | 2018-2023         | all days        |       525843 |      670 |         0.220 |       0.441 |         0.435 |          0.438 |         0.523 |           0.558 |            0.557 |
| S&P 400+600 | 2018-2023         | excl. jump days |       524688 |      670 |         0.220 |       0.343 |         0.341 |          0.341 |         0.440 |           0.481 |            0.481 |
| S&P 400+600 | holdout 2024-2026 | all days        |       464089 |      779 |         0.331 |       0.534 |         0.520 |          0.525 |         0.579 |           0.560 |            0.562 |
| S&P 400+600 | holdout 2024-2026 | excl. jump days |       462555 |      779 |         0.331 |       0.376 |         0.371 |          0.372 |         0.443 |           0.447 |            0.449 |

## 2. Diebold-Mariano tests, QLIKE

| universe    | period            | sample          | comparison          |   loss_change_% |   DM_t |   stocks_improved_% |
|:------------|:------------------|:----------------|:--------------------|----------------:|-------:|--------------------:|
| S&P 500     | OOS 2018-2026     | all days        | HAR-V vs HAR        |          -2.731 | -6.911 |              92.986 |
| S&P 500     | OOS 2018-2026     | all days        | HAR-VW vs HAR-V     |          -0.100 | -1.231 |              45.144 |
| S&P 500     | OOS 2018-2026     | all days        | GARCH-V vs GARCH    |           3.966 |  2.163 |              35.072 |
| S&P 500     | OOS 2018-2026     | all days        | GARCH-VW vs GARCH-V |           0.206 |  0.214 |              44.604 |
| S&P 500     | OOS 2018-2026     | all days        | HAR-V vs GARCH-V    |         -18.049 | -3.806 |              92.986 |
| S&P 500     | OOS 2018-2026     | excl. jump days | HAR-V vs HAR        |          -1.268 | -5.659 |              84.712 |
| S&P 500     | OOS 2018-2026     | excl. jump days | HAR-VW vs HAR-V     |           0.197 |  1.661 |              32.734 |
| S&P 500     | OOS 2018-2026     | excl. jump days | GARCH-V vs GARCH    |           7.600 |  3.093 |              26.619 |
| S&P 500     | OOS 2018-2026     | excl. jump days | GARCH-VW vs GARCH-V |           0.315 |  1.508 |              44.964 |
| S&P 500     | OOS 2018-2026     | excl. jump days | HAR-V vs GARCH-V    |         -24.468 | -4.629 |              98.921 |
| S&P 500     | 2018-2023         | all days        | HAR-V vs HAR        |          -2.125 | -4.124 |              88.627 |
| S&P 500     | 2018-2023         | all days        | HAR-VW vs HAR-V     |           0.172 |  0.709 |              34.902 |
| S&P 500     | 2018-2023         | all days        | GARCH-V vs GARCH    |           8.542 |  2.706 |              28.824 |
| S&P 500     | 2018-2023         | all days        | GARCH-VW vs GARCH-V |           0.159 | -0.136 |              48.039 |
| S&P 500     | 2018-2023         | all days        | HAR-V vs GARCH-V    |         -25.125 | -3.432 |              95.882 |
| S&P 500     | 2018-2023         | excl. jump days | HAR-V vs HAR        |          -1.218 | -3.969 |              80.588 |
| S&P 500     | 2018-2023         | excl. jump days | HAR-VW vs HAR-V     |           0.289 |  1.850 |              29.608 |
| S&P 500     | 2018-2023         | excl. jump days | GARCH-V vs GARCH    |          11.380 |  2.965 |              25.098 |
| S&P 500     | 2018-2023         | excl. jump days | GARCH-VW vs GARCH-V |           0.203 |  0.827 |              49.804 |
| S&P 500     | 2018-2023         | excl. jump days | HAR-V vs GARCH-V    |         -30.524 | -3.865 |              98.824 |
| S&P 500     | holdout 2024-2026 | all days        | HAR-V vs HAR        |          -3.526 | -6.167 |              92.802 |
| S&P 500     | holdout 2024-2026 | all days        | HAR-VW vs HAR-V     |          -0.462 | -2.754 |              55.058 |
| S&P 500     | holdout 2024-2026 | all days        | GARCH-V vs GARCH    |          -2.858 | -2.657 |              55.447 |
| S&P 500     | holdout 2024-2026 | all days        | GARCH-VW vs GARCH-V |           0.285 |  1.218 |              41.051 |
| S&P 500     | holdout 2024-2026 | all days        | HAR-V vs GARCH-V    |          -6.260 | -2.854 |              81.323 |
| S&P 500     | holdout 2024-2026 | excl. jump days | HAR-V vs HAR        |          -1.340 | -4.467 |              79.377 |
| S&P 500     | holdout 2024-2026 | excl. jump days | HAR-VW vs HAR-V     |           0.062 |  0.350 |              41.051 |
| S&P 500     | holdout 2024-2026 | excl. jump days | GARCH-V vs GARCH    |           1.328 |  1.807 |              45.525 |
| S&P 500     | holdout 2024-2026 | excl. jump days | GARCH-VW vs GARCH-V |           0.519 |  2.369 |              42.802 |
| S&P 500     | holdout 2024-2026 | excl. jump days | HAR-V vs GARCH-V    |         -13.420 | -6.480 |              97.471 |
| S&P 400+600 | OOS 2018-2026     | all days        | HAR-V vs HAR        |          -2.047 | -3.836 |              84.698 |
| S&P 400+600 | OOS 2018-2026     | all days        | HAR-VW vs HAR-V     |           0.818 |  1.028 |              44.840 |
| S&P 400+600 | OOS 2018-2026     | all days        | GARCH-V vs GARCH    |           1.716 |  2.324 |              48.399 |
| S&P 400+600 | OOS 2018-2026     | all days        | GARCH-VW vs GARCH-V |           0.056 | -0.704 |              44.484 |
| S&P 400+600 | OOS 2018-2026     | all days        | HAR-V vs GARCH-V    |         -15.072 | -4.069 |              86.240 |
| S&P 400+600 | OOS 2018-2026     | excl. jump days | HAR-V vs HAR        |          -0.923 | -2.055 |              73.665 |
| S&P 400+600 | OOS 2018-2026     | excl. jump days | HAR-VW vs HAR-V     |           0.113 |  1.202 |              37.248 |
| S&P 400+600 | OOS 2018-2026     | excl. jump days | GARCH-V vs GARCH    |           5.397 |  3.111 |              39.383 |
| S&P 400+600 | OOS 2018-2026     | excl. jump days | GARCH-VW vs GARCH-V |           0.180 |  0.827 |              47.331 |
| S&P 400+600 | OOS 2018-2026     | excl. jump days | HAR-V vs GARCH-V    |         -23.689 | -4.957 |              97.272 |
| S&P 400+600 | 2018-2023         | all days        | HAR-V vs HAR        |          -1.314 | -1.784 |              80.000 |
| S&P 400+600 | 2018-2023         | all days        | HAR-VW vs HAR-V     |           0.564 |  1.365 |              36.866 |
| S&P 400+600 | 2018-2023         | all days        | GARCH-V vs GARCH    |           6.728 |  2.894 |              38.806 |
| S&P 400+600 | 2018-2023         | all days        | GARCH-VW vs GARCH-V |          -0.288 | -1.273 |              51.642 |
| S&P 400+600 | 2018-2023         | all days        | HAR-V vs GARCH-V    |         -22.060 | -3.687 |              91.642 |
| S&P 400+600 | 2018-2023         | excl. jump days | HAR-V vs HAR        |          -0.600 | -0.740 |              68.955 |
| S&P 400+600 | 2018-2023         | excl. jump days | HAR-VW vs HAR-V     |           0.138 |  1.230 |              37.612 |
| S&P 400+600 | 2018-2023         | excl. jump days | GARCH-V vs GARCH    |           9.513 |  3.078 |              34.627 |
| S&P 400+600 | 2018-2023         | excl. jump days | GARCH-VW vs GARCH-V |          -0.131 | -0.044 |              55.522 |
| S&P 400+600 | 2018-2023         | excl. jump days | HAR-V vs GARCH-V    |         -29.269 | -4.073 |              97.761 |
| S&P 400+600 | holdout 2024-2026 | all days        | HAR-V vs HAR        |          -2.733 | -3.928 |              86.650 |
| S&P 400+600 | holdout 2024-2026 | all days        | HAR-VW vs HAR-V     |           1.059 |  0.718 |              51.091 |
| S&P 400+600 | holdout 2024-2026 | all days        | GARCH-V vs GARCH    |          -3.413 | -3.581 |              60.077 |
| S&P 400+600 | holdout 2024-2026 | all days        | GARCH-VW vs GARCH-V |           0.445 |  1.499 |              41.977 |
| S&P 400+600 | holdout 2024-2026 | all days        | HAR-V vs GARCH-V    |          -7.170 | -2.716 |              78.306 |
| S&P 400+600 | holdout 2024-2026 | excl. jump days | HAR-V vs HAR        |          -1.258 | -4.427 |              76.252 |
| S&P 400+600 | holdout 2024-2026 | excl. jump days | HAR-VW vs HAR-V     |           0.086 |  0.507 |              38.768 |
| S&P 400+600 | holdout 2024-2026 | excl. jump days | GARCH-V vs GARCH    |           0.768 |  0.984 |              50.706 |
| S&P 400+600 | holdout 2024-2026 | excl. jump days | GARCH-VW vs GARCH-V |           0.561 |  1.833 |              44.159 |
| S&P 400+600 | holdout 2024-2026 | excl. jump days | HAR-V vs GARCH-V    |         -16.868 | -8.248 |              96.406 |

## 3. Diebold-Mariano tests, MSE of log variance

| universe    | period            | sample          | comparison          |   loss_change_% |    DM_t |   stocks_improved_% |
|:------------|:------------------|:----------------|:--------------------|----------------:|--------:|--------------------:|
| S&P 500     | OOS 2018-2026     | all days        | HAR-V vs HAR        |          -1.038 |  -5.564 |              86.151 |
| S&P 500     | OOS 2018-2026     | all days        | HAR-VW vs HAR-V     |           0.078 |   0.351 |              36.691 |
| S&P 500     | OOS 2018-2026     | all days        | GARCH-V vs GARCH    |           1.477 |   1.829 |              36.331 |
| S&P 500     | OOS 2018-2026     | all days        | GARCH-VW vs GARCH-V |          -0.361 |  -3.664 |              53.957 |
| S&P 500     | OOS 2018-2026     | all days        | HAR-V vs GARCH-V    |         -20.049 | -10.291 |              98.921 |
| S&P 500     | OOS 2018-2026     | excl. jump days | HAR-V vs HAR        |          -0.901 |  -4.758 |              80.216 |
| S&P 500     | OOS 2018-2026     | excl. jump days | HAR-VW vs HAR-V     |           0.105 |   0.724 |              33.094 |
| S&P 500     | OOS 2018-2026     | excl. jump days | GARCH-V vs GARCH    |           1.823 |   2.073 |              34.532 |
| S&P 500     | OOS 2018-2026     | excl. jump days | GARCH-VW vs GARCH-V |          -0.367 |  -3.459 |              54.496 |
| S&P 500     | OOS 2018-2026     | excl. jump days | HAR-V vs GARCH-V    |         -21.013 | -10.572 |              98.921 |
| S&P 500     | 2018-2023         | all days        | HAR-V vs HAR        |          -1.105 |  -4.432 |              82.941 |
| S&P 500     | 2018-2023         | all days        | HAR-VW vs HAR-V     |           0.097 |   0.109 |              36.275 |
| S&P 500     | 2018-2023         | all days        | GARCH-V vs GARCH    |           2.973 |   2.199 |              32.157 |
| S&P 500     | 2018-2023         | all days        | GARCH-VW vs GARCH-V |          -0.465 |  -3.470 |              58.627 |
| S&P 500     | 2018-2023         | all days        | HAR-V vs GARCH-V    |         -21.601 |  -7.022 |              99.216 |
| S&P 500     | 2018-2023         | excl. jump days | HAR-V vs HAR        |          -1.015 |  -4.059 |              79.608 |
| S&P 500     | 2018-2023         | excl. jump days | HAR-VW vs HAR-V     |           0.104 |   0.244 |              35.882 |
| S&P 500     | 2018-2023         | excl. jump days | GARCH-V vs GARCH    |           3.243 |   2.271 |              30.588 |
| S&P 500     | 2018-2023         | excl. jump days | GARCH-VW vs GARCH-V |          -0.475 |  -3.275 |              59.020 |
| S&P 500     | 2018-2023         | excl. jump days | HAR-V vs GARCH-V    |         -22.383 |  -7.181 |              99.216 |
| S&P 500     | holdout 2024-2026 | all days        | HAR-V vs HAR        |          -0.941 |  -3.378 |              80.934 |
| S&P 500     | holdout 2024-2026 | all days        | HAR-VW vs HAR-V     |           0.050 |   0.383 |              40.078 |
| S&P 500     | holdout 2024-2026 | all days        | GARCH-V vs GARCH    |          -0.729 |  -1.124 |              44.358 |
| S&P 500     | holdout 2024-2026 | all days        | GARCH-VW vs GARCH-V |          -0.201 |  -1.286 |              54.086 |
| S&P 500     | holdout 2024-2026 | all days        | HAR-V vs GARCH-V    |         -17.675 | -12.495 |              98.444 |
| S&P 500     | holdout 2024-2026 | excl. jump days | HAR-V vs HAR        |          -0.731 |  -2.474 |              74.319 |
| S&P 500     | holdout 2024-2026 | excl. jump days | HAR-VW vs HAR-V     |           0.105 |   0.766 |              34.825 |
| S&P 500     | holdout 2024-2026 | excl. jump days | GARCH-V vs GARCH    |          -0.302 |  -0.438 |              42.023 |
| S&P 500     | holdout 2024-2026 | excl. jump days | GARCH-VW vs GARCH-V |          -0.201 |  -1.216 |              55.253 |
| S&P 500     | holdout 2024-2026 | excl. jump days | HAR-V vs GARCH-V    |         -18.890 | -12.940 |              98.444 |
| S&P 400+600 | OOS 2018-2026     | all days        | HAR-V vs HAR        |          -0.621 |  -3.922 |              76.275 |
| S&P 400+600 | OOS 2018-2026     | all days        | HAR-VW vs HAR-V     |           0.041 |  -0.160 |              38.909 |
| S&P 400+600 | OOS 2018-2026     | all days        | GARCH-V vs GARCH    |           0.803 |   2.125 |              43.179 |
| S&P 400+600 | OOS 2018-2026     | all days        | GARCH-VW vs GARCH-V |          -0.165 |  -2.224 |              53.381 |
| S&P 400+600 | OOS 2018-2026     | all days        | HAR-V vs GARCH-V    |         -23.487 | -11.680 |              96.441 |
| S&P 400+600 | OOS 2018-2026     | excl. jump days | HAR-V vs HAR        |          -0.467 |  -3.134 |              70.225 |
| S&P 400+600 | OOS 2018-2026     | excl. jump days | HAR-VW vs HAR-V     |           0.059 |   0.157 |              36.418 |
| S&P 400+600 | OOS 2018-2026     | excl. jump days | GARCH-V vs GARCH    |           1.157 |   2.350 |              41.281 |
| S&P 400+600 | OOS 2018-2026     | excl. jump days | GARCH-VW vs GARCH-V |          -0.174 |  -2.030 |              53.499 |
| S&P 400+600 | OOS 2018-2026     | excl. jump days | HAR-V vs GARCH-V    |         -24.768 | -11.964 |              96.679 |
| S&P 400+600 | 2018-2023         | all days        | HAR-V vs HAR        |          -0.381 |  -2.476 |              60.448 |
| S&P 400+600 | 2018-2023         | all days        | HAR-VW vs HAR-V     |           0.042 |  -0.580 |              41.045 |
| S&P 400+600 | 2018-2023         | all days        | GARCH-V vs GARCH    |           2.567 |   2.623 |              34.627 |
| S&P 400+600 | 2018-2023         | all days        | GARCH-VW vs GARCH-V |          -0.410 |  -2.986 |              58.507 |
| S&P 400+600 | 2018-2023         | all days        | HAR-V vs GARCH-V    |         -23.756 |  -7.546 |              94.328 |
| S&P 400+600 | 2018-2023         | excl. jump days | HAR-V vs HAR        |          -0.279 |  -2.145 |              55.970 |
| S&P 400+600 | 2018-2023         | excl. jump days | HAR-VW vs HAR-V     |           0.034 |  -0.554 |              42.239 |
| S&P 400+600 | 2018-2023         | excl. jump days | GARCH-V vs GARCH    |           2.836 |   2.682 |              33.582 |
| S&P 400+600 | 2018-2023         | excl. jump days | GARCH-VW vs GARCH-V |          -0.418 |  -2.761 |              58.507 |
| S&P 400+600 | 2018-2023         | excl. jump days | HAR-V vs GARCH-V    |         -24.748 |  -7.701 |              94.328 |
| S&P 400+600 | holdout 2024-2026 | all days        | HAR-V vs HAR        |          -0.880 |  -3.622 |              78.819 |
| S&P 400+600 | holdout 2024-2026 | all days        | HAR-VW vs HAR-V     |           0.039 |   0.434 |              38.768 |
| S&P 400+600 | holdout 2024-2026 | all days        | GARCH-V vs GARCH    |          -1.048 |  -1.593 |              51.605 |
| S&P 400+600 | holdout 2024-2026 | all days        | GARCH-VW vs GARCH-V |           0.101 |   0.572 |              49.807 |
| S&P 400+600 | holdout 2024-2026 | all days        | HAR-V vs GARCH-V    |         -23.195 | -17.198 |              97.176 |
| S&P 400+600 | holdout 2024-2026 | excl. jump days | HAR-V vs HAR        |          -0.673 |  -2.599 |              74.326 |
| S&P 400+600 | holdout 2024-2026 | excl. jump days | HAR-VW vs HAR-V     |           0.086 |   0.863 |              34.660 |
| S&P 400+600 | holdout 2024-2026 | excl. jump days | GARCH-V vs GARCH    |          -0.631 |  -0.928 |              49.037 |
| S&P 400+600 | holdout 2024-2026 | excl. jump days | GARCH-VW vs GARCH-V |           0.095 |   0.531 |              49.551 |
| S&P 400+600 | holdout 2024-2026 | excl. jump days | HAR-V vs GARCH-V    |         -24.790 | -17.795 |              97.047 |

## 4. Full-sample HAR-VW coefficients per stock (descriptive, HAC t)

| universe    |   stocks |   median_b_avol |   share_t_avol_gt2 |   median_b_awiki |   share_t_awiki_gt2 |   share_t_awiki_lt_m2 |
|:------------|---------:|----------------:|-------------------:|-----------------:|--------------------:|----------------------:|
| S&P 400+600 |      816 |           0.126 |              0.735 |            0.017 |               0.087 |                 0.029 |
| S&P 500     |      494 |           0.182 |              0.846 |            0.043 |               0.188 |                 0.018 |

# Value-at-Risk and Expected Shortfall (v6)

One-day VaR/ES of long positions, 2018-07-27..2026-11-16, 1271 stocks. Each variance model is turned into VaR/ES by filtered historical simulation (empirical quantile and tail mean of the previous 500 standardised returns, updated every 21 days). HS = plain historical simulation on raw returns (benchmark).

- `hit_rate_%`: share of days with a loss beyond VaR (should equal alpha).
- Per-stock backtests, share of stocks rejected at 5% (about 5% expected for a correct model): Kupiec unconditional coverage, Christoffersen independence and conditional coverage, McNeil-Frey ES test (exceedance residuals mean zero).
- Model comparison: tick loss (VaR) and FZ0 loss (VaR and ES jointly), Diebold-Mariano t over days; negative = first model better.

## 5. Backtests

| universe    | period            | alpha   | model    |   stocks |   hit_rate_% |   reject_kupiec_% |   reject_indep_% |   reject_cc_% |   reject_es_% |
|:------------|:------------------|:--------|:---------|---------:|-------------:|------------------:|-----------------:|--------------:|--------------:|
| S&P 500     | OOS 2018-2026     | 1%      | HAR      |      512 |         1.26 |              8.01 |            10.35 |         12.30 |          2.79 |
| S&P 500     | OOS 2018-2026     | 1%      | HAR-V    |      512 |         1.26 |              8.40 |            10.35 |         13.28 |          2.78 |
| S&P 500     | OOS 2018-2026     | 1%      | HAR-VW   |      512 |         1.27 |              8.01 |            10.35 |         12.89 |          3.38 |
| S&P 500     | OOS 2018-2026     | 1%      | GARCH    |      512 |         1.27 |             10.16 |            14.65 |         18.95 |          4.57 |
| S&P 500     | OOS 2018-2026     | 1%      | GARCH-V  |      512 |         1.29 |             11.52 |            15.82 |         19.92 |          3.78 |
| S&P 500     | OOS 2018-2026     | 1%      | GARCH-VW |      512 |         1.29 |             13.09 |            16.21 |         21.09 |          4.19 |
| S&P 500     | OOS 2018-2026     | 1%      | HS       |      512 |         1.48 |             39.65 |            57.23 |         68.55 |         20.48 |
| S&P 500     | OOS 2018-2026     | 2.5%    | HAR      |      512 |         2.73 |              1.95 |            13.28 |          8.59 |          2.73 |
| S&P 500     | OOS 2018-2026     | 2.5%    | HAR-V    |      512 |         2.74 |              2.15 |            11.13 |          7.42 |          2.54 |
| S&P 500     | OOS 2018-2026     | 2.5%    | HAR-VW   |      512 |         2.74 |              2.54 |            11.52 |          8.40 |          2.34 |
| S&P 500     | OOS 2018-2026     | 2.5%    | GARCH    |      512 |         2.76 |              5.86 |            15.04 |         12.30 |          2.15 |
| S&P 500     | OOS 2018-2026     | 2.5%    | GARCH-V  |      512 |         2.79 |              8.01 |            16.60 |         14.26 |          2.15 |
| S&P 500     | OOS 2018-2026     | 2.5%    | GARCH-VW |      512 |         2.79 |              7.62 |            16.99 |         15.23 |          2.54 |
| S&P 500     | OOS 2018-2026     | 2.5%    | HS       |      512 |         3.04 |             20.51 |            65.23 |         68.75 |          6.25 |
| S&P 500     | OOS 2018-2026     | 5%      | HAR      |      512 |         5.23 |              2.73 |            14.84 |          9.38 |          1.56 |
| S&P 500     | OOS 2018-2026     | 5%      | HAR-V    |      512 |         5.23 |              1.95 |            13.09 |          8.01 |          1.56 |
| S&P 500     | OOS 2018-2026     | 5%      | HAR-VW   |      512 |         5.24 |              2.15 |            12.50 |          7.03 |          1.56 |
| S&P 500     | OOS 2018-2026     | 5%      | GARCH    |      512 |         5.26 |              4.88 |            18.36 |         13.09 |          0.98 |
| S&P 500     | OOS 2018-2026     | 5%      | GARCH-V  |      512 |         5.28 |              7.23 |            17.97 |         16.02 |          0.20 |
| S&P 500     | OOS 2018-2026     | 5%      | GARCH-VW |      512 |         5.28 |              7.62 |            16.60 |         15.62 |          0.20 |
| S&P 500     | OOS 2018-2026     | 5%      | HS       |      512 |         5.60 |             21.48 |            66.02 |         67.38 |          2.54 |
| S&P 500     | 2018-2023         | 1%      | HAR      |      464 |         1.25 |              5.39 |             6.90 |          9.05 |          5.31 |
| S&P 500     | 2018-2023         | 1%      | HAR-V    |      464 |         1.25 |              6.90 |             8.19 |          9.70 |          4.43 |
| S&P 500     | 2018-2023         | 1%      | HAR-VW   |      464 |         1.25 |              6.68 |             7.76 |          9.70 |          4.44 |
| S&P 500     | 2018-2023         | 1%      | GARCH    |      464 |         1.25 |              7.76 |            10.78 |         13.15 |          7.81 |
| S&P 500     | 2018-2023         | 1%      | GARCH-V  |      464 |         1.25 |              7.54 |            11.64 |         13.58 |          7.92 |
| S&P 500     | 2018-2023         | 1%      | GARCH-VW |      464 |         1.26 |              8.84 |            12.07 |         13.58 |          7.94 |
| S&P 500     | 2018-2023         | 1%      | HS       |      464 |         1.51 |             28.66 |            51.51 |         56.47 |         25.17 |
| S&P 500     | 2018-2023         | 2.5%    | HAR      |      464 |         2.65 |              1.29 |            14.01 |          7.33 |          3.88 |
| S&P 500     | 2018-2023         | 2.5%    | HAR-V    |      464 |         2.62 |              1.72 |            11.64 |          6.68 |          3.88 |
| S&P 500     | 2018-2023         | 2.5%    | HAR-VW   |      464 |         2.61 |              1.72 |            12.28 |          7.54 |          3.67 |
| S&P 500     | 2018-2023         | 2.5%    | GARCH    |      464 |         2.64 |              3.23 |            11.85 |         10.99 |          3.90 |
| S&P 500     | 2018-2023         | 2.5%    | GARCH-V  |      464 |         2.61 |              4.53 |            14.01 |         11.85 |          3.46 |
| S&P 500     | 2018-2023         | 2.5%    | GARCH-VW |      464 |         2.61 |              4.09 |            14.01 |         12.07 |          2.81 |
| S&P 500     | 2018-2023         | 2.5%    | HS       |      464 |         2.96 |             11.42 |            61.85 |         57.33 |          6.29 |
| S&P 500     | 2018-2023         | 5%      | HAR      |      464 |         5.05 |              1.51 |            17.46 |         10.34 |          3.23 |
| S&P 500     | 2018-2023         | 5%      | HAR-V    |      464 |         5.01 |              1.08 |            15.73 |          8.19 |          3.45 |
| S&P 500     | 2018-2023         | 5%      | HAR-VW   |      464 |         5.02 |              1.08 |            15.09 |          8.84 |          3.02 |
| S&P 500     | 2018-2023         | 5%      | GARCH    |      464 |         5.04 |              3.45 |            19.18 |         12.72 |          1.94 |
| S&P 500     | 2018-2023         | 5%      | GARCH-V  |      464 |         4.95 |              4.09 |            19.61 |         15.73 |          1.72 |
| S&P 500     | 2018-2023         | 5%      | GARCH-VW |      464 |         4.95 |              4.31 |            19.40 |         15.73 |          1.94 |
| S&P 500     | 2018-2023         | 5%      | HS       |      464 |         5.39 |              9.91 |            67.24 |         61.85 |          2.59 |
| S&P 500     | holdout 2024-2026 | 1%      | HAR      |      480 |         1.27 |              5.00 |             3.33 |          4.38 |          2.79 |
| S&P 500     | holdout 2024-2026 | 1%      | HAR-V    |      480 |         1.28 |              5.00 |             2.71 |          3.75 |          3.00 |
| S&P 500     | holdout 2024-2026 | 1%      | HAR-VW   |      480 |         1.28 |              5.62 |             2.71 |          4.38 |          3.23 |
| S&P 500     | holdout 2024-2026 | 1%      | GARCH    |      480 |         1.30 |              6.25 |             3.96 |          7.50 |          2.38 |
| S&P 500     | holdout 2024-2026 | 1%      | GARCH-V  |      480 |         1.33 |              8.33 |             3.54 |          8.33 |          2.82 |
| S&P 500     | holdout 2024-2026 | 1%      | GARCH-VW |      480 |         1.34 |              8.75 |             2.50 |          9.17 |          2.39 |
| S&P 500     | holdout 2024-2026 | 1%      | HS       |      480 |         1.44 |             16.67 |            15.42 |         22.92 |          2.63 |
| S&P 500     | holdout 2024-2026 | 2.5%    | HAR      |      480 |         2.85 |              4.38 |             4.38 |          4.38 |          2.50 |
| S&P 500     | holdout 2024-2026 | 2.5%    | HAR-V    |      480 |         2.89 |              6.04 |             3.54 |          5.21 |          1.67 |
| S&P 500     | holdout 2024-2026 | 2.5%    | HAR-VW   |      480 |         2.89 |              5.21 |             3.96 |          5.83 |          1.46 |
| S&P 500     | holdout 2024-2026 | 2.5%    | GARCH    |      480 |         2.91 |              9.58 |             7.71 |          9.38 |          1.26 |
| S&P 500     | holdout 2024-2026 | 2.5%    | GARCH-V  |      480 |         3.01 |             16.04 |             6.25 |         13.33 |          1.88 |
| S&P 500     | holdout 2024-2026 | 2.5%    | GARCH-VW |      480 |         3.01 |             14.79 |             6.25 |         13.12 |          2.09 |
| S&P 500     | holdout 2024-2026 | 2.5%    | HS       |      480 |         3.15 |             23.54 |            21.46 |         30.42 |          2.51 |
| S&P 500     | holdout 2024-2026 | 5%      | HAR      |      480 |         5.47 |              3.12 |             7.08 |          3.75 |          2.50 |
| S&P 500     | holdout 2024-2026 | 5%      | HAR-V    |      480 |         5.50 |              3.96 |             6.25 |          4.58 |          1.67 |
| S&P 500     | holdout 2024-2026 | 5%      | HAR-VW   |      480 |         5.51 |              2.92 |             5.62 |          3.96 |          1.67 |
| S&P 500     | holdout 2024-2026 | 5%      | GARCH    |      480 |         5.54 |             10.21 |             9.38 |         10.00 |          2.08 |
| S&P 500     | holdout 2024-2026 | 5%      | GARCH-V  |      480 |         5.70 |             16.04 |             8.96 |         14.17 |          1.46 |
| S&P 500     | holdout 2024-2026 | 5%      | GARCH-VW |      480 |         5.70 |             16.04 |             8.12 |         13.54 |          1.46 |
| S&P 500     | holdout 2024-2026 | 5%      | HS       |      480 |         5.88 |             22.71 |            17.08 |         26.88 |          2.29 |
| S&P 400+600 | OOS 2018-2026     | 1%      | HAR      |      724 |         1.21 |              5.39 |            10.64 |         10.64 |          3.23 |
| S&P 400+600 | OOS 2018-2026     | 1%      | HAR-V    |      724 |         1.21 |              5.94 |            10.77 |         10.91 |          3.51 |
| S&P 400+600 | OOS 2018-2026     | 1%      | HAR-VW   |      724 |         1.22 |              6.63 |            10.22 |         11.05 |          4.24 |
| S&P 400+600 | OOS 2018-2026     | 1%      | GARCH    |      724 |         1.22 |              8.15 |            11.60 |         13.40 |          3.53 |
| S&P 400+600 | OOS 2018-2026     | 1%      | GARCH-V  |      724 |         1.23 |             10.36 |            11.33 |         15.75 |          4.55 |
| S&P 400+600 | OOS 2018-2026     | 1%      | GARCH-VW |      724 |         1.23 |             11.05 |            11.05 |         15.75 |          4.41 |
| S&P 400+600 | OOS 2018-2026     | 1%      | HS       |      724 |         1.30 |             19.89 |            34.53 |         39.23 |          9.30 |
| S&P 400+600 | OOS 2018-2026     | 2.5%    | HAR      |      724 |         2.68 |              2.90 |            13.54 |          9.53 |          3.33 |
| S&P 400+600 | OOS 2018-2026     | 2.5%    | HAR-V    |      724 |         2.68 |              3.18 |            12.29 |          9.39 |          3.46 |
| S&P 400+600 | OOS 2018-2026     | 2.5%    | HAR-VW   |      724 |         2.68 |              3.31 |            12.43 |          8.98 |          3.60 |
| S&P 400+600 | OOS 2018-2026     | 2.5%    | GARCH    |      724 |         2.65 |              7.04 |            14.78 |         14.09 |          2.78 |
| S&P 400+600 | OOS 2018-2026     | 2.5%    | GARCH-V  |      724 |         2.68 |             11.05 |            14.09 |         15.75 |          2.93 |
| S&P 400+600 | OOS 2018-2026     | 2.5%    | GARCH-VW |      724 |         2.68 |             11.19 |            13.81 |         14.78 |          2.93 |
| S&P 400+600 | OOS 2018-2026     | 2.5%    | HS       |      724 |         2.78 |             19.89 |            39.50 |         44.48 |          4.30 |
| S&P 400+600 | OOS 2018-2026     | 5%      | HAR      |      724 |         5.13 |              4.01 |            12.71 |          8.98 |          2.76 |
| S&P 400+600 | OOS 2018-2026     | 5%      | HAR-V    |      724 |         5.14 |              4.28 |            12.71 |          9.25 |          2.76 |
| S&P 400+600 | OOS 2018-2026     | 5%      | HAR-VW   |      724 |         5.14 |              4.56 |            12.57 |          9.39 |          2.62 |
| S&P 400+600 | OOS 2018-2026     | 5%      | GARCH    |      724 |         5.08 |              8.70 |            14.36 |         14.78 |          3.18 |
| S&P 400+600 | OOS 2018-2026     | 5%      | GARCH-V  |      724 |         5.10 |             13.40 |            15.61 |         19.34 |          3.32 |
| S&P 400+600 | OOS 2018-2026     | 5%      | GARCH-VW |      724 |         5.10 |             12.85 |            14.50 |         18.09 |          3.32 |
| S&P 400+600 | OOS 2018-2026     | 5%      | HS       |      724 |         5.23 |             24.03 |            39.92 |         46.41 |          2.35 |
| S&P 400+600 | 2018-2023         | 1%      | HAR      |      572 |         1.16 |              6.29 |             9.09 |          9.79 |          6.24 |
| S&P 400+600 | 2018-2023         | 1%      | HAR-V    |      572 |         1.16 |              6.12 |             9.09 |          9.97 |          5.48 |
| S&P 400+600 | 2018-2023         | 1%      | HAR-VW   |      572 |         1.16 |              6.99 |             9.44 |         10.49 |          6.30 |
| S&P 400+600 | 2018-2023         | 1%      | GARCH    |      572 |         1.09 |              5.94 |             8.74 |          9.44 |          7.26 |
| S&P 400+600 | 2018-2023         | 1%      | GARCH-V  |      572 |         1.07 |              7.34 |             8.92 |         10.84 |          8.28 |
| S&P 400+600 | 2018-2023         | 1%      | GARCH-VW |      572 |         1.07 |              7.87 |             8.57 |         10.14 |          8.91 |
| S&P 400+600 | 2018-2023         | 1%      | HS       |      572 |         1.19 |             16.78 |            29.72 |         32.69 |         18.59 |
| S&P 400+600 | 2018-2023         | 2.5%    | HAR      |      572 |         2.53 |              2.62 |            14.34 |          9.97 |          4.39 |
| S&P 400+600 | 2018-2023         | 2.5%    | HAR-V    |      572 |         2.50 |              2.80 |            13.29 |          8.92 |          4.91 |
| S&P 400+600 | 2018-2023         | 2.5%    | HAR-VW   |      572 |         2.49 |              2.27 |            13.11 |          9.09 |          4.57 |
| S&P 400+600 | 2018-2023         | 2.5%    | GARCH    |      572 |         2.34 |             10.66 |            12.59 |         12.59 |          4.26 |
| S&P 400+600 | 2018-2023         | 2.5%    | GARCH-V  |      572 |         2.29 |             13.64 |            13.64 |         15.21 |          5.72 |
| S&P 400+600 | 2018-2023         | 2.5%    | GARCH-VW |      572 |         2.28 |             12.41 |            12.76 |         15.03 |          5.90 |
| S&P 400+600 | 2018-2023         | 2.5%    | HS       |      572 |         2.42 |             19.23 |            33.57 |         41.78 |          8.84 |
| S&P 400+600 | 2018-2023         | 5%      | HAR      |      572 |         4.90 |              3.32 |            13.81 |          9.09 |          5.24 |
| S&P 400+600 | 2018-2023         | 5%      | HAR-V    |      572 |         4.85 |              4.20 |            13.11 |         10.66 |          5.42 |
| S&P 400+600 | 2018-2023         | 5%      | HAR-VW   |      572 |         4.86 |              4.37 |            13.46 |          9.97 |          5.07 |
| S&P 400+600 | 2018-2023         | 5%      | GARCH    |      572 |         4.56 |             16.96 |            12.24 |         19.93 |          6.12 |
| S&P 400+600 | 2018-2023         | 5%      | GARCH-V  |      572 |         4.44 |             22.55 |            15.21 |         27.27 |          5.78 |
| S&P 400+600 | 2018-2023         | 5%      | GARCH-VW |      572 |         4.43 |             23.95 |            14.34 |         25.87 |          5.95 |
| S&P 400+600 | 2018-2023         | 5%      | HS       |      572 |         4.66 |             26.22 |            33.57 |         48.25 |          8.04 |
| S&P 400+600 | holdout 2024-2026 | 1%      | HAR      |      655 |         1.26 |              4.27 |             2.90 |          3.97 |          5.26 |
| S&P 400+600 | holdout 2024-2026 | 1%      | HAR-V    |      655 |         1.27 |              5.19 |             3.05 |          4.27 |          4.28 |
| S&P 400+600 | holdout 2024-2026 | 1%      | HAR-VW   |      655 |         1.28 |              4.89 |             2.75 |          4.58 |          4.57 |
| S&P 400+600 | holdout 2024-2026 | 1%      | GARCH    |      655 |         1.34 |              8.24 |             5.50 |          9.16 |          3.76 |
| S&P 400+600 | holdout 2024-2026 | 1%      | GARCH-V  |      655 |         1.39 |             12.98 |             4.27 |         12.21 |          5.21 |
| S&P 400+600 | holdout 2024-2026 | 1%      | GARCH-VW |      655 |         1.39 |             13.74 |             5.19 |         13.89 |          5.77 |
| S&P 400+600 | holdout 2024-2026 | 1%      | HS       |      655 |         1.42 |             17.86 |            17.71 |         25.34 |          4.07 |
| S&P 400+600 | holdout 2024-2026 | 2.5%    | HAR      |      655 |         2.84 |              7.02 |             5.50 |          6.72 |          3.69 |
| S&P 400+600 | holdout 2024-2026 | 2.5%    | HAR-V    |      655 |         2.86 |              7.02 |             5.80 |          7.63 |          3.36 |
| S&P 400+600 | holdout 2024-2026 | 2.5%    | HAR-VW   |      655 |         2.87 |              7.48 |             5.04 |          7.63 |          3.37 |
| S&P 400+600 | holdout 2024-2026 | 2.5%    | GARCH    |      655 |         2.97 |             12.21 |             7.94 |         13.74 |          3.22 |
| S&P 400+600 | holdout 2024-2026 | 2.5%    | GARCH-V  |      655 |         3.07 |             17.56 |             5.65 |         17.25 |          2.91 |
| S&P 400+600 | holdout 2024-2026 | 2.5%    | GARCH-VW |      655 |         3.08 |             19.24 |             6.26 |         16.18 |          2.76 |
| S&P 400+600 | holdout 2024-2026 | 2.5%    | HS       |      655 |         3.13 |             24.12 |            20.61 |         31.45 |          2.29 |
| S&P 400+600 | holdout 2024-2026 | 5%      | HAR      |      655 |         5.37 |              5.65 |             6.56 |          5.95 |          3.21 |
| S&P 400+600 | holdout 2024-2026 | 5%      | HAR-V    |      655 |         5.43 |              7.18 |             4.89 |          6.56 |          2.75 |
| S&P 400+600 | holdout 2024-2026 | 5%      | HAR-VW   |      655 |         5.42 |              6.87 |             5.80 |          7.02 |          3.05 |
| S&P 400+600 | holdout 2024-2026 | 5%      | GARCH    |      655 |         5.62 |             15.42 |            10.08 |         15.27 |          3.05 |
| S&P 400+600 | holdout 2024-2026 | 5%      | GARCH-V  |      655 |         5.77 |             20.76 |             7.33 |         18.93 |          3.21 |
| S&P 400+600 | holdout 2024-2026 | 5%      | GARCH-VW |      655 |         5.78 |             20.46 |             7.33 |         19.39 |          3.21 |
| S&P 400+600 | holdout 2024-2026 | 5%      | HS       |      655 |         5.82 |             28.55 |            22.60 |         34.81 |          1.68 |

## 6. Model comparison, tick and FZ0 loss

| universe    | period            | alpha   | comparison          | loss   |   loss_change_% |   DM_t |   stocks_improved_% |
|:------------|:------------------|:--------|:--------------------|:-------|----------------:|-------:|--------------------:|
| S&P 500     | OOS 2018-2026     | 1%      | HAR vs HS           | tick   |          -18.10 |  -1.71 |               94.29 |
| S&P 500     | OOS 2018-2026     | 1%      | HAR vs HS           | FZ0    |          -24.94 |  -1.59 |               92.82 |
| S&P 500     | OOS 2018-2026     | 1%      | HAR-V vs HAR        | tick   |           -0.73 |  -2.76 |               70.90 |
| S&P 500     | OOS 2018-2026     | 1%      | HAR-V vs HAR        | FZ0    |           -0.59 |  -1.14 |               75.69 |
| S&P 500     | OOS 2018-2026     | 1%      | HAR-VW vs HAR-V     | tick   |            0.02 |  -0.21 |               47.15 |
| S&P 500     | OOS 2018-2026     | 1%      | HAR-VW vs HAR-V     | FZ0    |           -0.02 |  -0.88 |               50.46 |
| S&P 500     | OOS 2018-2026     | 1%      | GARCH-V vs GARCH    | tick   |            0.76 |   0.75 |               45.86 |
| S&P 500     | OOS 2018-2026     | 1%      | GARCH-V vs GARCH    | FZ0    |            0.12 |   0.32 |               47.88 |
| S&P 500     | OOS 2018-2026     | 1%      | GARCH-VW vs GARCH-V | tick   |           -0.03 |  -1.22 |               48.25 |
| S&P 500     | OOS 2018-2026     | 1%      | GARCH-VW vs GARCH-V | FZ0    |            0.06 |  -0.74 |               45.86 |
| S&P 500     | OOS 2018-2026     | 1%      | HAR-V vs GARCH-V    | tick   |           -6.12 |  -1.62 |               79.93 |
| S&P 500     | OOS 2018-2026     | 1%      | HAR-V vs GARCH-V    | FZ0    |           -4.29 |  -1.10 |               80.11 |
| S&P 500     | OOS 2018-2026     | 2.5%    | HAR vs HS           | tick   |          -11.68 |  -1.89 |               95.95 |
| S&P 500     | OOS 2018-2026     | 2.5%    | HAR vs HS           | FZ0    |          -11.34 |  -1.75 |               96.32 |
| S&P 500     | OOS 2018-2026     | 2.5%    | HAR-V vs HAR        | tick   |           -0.37 |  -1.18 |               68.51 |
| S&P 500     | OOS 2018-2026     | 2.5%    | HAR-V vs HAR        | FZ0    |           -0.30 |  -1.81 |               77.90 |
| S&P 500     | OOS 2018-2026     | 2.5%    | HAR-VW vs HAR-V     | tick   |            0.02 |  -0.20 |               45.49 |
| S&P 500     | OOS 2018-2026     | 2.5%    | HAR-VW vs HAR-V     | FZ0    |           -0.01 |  -0.79 |               49.91 |
| S&P 500     | OOS 2018-2026     | 2.5%    | GARCH-V vs GARCH    | tick   |            1.22 |   0.58 |               39.23 |
| S&P 500     | OOS 2018-2026     | 2.5%    | GARCH-V vs GARCH    | FZ0    |            0.24 |  -0.35 |               41.62 |
| S&P 500     | OOS 2018-2026     | 2.5%    | GARCH-VW vs GARCH-V | tick   |           -0.04 |   0.22 |               48.62 |
| S&P 500     | OOS 2018-2026     | 2.5%    | GARCH-VW vs GARCH-V | FZ0    |            0.01 |   0.37 |               48.43 |
| S&P 500     | OOS 2018-2026     | 2.5%    | HAR-V vs GARCH-V    | tick   |           -4.77 |  -0.89 |               86.56 |
| S&P 500     | OOS 2018-2026     | 2.5%    | HAR-V vs GARCH-V    | FZ0    |           -2.71 |  -0.85 |               88.58 |
| S&P 500     | OOS 2018-2026     | 5%      | HAR vs HS           | tick   |           -7.99 |  -2.20 |               96.50 |
| S&P 500     | OOS 2018-2026     | 5%      | HAR vs HS           | FZ0    |           -6.78 |  -1.94 |               96.13 |
| S&P 500     | OOS 2018-2026     | 5%      | HAR-V vs HAR        | tick   |           -0.21 |  -2.42 |               61.69 |
| S&P 500     | OOS 2018-2026     | 5%      | HAR-V vs HAR        | FZ0    |           -0.18 |  -2.85 |               72.56 |
| S&P 500     | OOS 2018-2026     | 5%      | HAR-VW vs HAR-V     | tick   |            0.02 |  -1.69 |               43.46 |
| S&P 500     | OOS 2018-2026     | 5%      | HAR-VW vs HAR-V     | FZ0    |           -0.00 |  -1.97 |               48.43 |
| S&P 500     | OOS 2018-2026     | 5%      | GARCH-V vs GARCH    | tick   |            1.13 |   1.17 |               33.70 |
| S&P 500     | OOS 2018-2026     | 5%      | GARCH-V vs GARCH    | FZ0    |            0.27 |  -0.26 |               39.41 |
| S&P 500     | OOS 2018-2026     | 5%      | GARCH-VW vs GARCH-V | tick   |           -0.03 |  -0.63 |               49.54 |
| S&P 500     | OOS 2018-2026     | 5%      | GARCH-VW vs GARCH-V | FZ0    |            0.00 |   0.50 |               48.07 |
| S&P 500     | OOS 2018-2026     | 5%      | HAR-V vs GARCH-V    | tick   |           -3.75 |  -0.07 |               88.21 |
| S&P 500     | OOS 2018-2026     | 5%      | HAR-V vs GARCH-V    | FZ0    |           -1.95 |   0.08 |               90.42 |
| S&P 500     | 2018-2023         | 1%      | HAR vs HS           | tick   |          -25.51 |  -1.56 |               95.33 |
| S&P 500     | 2018-2023         | 1%      | HAR vs HS           | FZ0    |          -49.21 |  -1.49 |               93.50 |
| S&P 500     | 2018-2023         | 1%      | HAR-V vs HAR        | tick   |           -0.74 |  -2.01 |               63.21 |
| S&P 500     | 2018-2023         | 1%      | HAR-V vs HAR        | FZ0    |           -0.51 |  -0.59 |               69.31 |
| S&P 500     | 2018-2023         | 1%      | HAR-VW vs HAR-V     | tick   |            0.18 |   0.65 |               40.04 |
| S&P 500     | 2018-2023         | 1%      | HAR-VW vs HAR-V     | FZ0    |            0.10 |  -0.39 |               41.87 |
| S&P 500     | 2018-2023         | 1%      | GARCH-V vs GARCH    | tick   |            2.77 |   1.37 |               39.02 |
| S&P 500     | 2018-2023         | 1%      | GARCH-V vs GARCH    | FZ0    |            1.35 |   0.89 |               42.28 |
| S&P 500     | 2018-2023         | 1%      | GARCH-VW vs GARCH-V | tick   |            0.07 |  -0.94 |               46.75 |
| S&P 500     | 2018-2023         | 1%      | GARCH-VW vs GARCH-V | FZ0    |            0.19 |  -0.58 |               44.31 |
| S&P 500     | 2018-2023         | 1%      | HAR-V vs GARCH-V    | tick   |           -8.94 |  -1.40 |               81.30 |
| S&P 500     | 2018-2023         | 1%      | HAR-V vs GARCH-V    | FZ0    |           -6.64 |  -0.88 |               79.27 |
| S&P 500     | 2018-2023         | 2.5%    | HAR vs HS           | tick   |          -16.09 |  -1.64 |               96.75 |
| S&P 500     | 2018-2023         | 2.5%    | HAR vs HS           | FZ0    |          -19.47 |  -1.58 |               96.75 |
| S&P 500     | 2018-2023         | 2.5%    | HAR-V vs HAR        | tick   |           -0.42 |  -0.72 |               61.99 |
| S&P 500     | 2018-2023         | 2.5%    | HAR-V vs HAR        | FZ0    |           -0.26 |  -0.95 |               67.68 |
| S&P 500     | 2018-2023         | 2.5%    | HAR-VW vs HAR-V     | tick   |            0.12 |   0.35 |               41.46 |
| S&P 500     | 2018-2023         | 2.5%    | HAR-VW vs HAR-V     | FZ0    |            0.05 |  -0.19 |               43.09 |
| S&P 500     | 2018-2023         | 2.5%    | GARCH-V vs GARCH    | tick   |            2.59 |   0.96 |               29.67 |
| S&P 500     | 2018-2023         | 2.5%    | GARCH-V vs GARCH    | FZ0    |            0.97 |   0.27 |               33.54 |
| S&P 500     | 2018-2023         | 2.5%    | GARCH-VW vs GARCH-V | tick   |            0.01 |   0.64 |               48.37 |
| S&P 500     | 2018-2023         | 2.5%    | GARCH-VW vs GARCH-V | FZ0    |            0.08 |   0.65 |               46.95 |
| S&P 500     | 2018-2023         | 2.5%    | HAR-V vs GARCH-V    | tick   |           -6.52 |  -0.44 |               84.76 |
| S&P 500     | 2018-2023         | 2.5%    | HAR-V vs GARCH-V    | FZ0    |           -3.95 |  -0.45 |               86.99 |
| S&P 500     | 2018-2023         | 5%      | HAR vs HS           | tick   |          -10.78 |  -1.85 |               97.15 |
| S&P 500     | 2018-2023         | 5%      | HAR vs HS           | FZ0    |          -11.02 |  -1.72 |               97.36 |
| S&P 500     | 2018-2023         | 5%      | HAR-V vs HAR        | tick   |           -0.24 |  -2.04 |               56.91 |
| S&P 500     | 2018-2023         | 5%      | HAR-V vs HAR        | FZ0    |           -0.15 |  -1.97 |               64.63 |
| S&P 500     | 2018-2023         | 5%      | HAR-VW vs HAR-V     | tick   |            0.06 |  -1.56 |               42.07 |
| S&P 500     | 2018-2023         | 5%      | HAR-VW vs HAR-V     | FZ0    |            0.03 |  -1.54 |               41.67 |
| S&P 500     | 2018-2023         | 5%      | GARCH-V vs GARCH    | tick   |            2.12 |   1.39 |               28.25 |
| S&P 500     | 2018-2023         | 5%      | GARCH-V vs GARCH    | FZ0    |            0.78 |   0.25 |               31.30 |
| S&P 500     | 2018-2023         | 5%      | GARCH-VW vs GARCH-V | tick   |           -0.03 |  -0.40 |               47.76 |
| S&P 500     | 2018-2023         | 5%      | GARCH-VW vs GARCH-V | FZ0    |            0.03 |   0.79 |               46.14 |
| S&P 500     | 2018-2023         | 5%      | HAR-V vs GARCH-V    | tick   |           -4.87 |   0.55 |               86.38 |
| S&P 500     | 2018-2023         | 5%      | HAR-V vs GARCH-V    | FZ0    |           -2.72 |   0.62 |               88.01 |
| S&P 500     | holdout 2024-2026 | 1%      | HAR vs HS           | tick   |           -5.23 |  -1.83 |               76.86 |
| S&P 500     | holdout 2024-2026 | 1%      | HAR vs HS           | FZ0    |           -3.61 |  -1.64 |               75.88 |
| S&P 500     | holdout 2024-2026 | 1%      | HAR-V vs HAR        | tick   |           -0.72 |  -4.11 |               65.69 |
| S&P 500     | holdout 2024-2026 | 1%      | HAR-V vs HAR        | FZ0    |           -0.69 |  -4.34 |               71.96 |
| S&P 500     | holdout 2024-2026 | 1%      | HAR-VW vs HAR-V     | tick   |           -0.21 |  -3.64 |               58.04 |
| S&P 500     | holdout 2024-2026 | 1%      | HAR-VW vs HAR-V     | FZ0    |           -0.16 |  -4.16 |               60.00 |
| S&P 500     | holdout 2024-2026 | 1%      | GARCH-V vs GARCH    | tick   |           -2.05 |  -6.52 |               60.59 |
| S&P 500     | holdout 2024-2026 | 1%      | GARCH-V vs GARCH    | FZ0    |           -1.39 |  -5.29 |               59.61 |
| S&P 500     | holdout 2024-2026 | 1%      | GARCH-VW vs GARCH-V | tick   |           -0.17 |  -1.66 |               50.00 |
| S&P 500     | holdout 2024-2026 | 1%      | GARCH-VW vs GARCH-V | FZ0    |           -0.10 |  -1.49 |               50.59 |
| S&P 500     | holdout 2024-2026 | 1%      | HAR-V vs GARCH-V    | tick   |           -1.98 |  -1.79 |               67.65 |
| S&P 500     | holdout 2024-2026 | 1%      | HAR-V vs GARCH-V    | FZ0    |           -1.48 |  -1.53 |               68.63 |
| S&P 500     | holdout 2024-2026 | 2.5%    | HAR vs HS           | tick   |           -4.57 |  -2.28 |               85.49 |
| S&P 500     | holdout 2024-2026 | 2.5%    | HAR vs HS           | FZ0    |           -2.61 |  -2.01 |               82.35 |
| S&P 500     | holdout 2024-2026 | 2.5%    | HAR-V vs HAR        | tick   |           -0.31 |  -2.88 |               64.31 |
| S&P 500     | holdout 2024-2026 | 2.5%    | HAR-V vs HAR        | FZ0    |           -0.35 |  -4.23 |               70.98 |
| S&P 500     | holdout 2024-2026 | 2.5%    | HAR-VW vs HAR-V     | tick   |           -0.11 |  -2.69 |               49.61 |
| S&P 500     | holdout 2024-2026 | 2.5%    | HAR-VW vs HAR-V     | FZ0    |           -0.09 |  -3.50 |               57.65 |
| S&P 500     | holdout 2024-2026 | 2.5%    | GARCH-V vs GARCH    | tick   |           -0.74 |  -3.83 |               56.08 |
| S&P 500     | holdout 2024-2026 | 2.5%    | GARCH-V vs GARCH    | FZ0    |           -0.65 |  -4.54 |               59.41 |
| S&P 500     | holdout 2024-2026 | 2.5%    | GARCH-VW vs GARCH-V | tick   |           -0.12 |  -1.98 |               49.22 |
| S&P 500     | holdout 2024-2026 | 2.5%    | GARCH-VW vs GARCH-V | FZ0    |           -0.07 |  -1.87 |               49.80 |
| S&P 500     | holdout 2024-2026 | 2.5%    | HAR-V vs GARCH-V    | tick   |           -2.19 |  -3.23 |               78.63 |
| S&P 500     | holdout 2024-2026 | 2.5%    | HAR-V vs GARCH-V    | FZ0    |           -1.21 |  -2.26 |               75.49 |
| S&P 500     | holdout 2024-2026 | 5%      | HAR vs HS           | tick   |           -3.65 |  -2.72 |               89.02 |
| S&P 500     | holdout 2024-2026 | 5%      | HAR vs HS           | FZ0    |           -1.93 |  -2.33 |               86.27 |
| S&P 500     | holdout 2024-2026 | 5%      | HAR-V vs HAR        | tick   |           -0.17 |  -2.36 |               59.61 |
| S&P 500     | holdout 2024-2026 | 5%      | HAR-V vs HAR        | FZ0    |           -0.21 |  -4.11 |               69.61 |
| S&P 500     | holdout 2024-2026 | 5%      | HAR-VW vs HAR-V     | tick   |           -0.03 |  -0.75 |               48.24 |
| S&P 500     | holdout 2024-2026 | 5%      | HAR-VW vs HAR-V     | FZ0    |           -0.04 |  -2.38 |               53.73 |
| S&P 500     | holdout 2024-2026 | 5%      | GARCH-V vs GARCH    | tick   |           -0.29 |  -1.80 |               51.18 |
| S&P 500     | holdout 2024-2026 | 5%      | GARCH-V vs GARCH    | FZ0    |           -0.35 |  -3.48 |               54.90 |
| S&P 500     | holdout 2024-2026 | 5%      | GARCH-VW vs GARCH-V | tick   |           -0.04 |  -0.91 |               50.39 |
| S&P 500     | holdout 2024-2026 | 5%      | GARCH-VW vs GARCH-V | FZ0    |           -0.04 |  -1.57 |               51.18 |
| S&P 500     | holdout 2024-2026 | 5%      | HAR-V vs GARCH-V    | tick   |           -2.08 |  -4.73 |               85.29 |
| S&P 500     | holdout 2024-2026 | 5%      | HAR-V vs GARCH-V    | FZ0    |           -1.02 |  -3.02 |               79.80 |
| S&P 400+600 | OOS 2018-2026     | 1%      | HAR vs HS           | tick   |          -11.40 |  -1.84 |               85.10 |
| S&P 400+600 | OOS 2018-2026     | 1%      | HAR vs HS           | FZ0    |          -13.65 |  -1.57 |               81.07 |
| S&P 400+600 | OOS 2018-2026     | 1%      | HAR-V vs HAR        | tick   |           -0.58 |  -2.72 |               65.45 |
| S&P 400+600 | OOS 2018-2026     | 1%      | HAR-V vs HAR        | FZ0    |           -0.52 |  -1.10 |               70.57 |
| S&P 400+600 | OOS 2018-2026     | 1%      | HAR-VW vs HAR-V     | tick   |           -0.06 |  -1.29 |               53.72 |
| S&P 400+600 | OOS 2018-2026     | 1%      | HAR-VW vs HAR-V     | FZ0    |           -0.01 |  -0.24 |               53.36 |
| S&P 400+600 | OOS 2018-2026     | 1%      | GARCH-V vs GARCH    | tick   |            0.04 |   0.69 |               49.82 |
| S&P 400+600 | OOS 2018-2026     | 1%      | GARCH-V vs GARCH    | FZ0    |           -0.22 |   0.45 |               53.48 |
| S&P 400+600 | OOS 2018-2026     | 1%      | GARCH-VW vs GARCH-V | tick   |            0.09 |  -0.79 |               46.89 |
| S&P 400+600 | OOS 2018-2026     | 1%      | GARCH-VW vs GARCH-V | FZ0    |           -0.06 |  -1.28 |               47.74 |
| S&P 400+600 | OOS 2018-2026     | 1%      | HAR-V vs GARCH-V    | tick   |           -4.50 |  -2.12 |               76.19 |
| S&P 400+600 | OOS 2018-2026     | 1%      | HAR-V vs GARCH-V    | FZ0    |           -3.09 |  -1.19 |               70.45 |
| S&P 400+600 | OOS 2018-2026     | 2.5%    | HAR vs HS           | tick   |           -8.28 |  -2.15 |               91.21 |
| S&P 400+600 | OOS 2018-2026     | 2.5%    | HAR vs HS           | FZ0    |           -7.09 |  -1.81 |               87.91 |
| S&P 400+600 | OOS 2018-2026     | 2.5%    | HAR-V vs HAR        | tick   |           -0.29 |  -1.18 |               63.37 |
| S&P 400+600 | OOS 2018-2026     | 2.5%    | HAR-V vs HAR        | FZ0    |           -0.27 |  -1.39 |               71.31 |
| S&P 400+600 | OOS 2018-2026     | 2.5%    | HAR-VW vs HAR-V     | tick   |           -0.00 |  -0.12 |               49.69 |
| S&P 400+600 | OOS 2018-2026     | 2.5%    | HAR-VW vs HAR-V     | FZ0    |            0.00 |   0.12 |               52.87 |
| S&P 400+600 | OOS 2018-2026     | 2.5%    | GARCH-V vs GARCH    | tick   |            0.57 |   0.68 |               46.03 |
| S&P 400+600 | OOS 2018-2026     | 2.5%    | GARCH-V vs GARCH    | FZ0    |           -0.03 |  -0.07 |               51.40 |
| S&P 400+600 | OOS 2018-2026     | 2.5%    | GARCH-VW vs GARCH-V | tick   |            0.10 |   2.17 |               46.28 |
| S&P 400+600 | OOS 2018-2026     | 2.5%    | GARCH-VW vs GARCH-V | FZ0    |            0.00 |   0.51 |               47.13 |
| S&P 400+600 | OOS 2018-2026     | 2.5%    | HAR-V vs GARCH-V    | tick   |           -4.46 |  -1.90 |               83.52 |
| S&P 400+600 | OOS 2018-2026     | 2.5%    | HAR-V vs GARCH-V    | FZ0    |           -2.36 |  -1.18 |               79.98 |
| S&P 400+600 | OOS 2018-2026     | 5%      | HAR vs HS           | tick   |           -5.83 |  -2.48 |               90.60 |
| S&P 400+600 | OOS 2018-2026     | 5%      | HAR vs HS           | FZ0    |           -4.51 |  -2.01 |               90.96 |
| S&P 400+600 | OOS 2018-2026     | 5%      | HAR-V vs HAR        | tick   |           -0.16 |  -2.91 |               60.81 |
| S&P 400+600 | OOS 2018-2026     | 5%      | HAR-V vs HAR        | FZ0    |           -0.16 |  -2.60 |               69.35 |
| S&P 400+600 | OOS 2018-2026     | 5%      | HAR-VW vs HAR-V     | tick   |           -0.02 |  -1.65 |               50.55 |
| S&P 400+600 | OOS 2018-2026     | 5%      | HAR-VW vs HAR-V     | FZ0    |           -0.00 |  -0.74 |               52.75 |
| S&P 400+600 | OOS 2018-2026     | 5%      | GARCH-V vs GARCH    | tick   |            0.73 |   1.43 |               41.03 |
| S&P 400+600 | OOS 2018-2026     | 5%      | GARCH-V vs GARCH    | FZ0    |            0.09 |  -0.07 |               47.62 |
| S&P 400+600 | OOS 2018-2026     | 5%      | GARCH-VW vs GARCH-V | tick   |            0.06 |   0.65 |               44.69 |
| S&P 400+600 | OOS 2018-2026     | 5%      | GARCH-VW vs GARCH-V | FZ0    |            0.01 |   0.45 |               43.96 |
| S&P 400+600 | OOS 2018-2026     | 5%      | HAR-V vs GARCH-V    | tick   |           -3.72 |  -1.57 |               86.81 |
| S&P 400+600 | OOS 2018-2026     | 5%      | HAR-V vs GARCH-V    | FZ0    |           -1.84 |  -0.50 |               85.23 |
| S&P 400+600 | 2018-2023         | 1%      | HAR vs HS           | tick   |          -16.47 |  -1.63 |               85.98 |
| S&P 400+600 | 2018-2023         | 1%      | HAR vs HS           | FZ0    |          -26.03 |  -1.47 |               82.59 |
| S&P 400+600 | 2018-2023         | 1%      | HAR-V vs HAR        | tick   |           -0.29 |  -1.54 |               55.78 |
| S&P 400+600 | 2018-2023         | 1%      | HAR-V vs HAR        | FZ0    |           -0.27 |  -0.47 |               61.48 |
| S&P 400+600 | 2018-2023         | 1%      | HAR-VW vs HAR-V     | tick   |            0.05 |   0.06 |               45.61 |
| S&P 400+600 | 2018-2023         | 1%      | HAR-VW vs HAR-V     | FZ0    |            0.09 |   0.15 |               44.84 |
| S&P 400+600 | 2018-2023         | 1%      | GARCH-V vs GARCH    | tick   |            2.17 |   1.35 |               39.29 |
| S&P 400+600 | 2018-2023         | 1%      | GARCH-V vs GARCH    | FZ0    |            1.37 |   0.99 |               44.99 |
| S&P 400+600 | 2018-2023         | 1%      | GARCH-VW vs GARCH-V | tick   |            0.03 |  -1.23 |               46.38 |
| S&P 400+600 | 2018-2023         | 1%      | GARCH-VW vs GARCH-V | FZ0    |           -0.11 |  -1.28 |               45.15 |
| S&P 400+600 | 2018-2023         | 1%      | HAR-V vs GARCH-V    | tick   |           -6.79 |  -1.82 |               79.66 |
| S&P 400+600 | 2018-2023         | 1%      | HAR-V vs GARCH-V    | FZ0    |           -4.98 |  -1.01 |               74.58 |
| S&P 400+600 | 2018-2023         | 2.5%    | HAR vs HS           | tick   |          -11.23 |  -1.81 |               88.75 |
| S&P 400+600 | 2018-2023         | 2.5%    | HAR vs HS           | FZ0    |          -11.84 |  -1.63 |               86.13 |
| S&P 400+600 | 2018-2023         | 2.5%    | HAR-V vs HAR        | tick   |           -0.18 |  -0.39 |               51.46 |
| S&P 400+600 | 2018-2023         | 2.5%    | HAR-V vs HAR        | FZ0    |           -0.13 |  -0.46 |               57.16 |
| S&P 400+600 | 2018-2023         | 2.5%    | HAR-VW vs HAR-V     | tick   |            0.05 |   0.33 |               46.38 |
| S&P 400+600 | 2018-2023         | 2.5%    | HAR-VW vs HAR-V     | FZ0    |            0.04 |   0.41 |               45.15 |
| S&P 400+600 | 2018-2023         | 2.5%    | GARCH-V vs GARCH    | tick   |            2.07 |   1.21 |               35.90 |
| S&P 400+600 | 2018-2023         | 2.5%    | GARCH-V vs GARCH    | FZ0    |            0.87 |   0.59 |               39.60 |
| S&P 400+600 | 2018-2023         | 2.5%    | GARCH-VW vs GARCH-V | tick   |            0.03 |   1.54 |               48.54 |
| S&P 400+600 | 2018-2023         | 2.5%    | GARCH-VW vs GARCH-V | FZ0    |           -0.02 |   0.39 |               46.38 |
| S&P 400+600 | 2018-2023         | 2.5%    | HAR-V vs GARCH-V    | tick   |           -6.15 |  -1.20 |               85.67 |
| S&P 400+600 | 2018-2023         | 2.5%    | HAR-V vs GARCH-V    | FZ0    |           -3.48 |  -0.77 |               82.90 |
| S&P 400+600 | 2018-2023         | 5%      | HAR vs HS           | tick   |           -7.57 |  -2.03 |               89.21 |
| S&P 400+600 | 2018-2023         | 5%      | HAR vs HS           | FZ0    |           -7.05 |  -1.76 |               88.91 |
| S&P 400+600 | 2018-2023         | 5%      | HAR-V vs HAR        | tick   |           -0.09 |  -2.15 |               49.46 |
| S&P 400+600 | 2018-2023         | 5%      | HAR-V vs HAR        | FZ0    |           -0.07 |  -1.54 |               56.24 |
| S&P 400+600 | 2018-2023         | 5%      | HAR-VW vs HAR-V     | tick   |           -0.01 |  -1.57 |               50.39 |
| S&P 400+600 | 2018-2023         | 5%      | HAR-VW vs HAR-V     | FZ0    |            0.01 |  -0.59 |               47.77 |
| S&P 400+600 | 2018-2023         | 5%      | GARCH-V vs GARCH    | tick   |            1.80 |   1.78 |               28.97 |
| S&P 400+600 | 2018-2023         | 5%      | GARCH-V vs GARCH    | FZ0    |            0.70 |   0.55 |               33.59 |
| S&P 400+600 | 2018-2023         | 5%      | GARCH-VW vs GARCH-V | tick   |           -0.02 |  -0.31 |               52.08 |
| S&P 400+600 | 2018-2023         | 5%      | GARCH-VW vs GARCH-V | FZ0    |           -0.02 |   0.16 |               46.38 |
| S&P 400+600 | 2018-2023         | 5%      | HAR-V vs GARCH-V    | tick   |           -4.90 |  -0.64 |               88.75 |
| S&P 400+600 | 2018-2023         | 5%      | HAR-V vs GARCH-V    | FZ0    |           -2.57 |   0.08 |               87.67 |
| S&P 400+600 | holdout 2024-2026 | 1%      | HAR vs HS           | tick   |           -5.40 |  -2.56 |               74.61 |
| S&P 400+600 | holdout 2024-2026 | 1%      | HAR vs HS           | FZ0    |           -3.48 |  -2.03 |               70.68 |
| S&P 400+600 | holdout 2024-2026 | 1%      | HAR-V vs HAR        | tick   |           -0.88 |  -5.16 |               67.02 |
| S&P 400+600 | holdout 2024-2026 | 1%      | HAR-V vs HAR        | FZ0    |           -0.77 |  -4.39 |               71.73 |
| S&P 400+600 | holdout 2024-2026 | 1%      | HAR-VW vs HAR-V     | tick   |           -0.18 |  -3.48 |               57.59 |
| S&P 400+600 | holdout 2024-2026 | 1%      | HAR-VW vs HAR-V     | FZ0    |           -0.10 |  -1.56 |               60.73 |
| S&P 400+600 | holdout 2024-2026 | 1%      | GARCH-V vs GARCH    | tick   |           -2.22 |  -6.68 |               61.39 |
| S&P 400+600 | holdout 2024-2026 | 1%      | GARCH-V vs GARCH    | FZ0    |           -1.80 |  -6.01 |               63.09 |
| S&P 400+600 | holdout 2024-2026 | 1%      | GARCH-VW vs GARCH-V | tick   |            0.15 |   1.21 |               48.43 |
| S&P 400+600 | holdout 2024-2026 | 1%      | GARCH-VW vs GARCH-V | FZ0    |           -0.01 |  -0.09 |               49.08 |
| S&P 400+600 | holdout 2024-2026 | 1%      | HAR-V vs GARCH-V    | tick   |           -1.98 |  -2.23 |               64.27 |
| S&P 400+600 | holdout 2024-2026 | 1%      | HAR-V vs GARCH-V    | FZ0    |           -1.28 |  -1.48 |               63.22 |
| S&P 400+600 | holdout 2024-2026 | 2.5%    | HAR vs HS           | tick   |           -4.92 |  -2.93 |               83.90 |
| S&P 400+600 | holdout 2024-2026 | 2.5%    | HAR vs HS           | FZ0    |           -2.74 |  -2.53 |               79.32 |
| S&P 400+600 | holdout 2024-2026 | 2.5%    | HAR-V vs HAR        | tick   |           -0.41 |  -4.07 |               65.97 |
| S&P 400+600 | holdout 2024-2026 | 2.5%    | HAR-V vs HAR        | FZ0    |           -0.40 |  -4.69 |               73.82 |
| S&P 400+600 | holdout 2024-2026 | 2.5%    | HAR-VW vs HAR-V     | tick   |           -0.06 |  -1.39 |               52.62 |
| S&P 400+600 | holdout 2024-2026 | 2.5%    | HAR-VW vs HAR-V     | FZ0    |           -0.04 |  -0.86 |               58.90 |
| S&P 400+600 | holdout 2024-2026 | 2.5%    | GARCH-V vs GARCH    | tick   |           -1.03 |  -4.54 |               60.08 |
| S&P 400+600 | holdout 2024-2026 | 2.5%    | GARCH-V vs GARCH    | FZ0    |           -0.92 |  -5.41 |               62.57 |
| S&P 400+600 | holdout 2024-2026 | 2.5%    | GARCH-VW vs GARCH-V | tick   |            0.17 |   1.76 |               46.34 |
| S&P 400+600 | holdout 2024-2026 | 2.5%    | GARCH-VW vs GARCH-V | FZ0    |            0.03 |   0.59 |               46.34 |
| S&P 400+600 | holdout 2024-2026 | 2.5%    | HAR-V vs GARCH-V    | tick   |           -2.59 |  -4.02 |               75.65 |
| S&P 400+600 | holdout 2024-2026 | 2.5%    | HAR-V vs GARCH-V    | FZ0    |           -1.27 |  -2.54 |               70.81 |
| S&P 400+600 | holdout 2024-2026 | 5%      | HAR vs HS           | tick   |           -3.89 |  -3.23 |               85.86 |
| S&P 400+600 | holdout 2024-2026 | 5%      | HAR vs HS           | FZ0    |           -2.09 |  -2.91 |               84.42 |
| S&P 400+600 | holdout 2024-2026 | 5%      | HAR-V vs HAR        | tick   |           -0.24 |  -3.57 |               63.87 |
| S&P 400+600 | holdout 2024-2026 | 5%      | HAR-V vs HAR        | FZ0    |           -0.25 |  -4.81 |               73.82 |
| S&P 400+600 | holdout 2024-2026 | 5%      | HAR-VW vs HAR-V     | tick   |           -0.02 |  -0.54 |               49.87 |
| S&P 400+600 | holdout 2024-2026 | 5%      | HAR-VW vs HAR-V     | FZ0    |           -0.02 |  -0.54 |               56.68 |
| S&P 400+600 | holdout 2024-2026 | 5%      | GARCH-V vs GARCH    | tick   |           -0.43 |  -2.48 |               56.15 |
| S&P 400+600 | holdout 2024-2026 | 5%      | GARCH-V vs GARCH    | FZ0    |           -0.51 |  -4.39 |               60.34 |
| S&P 400+600 | holdout 2024-2026 | 5%      | GARCH-VW vs GARCH-V | tick   |            0.14 |   2.06 |               43.06 |
| S&P 400+600 | holdout 2024-2026 | 5%      | GARCH-VW vs GARCH-V | FZ0    |            0.04 |   1.21 |               45.16 |
| S&P 400+600 | holdout 2024-2026 | 5%      | HAR-V vs GARCH-V    | tick   |           -2.42 |  -5.16 |               80.24 |
| S&P 400+600 | holdout 2024-2026 | 5%      | HAR-V vs GARCH-V    | FZ0    |           -1.12 |  -3.45 |               76.31 |

# Panel econometrics, weekly (v6)

Weekly panel (Fri..Thu attention, trade at Friday close). Attention measures in units of one standard deviation; all variables winsorized 1/99%; `lrv` = log weekly realised volatility; `ret` in %; `news` = any 8-K in the attention window.

## 7. Two-way fixed effects (stock + week), SE clustered by stock and week

'rich volume' adds three lags of abnormal volume and the last-day volume of the window (`vol_lastday`). `r2_gain_wiki` = within R2 lost when the Wikipedia terms are dropped, i.e. what Wikipedia adds beyond the other regressors.

| universe    | outcome              | spec                          | variable    |    coef |       t |      n |   within_r2 |   r2_gain_wiki |
|:------------|:---------------------|:------------------------------|:------------|--------:|--------:|-------:|------------:|---------------:|
| S&P 500     | abnormal volume t+1  | wiki only                     | abn_wiki    |  0.0274 | 19.1865 | 263426 |      0.0077 |         0.0077 |
| S&P 500     | abnormal volume t+1  | wiki + volume + controls      | abn_wiki    |  0.0041 |  4.8876 | 258170 |      0.1929 |         0.0002 |
| S&P 500     | abnormal volume t+1  | wiki + volume + controls      | abn_vol     |  0.1563 | 91.8086 | 258170 |      0.1929 |         0.0002 |
| S&P 500     | abnormal volume t+1  | + wiki x news                 | abn_wiki    |  0.0059 |  6.2752 | 258170 |      0.1930 |         0.0003 |
| S&P 500     | abnormal volume t+1  | + wiki x news                 | abn_vol     |  0.1565 | 92.2696 | 258170 |      0.1930 |         0.0003 |
| S&P 500     | abnormal volume t+1  | + wiki x news                 | wiki_x_news | -0.0068 | -4.5924 | 258170 |      0.1930 |         0.0003 |
| S&P 500     | abnormal volume t+1  | wiki + rich volume + controls | abn_wiki    |  0.0047 |  5.7316 | 258164 |      0.2160 |         0.0002 |
| S&P 500     | abnormal volume t+1  | wiki + rich volume + controls | abn_vol     |  0.1555 | 97.8162 | 258164 |      0.2160 |         0.0002 |
| S&P 500     | abnormal volume t+1  | wiki + rich volume + controls | vol_lastday |  0.1780 | 48.7546 | 258164 |      0.2160 |         0.0002 |
| S&P 500     | log realised vol t+1 | wiki only                     | abn_wiki    |  0.0012 |  0.8744 | 263490 |      0.0000 |         0.0000 |
| S&P 500     | log realised vol t+1 | wiki + volume + controls      | abn_wiki    | -0.0006 | -0.4968 | 258170 |      0.0292 |         0.0000 |
| S&P 500     | log realised vol t+1 | wiki + volume + controls      | abn_vol     | -0.0166 | -7.6678 | 258170 |      0.0292 |         0.0000 |
| S&P 500     | log realised vol t+1 | + wiki x news                 | abn_wiki    |  0.0012 |  0.8673 | 258170 |      0.0292 |         0.0000 |
| S&P 500     | log realised vol t+1 | + wiki x news                 | abn_vol     | -0.0163 | -7.5555 | 258170 |      0.0292 |         0.0000 |
| S&P 500     | log realised vol t+1 | + wiki x news                 | wiki_x_news | -0.0069 | -2.9288 | 258170 |      0.0292 |         0.0000 |
| S&P 500     | log realised vol t+1 | wiki + rich volume + controls | abn_wiki    | -0.0005 | -0.4507 | 258164 |      0.0290 |         0.0000 |
| S&P 500     | log realised vol t+1 | wiki + rich volume + controls | abn_vol     | -0.0160 | -6.7906 | 258164 |      0.0290 |         0.0000 |
| S&P 500     | log realised vol t+1 | wiki + rich volume + controls | vol_lastday |  0.0049 |  0.9536 | 258164 |      0.0290 |         0.0000 |
| S&P 500     | return t+1 (%)       | wiki only                     | abn_wiki    |  0.0101 |  0.8078 | 263490 |      0.0000 |         0.0000 |
| S&P 500     | return t+1 (%)       | wiki + volume + controls      | abn_wiki    |  0.0120 |  0.9427 | 258170 |      0.0009 |         0.0000 |
| S&P 500     | return t+1 (%)       | wiki + volume + controls      | abn_vol     | -0.0267 | -1.6664 | 258170 |      0.0009 |         0.0000 |
| S&P 500     | return t+1 (%)       | + wiki x news                 | abn_wiki    |  0.0167 |  1.1335 | 258170 |      0.0009 |         0.0000 |
| S&P 500     | return t+1 (%)       | + wiki x news                 | abn_vol     | -0.0260 | -1.6198 | 258170 |      0.0009 |         0.0000 |
| S&P 500     | return t+1 (%)       | + wiki x news                 | wiki_x_news | -0.0179 | -0.8818 | 258170 |      0.0009 |         0.0000 |
| S&P 500     | return t+1 (%)       | wiki + rich volume + controls | abn_wiki    |  0.0118 |  0.9211 | 258164 |      0.0009 |         0.0000 |
| S&P 500     | return t+1 (%)       | wiki + rich volume + controls | abn_vol     | -0.0327 | -1.8710 | 258164 |      0.0009 |         0.0000 |
| S&P 500     | return t+1 (%)       | wiki + rich volume + controls | vol_lastday | -0.0107 | -0.2227 | 258164 |      0.0009 |         0.0000 |
| S&P 400+600 | abnormal volume t+1  | wiki only                     | abn_wiki    |  0.0293 | 18.3131 | 261146 |      0.0064 |         0.0064 |
| S&P 400+600 | abnormal volume t+1  | wiki + volume + controls      | abn_wiki    |  0.0053 |  6.0189 | 256664 |      0.2030 |         0.0002 |
| S&P 400+600 | abnormal volume t+1  | wiki + volume + controls      | abn_vol     |  0.1801 | 83.9445 | 256664 |      0.2030 |         0.0002 |
| S&P 400+600 | abnormal volume t+1  | + wiki x news                 | abn_wiki    |  0.0072 |  7.3643 | 256664 |      0.2031 |         0.0003 |
| S&P 400+600 | abnormal volume t+1  | + wiki x news                 | abn_vol     |  0.1804 | 84.2398 | 256664 |      0.2031 |         0.0003 |
| S&P 400+600 | abnormal volume t+1  | + wiki x news                 | wiki_x_news | -0.0082 | -4.1837 | 256664 |      0.2031 |         0.0003 |
| S&P 400+600 | abnormal volume t+1  | wiki + rich volume + controls | abn_wiki    |  0.0056 |  6.7012 | 256664 |      0.2303 |         0.0002 |
| S&P 400+600 | abnormal volume t+1  | wiki + rich volume + controls | abn_vol     |  0.1795 | 93.6662 | 256664 |      0.2303 |         0.0002 |
| S&P 400+600 | abnormal volume t+1  | wiki + rich volume + controls | vol_lastday |  0.1982 | 47.9566 | 256664 |      0.2303 |         0.0002 |
| S&P 400+600 | log realised vol t+1 | wiki only                     | abn_wiki    |  0.0026 |  1.6669 | 261168 |      0.0000 |         0.0000 |
| S&P 400+600 | log realised vol t+1 | wiki + volume + controls      | abn_wiki    |  0.0004 |  0.2910 | 256664 |      0.0366 |         0.0000 |
| S&P 400+600 | log realised vol t+1 | wiki + volume + controls      | abn_vol     | -0.0142 | -6.6505 | 256664 |      0.0366 |         0.0000 |
| S&P 400+600 | log realised vol t+1 | + wiki x news                 | abn_wiki    |  0.0027 |  1.8559 | 256664 |      0.0367 |         0.0001 |
| S&P 400+600 | log realised vol t+1 | + wiki x news                 | abn_vol     | -0.0138 | -6.4991 | 256664 |      0.0367 |         0.0001 |
| S&P 400+600 | log realised vol t+1 | + wiki x news                 | wiki_x_news | -0.0105 | -3.9874 | 256664 |      0.0367 |         0.0001 |
| S&P 400+600 | log realised vol t+1 | wiki + rich volume + controls | abn_wiki    |  0.0005 |  0.3592 | 256664 |      0.0370 |         0.0000 |
| S&P 400+600 | log realised vol t+1 | wiki + rich volume + controls | abn_vol     | -0.0125 | -5.1893 | 256664 |      0.0370 |         0.0000 |
| S&P 400+600 | log realised vol t+1 | wiki + rich volume + controls | vol_lastday |  0.0285 |  5.5621 | 256664 |      0.0370 |         0.0000 |
| S&P 400+600 | return t+1 (%)       | wiki only                     | abn_wiki    |  0.0000 |  0.0031 | 261168 |      0.0000 |         0.0000 |
| S&P 400+600 | return t+1 (%)       | wiki + volume + controls      | abn_wiki    | -0.0011 | -0.0777 | 256664 |      0.0007 |         0.0000 |
| S&P 400+600 | return t+1 (%)       | wiki + volume + controls      | abn_vol     | -0.0016 | -0.0938 | 256664 |      0.0007 |         0.0000 |
| S&P 400+600 | return t+1 (%)       | + wiki x news                 | abn_wiki    |  0.0020 |  0.1333 | 256664 |      0.0007 |         0.0000 |
| S&P 400+600 | return t+1 (%)       | + wiki x news                 | abn_vol     | -0.0011 | -0.0661 | 256664 |      0.0007 |         0.0000 |
| S&P 400+600 | return t+1 (%)       | + wiki x news                 | wiki_x_news | -0.0136 | -0.5685 | 256664 |      0.0007 |         0.0000 |
| S&P 400+600 | return t+1 (%)       | wiki + rich volume + controls | abn_wiki    | -0.0013 | -0.0964 | 256664 |      0.0007 |         0.0000 |
| S&P 400+600 | return t+1 (%)       | wiki + rich volume + controls | abn_vol     | -0.0103 | -0.5609 | 256664 |      0.0007 |         0.0000 |
| S&P 400+600 | return t+1 (%)       | wiki + rich volume + controls | vol_lastday |  0.0319 |  0.6997 | 256664 |      0.0007 |         0.0000 |

## 8. Panel VAR(2) in [abn_wiki, abn_vol, lrv, ret], stock and week effects removed

Granger Wald tests (two-way clustered), H0: all lags of `cause` are zero in `effect`'s equation.

| universe    | cause    | effect   |   lag1_coef |   sum_coef |     wald |      p |      n |   stocks |
|:------------|:---------|:---------|------------:|-----------:|---------:|-------:|-------:|---------:|
| S&P 500     | abn_vol  | abn_wiki |     -0.0016 |    -0.0079 |   7.0422 | 0.0296 | 262539 |      592 |
| S&P 500     | lrv      | abn_wiki |      0.0420 |    -0.0051 | 114.8259 | 0.0000 | 262539 |      592 |
| S&P 500     | ret      | abn_wiki |      0.0022 |     0.0031 |   7.2594 | 0.0265 | 262539 |      592 |
| S&P 500     | abn_wiki | abn_vol  |      0.0123 |     0.0147 |  31.3019 | 0.0000 | 262539 |      592 |
| S&P 500     | lrv      | abn_vol  |      0.0904 |    -0.0471 | 621.2341 | 0.0000 | 262539 |      592 |
| S&P 500     | ret      | abn_vol  |     -0.0146 |    -0.0245 | 281.8356 | 0.0000 | 262539 |      592 |
| S&P 500     | abn_wiki | lrv      |     -0.0028 |    -0.0024 |   5.2843 | 0.0712 | 262539 |      592 |
| S&P 500     | abn_vol  | lrv      |     -0.0236 |    -0.0449 | 258.5375 | 0.0000 | 262539 |      592 |
| S&P 500     | ret      | lrv      |     -0.0059 |    -0.0105 |  91.5448 | 0.0000 | 262539 |      592 |
| S&P 500     | abn_wiki | ret      |      0.0007 |     0.0201 |   2.8521 | 0.2403 | 262539 |      592 |
| S&P 500     | abn_vol  | ret      |     -0.0347 |    -0.0338 |   4.5202 | 0.1043 | 262539 |      592 |
| S&P 500     | lrv      | ret      |      0.0897 |     0.1423 |   4.2374 | 0.1202 | 262539 |      592 |
| S&P 400+600 | abn_vol  | abn_wiki |      0.0074 |    -0.0000 |   8.9371 | 0.0115 | 258825 |      945 |
| S&P 400+600 | lrv      | abn_wiki |      0.0297 |    -0.0078 |  72.4178 | 0.0000 | 258825 |      945 |
| S&P 400+600 | ret      | abn_wiki |      0.0020 |     0.0021 |  11.3768 | 0.0034 | 258825 |      945 |
| S&P 400+600 | abn_wiki | abn_vol  |      0.0133 |     0.0158 |  37.1271 | 0.0000 | 258825 |      945 |
| S&P 400+600 | lrv      | abn_vol  |      0.1100 |    -0.0253 | 565.1794 | 0.0000 | 258825 |      945 |
| S&P 400+600 | ret      | abn_vol  |     -0.0078 |    -0.0133 | 163.2257 | 0.0000 | 258825 |      945 |
| S&P 400+600 | abn_wiki | lrv      |     -0.0012 |    -0.0012 |   0.8074 | 0.6678 | 258825 |      945 |
| S&P 400+600 | abn_vol  | lrv      |     -0.0197 |    -0.0408 | 226.7034 | 0.0000 | 258825 |      945 |
| S&P 400+600 | ret      | lrv      |     -0.0040 |    -0.0064 |  86.9587 | 0.0000 | 258825 |      945 |
| S&P 400+600 | abn_wiki | ret      |      0.0078 |    -0.0180 |   3.3162 | 0.1905 | 258825 |      945 |
| S&P 400+600 | abn_vol  | ret      |     -0.0154 |     0.0003 |   1.3225 | 0.5162 | 258825 |      945 |
| S&P 400+600 | lrv      | ret      |      0.1088 |     0.1723 |   5.6102 | 0.0605 | 258825 |      945 |

Orthogonalised responses to a one-SD Wikipedia shock, 90% stock-bootstrap bands (200 draws). 'attention first' lets attention move volume, volatility and returns in the same week; 'attention last' attributes all same-week co-movement to the market variables, so its week-0 responses are zero by construction and only the later weeks are informative.

| universe    | ordering        | response   |   week |     irf |    lo90 |    hi90 |
|:------------|:----------------|:-----------|-------:|--------:|--------:|--------:|
| S&P 500     | attention first | abn_wiki   |      0 |  0.7929 |  0.7816 |  0.8046 |
| S&P 500     | attention first | abn_wiki   |      1 |  0.3793 |  0.3690 |  0.3886 |
| S&P 500     | attention first | abn_wiki   |      2 |  0.1888 |  0.1819 |  0.1953 |
| S&P 500     | attention first | abn_wiki   |      4 |  0.0475 |  0.0443 |  0.0506 |
| S&P 500     | attention first | abn_vol    |      0 |  0.1304 |  0.1242 |  0.1382 |
| S&P 500     | attention first | abn_vol    |      1 |  0.0623 |  0.0576 |  0.0669 |
| S&P 500     | attention first | abn_vol    |      2 |  0.0257 |  0.0230 |  0.0287 |
| S&P 500     | attention first | abn_vol    |      4 |  0.0064 |  0.0051 |  0.0078 |
| S&P 500     | attention first | lrv        |      0 |  0.0412 |  0.0392 |  0.0435 |
| S&P 500     | attention first | lrv        |      1 |  0.0007 | -0.0006 |  0.0022 |
| S&P 500     | attention first | lrv        |      2 |  0.0002 | -0.0011 |  0.0014 |
| S&P 500     | attention first | lrv        |      4 | -0.0015 | -0.0020 | -0.0009 |
| S&P 500     | attention first | ret        |      0 |  0.0096 | -0.0084 |  0.0273 |
| S&P 500     | attention first | ret        |      1 | -0.0005 | -0.0113 |  0.0103 |
| S&P 500     | attention first | ret        |      2 |  0.0158 |  0.0049 |  0.0267 |
| S&P 500     | attention first | ret        |      4 |  0.0029 |  0.0005 |  0.0053 |
| S&P 500     | attention last  | abn_wiki   |      0 |  0.7801 |  0.7685 |  0.7915 |
| S&P 500     | attention last  | abn_wiki   |      1 |  0.3717 |  0.3614 |  0.3813 |
| S&P 500     | attention last  | abn_wiki   |      2 |  0.1877 |  0.1813 |  0.1942 |
| S&P 500     | attention last  | abn_wiki   |      4 |  0.0476 |  0.0446 |  0.0507 |
| S&P 500     | attention last  | abn_vol    |      0 |  0.0000 |  0.0000 |  0.0000 |
| S&P 500     | attention last  | abn_vol    |      1 |  0.0096 |  0.0065 |  0.0119 |
| S&P 500     | attention last  | abn_vol    |      2 |  0.0099 |  0.0075 |  0.0127 |
| S&P 500     | attention last  | abn_vol    |      4 |  0.0042 |  0.0028 |  0.0054 |
| S&P 500     | attention last  | lrv        |      0 |  0.0000 |  0.0000 |  0.0000 |
| S&P 500     | attention last  | lrv        |      1 | -0.0022 | -0.0035 | -0.0007 |
| S&P 500     | attention last  | lrv        |      2 | -0.0013 | -0.0026 |  0.0000 |
| S&P 500     | attention last  | lrv        |      4 | -0.0010 | -0.0016 | -0.0005 |
| S&P 500     | attention last  | ret        |      0 |  0.0000 |  0.0000 |  0.0000 |
| S&P 500     | attention last  | ret        |      1 |  0.0005 | -0.0105 |  0.0116 |
| S&P 500     | attention last  | ret        |      2 |  0.0149 |  0.0039 |  0.0257 |
| S&P 500     | attention last  | ret        |      4 |  0.0031 |  0.0007 |  0.0055 |
| S&P 400+600 | attention first | abn_wiki   |      0 |  0.8300 |  0.8192 |  0.8419 |
| S&P 400+600 | attention first | abn_wiki   |      1 |  0.3438 |  0.3348 |  0.3552 |
| S&P 400+600 | attention first | abn_wiki   |      2 |  0.1737 |  0.1672 |  0.1813 |
| S&P 400+600 | attention first | abn_wiki   |      4 |  0.0420 |  0.0390 |  0.0454 |
| S&P 400+600 | attention first | abn_vol    |      0 |  0.1122 |  0.1062 |  0.1173 |
| S&P 400+600 | attention first | abn_vol    |      1 |  0.0586 |  0.0544 |  0.0629 |
| S&P 400+600 | attention first | abn_vol    |      2 |  0.0263 |  0.0234 |  0.0294 |
| S&P 400+600 | attention first | abn_vol    |      4 |  0.0074 |  0.0060 |  0.0089 |
| S&P 400+600 | attention first | lrv        |      0 |  0.0341 |  0.0319 |  0.0359 |
| S&P 400+600 | attention first | lrv        |      1 |  0.0022 |  0.0003 |  0.0037 |
| S&P 400+600 | attention first | lrv        |      2 |  0.0005 | -0.0008 |  0.0018 |
| S&P 400+600 | attention first | lrv        |      4 | -0.0011 | -0.0016 | -0.0005 |
| S&P 400+600 | attention first | ret        |      0 |  0.0801 |  0.0623 |  0.1019 |
| S&P 400+600 | attention first | ret        |      1 |  0.0071 | -0.0086 |  0.0214 |
| S&P 400+600 | attention first | ret        |      2 | -0.0155 | -0.0274 | -0.0025 |
| S&P 400+600 | attention first | ret        |      4 | -0.0036 | -0.0061 | -0.0010 |
| S&P 400+600 | attention last  | abn_wiki   |      0 |  0.8209 |  0.8105 |  0.8325 |
| S&P 400+600 | attention last  | abn_wiki   |      1 |  0.3381 |  0.3287 |  0.3493 |
| S&P 400+600 | attention last  | abn_wiki   |      2 |  0.1726 |  0.1661 |  0.1802 |
| S&P 400+600 | attention last  | abn_wiki   |      4 |  0.0419 |  0.0389 |  0.0453 |
| S&P 400+600 | attention last  | abn_vol    |      0 |  0.0000 |  0.0000 |  0.0000 |
| S&P 400+600 | attention last  | abn_vol    |      1 |  0.0109 |  0.0082 |  0.0138 |
| S&P 400+600 | attention last  | abn_vol    |      2 |  0.0107 |  0.0079 |  0.0138 |
| S&P 400+600 | attention last  | abn_vol    |      4 |  0.0049 |  0.0036 |  0.0063 |
| S&P 400+600 | attention last  | lrv        |      0 |  0.0000 |  0.0000 |  0.0000 |
| S&P 400+600 | attention last  | lrv        |      1 | -0.0010 | -0.0028 |  0.0003 |
| S&P 400+600 | attention last  | lrv        |      2 | -0.0008 | -0.0019 |  0.0006 |
| S&P 400+600 | attention last  | lrv        |      4 | -0.0007 | -0.0011 | -0.0001 |
| S&P 400+600 | attention last  | ret        |      0 |  0.0000 |  0.0000 |  0.0000 |
| S&P 400+600 | attention last  | ret        |      1 |  0.0064 | -0.0083 |  0.0206 |
| S&P 400+600 | attention last  | ret        |      2 | -0.0189 | -0.0306 | -0.0066 |
| S&P 400+600 | attention last  | ret        |      4 | -0.0038 | -0.0060 | -0.0012 |

## 9. Per-stock Granger tests (each stock's own VAR, no week effects)

Share of stocks rejecting no-causality at 5%; about 5% expected if there is no effect.

| universe    | cause    | effect   |   stocks |   reject_5%_share |   median_p |
|:------------|:---------|:---------|---------:|------------------:|-----------:|
| S&P 500     | abn_wiki | lrv      |      514 |            0.0681 |     0.5217 |
| S&P 500     | abn_wiki | abn_vol  |      514 |            0.2510 |     0.2141 |
| S&P 500     | abn_wiki | ret      |      514 |            0.0506 |     0.5170 |
| S&P 500     | abn_vol  | lrv      |      514 |            0.5175 |     0.0449 |
| S&P 500     | lrv      | abn_wiki |      514 |            0.2043 |     0.2983 |
| S&P 500     | ret      | abn_wiki |      514 |            0.1206 |     0.3970 |
| S&P 500     | abn_vol  | abn_wiki |      514 |            0.2685 |     0.1952 |
| S&P 400+600 | abn_wiki | lrv      |      674 |            0.0742 |     0.4629 |
| S&P 400+600 | abn_wiki | abn_vol  |      674 |            0.1543 |     0.3744 |
| S&P 400+600 | abn_wiki | ret      |      674 |            0.0757 |     0.4851 |
| S&P 400+600 | abn_vol  | lrv      |      674 |            0.2923 |     0.1765 |
| S&P 400+600 | lrv      | abn_wiki |      674 |            0.1068 |     0.3866 |
| S&P 400+600 | ret      | abn_wiki |      674 |            0.0935 |     0.4090 |
| S&P 400+600 | abn_vol  | abn_wiki |      674 |            0.1780 |     0.2996 |
