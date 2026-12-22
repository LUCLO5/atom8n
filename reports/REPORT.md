# Strategy comparison

## NO VALIDATED STRATEGY

23 strategies, 110 configurations. 0 PASS, 23 FAIL, 0 INSUFFICIENT_DATA, 0 UNVERIFIED.

![Overview](figures/overview.png)

| Strategy | Status | Trades | Net P&L, 1 MNQ | Profit factor | Max drawdown | OOS expectancy (95% CI) | Pass | Fail or stall | Gates cleared | Neighbours profitable |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| [Multi-horizon sign agreement](figures/multi_horizon.png) | FAIL | 598 | $28,588 | 1.30 | 21R | +0.148R (+0.04 to +0.26) | 21% | 35% | 7/9 | 100% |
| [Moving-average trend](figures/ma_trend.png) | FAIL | 857 | $23,999 | 1.28 | 28R | +0.093R (+0.03 to +0.16) | 19% | 25% | 7/9 | 100% |
| [Noise-area momentum (Zarattini-Aziz-Barbon)](figures/noise_area.png) | FAIL | 848 | $25,423 | 1.42 | 5R | +0.057R (+0.02 to +0.09) | 7% | 29% | 7/9 | 100% |
| [VWAP trend continuation](figures/vwap_trend.png) | FAIL | 2167 | $41,048 | 1.18 | 15R | +0.057R (+0.02 to +0.09) | 20% | 49% | 7/9 | 100% |
| [ATR-based momentum](figures/atr_momentum.png) | FAIL | 961 | $19,271 | 1.20 | 19R | +0.114R (+0.01 to +0.22) | 27% | 48% | 7/9 | 100% |
| [Opening drive continuation](figures/opening_drive.png) | FAIL | 528 | $18,145 | 1.22 | 25R | +0.106R (+0.01 to +0.20) | 16% | 40% | 7/9 | 100% |
| [Donchian channel breakout](figures/donchian.png) | FAIL | 965 | $9,610 | 1.12 | 20R | +0.044R (-0.02 to +0.11) | 19% | 28% | 6/9 | 83% |
| [First-candle ORB (Zarattini-Aziz)](figures/orb_candle.png) | FAIL | 1473 | $21,977 | 1.13 | 43R | +0.106R (-0.01 to +0.22) | 29% | 71% | 5/9 | 100% |
| [Opening range breakout](figures/orb.png) | FAIL | 1484 | $4,670 | 1.08 | 60R | +0.060R (-0.04 to +0.16) | 23% | 45% | 5/9 | 67% |
| [Opening gap follow/fade](figures/gap.png) | FAIL | 385 | $6,640 | 1.16 | 19R | +0.087R (-0.05 to +0.23) | 19% | 36% | 5/9 | 100% |
| [Volatility compression to expansion](figures/squeeze.png) | FAIL | 344 | $13,115 | 1.24 | 16R | +0.124R (-0.04 to +0.30) | 13% | 26% | 4/9 | 100% |
| [Previous session high/low breakout](figures/prior_day_break.png) | FAIL | 438 | $6,901 | 1.07 | 22R | +0.040R (-0.08 to +0.16) | 7% | 40% | 4/9 | 100% |
| [Overnight drift (Boyarchenko et al.)](figures/overnight_drift.png) | FAIL | 1084 | $16,329 | 1.09 | 17R | +0.013R (-0.01 to +0.04) | 1% | 19% | 3/9 | 50% |
| [Intraday pullback continuation](figures/pullback.png) | FAIL | 2027 | $12,565 | 1.05 | 40R | +0.026R (-0.02 to +0.08) | 22% | 54% | 3/9 | 25% |
| [Daily-trend-aligned ORB](figures/trend_aligned_orb.png) | FAIL | 897 | $1,420 | 1.04 | 33R | +0.019R (-0.05 to +0.08) | 15% | 33% | 3/9 | 100% |
| [ORB with volatility filter](figures/orb_vol.png) | FAIL | 848 | $10,137 | 1.05 | 40R | +0.032R (-0.06 to +0.14) | 16% | 46% | 3/9 | 75% |
| [Lunch range breakout](figures/lunch_break.png) | FAIL | 529 | $-2,309 | 0.94 | 33R | -0.022R (-0.09 to +0.05) | 4% | 15% | 2/9 | 75% |
| [Overnight range breakout](figures/overnight_break.png) | FAIL | 664 | $1,951 | 1.01 | 26R | +0.003R (-0.09 to +0.09) | 7% | 58% | 1/9 | 100% |
| [Bollinger Band mean reversion](figures/bollinger_reversion.png) | FAIL | 927 | $-19,919 | 0.89 | 67R | -0.061R (-0.13 to +0.01) | 9% | 32% | 1/9 | 0% |
| [Last half-hour momentum (Gao et al.)](figures/last_half_hour.png) | FAIL | 636 | $-2,552 | 0.83 | 26R | -0.038R (-0.08 to +0.01) | 0% | 19% | 0/9 | 0% |
| [Regime-adaptive trend and reversion](figures/regime_adaptive.png) | FAIL | 643 | $8,948 | 0.99 | 29R | -0.003R (-0.10 to +0.09) | 9% | 29% | 0/9 | 0% |
| [Previous session high/low rejection](figures/prior_day_reject.png) | FAIL | 1340 | $-17,594 | 0.95 | 94R | -0.031R (-0.10 to +0.04) | 20% | 57% | 0/9 | 0% |
| [VWAP mean reversion](figures/vwap_reversion.png) | FAIL | 655 | $-5,998 | 0.87 | 53R | -0.069R (-0.14 to +0.00) | 4% | 28% | 0/9 | 0% |

