# Round 3: getting paid under Lucid's own rules

## Outcome

**No strategy is eligible for a blind test.** 13 new hypotheses, 48 settings. In total: 82 strategies and 341 settings, with 439 trials counted. The 2023-2026 holdout is still sealed.

I stopped this direction with 12 of 60 settings unspent. The evidence says more rules on these same bars will not produce a credible winner.

## LucidDirect or LucidPro?

**Direct pays more often. Pro gives more for the money.** Same strategy, one MNQ per trade:

| | Direct: paid | Direct: net cash | Pro: paid | Pro: net cash |
|---|--:|--:|--:|--:|
| Trend committee, as measured | 66% | $1,492 | 50% | $3,148 |
| Trend committee, half the edge | 30% | $143 | 21% | $665 |
| Trend committee, no edge | 6% | -$398 | 5% | -$66 |
| Trend committee, winners capped at 2R, as measured | 63% | $2,121 | 46% | $2,313 |
| Trend committee, winners capped at 2R, half the edge | 38% | $587 | 22% | $569 |
| Trend committee, winners capped at 2R, no edge | 17% | -$152 | 7% | -$43 |

- Direct skips one $3,000 hurdle, which matters more than its 20% rule when trades are small.
- Pro costs $180 against $515, so a failed attempt hurts less.
- For the capped version, the fees spent before a first payout average $816 on Direct and $325 on Pro, counting repeat attempts.
- Median time to a first payout is 186 trading days on Direct and 228 on Pro.
- On Direct, the 20% rule delays a payout in 66% of accounts.
- Two or three MNQ cut the odds on both. One contract is already large for a $2,000 drawdown.

Prices are undiscounted and come from reviewers, not from a Lucid page I could read. Details: [rules audit](../docs/RULES_AUDIT.md).

## What each batch showed

| Batch | Hypotheses | Settings | Single-strategy tests | Luck tests | Payout gates |
|---|--:|--:|--:|--:|--:|
| A (registered `85c6c63`) | 6 | 24 | 0 | 0 | 0 |
| B (registered `00955aa`) | 5 | 17 | 2 | 0 | 0 |
| C (registered `a46fc4f`) | 2 | 7 | 0 | 0 | 0 |

**A. Overnight and pre-market.** Small gross gains, eaten by costs. Fading quiet Asian hours lost the most, so fading is closed as a direction. The 7:00 CT committee made nothing. I had written beforehand that this would weaken the 9:30 result, and it does.

**B. Combining signals and capping winners.** A vote of all 38 continuation rules made money but was no stronger than its best member. Capping the trend committee at 2R worked as intended: +0.18R per trade, and +0.08R without its best 5% of trades.

**C. The ceiling.** Each year's best 3, 6 or 12 strategies, chosen on past data only, reached a Sharpe ratio of 1.10. The gate needs about 2.7. The good strategies are all the same bet, so stacking them does not help. The turn-of-month effect did not show up in NQ cash hours.

## Best candidate: trend committee, winners capped at 2R

At 9:30 CT, trade only if price is on the same side of the cash open, VWAP, prior close, 26-bar average and 20-day average. Stop 0.25 ATR, target 2R, exit 14:59 CT.

- **Good:** profitable in all six years, on all three targets, and without its best 5% of trades. 63% paid on Direct.
- **Missed:** deflated Sharpe probability = 0.040 (limit 0.95); family-wise SPA p-value = 0.151 (limit 0.1); direct, 1 MNQ: P(account lost before payout) = 0.361 (limit 0.35).
- **Caution:** it is a variation on an idea found on this same data, and I chose to cap winners after seeing how much the big ones mattered. The payout odds inherit that flattery.

## Every experiment

