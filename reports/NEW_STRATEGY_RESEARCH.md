# New strategy research, round 2

> **Later work:** [Round 3](ROUND_3.md) judges strategies on being paid under Lucid's own rules, and tests this report's lead further.

## Outcome: NO VALIDATED STRATEGY

46 new hypotheses, 183 settings. With round 1 and the exploratory statistics, 391 trials count against every result. The 2023-2026 holdout was not opened.

| Stage | Strategies left |
|---|--:|
| Registered | 46 |
| Made money in 2013-2018 at some setting | 35 |
| Made money out of sample, 2017-2022 | 30 |
| 95% interval above zero | 6 |
| Passed every single-strategy test | 5 |
| Also survived the multiple-testing correction | 0 |
| Met the account gates with registered sizing | 0 |
| Holdout opened | 0 |
| **Validated** | **0** |

![Overview](figures_v2/overview.png)

## Strongest candidates

Pass and fail figures use the best size in the registered range, up to $400 of risk per trade.

| Strategy | Expectancy (95% CI) | Profit factor | Adverse costs | SPA p | Deflated Sharpe | Pass / fail | Pass / fail, always 1 MNQ | Extra edge needed for 60% |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| [Trend committee](figures_v2/trend_vote.png) | +0.259R (+0.14 to +0.40) | 1.51 | +0.229R | 0.03 | 0.13 | 39% / 25% | 67% / 16% | +0.14R |
| [ATR break from prior close](figures_v2/close_anchor_break.png) | +0.229R (+0.04 to +0.44) | 1.38 | +0.189R | 0.76 | 0.00 | 43% / 19% | 34% / 43% | +0.14R |
| [Directional movement trend](figures_v2/adx_trend.png) | +0.139R (+0.03 to +0.25) | 1.23 | +0.104R | 0.79 | 0.00 | 34% / 34% | 47% / 48% | +0.14R |
| [Volatility regime shift](figures_v2/vol_shift.png) | +0.148R (+0.03 to +0.27) | 1.29 | +0.127R | 0.97 | 0.00 | 13% / 30% | 40% / 19% | +0.28R |
| [Trend resumes after consolidation](figures_v2/consolidation.png) | +0.127R (+0.02 to +0.23) | 1.32 | +0.091R | 0.81 | 0.01 | 19% / 5% | 9% / 19% | +0.22R |

## The lead: trend committee

**Rule.** At 9:30 CT, five readings vote: price against the cash open, VWAP, the prior close, the 26-bar average of 15-minute closes and the 20-day average. If all five agree, enter that way. Stop 0.25 ATR. Exit 14:59 CT.

**For it**

- Positive in all 6 out-of-sample years: 2017 +0.20R, 2018 +0.33R, 2019 +0.01R, 2020 +0.17R, 2021 +0.18R, 2022 +0.66R.
- Family-wise p-value 0.029 across both rounds. It clears that gate, and nothing in round 1 did.
- All four settings were profitable. The walk-forward picked the same one every year.
- Entering 10 minutes late still gives +0.24R.
- Average gross profit is 35 points a trade against 2.5 points of assumed cost, so it is not sensitive to MNQ slippage.

**Against it**

- Deflated Sharpe probability is 0.13; 0.95 is required. A more lenient version, which assumes the other trials were pure noise, gives 0.79. It fails both.
- Ten of 516 trades made 47% of the profit. Without the best 20 the average falls from +0.26R to +0.07R.
- 2013-2016 was close to flat (+0.025R).
- +0.66R came from 2022, a strongly trending bear market. Shorts made +0.56R and longs +0.12R.
- It is a relative of round 1's multi-horizon rule, and I designed it after seeing round 1's results on the same years. Its record is not independent evidence.
- It passes 39% of simulated evaluations at up to $400 of risk per trade, the top of the registered range. At the repository's default of $250 it passes 19%. 60% is required.

**One MNQ on every signal**

The risk manager skips many of its best trades, because one contract's stop exceeds the budget once volatility rises. Taking one MNQ on every signal looks like this:

| Assumption | Pass in 250 days | Fail or stall | Pass in 500 days | Fail or stall |
|---|--:|--:|--:|--:|
| Backtest as measured | 67% | 16% | 82% | 18% |
| Adverse costs | 58% | 21% | 74% | 24% |
| Severe costs | 49% | 30% | 63% | 35% |
| Half the edge is real | 41% | 39% | 53% | 46% |
| No edge | 21% | 66% | 25% | 74% |

This is **not** a pass. It was not the registered sizing, and it breaks the risk manager's own limits: the median stop is $201, one in ten is over $403 and the largest was $1,104, against $2,000 of room. The median pass takes 129 trading days. If only half the edge is real, failing is about as likely as passing.

## What did not work

- **Fading.** Exhaustion, first-hour fades, z-score reversion and ATR extremes lost money, in line with round 1.
- **Retests.** Waiting for a pullback to the broken range lost money. A likely reason is that the strongest breakouts never come back to fill the order.
- **Learning models.** The daily ridge forecast made a little. The hourly one lost. The hidden Markov filter added nothing reliable.
- **Patterns from exploration.** Five ideas drew on the 2013-2018 exploration. All averaged between -0.05R and +0.05R after costs.

## Every hypothesis

| Strategy | Family | Hypothesis | Status | Trades | Expectancy | Gates | Gross / cost, points | Closed in entry bar |
|---|---|---|---|--:|--:|--:|--:|--:|
| Trend committee | trend and momentum | Averaging weak signals cuts noise without choosing a winner. | FAIL | 516 | +0.259R | 10/13 | 35.3 / 2.5 | 0% |
| ATR break from prior close | volatility and breakout | Distance from the last settlement drives hedging flows. | FAIL | 474 | +0.229R | 9/13 | 19.9 / 2.5 | 3% |
| Directional movement trend | trend and momentum | Trade direction only when trend strength is confirmed. | FAIL | 869 | +0.139R | 9/13 | 13.0 / 2.5 | 0% |
| Volatility regime shift | volatility and breakout | Trends carry further just as volatility picks up. | FAIL | 341 | +0.148R | 9/13 | 13.7 / 2.5 | 1% |
| Trend resumes after consolidation | trend and momentum | A tight pause after a move means the move was not rejected. | FAIL | 394 | +0.127R | 9/13 | 17.3 / 2.5 | 0% |
| Swing structure break | market structure | Higher highs and higher lows define a trend. | FAIL | 1062 | +0.084R | 8/13 | 7.6 / 2.5 | 0% |
| Ridge forecast of the day | statistical and adaptive | Many weak predictors combined with shrinkage may beat any one rule. | FAIL | 698 | +0.096R | 7/13 | 11.9 / 2.5 | 0% |
| Adaptive moving-average trend | trend and momentum | An average that speeds up in clean moves avoids whipsaw. | FAIL | 1347 | +0.054R | 6/13 | 11.3 / 2.5 | 0% |
| Follow or fade a wide directional day | volatility and breakout | Unfinished flow may continue, or an overshoot may correct. | FAIL | 202 | +0.145R | 5/13 | 27.6 / 2.5 | 0% |
| Multi-day range breakout | volatility and breakout | Wider ranges hold more resting orders. | FAIL | 434 | +0.070R | 5/13 | 5.3 / 2.5 | 4% |
| Hidden Markov volatility regime | statistical and adaptive | First-hour moves persist in the high-volatility state. | FAIL | 738 | +0.079R | 4/13 | 15.6 / 2.5 | 0% |
| After-close drift | statistical and adaptive | Hedges are lifted after the cash close. | FAIL | 1486 | +0.016R | 4/13 | 3.8 / 2.5 | 0% |
| Morning half-hour persistence | statistical and adaptive | Half-hour moves before 10:30 CT carried into the next half hour in 2013-2018. | FAIL | 2523 | +0.015R | 4/13 | 3.5 / 2.5 | 0% |
| Volatility-scaled momentum | trend and momentum | Returns that are large for current volatility show under-reaction. | FAIL | 787 | +0.088R | 4/13 | 15.0 / 2.5 | 0% |
| Follow-or-fade switch | statistical and adaptive | Trend and reversion regimes last for weeks. | FAIL | 1483 | +0.029R | 4/13 | 5.3 / 2.5 | 0% |
| Rolling autocorrelation | statistical and adaptive | Short-term serial correlation is persistent across days. | FAIL | 1199 | +0.046R | 4/13 | 7.0 / 2.5 | 0% |
| Rolling time-of-day drift | statistical and adaptive | Recurring flows leave a pattern at fixed times. | FAIL | 309 | +0.028R | 4/13 | 5.4 / 2.5 | 0% |
| Regression-line pullback | trend and momentum | Residuals around a strong trend line revert to the line. | FAIL | 1636 | +0.035R | 3/13 | 6.6 / 2.3 | 0% |
| Multi-timeframe alignment | trend and momentum | Moves backed by several horizons at once are less likely to be noise. | FAIL | 1437 | +0.049R | 3/13 | 6.9 / 2.5 | 0% |
| Trend acceleration | trend and momentum | A trend that steepens is drawing in new participants. | FAIL | 1472 | +0.029R | 3/13 | 3.9 / 2.5 | 0% |
| Initial balance extension | market structure | Narrow first hours tend to be extended. | FAIL | 1041 | +0.035R | 3/13 | 10.3 / 2.4 | 0% |
| Variance-ratio regime | statistical and adaptive | The variance ratio separates trending from reverting tape. | FAIL | 1090 | +0.018R | 3/13 | 2.7 / 2.3 | 0% |
| Overnight inventory fade | market structure | Overnight positions are unwound at the cash open. | FAIL | 1006 | +0.020R | 3/13 | 3.8 / 2.5 | 2% |
| Bollinger-Keltner squeeze release | volatility and breakout | Compression ends in expansion. | FAIL | 474 | +0.011R | 3/13 | 5.5 / 2.5 | 0% |
| Acceptance beyond prior range | market structure | Time spent beyond a level is stronger evidence than a touch. | FAIL | 1001 | +0.042R | 2/13 | 4.2 / 2.4 | 0% |
| Failed opening breakout | mean reversion | A break that cannot hold leaves trapped traders on the wrong side. | FAIL | 1182 | +0.024R | 2/13 | 5.2 / 2.1 | 1% |
| Quiet-open continuation | statistical and adaptive | Small early moves were more reliable than large ones in 2013-2018. | FAIL | 651 | +0.049R | 2/13 | 5.8 / 2.5 | 0% |
| Stochastic pullback with daily trend | trend and momentum | Dips in a daily uptrend are liquidity events, not reversals. | FAIL | 1363 | +0.002R | 2/13 | 0.1 / 2.4 | 0% |
| Overnight extreme rejection | mean reversion | Failed breaks of the overnight range trap early traders. | FAIL | 1017 | +0.007R | 2/13 | -1.5 / 2.4 | 0% |
| Pre-market drift | statistical and adaptive | US participants arriving around 7:00 ET push prices up on average. | FAIL | 1080 | -0.044R | 2/13 | -0.4 / 2.5 | 0% |
| High-volume sweep reversal | mean reversion | Heavy volume with no follow-through suggests absorption. | FAIL | 303 | -0.001R | 2/13 | 7.7 / 2.1 | 0% |
| Tail returns by time of day | statistical and adaptive | Abnormal half-hours either continue or correct. | FAIL | 1072 | -0.017R | 1/13 | -2.2 / 2.5 | 0% |
| Ridge forecast of the next hour | statistical and adaptive | Pooling times of day gives more samples. | FAIL | 830 | -0.041R | 1/13 | 0.6 / 2.5 | 0% |
| Open outside, fail back in | market structure | A rejected open outside yesterday's range often rotates through it. | FAIL | 312 | -0.005R | 1/13 | -10.7 / 2.3 | 1% |
| Time-of-day volatility burst | volatility and breakout | News is absorbed over minutes, not instantly. | FAIL | 1022 | -0.043R | 1/13 | -4.3 / 2.5 | 1% |
| Prior-day VWAP retest | market structure | Yesterday's average price is where acceptance is tested. | FAIL | 398 | -0.014R | 1/13 | 3.2 / 1.3 | 1% |
| Rolling z-score reversion | mean reversion | In inefficient, choppy tape, stretched prices are paid liquidity provision. | FAIL | 944 | -0.092R | 1/13 | -7.9 / 2.1 | 0% |
| First-hour range fade | mean reversion | If the first hour still holds at 10:30 the day is likely balanced. | FAIL | 208 | -0.193R | 1/13 | -11.1 / 1.2 | 0% |
| Momentum exhaustion | trend and momentum | Late buyers are trapped when a stretched move prints its first opposite bar. | FAIL | 201 | -0.238R | 1/13 | -13.1 / 2.3 | 0% |
| Breakout then retest | trend and momentum | A retest gives a better price and a closer stop than chasing the break. | FAIL | 929 | -0.070R | 0/13 | -3.6 / 1.4 | 0% |
| Anchored VWAP reversion | mean reversion | The full-session average price is a fair-value anchor. | FAIL | 328 | -0.064R | 0/13 | -4.0 / 2.3 | 1% |
| Reversal after a shock day | mean reversion | Forced selling and buying overshoots. | FAIL | 235 | -0.016R | 0/13 | 1.9 / 2.5 | 0% |
| Opening breakout after a wide day | volatility and breakout | Volatility clusters, so breakouts after wide days have room. | FAIL | 339 | -0.009R | 0/13 | -4.0 / 2.5 | 3% |
| Inside-day and NR4 breakout | volatility and breakout | A narrow day is stored energy. | INSUFFICIENT_DATA | 74 | +0.230R | n/a | 62.5 / 2.5 | 1% |
| Double top or bottom level | market structure | Levels seen twice attract orders. | INSUFFICIENT_DATA | 105 | -0.093R | n/a | -4.5 / 1.5 | 1% |
| ATR-extreme retrace | mean reversion | Daily range is bounded in practice; very stretched days give some back. | INSUFFICIENT_DATA | 167 | -0.192R | n/a | -27.7 / 2.3 | 0% |