**How to read this**

- Results are walk-forward out of sample, 2017-01-03 to 2022-12-30. Settings for each year were chosen on the four years before it.
- Prices are NQ, rescaled to an index level of 28,000. MNQ costs are a proxy because the archive holds no MNQ data.
- R is one unit of planned risk (entry to stop). Net P&L is for one MNQ on every signal, with no account limits.
- Pass and fail come from 4,000 simulated evaluations of up to 250 trading days. Paths that did neither are still open.
- Rank order: gates cleared, then the low end of the expectancy interval.
- The 2023-01-01 to 2026-12-18 holdout was never opened, because nothing earned it. It is still clean.

## Why each one failed

| Strategy | Gates missed |
|---|---|
| Multi-horizon sign agreement | deflated Sharpe probability = 0.023 (limit 0.95); family-wise SPA p-value = 0.225 (limit 0.1) |
| Moving-average trend | deflated Sharpe probability = 0.032 (limit 0.95); family-wise SPA p-value = 0.176 (limit 0.1) |
| Noise-area momentum (Zarattini-Aziz-Barbon) | deflated Sharpe probability = 0.022 (limit 0.95); family-wise SPA p-value = 0.165 (limit 0.1) |
| VWAP trend continuation | deflated Sharpe probability = 0.035 (limit 0.95); family-wise SPA p-value = 0.180 (limit 0.1) |
| ATR-based momentum | deflated Sharpe probability = 0.005 (limit 0.95); family-wise SPA p-value = 0.589 (limit 0.1) |
| Opening drive continuation | deflated Sharpe probability = 0.003 (limit 0.95); family-wise SPA p-value = 0.716 (limit 0.1) |
| Donchian channel breakout | OOS mean net R, 95% CI low = -0.015 (limit 0); deflated Sharpe probability = 0.001 (limit 0.95); family-wise SPA p-value = 0.956 (limit 0.1) |
| First-candle ORB (Zarattini-Aziz) | OOS mean net R, 95% CI low = -0.012 (limit 0); deflated Sharpe probability = 0.002 (limit 0.95); family-wise SPA p-value = 0.851 (limit 0.1); random-direction p-value = 0.080 (limit 0.05) |
| Opening range breakout | OOS mean net R, 95% CI low = -0.037 (limit 0); OOS profit factor = 1.079 (limit 1.1); deflated Sharpe probability = 0.000 (limit 0.95); family-wise SPA p-value = 0.996 (limit 0.1) |
| Opening gap follow/fade | OOS mean net R, 95% CI low = -0.052 (limit 0); deflated Sharpe probability = 0.000 (limit 0.95); family-wise SPA p-value = 0.978 (limit 0.1); random-direction p-value = 0.164 (limit 0.05) |
| Volatility compression to expansion | OOS mean net R, 95% CI low = -0.035 (limit 0); deflated Sharpe probability = 0.001 (limit 0.95); family-wise SPA p-value = 0.907 (limit 0.1); worst regime mean R = -0.137 (limit -0.1); random-direction p-value = 0.104 (limit 0.05) |
| Previous session high/low breakout | OOS mean net R, 95% CI low = -0.080 (limit 0); OOS profit factor = 1.070 (limit 1.1); deflated Sharpe probability = 0.000 (limit 0.95); family-wise SPA p-value = 1.000 (limit 0.1); random-direction p-value = 0.229 (limit 0.05) |
| Overnight drift (Boyarchenko et al.) | OOS mean net R, 95% CI low = -0.014 (limit 0); OOS profit factor = 1.089 (limit 1.1); OOS mean R at adverse costs = -0.004 (limit 0); deflated Sharpe probability = 0.000 (limit 0.95); family-wise SPA p-value = 0.999 (limit 0.1); share of grid that is profitable = 0.500 (limit 0.6) |
| Intraday pullback continuation | OOS mean net R, 95% CI low = -0.023 (limit 0); OOS profit factor = 1.055 (limit 1.1); OOS mean R at adverse costs = -0.002 (limit 0); deflated Sharpe probability = 0.000 (limit 0.95); family-wise SPA p-value = 0.995 (limit 0.1); share of grid that is profitable = 0.250 (limit 0.6) |
| Daily-trend-aligned ORB | OOS mean net R, 95% CI low = -0.045 (limit 0); OOS profit factor = 1.044 (limit 1.1); OOS mean R at adverse costs = -0.003 (limit 0); deflated Sharpe probability = 0.000 (limit 0.95); family-wise SPA p-value = 1.000 (limit 0.1); random-direction p-value = 0.353 (limit 0.05) |
| ORB with volatility filter | OOS mean net R, 95% CI low = -0.063 (limit 0); OOS profit factor = 1.054 (limit 1.1); deflated Sharpe probability = 0.000 (limit 0.95); family-wise SPA p-value = 1.000 (limit 0.1); share of positive years = 0.333 (limit 0.6); random-direction p-value = 0.478 (limit 0.05) |
| Lunch range breakout | OOS mean net R, 95% CI low = -0.093 (limit 0); OOS profit factor = 0.938 (limit 1.1); OOS mean R at adverse costs = -0.056 (limit 0); deflated Sharpe probability = 0.000 (limit 0.95); family-wise SPA p-value = 1.000 (limit 0.1); share of positive years = 0.500 (limit 0.6); random-direction p-value = 0.393 (limit 0.05) |
| Overnight range breakout | OOS mean net R, 95% CI low = -0.092 (limit 0); OOS profit factor = 1.006 (limit 1.1); OOS mean R at adverse costs = -0.017 (limit 0); deflated Sharpe probability = 0.000 (limit 0.95); family-wise SPA p-value = 1.000 (limit 0.1); share of positive years = 0.500 (limit 0.6); worst regime mean R = -0.141 (limit -0.1); random-direction p-value = 0.373 (limit 0.05) |
| Bollinger Band mean reversion | OOS mean net R, 95% CI low = -0.131 (limit 0); OOS profit factor = 0.895 (limit 1.1); OOS mean R at adverse costs = -0.092 (limit 0); deflated Sharpe probability = 0.000 (limit 0.95); family-wise SPA p-value = 1.000 (limit 0.1); share of positive years = 0.167 (limit 0.6); share of grid that is profitable = 0.000 (limit 0.6); random-direction p-value = 0.886 (limit 0.05) |
| Last half-hour momentum (Gao et al.) | OOS mean net R, 95% CI low = -0.082 (limit 0); OOS profit factor = 0.834 (limit 1.1); OOS mean R at adverse costs = -0.061 (limit 0); deflated Sharpe probability = 0.000 (limit 0.95); family-wise SPA p-value = 1.000 (limit 0.1); share of positive years = 0.167 (limit 0.6); worst regime mean R = -0.120 (limit -0.1); share of grid that is profitable = 0.000 (limit 0.6); random-direction p-value = 0.726 (limit 0.05) |
| Regime-adaptive trend and reversion | OOS mean net R, 95% CI low = -0.095 (limit 0); OOS profit factor = 0.994 (limit 1.1); OOS mean R at adverse costs = -0.036 (limit 0); deflated Sharpe probability = 0.000 (limit 0.95); family-wise SPA p-value = 1.000 (limit 0.1); share of positive years = 0.500 (limit 0.6); worst regime mean R = -0.215 (limit -0.1); share of grid that is profitable = 0.000 (limit 0.6); random-direction p-value = 0.567 (limit 0.05) |
| Previous session high/low rejection | OOS mean net R, 95% CI low = -0.096 (limit 0); OOS profit factor = 0.949 (limit 1.1); OOS mean R at adverse costs = -0.077 (limit 0); deflated Sharpe probability = 0.000 (limit 0.95); family-wise SPA p-value = 1.000 (limit 0.1); share of positive years = 0.333 (limit 0.6); worst regime mean R = -0.118 (limit -0.1); share of grid that is profitable = 0.000 (limit 0.6); random-direction p-value = 0.174 (limit 0.05) |
| VWAP mean reversion | OOS mean net R, 95% CI low = -0.143 (limit 0); OOS profit factor = 0.866 (limit 1.1); OOS mean R at adverse costs = -0.098 (limit 0); deflated Sharpe probability = 0.000 (limit 0.95); family-wise SPA p-value = 1.000 (limit 0.1); share of positive years = 0.167 (limit 0.6); worst regime mean R = -0.255 (limit -0.1); share of grid that is profitable = 0.000 (limit 0.6); random-direction p-value = 0.876 (limit 0.05) |

