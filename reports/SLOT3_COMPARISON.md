# SAFETY slot 3: multi-horizon against moving-average trend

Read-only, from saved trades. No backtest was run and no setting changed. **Multi-horizon is still locked in slot 3.**

## Summary

- **Moving-average trend is the better diversifier.** It is much less tied to the trend committee, and that holds under both ways of measuring it.
- **Its exact 8/55 setting has weaker evidence.** It was picked using 2019-2022, and no payout simulation of it exists.
- **Neither keeps a positive average trade** without its best 5% of trades.

## How it was measured

- **Dates:** the same 1,486 trading days for everyone, January 2017 to December 2022.
- **Daily return:** the sum of net R for trades that day, after standard costs, at an index of 28,000.
- **Days with no trade count as zero.** A second figure uses only days when both traded.
- **Protected versions:** the exact locked settings. The capped version uses 2R in every year.
- **Checks:** saved trades match the committed ledger, the published totals and the locked multi-horizon snapshot.

## Exact settings proposed for SAFETY

Multi-horizon at 10:00 CT with a 0.25 ATR stop. Moving averages 8 and 55 with a 0.25 ATR stop.

### Correlation

| Against | Measure | Multi-horizon | MA 8/55 |
|---|---|--:|--:|
| Original | All days (95% range) | 0.48 (0.39 to 0.57) | 0.21 (0.15 to 0.28) |
| Original | Days both traded | 0.83 on 312 days | 0.47 on 191 days |
| Original | Same direction on those days | 98% | 82% |
| Capped 2R | All days (95% range) | 0.39 (0.32 to 0.45) | 0.20 (0.14 to 0.25) |
| Capped 2R | Days both traded | 0.64 on 312 days | 0.48 on 191 days |
| Capped 2R | Same direction on those days | 98% | 82% |

The gap on all days is 0.16 to 0.38 against the original and 0.11 to 0.26 against the capped version (95% ranges), so it is unlikely to be chance.

### Losing on the same days

| Against | Measure | Multi-horizon | MA 8/55 |
|---|---|--:|--:|
| Original | Days both lost, of its 275 losing days | 120 | 62 |
| Original | Expected if unrelated | 58 | 59 |
| Original | Average result on its losing days | -0.37R | -0.06R |
| Capped 2R | Days both lost, of its 268 losing days | 113 | 61 |
| Capped 2R | Expected if unrelated | 57 | 57 |
| Capped 2R | Average result on its losing days | -0.36R | -0.07R |

### The trend committee's five deepest falls

**Original**

| Fall | Trend committee | Multi-horizon | MA 8/55 |
|---|--:|--:|--:|
| 2018-02-09 to 2018-10-03 | -16.5R | -19.6R | +6.8R |
| 2019-05-08 to 2019-07-02 | -8.5R | +0.6R | -3.2R |
| 2020-11-02 to 2021-01-05 | -7.6R | -3.8R | +8.8R |
| 2022-05-19 to 2022-07-01 | -7.1R | -5.3R | +2.0R |
| 2021-03-03 to 2021-03-16 | -5.1R | +3.3R | -0.7R |

**Capped 2R**

| Fall | Trend committee | Multi-horizon | MA 8/55 |
|---|--:|--:|--:|
| 2017-02-16 to 2017-04-11 | -11.8R | -3.2R | -4.1R |
| 2018-02-09 to 2018-08-23 | -11.1R | -13.1R | +7.7R |
| 2020-11-02 to 2021-01-05 | -7.6R | -3.8R | +8.8R |
| 2022-05-19 to 2022-07-01 | -7.1R | -5.3R | +2.0R |
| 2021-03-03 to 2021-03-16 | -5.1R | +3.3R | -0.7R |

| Share of days at least 5R below a peak | Multi-horizon | MA 8/55 |
|---|--:|--:|
| Any day | 35% | 22% |
| While the original was too | 62% | 29% |
| While the capped version was too | 45% | 46% |

Moving averages were not immune: they were in a slump of their own on 46% of the capped version's slump days, about twice their usual rate. Every fall from 2019 on lies in years used to pick 8/55; the 2017 and 2018 falls do not.

### Without the best 5% of trades

Both ranked by net R, removing 5% of trades rounded up. Dollars are for one MNQ on the trades that remain.

| | Multi-horizon | MA 8/55 |
|---|--:|--:|
| Trades, removed | 598, 30 | 756, 38 |
| Average trade, all | +0.148R | +0.124R |
| Average trade, trimmed | -0.053R | -0.020R |
| Total, trimmed | -29.8R | -14.1R |
| Net dollars, all | $28,588 | $28,651 |
| Net dollars, trimmed | -$2,516 | $2,756 |

MA 8/55 ends positive in dollars but negative in R, because its remaining trades did better when the stop was wider. R is the fairer measure of the average trade.

## When each setting was chosen

**Yes, 8/55 was chosen after seeing most of this period.** The fixed rule picked it on 2019-2022 results, which are four of the six years compared here. In walk-forward testing it was never used in any year. It also has the highest 2017-2022 total of the eight settings tried, so its full-period figures are flattering.

| Average trade | Multi-horizon | MA 8/55 |
|---|--:|--:|
| 2017-2018, not used to pick 8/55 | +0.160R | +0.024R |
| 2019-2022, used to pick 8/55 | +0.142R | +0.179R |

Multi-horizon's final pick used 2019-2022 as well. The difference is that the rule also chose the same setting before every scored year, using earlier years only.

The eight moving-average settings were fixed before any result was seen (commit `a660b85`). Both strategies became slot 3 candidates after all results were known.

## Results from other settings

Kept apart, because they do not describe 8/55. The walk-forward moving average used 8/34 in 2017-2018 and 13/34 in 2019-2022.

| | Multi-horizon | Moving average, walk-forward |
|---|--:|--:|
| Same as the exact setting? | Yes, every year | **No** |
| Correlation with the original, all days | 0.48 | 0.19 |
| Correlation with the capped version, all days | 0.39 | 0.18 |
| Average trade | +0.148R | +0.093R |
| Average trade, trimmed | -0.053R | -0.063R |
| Pro: passes, paid, net | 64%, 39%, $2,216 | 65%, 43%, $2,180 |
| Direct: paid, net | 56%, $1,122 | 58%, $1,285 |

## Unavailable for MA 8/55

- Evaluation pass rate, payout rate and net per attempt.
- Deflated Sharpe, family-wise and random-direction tests of that one setting.

They had not been calculated for 8/55 alone when this was written. The payout figures came later, in [EXP-507](../research/results/EXP-507.md). The luck tests are still missing.