| Experiment | Strategy | Status | Trades | Expectancy (95% CI) | Sharpe | Best account | Paid | Lost first | Main reason |
|---|---|---|--:|--:|--:|---|--:|--:|---|
| [EXP-301](../research/results/EXP-301.md) | European opening range breakout | FAIL | 1442 | +0.061 (-0.01 to +0.14) | 0.64 | Direct, 1 MNQ | 11% | 87% | OOS mean net R, 95% CI low = -0.011 (limit 0) |
| [EXP-302](../research/results/EXP-302.md) | Asian range breakout in Europe | FAIL | 576 | +0.048 (-0.07 to +0.17) | 0.32 | Direct, 1 MNQ | 17% | 78% | OOS mean net R, 95% CI low = -0.065 (limit 0) |
| [EXP-303](../research/results/EXP-303.md) | First European hour continuation | FAIL | 913 | +0.030 (-0.04 to +0.10) | 0.36 | Direct, 1 MNQ | 25% | 62% | OOS mean net R, 95% CI low = -0.037 (limit 0) |
| [EXP-304](../research/results/EXP-304.md) | Pre-market trend committee | FAIL | 471 | +0.007 (-0.11 to +0.13) | 0.04 | Pro, 2 MNQ | 3% | 96% | OOS mean net R, 95% CI low = -0.108 (limit 0) |
| [EXP-305](../research/results/EXP-305.md) | Reaction to 7:30 CT releases | INSUFFICIENT_DATA | 67 | +0.048 (-0.24 to +0.38) | 0.13 | Direct, 1 MNQ | 0% | 100% | only 67 out-of-sample trades, 200 required |
| [EXP-306](../research/results/EXP-306.md) | Quiet-hours reversion | FAIL | 658 | -0.149 (-0.25 to -0.05) | -1.14 | Direct, 3 MNQ | 1% | 98% | OOS mean net R, 95% CI low = -0.252 (limit 0) |
| [EXP-307](../research/results/EXP-307.md) | Consensus of 38 continuation rules | FAIL | 591 | +0.111 (+0.03 to +0.20) | 0.91 | Direct, 1 MNQ | 45% | 55% | deflated Sharpe probability = 0.003 (limit 0.95) |
| [EXP-308](../research/results/EXP-308.md) | Blended crossover forecast | FAIL | 397 | +0.035 (-0.13 to +0.20) | 0.17 | Pro, 1 MNQ | 14% | 84% | OOS mean net R, 95% CI low = -0.127 (limit 0) |
| [EXP-309](../research/results/EXP-309.md) | Trend committee with capped winners | FAIL | 516 | +0.179 (+0.07 to +0.29) | 1.32 | Direct, 1 MNQ | 63% | 36% | deflated Sharpe probability = 0.040 (limit 0.95) |
| [EXP-310](../research/results/EXP-310.md) | Hourly trend committee | FAIL | 1509 | +0.088 (+0.03 to +0.15) | 1.15 | Direct, 1 MNQ | 59% | 41% | deflated Sharpe probability = 0.017 (limit 0.95) |
| [EXP-311](../research/results/EXP-311.md) | Afternoon continuation at the extreme | FAIL | 417 | +0.195 (+0.04 to +0.36) | 0.94 | Pro, 2 MNQ | 21% | 78% | deflated Sharpe probability = 0.001 (limit 0.95) |
| [EXP-312](../research/results/EXP-312.md) | Yearly book of the best strategies | FAIL | 2375 | +0.096 (+0.03 to +0.17) | 1.10 | n/a | n/a | n/a | best Sharpe 1.10, deflated Sharpe probability 0.004 (limit 0.95) |
| [EXP-313](../research/results/EXP-313.md) | Turn-of-month premium | FAIL | 424 | +0.055 (-0.06 to +0.18) | 0.35 | Direct, 1 MNQ | 4% | 95% | OOS mean net R, 95% CI low = -0.064 (limit 0) |

Baseline payout odds for all 69 earlier strategies: [EXP-300](../research/results/EXP-300.md).

## Why stop here

The luck penalty grows with every trial and never resets. After 439 trials on six scored years, a strategy needs a Sharpe ratio near 2.7. The best of 82 reached 1.5. More variations raise the bar without adding information. Fresh data does the opposite: one frozen rule tested once on unseen days carries no such penalty.

**This was my judgement, not a clean trigger.** The written rule was to stop after two batches with nothing "inside half of the deflated-Sharpe hurdle", and I worded it loosely. If the hurdle is the 2.65 needed to pass, half is 1.326. Batch B's best was 1.317, so I should have stopped before batch C. If it is the 1.97 expected from the best trial, the rule never triggered. Batch C added 7 settings to the count and changed no verdict.

## Next test, frozen and waiting

[EXP-401](../research/experiments/EXP-401.yaml): the capped trend committee, exactly as it stands, once, on NQ bars from June 2010 to December 2012. It needs data we do not have.

| If the true edge is | Chance of passing on 2010-2012 | Chance of passing on the 2023-2026 holdout |
|---|--:|--:|
| As measured | 68% | 83% |
| Half | 28% | 37% |
| Zero | 5% | 5% |

So a pass would mean something, and a fail would not fully rule the idea out.

**Data to buy, if you choose to:** Databento `GLBX.MDP3`, `ohlcv-1m`, `NQ.FUT` (parent), 2010-06-06 to 2012-12-31. By size it is about a sixth of your first order. I have not requested a quote. Databento shows the exact price before you pay.

## Integrity

- Every specification was on GitHub before its run. The runner refuses otherwise.
- The research data file no longer contains 2023-2026. [Holdout log](../research/holdout_log.jsonl).
- Both simulators agree on every round 3 trade checked on real data.
- 2017-2022 has now been scored three times. Treat every number here as optimistic.
- EXP-312 books simultaneous trades one after another, which flatters its payout figures. Its verdict rests on the Sharpe ratio.
- EXP-313's stated reason, month-end flows, is disputed by the paper it cites. The rule was tested as registered.