## Costs, timing and regimes

| Strategy | Gross R | Baseline | Adverse | Severe | One bar late | Low vol | Mid vol | High vol | Long | Short | Extreme days |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Multi-horizon sign agreement | +0.174 | +0.148 | +0.118 | +0.077 | +0.139 | +0.073 | -0.086 | +0.251 | +0.203 | +0.063 | +1.522 |
| Moving-average trend | +0.120 | +0.093 | +0.063 | +0.020 | +0.088 | +0.025 | +0.042 | +0.141 | +0.120 | +0.067 | +0.547 |
| Noise-area momentum (Zarattini-Aziz-Barbon) | +0.066 | +0.057 | +0.046 | +0.031 | +0.053 | +0.061 | +0.051 | +0.057 | +0.041 | +0.072 | +0.274 |
| VWAP trend continuation | +0.075 | +0.057 | +0.036 | +0.007 | +0.052 | +0.009 | +0.100 | +0.058 | +0.078 | +0.032 | +0.560 |
| ATR-based momentum | +0.140 | +0.114 | +0.084 | +0.043 | +0.114 | +0.126 | +0.140 | +0.100 | +0.118 | +0.110 | +0.692 |
| Opening drive continuation | +0.124 | +0.106 | +0.084 | +0.055 | +0.105 | -0.008 | +0.207 | +0.106 | +0.103 | +0.109 | -0.121 |
| Donchian channel breakout | +0.070 | +0.044 | +0.013 | -0.030 | +0.026 | +0.086 | +0.027 | +0.032 | +0.054 | +0.028 | +0.305 |
| First-candle ORB (Zarattini-Aziz) | +0.158 | +0.106 | +0.046 | -0.037 | +0.092 | +0.077 | +0.269 | +0.062 | +0.101 | +0.111 | +1.116 |
| Opening range breakout | +0.102 | +0.060 | +0.012 | -0.054 | +0.063 | +0.130 | +0.115 | +0.017 | +0.120 | +0.001 | +0.451 |
| Opening gap follow/fade | +0.108 | +0.087 | +0.063 | +0.029 | +0.078 | +0.031 | +0.171 | +0.085 | +0.116 | +0.052 | -0.141 |
| Volatility compression to expansion | +0.147 | +0.124 | +0.097 | +0.060 | +0.117 | -0.137 | -0.097 | +0.267 | +0.181 | +0.063 | +0.262 |
| Previous session high/low breakout | +0.065 | +0.040 | +0.012 | -0.027 | +0.036 | +0.056 | -0.012 | +0.052 | +0.017 | +0.065 | +0.458 |
| Overnight drift (Boyarchenko et al.) | +0.029 | +0.013 | -0.004 | -0.029 | +0.011 | -0.028 | -0.008 | +0.031 | +0.013 | n/a | +0.469 |
| Intraday pullback continuation | +0.051 | +0.026 | -0.002 | -0.040 | +0.024 | +0.012 | -0.013 | +0.044 | +0.073 | -0.026 | +0.340 |
| Daily-trend-aligned ORB | +0.038 | +0.019 | -0.003 | -0.033 | +0.017 | +0.030 | +0.062 | +0.001 | +0.013 | +0.035 | +0.282 |
| ORB with volatility filter | +0.057 | +0.032 | +0.003 | -0.037 | +0.044 | +0.050 | -0.088 | +0.048 | +0.031 | +0.033 | +0.798 |
| Lunch range breakout | +0.008 | -0.022 | -0.056 | -0.103 | -0.005 | -0.023 | -0.063 | -0.005 | -0.016 | -0.030 | +1.007 |
| Overnight range breakout | +0.020 | +0.003 | -0.017 | -0.044 | +0.004 | -0.141 | +0.189 | +0.003 | +0.005 | +0.001 | +0.516 |
| Bollinger Band mean reversion | -0.033 | -0.061 | -0.092 | -0.136 | -0.033 | -0.037 | -0.079 | -0.064 | +0.000 | -0.123 | -0.874 |
| Last half-hour momentum (Gao et al.) | -0.017 | -0.038 | -0.061 | -0.093 | -0.029 | -0.090 | -0.120 | -0.002 | -0.054 | -0.015 | +0.463 |
| Regime-adaptive trend and reversion | +0.025 | -0.003 | -0.036 | -0.080 | -0.007 | -0.215 | -0.023 | +0.072 | -0.021 | +0.021 | +0.309 |
| Previous session high/low rejection | +0.010 | -0.031 | -0.077 | -0.140 | -0.036 | +0.109 | -0.073 | -0.070 | -0.003 | -0.054 | -0.234 |
| VWAP mean reversion | -0.043 | -0.069 | -0.098 | -0.138 | -0.072 | -0.255 | -0.022 | -0.029 | -0.079 | -0.056 | -0.259 |

