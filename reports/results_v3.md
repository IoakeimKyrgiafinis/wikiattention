# Results v3: attention and next-week outcomes, S&P 500

Panel: 2015-07-03 .. 2026-11-13, 267,552 stock-weeks (262,733 with all attention measures: abn_wiki, abn_vol). Factor alphas end 2026-09-25 (Ken French data lag). Newey-West t-stats with 4 lags.
Trade at Friday close. Wikipedia views and volume: Fri..Thu before. Google Trends not included (data access dropped; see README).

## 1. Long-short portfolio sorts (top minus bottom group)

`net10bp` charges 10 bp per unit of weight traded (one-way). `alpha7f`: FF5 + momentum + short-term reversal. `HmSPY`: long top group minus SPY (Pyun's H-M-S&P).

| signal                   |   groups | weight   | period                  |   weeks |   LS_ann_% |   LS_t |   LS_sharpe |   LS_maxdd_% |   turnover_wk |   net10bp_ann_% |   alpha7f_wk_% |   alpha7f_t |   t_STREV |   HmSPY_ann_% |   HmSPY_t |
|:-------------------------|---------:|:---------|:------------------------|--------:|-----------:|-------:|------------:|-------------:|--------------:|----------------:|---------------:|------------:|----------:|--------------:|----------:|
| dviews (Pyun raw change) |        3 | vw       | full                    |     591 |      2.250 |  1.023 |       0.307 |      -17.609 |         2.729 |         -11.287 |          0.037 |       0.893 |     0.497 |         2.091 |     1.653 |
| dviews (Pyun raw change) |        3 | vw       | pyun (2016-10..2023-12) |     378 |      3.612 |  1.284 |       0.519 |      -16.411 |         2.741 |         -10.159 |          0.073 |       1.446 |    -0.045 |         2.731 |     1.770 |
| dviews (Pyun raw change) |        3 | vw       | holdout (2024..2026)    |     149 |     -1.828 | -0.398 |      -0.201 |      -17.609 |         2.702 |         -14.718 |         -0.067 |      -0.728 |     1.536 |        -0.379 |    -0.131 |
| dviews (Pyun raw change) |        3 | ew       | full                    |     591 |     -0.078 | -0.062 |      -0.018 |      -14.988 |         2.836 |         -13.799 |         -0.014 |      -0.585 |     1.459 |        -0.727 |    -0.374 |
| dviews (Pyun raw change) |        3 | ew       | pyun (2016-10..2023-12) |     378 |      0.726 |  0.490 |       0.163 |      -10.623 |         2.848 |         -13.155 |          0.011 |       0.378 |     1.142 |         0.215 |     0.097 |
| dviews (Pyun raw change) |        3 | ew       | holdout (2024..2026)    |     149 |     -3.142 | -1.108 |      -0.694 |      -14.988 |         2.816 |         -16.360 |         -0.095 |      -1.900 |     2.021 |        -4.676 |    -0.954 |
| abn_wiki                 |        3 | vw       | full                    |     586 |      1.265 |  0.502 |       0.143 |      -26.816 |         1.920 |          -8.365 |          0.019 |       0.384 |     1.144 |         2.001 |     1.456 |
| abn_wiki                 |        3 | vw       | pyun (2016-10..2023-12) |     378 |      2.370 |  0.829 |       0.291 |      -15.475 |         1.918 |          -7.352 |          0.036 |       0.664 |     0.148 |         1.660 |     1.085 |
| abn_wiki                 |        3 | vw       | holdout (2024..2026)    |     149 |     -1.879 | -0.297 |      -0.164 |      -17.627 |         1.908 |         -11.160 |         -0.056 |      -0.446 |     1.899 |         2.554 |     0.709 |
| abn_wiki                 |        3 | ew       | full                    |     586 |      2.469 |  1.800 |       0.516 |      -10.253 |         1.825 |          -6.810 |          0.044 |       1.671 |     0.151 |        -0.391 |    -0.197 |
| abn_wiki                 |        3 | ew       | pyun (2016-10..2023-12) |     378 |      3.055 |  1.841 |       0.658 |       -8.291 |         1.831 |          -6.306 |          0.059 |       1.877 |    -0.729 |         0.556 |     0.254 |
| abn_wiki                 |        3 | ew       | holdout (2024..2026)    |     149 |      2.422 |  0.883 |       0.444 |       -6.730 |         1.805 |          -6.757 |          0.017 |       0.316 |     1.816 |        -2.873 |    -0.544 |
| abn_wiki                 |        5 | ew       | full                    |     586 |      1.983 |  1.107 |       0.316 |      -12.993 |         2.155 |          -8.835 |          0.041 |       1.181 |    -0.815 |        -1.329 |    -0.673 |
| abn_wiki                 |        5 | ew       | pyun (2016-10..2023-12) |     378 |      1.976 |  0.932 |       0.331 |      -10.780 |         2.162 |          -8.873 |          0.040 |       0.962 |    -1.671 |        -0.913 |    -0.399 |
| abn_wiki                 |        5 | ew       | holdout (2024..2026)    |     149 |      3.166 |  0.801 |       0.428 |       -7.806 |         2.134 |          -7.675 |          0.037 |       0.508 |     1.491 |        -2.946 |    -0.586 |
| abn_vol                  |        3 | vw       | full                    |     593 |     -1.652 | -0.696 |      -0.184 |      -30.824 |         2.250 |         -12.523 |         -0.040 |      -0.853 |    -2.496 |        -0.306 |    -0.215 |
| abn_vol                  |        3 | vw       | pyun (2016-10..2023-12) |     378 |     -1.118 | -0.415 |      -0.136 |      -24.345 |         2.254 |         -12.069 |         -0.026 |      -0.497 |    -2.375 |        -1.730 |    -1.200 |
| abn_vol                  |        3 | vw       | holdout (2024..2026)    |     149 |     -1.926 | -0.318 |      -0.166 |      -20.866 |         2.286 |         -12.935 |         -0.019 |      -0.145 |    -1.213 |         3.180 |     0.770 |
| abn_vol                  |        3 | ew       | full                    |     593 |      0.710 |  0.466 |       0.120 |      -12.070 |         2.010 |          -9.294 |          0.023 |       0.675 |    -2.095 |        -1.063 |    -0.498 |
| abn_vol                  |        3 | ew       | pyun (2016-10..2023-12) |     378 |      1.726 |  0.972 |       0.280 |       -8.274 |         2.014 |          -8.397 |          0.043 |       1.130 |    -2.574 |         0.128 |     0.052 |
| abn_vol                  |        3 | ew       | holdout (2024..2026)    |     149 |      0.306 |  0.089 |       0.052 |       -7.905 |         2.014 |          -9.675 |          0.003 |       0.038 |     0.148 |        -4.066 |    -0.727 |
| abn_vol                  |        5 | ew       | full                    |     593 |      0.571 |  0.304 |       0.078 |      -14.288 |         2.436 |         -11.407 |          0.024 |       0.580 |    -2.030 |        -1.217 |    -0.548 |
| abn_vol                  |        5 | ew       | pyun (2016-10..2023-12) |     378 |      0.833 |  0.383 |       0.110 |      -14.288 |         2.445 |         -11.215 |          0.030 |       0.633 |    -2.628 |        -0.278 |    -0.108 |
| abn_vol                  |        5 | ew       | holdout (2024..2026)    |     149 |      1.707 |  0.372 |       0.228 |       -8.737 |         2.432 |         -10.383 |          0.032 |       0.343 |     0.714 |        -3.373 |    -0.593 |

## 2. Fama-MacBeth: next-week outcomes on standardized attention

Coefficients are per one cross-sectional SD of the regressor (weekly z-scores, winsorized 1/99%). `ret_fwd` in decimal weekly return; `abn_vol_fwd` and `log_rv_fwd` in log points. Controls: past-week return, momentum, 4-week volatility, log size.

| sample   | y           | spec                                                          | period                  | var      |   coef (ret_fwd in bp/wk) |       t |   weeks |   avg_R2 |
|:---------|:------------|:--------------------------------------------------------------|:------------------------|:---------|--------------------------:|--------:|--------:|---------:|
| common   | ret_fwd     | abn_wiki                                                      | full                    | abn_wiki |                     0.608 |   0.610 |     586 |    0.006 |
| common   | ret_fwd     | abn_wiki                                                      | pyun (2016-10..2023-12) | abn_wiki |                     1.087 |   0.883 |     378 |    0.006 |
| common   | ret_fwd     | abn_wiki                                                      | holdout (2024..2026)    | abn_wiki |                     0.298 |   0.144 |     149 |    0.005 |
| common   | ret_fwd     | abn_vol                                                       | full                    | abn_vol  |                    -0.213 |  -0.174 |     586 |    0.007 |
| common   | ret_fwd     | abn_vol                                                       | pyun (2016-10..2023-12) | abn_vol  |                    -0.545 |  -0.382 |     378 |    0.007 |
| common   | ret_fwd     | abn_vol                                                       | holdout (2024..2026)    | abn_vol  |                     0.965 |   0.322 |     149 |    0.006 |
| common   | ret_fwd     | abn_wiki + abn_vol                                            | full                    | abn_wiki |                     0.616 |   0.610 |     586 |    0.012 |
| common   | ret_fwd     | abn_wiki + abn_vol                                            | full                    | abn_vol  |                    -0.286 |  -0.227 |     586 |    0.012 |
| common   | ret_fwd     | abn_wiki + abn_vol                                            | pyun (2016-10..2023-12) | abn_wiki |                     1.170 |   0.918 |     378 |    0.013 |
| common   | ret_fwd     | abn_wiki + abn_vol                                            | pyun (2016-10..2023-12) | abn_vol  |                    -0.657 |  -0.445 |     378 |    0.013 |
| common   | ret_fwd     | abn_wiki + abn_vol                                            | holdout (2024..2026)    | abn_wiki |                    -0.032 |  -0.016 |     149 |    0.011 |
| common   | ret_fwd     | abn_wiki + abn_vol                                            | holdout (2024..2026)    | abn_vol  |                     0.936 |   0.310 |     149 |    0.011 |
| common   | ret_fwd     | abn_wiki + abn_vol + ret + mom + rv_past4 + log_mcap          | full                    | abn_wiki |                     1.775 |   1.937 |     574 |    0.136 |
| common   | ret_fwd     | abn_wiki + abn_vol + ret + mom + rv_past4 + log_mcap          | full                    | abn_vol  |                    -0.908 |  -0.789 |     574 |    0.136 |
| common   | ret_fwd     | abn_wiki + abn_vol + ret + mom + rv_past4 + log_mcap          | full                    | ret      |                    -4.318 |  -1.439 |     574 |    0.136 |
| common   | ret_fwd     | abn_wiki + abn_vol + ret + mom + rv_past4 + log_mcap          | pyun (2016-10..2023-12) | abn_wiki |                     2.466 |   2.184 |     378 |    0.140 |
| common   | ret_fwd     | abn_wiki + abn_vol + ret + mom + rv_past4 + log_mcap          | pyun (2016-10..2023-12) | abn_vol  |                    -1.211 |  -0.978 |     378 |    0.140 |
| common   | ret_fwd     | abn_wiki + abn_vol + ret + mom + rv_past4 + log_mcap          | pyun (2016-10..2023-12) | ret      |                    -6.733 |  -1.600 |     378 |    0.140 |
| common   | ret_fwd     | abn_wiki + abn_vol + ret + mom + rv_past4 + log_mcap          | holdout (2024..2026)    | abn_wiki |                     0.912 |   0.515 |     149 |    0.125 |
| common   | ret_fwd     | abn_wiki + abn_vol + ret + mom + rv_past4 + log_mcap          | holdout (2024..2026)    | abn_vol  |                     0.422 |   0.139 |     149 |    0.125 |
| common   | ret_fwd     | abn_wiki + abn_vol + ret + mom + rv_past4 + log_mcap          | holdout (2024..2026)    | ret      |                    -1.909 |  -0.495 |     149 |    0.125 |
| common   | abn_vol_fwd | abn_wiki + abn_vol                                            | full                    | abn_wiki |                     0.002 |   2.614 |     586 |    0.205 |
| common   | abn_vol_fwd | abn_wiki + abn_vol                                            | full                    | abn_vol  |                     0.123 |  77.223 |     586 |    0.205 |
| common   | abn_vol_fwd | abn_wiki + abn_vol                                            | pyun (2016-10..2023-12) | abn_wiki |                     0.001 |   1.644 |     378 |    0.202 |
| common   | abn_vol_fwd | abn_wiki + abn_vol                                            | pyun (2016-10..2023-12) | abn_vol  |                     0.121 |  57.399 |     378 |    0.202 |
| common   | abn_vol_fwd | abn_wiki + abn_vol                                            | holdout (2024..2026)    | abn_wiki |                     0.004 |   2.698 |     149 |    0.206 |
| common   | abn_vol_fwd | abn_wiki + abn_vol                                            | holdout (2024..2026)    | abn_vol  |                     0.123 |  53.722 |     149 |    0.206 |
| common   | abn_vol_fwd | abn_wiki + abn_vol + ret + mom + rv_past4 + log_mcap          | full                    | abn_wiki |                     0.002 |   3.634 |     574 |    0.232 |
| common   | abn_vol_fwd | abn_wiki + abn_vol + ret + mom + rv_past4 + log_mcap          | full                    | abn_vol  |                     0.123 |  83.183 |     574 |    0.232 |
| common   | abn_vol_fwd | abn_wiki + abn_vol + ret + mom + rv_past4 + log_mcap          | full                    | ret      |                    -0.018 | -15.178 |     574 |    0.232 |
| common   | abn_vol_fwd | abn_wiki + abn_vol + ret + mom + rv_past4 + log_mcap          | pyun (2016-10..2023-12) | abn_wiki |                     0.002 |   2.261 |     378 |    0.232 |
| common   | abn_vol_fwd | abn_wiki + abn_vol + ret + mom + rv_past4 + log_mcap          | pyun (2016-10..2023-12) | abn_vol  |                     0.122 |  63.278 |     378 |    0.232 |
| common   | abn_vol_fwd | abn_wiki + abn_vol + ret + mom + rv_past4 + log_mcap          | pyun (2016-10..2023-12) | ret      |                    -0.018 | -11.996 |     378 |    0.232 |
| common   | abn_vol_fwd | abn_wiki + abn_vol + ret + mom + rv_past4 + log_mcap          | holdout (2024..2026)    | abn_wiki |                     0.004 |   3.387 |     149 |    0.230 |
| common   | abn_vol_fwd | abn_wiki + abn_vol + ret + mom + rv_past4 + log_mcap          | holdout (2024..2026)    | abn_vol  |                     0.124 |  55.707 |     149 |    0.230 |
| common   | abn_vol_fwd | abn_wiki + abn_vol + ret + mom + rv_past4 + log_mcap          | holdout (2024..2026)    | ret      |                    -0.016 |  -7.518 |     149 |    0.230 |
| common   | log_rv_fwd  | abn_wiki + abn_vol                                            | full                    | abn_wiki |                     0.000 |   0.131 |     586 |    0.013 |
| common   | log_rv_fwd  | abn_wiki + abn_vol                                            | full                    | abn_vol  |                     0.010 |   4.320 |     586 |    0.013 |
| common   | log_rv_fwd  | abn_wiki + abn_vol                                            | pyun (2016-10..2023-12) | abn_wiki |                    -0.002 |  -0.970 |     378 |    0.013 |
| common   | log_rv_fwd  | abn_wiki + abn_vol                                            | pyun (2016-10..2023-12) | abn_vol  |                     0.011 |   3.938 |     378 |    0.013 |
| common   | log_rv_fwd  | abn_wiki + abn_vol                                            | holdout (2024..2026)    | abn_wiki |                     0.006 |   1.436 |     149 |    0.013 |
| common   | log_rv_fwd  | abn_wiki + abn_vol                                            | holdout (2024..2026)    | abn_vol  |                     0.008 |   1.914 |     149 |    0.013 |
| common   | log_rv_fwd  | abn_wiki + abn_vol + log_rv + ret + mom + rv_past4 + log_mcap | full                    | abn_wiki |                    -0.005 |  -4.751 |     574 |    0.274 |
| common   | log_rv_fwd  | abn_wiki + abn_vol + log_rv + ret + mom + rv_past4 + log_mcap | full                    | abn_vol  |                    -0.046 | -22.243 |     574 |    0.274 |
| common   | log_rv_fwd  | abn_wiki + abn_vol + log_rv + ret + mom + rv_past4 + log_mcap | full                    | ret      |                    -0.021 |  -8.368 |     574 |    0.274 |
| common   | log_rv_fwd  | abn_wiki + abn_vol + log_rv + ret + mom + rv_past4 + log_mcap | pyun (2016-10..2023-12) | abn_wiki |                    -0.005 |  -4.098 |     378 |    0.268 |
| common   | log_rv_fwd  | abn_wiki + abn_vol + log_rv + ret + mom + rv_past4 + log_mcap | pyun (2016-10..2023-12) | abn_vol  |                    -0.043 | -16.915 |     378 |    0.268 |
| common   | log_rv_fwd  | abn_wiki + abn_vol + log_rv + ret + mom + rv_past4 + log_mcap | pyun (2016-10..2023-12) | ret      |                    -0.024 |  -7.919 |     378 |    0.268 |
| common   | log_rv_fwd  | abn_wiki + abn_vol + log_rv + ret + mom + rv_past4 + log_mcap | holdout (2024..2026)    | abn_wiki |                    -0.006 |  -3.363 |     149 |    0.266 |
| common   | log_rv_fwd  | abn_wiki + abn_vol + log_rv + ret + mom + rv_past4 + log_mcap | holdout (2024..2026)    | abn_vol  |                    -0.051 | -14.135 |     149 |    0.266 |
| common   | log_rv_fwd  | abn_wiki + abn_vol + log_rv + ret + mom + rv_past4 + log_mcap | holdout (2024..2026)    | ret      |                    -0.009 |  -1.876 |     149 |    0.266 |

## 2b. Does attention change reversal and momentum? Fama-MacBeth with interactions

`ret_fwd ~ ret + mom + abn_wiki + abn_vol + rv_past4 + log_mcap + interactions`, all z-scored weekly; coefficients in bp of next-week return per SD. A negative `ret` slope is short-term reversal; a positive `ret x abn_wiki` means reversal is weaker after an attention spike (price moves on news continue, moves without news revert).

| spec   | period                  | var            |   coef_bp |     t |   weeks |
|:-------|:------------------------|:---------------|----------:|------:|--------:|
| wiki   | full                    | ret            |     -4.19 | -1.41 |     574 |
| wiki   | full                    | mom            |      0.11 |  0.04 |     574 |
| wiki   | full                    | abn_wiki       |      1.61 |  1.80 |     574 |
| wiki   | full                    | abn_vol        |     -0.97 | -0.85 |     574 |
| wiki   | full                    | ret x abn_wiki |     -0.35 | -0.46 |     574 |
| wiki   | full                    | mom x abn_wiki |      0.23 |  0.24 |     574 |
| wiki   | pyun (2016-10..2023-12) | ret            |     -6.59 | -1.58 |     378 |
| wiki   | pyun (2016-10..2023-12) | mom            |     -1.46 | -0.43 |     378 |
| wiki   | pyun (2016-10..2023-12) | abn_wiki       |      2.02 |  1.87 |     378 |
| wiki   | pyun (2016-10..2023-12) | abn_vol        |     -1.43 | -1.16 |     378 |
| wiki   | pyun (2016-10..2023-12) | ret x abn_wiki |      0.07 |  0.07 |     378 |
| wiki   | pyun (2016-10..2023-12) | mom x abn_wiki |      0.05 |  0.05 |     378 |
| wiki   | holdout (2024..2026)    | ret            |     -1.82 | -0.48 |     149 |
| wiki   | holdout (2024..2026)    | mom            |      6.78 |  0.96 |     149 |
| wiki   | holdout (2024..2026)    | abn_wiki       |      1.33 |  0.75 |     149 |
| wiki   | holdout (2024..2026)    | abn_vol        |      0.69 |  0.23 |     149 |
| wiki   | holdout (2024..2026)    | ret x abn_wiki |     -0.63 | -0.41 |     149 |
| wiki   | holdout (2024..2026)    | mom x abn_wiki |      0.41 |  0.18 |     149 |
| volume | full                    | ret            |     -4.14 | -1.29 |     574 |
| volume | full                    | mom            |      0.30 |  0.10 |     574 |
| volume | full                    | abn_wiki       |      1.64 |  1.83 |     574 |
| volume | full                    | abn_vol        |     -0.96 | -0.87 |     574 |
| volume | full                    | ret x abn_vol  |     -0.30 | -0.31 |     574 |
| volume | full                    | mom x abn_vol  |     -0.83 | -0.91 |     574 |
| volume | pyun (2016-10..2023-12) | ret            |     -7.05 | -1.58 |     378 |
| volume | pyun (2016-10..2023-12) | mom            |     -1.46 | -0.42 |     378 |
| volume | pyun (2016-10..2023-12) | abn_wiki       |      2.27 |  2.06 |     378 |
| volume | pyun (2016-10..2023-12) | abn_vol        |     -1.26 | -1.04 |     378 |
| volume | pyun (2016-10..2023-12) | ret x abn_vol  |      0.12 |  0.10 |     378 |
| volume | pyun (2016-10..2023-12) | mom x abn_vol  |     -1.12 | -1.09 |     378 |
| volume | holdout (2024..2026)    | ret            |     -0.82 | -0.19 |     149 |
| volume | holdout (2024..2026)    | mom            |      7.58 |  1.06 |     149 |
| volume | holdout (2024..2026)    | abn_wiki       |      1.10 |  0.64 |     149 |
| volume | holdout (2024..2026)    | abn_vol        |      0.39 |  0.14 |     149 |
| volume | holdout (2024..2026)    | ret x abn_vol  |     -0.79 | -0.44 |     149 |
| volume | holdout (2024..2026)    | mom x abn_vol  |      0.85 |  0.40 |     149 |
| both   | full                    | ret            |     -4.31 | -1.35 |     574 |
| both   | full                    | mom            |      0.18 |  0.06 |     574 |
| both   | full                    | abn_wiki       |      1.54 |  1.77 |     574 |
| both   | full                    | abn_vol        |     -1.00 | -0.91 |     574 |
| both   | full                    | ret x abn_wiki |     -0.45 | -0.57 |     574 |
| both   | full                    | mom x abn_wiki |      0.67 |  0.67 |     574 |
| both   | full                    | ret x abn_vol  |      0.10 |  0.09 |     574 |
| both   | full                    | mom x abn_vol  |     -0.77 | -0.84 |     574 |
| both   | pyun (2016-10..2023-12) | ret            |     -7.11 | -1.59 |     378 |
| both   | pyun (2016-10..2023-12) | mom            |     -1.44 | -0.42 |     378 |
| both   | pyun (2016-10..2023-12) | abn_wiki       |      1.98 |  1.87 |     378 |
| both   | pyun (2016-10..2023-12) | abn_vol        |     -1.43 | -1.20 |     378 |
| both   | pyun (2016-10..2023-12) | ret x abn_wiki |      0.03 |  0.03 |     378 |
| both   | pyun (2016-10..2023-12) | mom x abn_wiki |      0.50 |  0.42 |     378 |
| both   | pyun (2016-10..2023-12) | ret x abn_vol  |      0.31 |  0.24 |     378 |
| both   | pyun (2016-10..2023-12) | mom x abn_vol  |     -0.89 | -0.85 |     378 |
| both   | holdout (2024..2026)    | ret            |     -1.25 | -0.30 |     149 |
| both   | holdout (2024..2026)    | mom            |      6.89 |  0.96 |     149 |
| both   | holdout (2024..2026)    | abn_wiki       |      1.42 |  0.82 |     149 |
| both   | holdout (2024..2026)    | abn_vol        |      0.54 |  0.19 |     149 |
| both   | holdout (2024..2026)    | ret x abn_wiki |     -0.95 | -0.57 |     149 |
| both   | holdout (2024..2026)    | mom x abn_wiki |      0.66 |  0.32 |     149 |
| both   | holdout (2024..2026)    | ret x abn_vol  |     -0.03 | -0.02 |     149 |
| both   | holdout (2024..2026)    | mom x abn_vol  |      0.67 |  0.34 |     149 |

## 2c. Double sorts: strategy return within attention terciles

Each week, independent sorts on the base signal (quintiles) and attention (terciles); equal-weighted long-short within each attention tercile, gross of costs. T1 = lowest attention. `high-low` = strategy return in T3 minus T1.

| strategy                          | conditioned on   | period                  | attention group   |   ann_% |   mean_wk_bp |     t |
|:----------------------------------|:-----------------|:------------------------|:------------------|--------:|-------------:|------:|
| reversal (buy last week's losers) | abn_wiki         | full                    | abn_wiki T1       |    9.10 |        16.77 |  1.55 |
| reversal (buy last week's losers) | abn_wiki         | full                    | abn_wiki T2       |    7.89 |        14.62 |  1.23 |
| reversal (buy last week's losers) | abn_wiki         | full                    | abn_wiki T3       |    6.73 |        12.53 |  1.01 |
| reversal (buy last week's losers) | abn_wiki         | full                    | high-low          |   -2.18 |        -4.24 | -0.57 |
| reversal (buy last week's losers) | abn_wiki         | pyun (2016-10..2023-12) | abn_wiki T1       |   11.30 |        20.60 |  1.38 |
| reversal (buy last week's losers) | abn_wiki         | pyun (2016-10..2023-12) | abn_wiki T2       |   14.56 |        26.17 |  1.55 |
| reversal (buy last week's losers) | abn_wiki         | pyun (2016-10..2023-12) | abn_wiki T3       |   11.49 |        20.93 |  1.16 |
| reversal (buy last week's losers) | abn_wiki         | pyun (2016-10..2023-12) | high-low          |    0.17 |         0.33 |  0.04 |
| reversal (buy last week's losers) | abn_wiki         | holdout (2024..2026)    | abn_wiki T1       |    7.06 |        13.13 |  0.78 |
| reversal (buy last week's losers) | abn_wiki         | holdout (2024..2026)    | abn_wiki T2       |   -1.83 |        -3.55 | -0.22 |
| reversal (buy last week's losers) | abn_wiki         | holdout (2024..2026)    | abn_wiki T3       |    0.44 |         0.84 |  0.06 |
| reversal (buy last week's losers) | abn_wiki         | holdout (2024..2026)    | high-low          |   -6.20 |       -12.29 | -0.76 |
| reversal (buy last week's losers) | abn_vol          | full                    | abn_vol T1        |    9.22 |        16.97 |  1.48 |
| reversal (buy last week's losers) | abn_vol          | full                    | abn_vol T2        |    5.25 |         9.84 |  0.85 |
| reversal (buy last week's losers) | abn_vol          | full                    | abn_vol T3        |    7.86 |        14.57 |  1.26 |
| reversal (buy last week's losers) | abn_vol          | full                    | high-low          |   -1.24 |        -2.40 | -0.29 |
| reversal (buy last week's losers) | abn_vol          | pyun (2016-10..2023-12) | abn_vol T1        |   15.16 |        27.18 |  1.69 |
| reversal (buy last week's losers) | abn_vol          | pyun (2016-10..2023-12) | abn_vol T2        |    6.87 |        12.79 |  0.77 |
| reversal (buy last week's losers) | abn_vol          | pyun (2016-10..2023-12) | abn_vol T3        |   14.31 |        25.75 |  1.56 |
| reversal (buy last week's losers) | abn_vol          | pyun (2016-10..2023-12) | high-low          |   -0.74 |        -1.43 | -0.15 |
| reversal (buy last week's losers) | abn_vol          | holdout (2024..2026)    | abn_vol T1        |    4.40 |         8.29 |  0.46 |
| reversal (buy last week's losers) | abn_vol          | holdout (2024..2026)    | abn_vol T2        |    6.10 |        11.40 |  0.68 |
| reversal (buy last week's losers) | abn_vol          | holdout (2024..2026)    | abn_vol T3        |    0.51 |         0.98 |  0.06 |
| reversal (buy last week's losers) | abn_vol          | holdout (2024..2026)    | high-low          |   -3.73 |        -7.31 | -0.37 |
| momentum (buy 12-1m winners)      | abn_wiki         | full                    | abn_wiki T1       |   -3.26 |        -6.37 | -0.52 |
| momentum (buy 12-1m winners)      | abn_wiki         | full                    | abn_wiki T2       |    1.02 |         1.94 |  0.17 |
| momentum (buy 12-1m winners)      | abn_wiki         | full                    | abn_wiki T3       |    0.84 |         1.61 |  0.14 |
| momentum (buy 12-1m winners)      | abn_wiki         | full                    | high-low          |    4.24 |         7.98 |  1.00 |
| momentum (buy 12-1m winners)      | abn_wiki         | pyun (2016-10..2023-12) | abn_wiki T1       |   -6.82 |       -13.58 | -0.89 |
| momentum (buy 12-1m winners)      | abn_wiki         | pyun (2016-10..2023-12) | abn_wiki T2       |   -3.35 |        -6.56 | -0.45 |
| momentum (buy 12-1m winners)      | abn_wiki         | pyun (2016-10..2023-12) | abn_wiki T3       |   -4.33 |        -8.51 | -0.60 |
| momentum (buy 12-1m winners)      | abn_wiki         | pyun (2016-10..2023-12) | high-low          |    2.67 |         5.07 |  0.56 |
| momentum (buy 12-1m winners)      | abn_wiki         | holdout (2024..2026)    | abn_wiki T1       |   13.25 |        23.96 |  1.01 |
| momentum (buy 12-1m winners)      | abn_wiki         | holdout (2024..2026)    | abn_wiki T2       |   12.20 |        22.15 |  0.98 |
| momentum (buy 12-1m winners)      | abn_wiki         | holdout (2024..2026)    | abn_wiki T3       |   21.33 |        37.25 |  1.61 |
| momentum (buy 12-1m winners)      | abn_wiki         | holdout (2024..2026)    | high-low          |    7.15 |        13.28 |  0.72 |
| momentum (buy 12-1m winners)      | abn_vol          | full                    | abn_vol T1        |    1.35 |         2.58 |  0.23 |
| momentum (buy 12-1m winners)      | abn_vol          | full                    | abn_vol T2        |   -2.05 |        -3.98 | -0.32 |
| momentum (buy 12-1m winners)      | abn_vol          | full                    | abn_vol T3        |   -0.89 |        -1.72 | -0.15 |
| momentum (buy 12-1m winners)      | abn_vol          | full                    | high-low          |   -2.22 |        -4.31 | -0.60 |
| momentum (buy 12-1m winners)      | abn_vol          | pyun (2016-10..2023-12) | abn_vol T1        |   -2.13 |        -4.14 | -0.30 |
| momentum (buy 12-1m winners)      | abn_vol          | pyun (2016-10..2023-12) | abn_vol T2        |   -3.67 |        -7.18 | -0.46 |
| momentum (buy 12-1m winners)      | abn_vol          | pyun (2016-10..2023-12) | abn_vol T3        |   -6.98 |       -13.91 | -0.96 |
| momentum (buy 12-1m winners)      | abn_vol          | pyun (2016-10..2023-12) | high-low          |   -4.96 |        -9.78 | -1.12 |
| momentum (buy 12-1m winners)      | abn_vol          | holdout (2024..2026)    | abn_vol T1        |   15.12 |        27.12 |  1.20 |
| momentum (buy 12-1m winners)      | abn_vol          | holdout (2024..2026)    | abn_vol T2        |    5.65 |        10.57 |  0.42 |
| momentum (buy 12-1m winners)      | abn_vol          | holdout (2024..2026)    | abn_vol T3        |   22.82 |        39.61 |  1.78 |
| momentum (buy 12-1m winners)      | abn_vol          | holdout (2024..2026)    | high-low          |    6.71 |        12.49 |  0.84 |

## 3. Moat et al. (2013) market timing on SPY

Short SPY next week if views rose vs the previous 3-week mean, else long. `z` = cumulative log return in SDs of 10,000 random strategies. Per-article strategies are highly correlated (same SPY return each week), so their mean z is descriptive only.

| period                  |   weeks |   articles |   per_article_mean_z |   per_article_median_z |   share_z_pos |   aggregate_R |   aggregate_z |   aggregate_ann_% |   aggregate_t |   spy_buyhold_ann_% |
|:------------------------|--------:|-----------:|---------------------:|-----------------------:|--------------:|--------------:|--------------:|------------------:|--------------:|--------------------:|
| full                    |     593 |        576 |                0.274 |                  0.215 |         0.634 |         0.590 |         1.029 |             5.349 |         0.942 |              13.818 |
| pyun (2016-10..2023-12) |     378 |        519 |                0.221 |                  0.166 |         0.578 |         0.371 |         0.750 |             5.235 |         0.654 |              13.228 |
| holdout (2024..2026)    |     149 |        513 |                0.157 |                  0.138 |         0.573 |         0.175 |         0.695 |             6.285 |         0.734 |              19.472 |