Exact rules and grids: [registry_v2.json](../research/registry_v2.json). Reasons for each verdict: [STRATEGY_COMPARISON.md](STRATEGY_COMPARISON.md). Full metrics: [results_v2](results_v2).

## Regimes, costs and settings

| Strategy | Baseline | Adverse | Severe | One bar late | Low vol | Mid vol | High vol | Uptrend | Downtrend | Settings profitable | Losing streak p95 | Median days to pass |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Trend committee | +0.259 | +0.229 | +0.186 | +0.240 | +0.219 | +0.051 | +0.349 | +0.165 | +0.516 | 100% | 8 | 101 |
| ATR break from prior close | +0.229 | +0.189 | +0.134 | +0.227 | +0.494 | +0.120 | +0.174 | +0.184 | +0.304 | 100% | 10 | 80 |
| Directional movement trend | +0.139 | +0.104 | +0.054 | +0.134 | +0.231 | +0.124 | +0.119 | +0.150 | +0.118 | 75% | 9 | 62 |
| Volatility regime shift | +0.148 | +0.127 | +0.097 | +0.145 | +0.140 | +0.422 | +0.045 | +0.157 | +0.133 | 100% | 6 | 170 |
| Trend resumes after consolidation | +0.127 | +0.091 | +0.040 | +0.134 | +0.365 | +0.054 | +0.091 | +0.100 | +0.178 | 100% | 7 | 144 |
| Swing structure break | +0.084 | +0.045 | -0.009 | +0.090 | +0.051 | +0.133 | +0.078 | +0.093 | +0.064 | 100% | 10 | 69 |
| Ridge forecast of the day | +0.096 | +0.067 | +0.027 | +0.094 | +0.071 | +0.119 | +0.096 | +0.127 | +0.017 | 100% | 8 | 99 |
| Adaptive moving-average trend | +0.054 | +0.023 | -0.020 | +0.049 | +0.048 | -0.023 | +0.083 | -0.000 | +0.181 | 100% | 11 | 46 |
| Follow or fade a wide directional day | +0.145 | +0.120 | +0.086 | +0.116 | -0.179 | +0.361 | +0.199 | +0.112 | +0.199 | 50% | 7 | 118 |
| Multi-day range breakout | +0.070 | +0.027 | -0.035 | +0.069 | +0.092 | +0.137 | +0.041 | +0.080 | +0.048 | 50% | 11 | 73 |
| Hidden Markov volatility regime | +0.079 | +0.061 | +0.035 | +0.067 | +0.548 | -0.181 | +0.092 | +0.008 | +0.138 | 100% | 8 | 114 |
| After-close drift | +0.016 | -0.021 | -0.074 | -0.007 | +0.002 | +0.005 | +0.025 | +0.008 | +0.034 | 50% | 10 | 136 |
| Morning half-hour persistence | +0.015 | -0.015 | -0.057 | +0.010 | +0.008 | +0.083 | -0.004 | +0.017 | +0.012 | 75% | 9 | 90 |
| Volatility-scaled momentum | +0.088 | +0.058 | +0.017 | +0.077 | +0.140 | -0.048 | +0.111 | +0.082 | +0.098 | 100% | 10 | 68 |
| Follow-or-fade switch | +0.029 | +0.001 | -0.039 | +0.024 | +0.070 | -0.044 | +0.039 | +0.012 | +0.068 | 75% | 10 | 53 |
| Rolling autocorrelation | +0.046 | +0.008 | -0.045 | +0.045 | -0.028 | +0.112 | +0.055 | +0.017 | +0.113 | 75% | 10 | 34 |
| Rolling time-of-day drift | +0.028 | +0.003 | -0.033 | +0.017 | -0.145 | +0.221 | +0.014 | +0.082 | -0.016 | 25% | 6 | 197 |
| Regression-line pullback | +0.035 | +0.000 | -0.047 | +0.025 | -0.021 | +0.001 | +0.067 | +0.006 | +0.094 | 75% | 9 | 46 |
| Multi-timeframe alignment | +0.049 | +0.011 | -0.041 | +0.048 | -0.044 | +0.114 | +0.061 | -0.018 | +0.204 | 100% | 10 | 41 |
| Trend acceleration | +0.029 | -0.007 | -0.058 | +0.021 | -0.003 | +0.101 | +0.017 | +0.004 | +0.086 | 100% | 10 | 44 |
| Initial balance extension | +0.035 | +0.002 | -0.044 | +0.033 | -0.013 | -0.031 | +0.067 | -0.013 | +0.127 | 100% | 10 | 60 |
| Variance-ratio regime | +0.018 | -0.015 | -0.060 | +0.020 | +0.084 | -0.006 | +0.003 | +0.046 | -0.047 | 75% | 9 | 75 |
| Overnight inventory fade | +0.020 | -0.018 | -0.072 | +0.040 | +0.151 | +0.085 | -0.056 | +0.052 | -0.042 | 75% | 9 | 55 |
| Bollinger-Keltner squeeze release | +0.011 | -0.025 | -0.075 | -0.001 | -0.066 | +0.002 | +0.049 | -0.001 | +0.041 | 100% | 10 | 78 |
| Acceptance beyond prior range | +0.042 | +0.006 | -0.044 | +0.032 | +0.003 | -0.132 | +0.112 | -0.015 | +0.177 | 100% | 11 | 56 |
| Failed opening breakout | +0.024 | -0.012 | -0.059 | +0.015 | +0.038 | -0.051 | +0.043 | -0.019 | +0.126 | 50% | 11 | 61 |
| Quiet-open continuation | +0.049 | +0.018 | -0.025 | +0.052 | +0.108 | -0.087 | +0.066 | +0.102 | -0.082 | 50% | 8 | 75 |
| Stochastic pullback with daily trend | +0.002 | -0.027 | -0.067 | +0.009 | +0.062 | +0.021 | -0.025 | +0.023 | -0.042 | 50% | 9 | 79 |
| Overnight extreme rejection | +0.007 | -0.029 | -0.078 | +0.004 | +0.197 | -0.090 | -0.029 | +0.056 | -0.107 | 100% | 11 | 81 |
| Pre-market drift | -0.044 | -0.095 | -0.166 | -0.050 | -0.085 | -0.062 | -0.021 | -0.060 | -0.010 | 0% | 10 | 120 |
| High-volume sweep reversal | -0.001 | -0.043 | -0.099 | +0.010 | +0.052 | -0.046 | -0.010 | -0.050 | +0.149 | 0% | 9 | 130 |
| Tail returns by time of day | -0.017 | -0.044 | -0.082 | -0.021 | +0.082 | -0.070 | -0.027 | -0.031 | +0.001 | 50% | 9 | 84 |
| Ridge forecast of the next hour | -0.041 | -0.082 | -0.139 | -0.054 | -0.046 | -0.107 | -0.017 | -0.085 | +0.024 | 100% | 9 | 80 |
| Open outside, fail back in | -0.005 | -0.026 | -0.056 | +0.003 | +0.094 | +0.092 | -0.066 | +0.051 | -0.145 | 50% | 8 | 125 |
| Time-of-day volatility burst | -0.043 | -0.079 | -0.130 | -0.027 | -0.084 | +0.105 | -0.067 | -0.021 | -0.077 | 0% | 11 | 43 |
| Prior-day VWAP retest | -0.014 | -0.033 | -0.056 | -0.014 | -0.039 | -0.126 | +0.040 | -0.064 | +0.103 | 75% | 10 | 93 |
| Rolling z-score reversion | -0.092 | -0.120 | -0.158 | -0.095 | +0.024 | -0.114 | -0.117 | -0.027 | -0.204 | 0% | 8 | 103 |
| First-hour range fade | -0.193 | -0.214 | -0.238 | -0.193 | -0.099 | -0.231 | -0.207 | -0.179 | -0.224 | 0% | 9 | 125 |
| Momentum exhaustion | -0.238 | -0.286 | -0.351 | -0.203 | -0.037 | -0.271 | -0.311 | -0.165 | -0.417 | 0% | 11 | 135 |
| Breakout then retest | -0.070 | -0.090 | -0.114 | -0.070 | +0.010 | -0.057 | -0.101 | -0.074 | -0.060 | 0% | 10 | 56 |
| Anchored VWAP reversion | -0.064 | -0.092 | -0.130 | -0.075 | -0.047 | -0.204 | -0.001 | -0.010 | -0.198 | 25% | 8 | 122 |
| Reversal after a shock day | -0.016 | -0.038 | -0.068 | -0.040 | -0.199 | +0.074 | -0.020 | +0.062 | -0.128 | 50% | 7 | 140 |
| Opening breakout after a wide day | -0.009 | -0.053 | -0.114 | +0.018 | -0.042 | +0.582 | -0.173 | +0.201 | -0.327 | 0% | 12 | 63 |
| Inside-day and NR4 breakout | +0.230 | +0.197 | +0.151 | +0.228 | -0.487 | -0.569 | +0.750 | -0.204 | +0.986 | 50% | 7 | 164 |
| Double top or bottom level | -0.093 | -0.122 | -0.158 | -0.095 | -0.223 | -0.228 | -0.008 | -0.188 | +0.166 | 50% | 9 | 155 |
| ATR-extreme retrace | -0.192 | -0.220 | -0.259 | -0.148 | -0.017 | +0.114 | -0.366 | -0.151 | -0.275 | 0% | 7 | 144 |

## Proxies

Bars show price and volume only. These strategies rest on something bars cannot confirm:

- **High-volume sweep reversal:** Absorption and stop runs are inferred from price and volume. Bars do not show orders or liquidity.
- **Overnight extreme rejection:** Trapped traders are assumed, not observed.
- **Time-of-day volatility burst:** News is inferred from the size of the move.
- **Overnight inventory fade:** Inventory is inferred from the overnight price change.
- **Double top or bottom level:** Resting orders are assumed, not observed.
- **After-close drift:** Hedging flow is assumed, not observed.

## How it was run

- Hypotheses, grids and gates were committed and pushed before testing (commit `178dcc9`). No gate was loosened. The account gates now apply before the holdout, which is stricter.
- 98 exploratory statistics from 2013-2018 count as trials.
- 2013-2022 had already been used in round 1, so round 2 cannot be fully independent of it.
- One simulator bug was found and fixed after the first verdicts. See [AMENDMENTS.md](../docs/AMENDMENTS.md).