## Account simulation

| Strategy | Risk per trade | One MNQ stop | Pass (95% CI) | No-edge control | Adverse costs | Median days to pass | Intraday DD p95 | Losing streak p95 | Funded: any payout | Funded: mean payout |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Multi-horizon sign agreement | $400 | $214 | 21% (20% to 23%) | 6% | 16% | 104 | $1,700 | 8 | 17% | $269 |
| Moving-average trend | $400 | $198 | 19% (17% to 20%) | 4% | 11% | 124 | $1,648 | 10 | 22% | $282 |
| Noise-area momentum (Zarattini-Aziz-Barbon) | $400 | $729 | 7% (7% to 8%) | 3% | 6% | 161 | $1,060 | 10 | 4% | $57 |
| VWAP trend continuation | $400 | $309 | 20% (19% to 21%) | 6% | 12% | 86 | $1,692 | 13 | 20% | $340 |
| ATR-based momentum | $400 | $215 | 27% (26% to 29%) | 13% | 21% | 58 | $1,880 | 9 | 21% | $437 |
| Opening drive continuation | $400 | $306 | 16% (15% to 17%) | 6% | 12% | 133 | $1,507 | 7 | 13% | $157 |
| Donchian channel breakout | $400 | $210 | 19% (18% to 20%) | 8% | 11% | 108 | $1,623 | 11 | 20% | $269 |
| First-candle ORB (Zarattini-Aziz) | $400 | $122 | 29% (27% to 30%) | 17% | 23% | 18 | $2,107 | 14 | 17% | $523 |
| Opening range breakout | $300 | $136 | 23% (22% to 25%) | 13% | 16% | 47 | $2,016 | 14 | 17% | $358 |
| Opening gap follow/fade | $400 | $248 | 19% (18% to 21%) | 12% | 16% | 119 | $1,555 | 8 | 16% | $225 |
| Volatility compression to expansion | $400 | $242 | 13% (12% to 14%) | 6% | 10% | 122 | $1,571 | 9 | 12% | $152 |
| Previous session high/low breakout | $400 | $217 | 7% (6% to 7%) | 4% | 5% | 118 | $1,610 | 8 | 8% | $84 |
| Overnight drift (Boyarchenko et al.) | $400 | $352 | 1% (1% to 2%) | 0% | 0% | 145 | $1,220 | 9 | 1% | $7 |
| Intraday pullback continuation | $400 | $211 | 22% (21% to 23%) | 13% | 17% | 53 | $1,963 | 9 | 23% | $490 |
| Daily-trend-aligned ORB | $400 | $297 | 15% (14% to 16%) | 11% | 11% | 108 | $1,654 | 8 | 15% | $210 |
| ORB with volatility filter | $400 | $228 | 16% (15% to 17%) | 11% | 12% | 80 | $1,843 | 10 | 10% | $156 |
| Lunch range breakout | $400 | $178 | 4% (4% to 5%) | 3% | 1% | 145 | $1,631 | 9 | 5% | $48 |
| Overnight range breakout | $400 | $317 | 7% (6% to 8%) | 6% | 5% | 107 | $1,417 | 7 | 6% | $56 |
| Bollinger Band mean reversion | $400 | $216 | 9% (8% to 10%) | 12% | 7% | 90 | $1,885 | 10 | 12% | $163 |
| Last half-hour momentum (Gao et al.) | $400 | $283 | 0% (0% to 0%) | 0% | 0% | 177 | $1,437 | 9 | 0% | $1 |
| Regime-adaptive trend and reversion | $400 | $227 | 9% (8% to 10%) | 7% | 6% | 95 | $1,863 | 10 | 9% | $110 |
| Previous session high/low rejection | $400 | $142 | 20% (19% to 21%) | 18% | 13% | 57 | $2,171 | 10 | 23% | $432 |
| VWAP mean reversion | $400 | $199 | 4% (4% to 5%) | 7% | 3% | 115 | $1,775 | 9 | 6% | $57 |

Confidence intervals cover simulation noise only. They do not cover the chance that the backtest itself is wrong. Simulated pass rates are not a forecast. Expected evaluation and reset cost is not shown because no official price was found.

Data: 3,593 sessions, 3,452 tradable. Commit `3f7ba4d2f7`, protocol `47abc31ece68725e`.
