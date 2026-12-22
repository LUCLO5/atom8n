# Statistics audit

Every existing gate is kept at its old threshold. One defect was found in how uncertainty was reported, and one stricter gate was added.

## The defect

**Payout intervals were far too narrow.** They treated 4,000 simulated accounts as 4,000 observations. The accounts are redrawn from the same 1,486 days.

The vault resamples the history first, then draws accounts from each version of it.

| Net per attempt, one MNQ | Average | Simulation noise only | Honest 90% range |
|---|--:|---|---|
| Trend committee, Pro | $3,148 | $3,045 to $3,252 | $556 to $5,741 |
| Trend committee, Direct | $1,492 | $1,446 to $1,538 | $26 to $2,958 |
| Capped winners, Direct | $2,121 | $2,054 to $2,188 | $15 to $4,227 |
| Multi-horizon, Pro | $2,216 | $2,124 to $2,308 | -$70 to $4,503 |

Even these ranges ignore that the strategies were picked for looking good.

**New gate:** a champion's range must stay above zero. No old result was edited; old and new figures sit side by side.

## Each test

| Test | What it assumes | Verdict |
|---|---|---|
| Deflated Sharpe | Trials are independent, and daily results are not serially correlated | Kept. Many trials are close relatives, so counting each in full is strict. The spread across trials includes poor ones, which also raises the bar |
| Family-wise SPA | History repeats in blocks of about five days | Kept. It handles related strategies properly. It covers every strategy and setting whose results are stored |
| Bootstrap intervals | Same five-day blocks | Kept. Blocks of 21 and 63 days gave nearly the same ranges for the three protected strategies |
| Random direction | Entries and stops are fixed | Kept. It tests direction only |
| Walk-forward | Each year is new when scored | **No longer true.** 2017-2022 has been scored many times. It counts as development data |
| Regime split | Volatility cut-offs come from the training years | Kept |

## Dependence

- **Serial correlation:** the 516 trend committee trades are worth about 495 independent ones, so clustering is mild.
- **Overlap:** strategies hold one position at a time. The yearly book did overlap, so it is not ranked.
- **Related strategies:** daily results of the original and capped committee correlate at 0.86. They count as one idea in the ranking. Multi-horizon correlates with the original at 0.48.

## Power

Chance that six years of data would show the edge, before any luck correction:

| | If the measured edge is real | If half of it is |
|---|--:|--:|
| Trend committee | 98% | 58% |
| Capped winners | 94% | 48% |
| Multi-horizon | 83% | 36% |

A small real edge could easily be missed, and a missed gate is not proof of no edge. Too few trades is reported as inconclusive, never as a pass.

## Trial count: 440, and its gaps

It covers 341 settings, 98 exploratory looks and the [EXP-507](../research/results/EXP-507.md) payout look, failures included. Three things are missing:

- The 98 looks were summaries, so they count in the deflated Sharpe ratio but cannot enter the SPA test.
- Each strategy was viewed on six account and size combinations. Those views are not counted.
- Ideas read about and never coded are not recorded.

**The count stays at 440, by the owner's decision on 2026-12-22.** The method is unchanged.

- **The rule:** `vault.trials.count` adds the distinct settings in the ledger to 98 logged looks. Judging a setting does not add a trial.
- **The ambiguity:** EXP-507 logged its payout simulation as one more look, although 8/55 was already counted. That choice was stricter than the rule and is why the count is 440, not 439.
- **The alternative:** treating EXP-508's gate evaluation the same way would give 441. It was not adopted.
- **The effect:** a higher count can only lower the deflated Sharpe probability. No verdict depends on the choice.
