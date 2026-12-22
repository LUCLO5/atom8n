# Can any SAFETY strategy become deployment-ready?

Audit of 2026-12-22, from commit `b8b1650`. Saved results only. No new strategy, setting, payout simulation or data. All payout figures are simulated.

## Decision

- **Eligible or deployable:** none of the four, on either account.
- **Path under the current rules:** none. Eligibility is judged only on 2017-2022, and no future test can change those results.
- **Worth studying:** only slot 1 on LucidDirect, and only if the owner first decides that new evidence can count.
- **EXP-401:** do not buy the data now. It cannot make slot 2 eligible.
- **Next action:** decide, in writing, whether a pass on unseen data may ever replace the deflated Sharpe gate. If not, stop here.

This audit was done by the same assistant that built the system. The formula was rewritten separately, but no outside person has reviewed it.

## 1. Deflated Sharpe

**The failures are weak evidence for this much searching, not a coding error.**

| Input | Value | Where |
|---|---|---|
| Returns | R per session, one value for each of 1,486 sessions in 2017-2022, zero on days without a trade | `Research.daily_r`, `research/vault/daily_r.json` |
| Units | Daily Sharpe throughout. Annual figures below are for reading only | `stats.probabilistic_sharpe` |
| Trials | 439 for slots 1 to 3, 440 for slot 4 | `vault.trials.count` |
| Spread of trial Sharpes | 0.664 a year, from 338 saved series | `Lab.sharpes` |
| Formula | Bailey and Lopez de Prado (2014), adjusted for skew and fat tails | `stats.deflated_sharpe` |
| Threshold | 0.95 | `configs/protocol_v3.yaml` |

`scripts/audit_deflated_sharpe.py` reproduces every saved value to within 0.000001, with the repository's code and with a separate rewrite.

| Slot | Sharpe | Expected best by luck | Score | Sharpe needed to pass |
|--:|--:|--:|--:|--:|
| 1 | 1.51 | 2.00 | 0.087 | 2.59 |
| 2, walk-forward | 1.32 | 2.00 | 0.042 | 2.65 |
| 3 | 1.07 | 2.00 | 0.007 | 2.63 |
| 4 | 1.41 | 2.00 | 0.060 | 2.63 |

All four score below what the best of about 440 tries would be expected to reach by luck, under this formula.

**A fail is not proof of no edge.** A strategy whose true Sharpe is 1.5 would almost never reach 2.6 in six years. The gate says this data cannot separate these strategies from luck.

### Unresolved method questions

None is a coding error, and nothing was changed.

1. **Related trials count in full.** Many settings are near-copies, so the effective number of tries is lower. This makes the gate stricter.
2. **The spread mixes luck with real differences.** It is 0.66, against 0.41 from luck alone. This also makes the gate stricter. With the luck-only spread, slot 1 scored 0.787 in round 2, still a fail (`reports/results_v2/deep_dive_trend_vote.json`).
3. **The spread comes from 338 series, the count from 439 or 440.** The rest are 98 exploratory looks and three yearly-book settings with no series in the pool, plus the EXP-507 look for slot 4. The effect is unknown.
4. **The two luck tests disagree on slots 1 and 4.** Both pass the family-wise SPA test (0.035 and 0.0885) and fail this one. SPA allows for related strategies, but it cannot see the 98 looks. The rules require both.

## 2. What each result belongs to

| Slot | Settings behind the gates | Exact frozen setting? |
|--:|---|---|
| 1 | 5 votes, 9:30, chosen in every year | Yes. The frozen trades match the walk-forward trades one for one |
| 2 | 1.5R target in 2017, 2R in 2018-2022 | **No.** 30 trades in 2017 differ |
| 3 | 10:00, 0.25 ATR, chosen in every year | Yes. Trades match one for one |
| 4 | 8/55, 0.25 ATR, fixed | Yes, but the setting was picked on 2019-2022, inside the scored years |

Two gates are never about one setting alone. "Share of the settings grid profitable" describes the family. The two luck tests compare a strategy with everything else tried.

Slot 4's family also has a walk-forward record, using 8/34 and 13/34. It is not evidence for 8/55.

### Slot 2, exact 2R setting

| Gate | LucidPro | LucidDirect |
|---|---|---|
| Reaches a payout, at least 60% | **Fail**, 46.9% | Pass, 63.9% |
| Account lost first, at most 35% | **Fail**, 53.1% | **Fail**, 35.55% |
| Payout at higher costs, at least 50% | **Fail**, 40.9% | Pass, 58.7% |
| Above the no-edge control, at least 10 points | Pass, 40.0 | Pass, 47.3 |
| Net at half the edge, above $0 | Pass, $580 | Pass, $591 |
| Share of the grid profitable | Pass, family-level | Pass, family-level |
| The other nine trading gates and the 90% net range | **Missing** | **Missing** |

- **Failed:** 3 on Pro, 1 on Direct. **Missing:** 10 on each.
- The 5 and 3 failures reported earlier belong to the walk-forward record, not to this setting.
- The Direct failure is 0.55 points, which is inside simulation noise. It is still a fail.
- Also on record, but not a gate: +0.185R a trade (`research/prospective/trend_committee_manifest.json`).

Filling the gaps would mean new calculations on saved trades. It needs approval and would not help: both accounts already fail.

## 3. Path to eligibility

| Slot | Account | Gates that would have to change | Path under current rules |
|--:|---|---|---|
| 1 | Pro | Deflated Sharpe, payout rate, account loss, payout at higher costs | None |
| 1 | Direct | Deflated Sharpe | None |
| 2, exact 2R | Pro | Payout rate, account loss, payout at higher costs, plus 10 missing | None |
| 2, exact 2R | Direct | Account loss, plus 10 missing | None |
| 3 | Pro and Direct | Both luck tests, result without the best 5% of trades, payout rate, account loss, payout at higher costs, low end of net range | None |
| 4 | Pro | Deflated Sharpe, result without the best 5%, payout rate, account loss, payout at higher costs | None |
| 4 | Direct | Deflated Sharpe, result without the best 5% | None |

Slots 1 on Direct and 2 on Pro are also blocked as near-duplicates of each other.

**Why no future test helps**

- **Champion status** reads only the 2017-2022 gates (`vault.lab.gates`, `champions.freeze`). A pass on unseen data is recorded, but nothing reads it when deciding eligibility.
- **The sealed holdout** opens only for a strategy that already passed the 15 historical gates (`holdout.unseal`).
- **The luck gate cannot drift into a pass.** The trial count never falls. Slot 1 would need the spread to drop from 0.66 to 0.31. The 48 settings still allowed could not take it below 0.62.
- **Even a champion could not trade.** Live trading also needs a PASS verdict, account rules confirmed by Lucid, and a broker adapter that does not exist.

### EXP-401

| | |
|---|---|
| **Purpose** | One test of slot 2's exact 2R rule on June 2010 to December 2012, never seen here |
| **Cost** | Databento's price, not quoted yet. About a sixth of the first order by size. It also uses up that period for good |
| **Also needed** | A runner. The specification is frozen, but no script executes it yet |
| **If it passes** | Supports the rule on older data. Slot 2 stays ineligible on both accounts |
| **If it fails** | The specification retires the trend committee, which covers the idea behind slot 1 too |

Estimated chance of a pass (`reports/ROUND_3.md`, based on the walk-forward Sharpe): 68% if the edge is as measured, 28% if half, 5% if none.

**The lower figures look more realistic.** The original committee made only +0.025R a trade in 2013-2016, against +0.259R in 2017-2022. The years nearest the test period are the weak ones.

**Decision value: low for eligibility, moderate for ending the idea.** A pass changes nothing the rules read. A fail is likely even if half the edge is real, so it would be a decision to stop, not proof.

### Paper-trading protocol, proposed only

**Not registered.** It is worth running only if the owner decides that unseen evidence can count.

| | |
|---|---|
| **Question** | Does slot 1, unchanged, make money per trade on days nobody has seen? |
| **Strategy** | `trend_committee_original`, digest `f67c830b6cd2eb84`. One strategy only, so luck gets one chance |
| **Data** | New NQ one-minute bars, dated after registration. 2023 to 18 December 2026 stays closed |
| **Measure** | Net R per trade at baseline costs, scored by `vault.forward` |
| **Pass** | Evidence score reaches 20, a 5% false-pass rate however often it is checked |
| **Stop, no pass** | Total falls 15R below the start |
| **Stop, inconclusive** | 400 trades without a pass |
| **Void** | Any change to the strategy, or a signal missed without a recorded reason |

- **Time:** about 87 trades a year. If the measured edge is real, the median is 183 trades, about two years. At half the edge it is 824 trades, beyond the 400 limit, so it would probably end without a pass.
- **What it cannot show:** payout odds, real fills, or readiness to trade.
- **Unsettled:** the runner asks for 160 sessions of recent history before the first signal, and those sessions are in the sealed holdout. Without opening it, the watch would first collect about eight months of new days. Settle this before registering.

## 4. Recommendation

| Slot | Verdict | Why |
|--:|---|---|
| 1 | Worth studying on Direct only, conditionally | Its one failed gate is the luck test, which is the question new data answers |
| 2 | No further testing now | Fails the account-loss gate on both accounts, which a luck answer would not fix |
| 3 | No further testing | Weakest on both luck tests, loses money without its best 5% of trades |
| 4 | No further testing now | Loses money without its best 5% of trades, and its setting was picked inside the scored years |

**Slot 1 is worth studying, not deploying.** Ten trades made 47% of its profit, 2013-2016 was nearly flat, and the low end of its simulated Direct net is $26 an attempt.

This replaces the next steps in [ELIGIBILITY.md](ELIGIBILITY.md), which proposed forward tests for slots 3 and 4 and EXP-401 for slot 2.

### The one next action

Decide this before any new result exists: **may a preregistered pass on unseen data replace the deflated Sharpe gate, for any strategy that passes every other gate?**

- **If no:** stop testing these four. No test can change the outcome, so none is worth its cost.
- **If yes:** write it as a general rule, then settle the 160-session question and register the slot 1 watch. Only slot 1 on Direct would qualify for it today, so the rule must be judged on its merits and not on that.
