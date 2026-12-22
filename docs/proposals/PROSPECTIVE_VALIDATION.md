# Proposal: a prospective validation route

**DRAFT, 2026-12-22. Not adopted, not registered, not implemented.** Nothing here changes a criterion, score, verdict, snapshot, ranking or trial count. No data may be collected under it until the owner approves.

## 1. The rule

A frozen strategy is **prospectively eligible** on one account only if all of these hold:

1. **Frozen.** A protected snapshot fixes its code, settings and costs.
2. **Every other gate passed.** All mandatory historical gates except the deflated Sharpe are passed, for the exact frozen setting on that account. A missing gate counts as not passed. Walk-forward results count only if every year used the frozen setting.
3. **On file first.** Those results were saved before registration, and nothing was rerun to obtain them.
4. **Registered first.** The section 3 protocol was pushed to GitHub before the first scored day.
5. **Passed** under that protocol, with no change to the strategy since.

The rule names no strategy. It replaces one gate only: the family-wise SPA test and all others stay mandatory.

## 2. The status is separate

| Record | After a prospective pass |
|---|---|
| Deflated Sharpe | Still shown as failed, with its original score |
| Historical champion verdict | Still "not eligible" |
| Prospective status | A new field with its own evidence, dates and registration |

**Statuses:** not registered, warming up, watching, pass, fail, inconclusive, void. A strategy that qualifies this way is always labelled "historical luck gate failed; prospective test passed".

The status lapses if the strategy changes, or if the account rules behind its payout gates change.

## 3. Preregistration protocol

### Hypotheses

- **Null:** over the scored trades, the average expected result is zero or less, after adverse costs.
- **Alternative:** it is above zero.

"Expected" means the average result given everything known before each trade. The test covers the period watched. It cannot promise the edge will last.

### Evidence score

For each scored trade with result `r`, in units of planned risk:

`score = average over stakes s of the product of (1 + s x r)`, with `s` = 0.02, 0.04, 0.08, 0.12, 0.16 and 0.20

This is the formula already in `vault/forward.py`. It starts at 1 and grows only if trades make money.

**Assumptions**

- Each result is scored in order, and each trade closes before the next one opens. A strategy with several trades a day is scored on its daily total.
- No loss is worse than 4 times planned risk. A worse one ends the test as a fail.
- Recorded results are not better than real ones would be. The formula cannot check this.

### False-positive control

- **Repeated checks:** covered. The limit holds however often the score is viewed.
- **Several candidates:** one 5% budget covers the whole route, for good. The first registration gets 2.5%, the second 1.25%, and so on, halving each time.
- **Threshold:** 1 divided by that share, so **40** for the first, 80 for the second, 160 for the third.
- **What uses a share:** every registration, including ones that end void or inconclusive. A changed or renamed strategy is a new registration.
- **Look-alikes:** only one of any group whose daily results correlate at 0.80 or more may be registered at a time.
- **Accounts:** one registration covers both, because the trades are the same.
- **EXP-401** is outside this route and cannot grant this status.

### Decision rules

All results below are at adverse costs unless stated. A pass is checked every 25 trades, from trade 100. The first outcome reached is final, and later trades cannot change it.

| Outcome | Condition |
|---|---|
| **Pass** | At a check: at least 100 trades over at least 12 months, score at or above the threshold on that day, average at adverse costs at least half the frozen historical average at adverse costs, and average at severe costs above zero |
| **Fail** | At any trade: total 15R below the start, or one loss worse than 4R. At 400 trades: average at adverse costs zero or less |
| **Inconclusive** | 400 trades or five years without a pass or fail, or more than 5% of scheduled days unusable |
| **Void** | The strategy, costs or protocol changed, sealed data was opened, or a missed day was not logged |

- **No extensions.** An inconclusive test may be registered again once, on new days only, using the next share.
- **A fail is final** for that strategy on this route. It is a stopping decision, not proof of no edge.

### Costs, gaps and dependence

| Issue | Treatment |
|---|---|
| **Costs** | The score uses the existing adverse costs, not baseline. Severe costs must also leave a positive average |
| **Prices** | Actual prices on the day, not rescaled to 28,000 |
| **Contract** | NQ bars, as frozen. MNQ fills stay an assumption, so a pass says nothing about real MNQ fills |
| **Day excluded in advance** | Only by the published calendar, or because an input was missing at 9:30 CT |
| **Data lost after entry** | Refilled from the same vendor within 30 days. Otherwise scored as a full stop at severe costs |
| **Day later marked poor by the vendor** | Still scored |
| **Clustered results** | Allowed. The proof does not need independent trades. Yearly results are reported beside the score |

## 4. Is the threshold of 20 really a 5% limit?

**Partly.** The mathematics holds for one strategy tested once, on honest results. It does not support the wider claim the project has been making.

**Why it holds.** If no trade has a positive expected result, each factor averages 1 or less, so the score is a nonnegative supermartingale. Ville's inequality then caps the chance of ever reaching 20 at 1 in 20 ([proof and background](https://ir.cwi.nl/pub/35761/35761.pdf), [betting tests for means](https://par.nsf.gov/servlets/purl/10379214)). It also covers edges that vary: `1 + x` never exceeds `e^x`, so a pass while the average expected result so far is zero or less stays within 5%.

**Checked on synthetic random numbers.** 20,000 made-up histories a row, 400 trades, shaped to slot 1's published win rate and spread. No market data, saved trade or strategy was used, so this is not a trial.

| Situation | Ever reaches 20 | Within 5%? |
|---|--:|---|
| No edge, independent trades | 2.6% | Yes |
| No edge, volatility clusters | 2.8% | Yes |
| Edge flips between +0.26R and -0.26R about every 200 trades, zero in the long run | 28.5% | **No, for the long run** |
| The same, counting only passes while the average so far was zero or less | 0.15% | Yes |
| No edge, costs understated by 0.03R | 4.6% | Barely |
| No edge, costs understated by 0.07R | 10.4% | **No** |
| No edge, 10% of losing trades left out | 9.8% | **No** |
| Four separate no-edge candidates, each at 20 | 9.9% | **No.** The guarantee allows up to 20% |

For scale, slot 1's average falls 0.03R from baseline to adverse costs, and 0.07R to severe.

**What the code does today.** Tested with made-up results. Nothing was changed.

1. **A stopped test can turn into a pass.** `status` checks for a pass across all trades first, so 16 straight losses followed by later wins reads PASS. The same happens after 400 trades.
2. **A pass ignores what follows.** One example shows PASS with a score of 0.27 and a losing average.
3. **Any error rate is accepted.** A plan with a 50% false-pass rate was registered without complaint.
4. **Several candidates are not counted.** Nothing shares the 5% between plans.
5. **A loss beyond 4R breaks the record** instead of ending the test. The row is saved, and every later update then fails.
6. **Results are typed in,** with no check that they came from the frozen strategy, and a duplicate day is accepted.
7. **Some days are dropped after the fact.** A day with over 15 missing cash minutes, or later flagged by the vendor, is removed even if a trade had started. That was 13 of 2,567 days in 2013-2022, but such gaps can come from the wildest sessions.

Items 1 and 2 do not break the 5% limit, but they break the stated decision rule. Items 3 to 7 can break the limit. Section 3 closes all seven on paper; the code would need changes before any test.

## 5. New data without the holdout

- **Sealed:** 2023 to 18 December 2026. Nothing dated 19 to 22 December 2026 is used either, because no dataset covers it.
- **Usable:** 23 December 2026 on, already registered as `nq_forward`. Every request must name a start date on or after that day.
- **Source:** the same vendor, schema and contract rule as the research data: Databento `GLBX.MDP3`, `ohlcv-1m`, `NQ.FUT`. A purchase needs separate approval.
- **Timing:** the rule is frozen, so bars can be fetched in batches after the fact. Each file's hash is pushed before it is scored. The bars themselves are never published.
- **Loader:** today's loader refuses every date from 2023 on. A new one must accept only `nq_forward` dates and refuse the sealed years.

**Warm-up is about one month, not eight.** My earlier audit said the test needs 160 sessions. That is the paper runner's setting, chosen to cover every strategy in the library.

| Slot 1 input | Earlier sessions needed |
|---|--:|
| 20-day average | 20 |
| 14-day average true range | 15 |
| 26-bar average of 15-minute closes | 20 is ample; the starting value then has no measurable weight |
| Day's open, average price and prior close | 1 |

**Proposed:** 25 complete sessions from 23 December 2026 or later. They set the indicators and are never scored or summarised. A trade counts only if its day comes after both registration and warm-up. Other strategies must state their own longest lookback.

**One check before use, needing approval:** on 2013-2022 bars, confirm that a 25-session start gives the same signals as the full history. It compares signals only and reports no profit.

## 6. Who meets the other gates today

| Slot | Account | Evidence for the exact setting | Other gates failed | Missing | Meets them |
|--:|---|---|---|--:|---|
| 1 | Pro | Complete | Payout rate, account loss, payout at higher costs | 0 | No |
| 1 | Direct | Complete | None | 0 | **Yes, see below** |
| 2, exact 2R | Pro | Partial | Payout rate, account loss, payout at higher costs | 9 | No |
| 2, exact 2R | Direct | Partial | Account loss, 35.55% against 35% | 9 | No |
| 3 | Pro and Direct | Complete | SPA, result without best 5%, payout rate, account loss, payout at higher costs, low end of net range | 0 | No |
| 4 | Pro | Complete | Result without best 5%, payout rate, account loss, payout at higher costs | 0 | No |
| 4 | Direct | Complete | Result without best 5% | 0 | No |

- **Missing** excludes the deflated Sharpe, which is also missing for exact 2R.
- **Slot 2's walk-forward record** used a 1.5R target in 2017. It also fails SPA and account loss on Direct, but it is not evidence for exact 2R.
- **Slot 4's family walk-forward record** covers other settings and is not used.

**The one qualifier has a catch.** The current code leaves slot 1 on Direct out of the ranking as a near-duplicate of slot 2's family, and only ranked strategies can become champions. That is a rule about list space, not evidence. This proposal handles look-alikes at registration instead. If the owner counts the ranking rule as a mandatory gate, **nobody qualifies**.

**It also qualifies narrowly:** the low end of its simulated net is $26 an attempt.

## 7. What a pass would authorize

| Level | A prospective pass gives | Still needed |
|---|---|---|
| **Research eligibility** | Yes. The strategy may be called prospectively eligible on that account, under its label | Owner approval before it enters any champion list |
| **Paper-trading readiness** | No | A tested live feed and runner, MNQ bars, and at least 60 sessions and 20 trades with fills no worse than the adverse-cost assumption |
| **Live capital** | No | Paper-trading readiness, payout odds rechecked on the new trades, Lucid's rules confirmed in writing, a tested broker connection, a written loss limit, and separate written authorization |

A pass supports one statement: the frozen rule had a positive average trade over the period watched, after assumed adverse costs. It does not confirm payout odds, future returns or real fills.

Paper runs may be used at any time to test software. They never count as evidence here.

## 8. What to expect

Synthetic estimates for slot 1 at threshold 40 and a 400-trade limit, before the 12-month, half-average, severe-cost and end-of-test average conditions:

| True edge | Pass | Fail | Inconclusive |
|---|--:|--:|--:|
| As measured, at adverse costs | 60% | 4% | 36% |
| Three quarters | 31% | 10% | 59% |
| Half | 11% | 21% | 69% |
| None | 0.6% | 63% | 36% |

- **Time:** about 87 trades a year, so 14 months to the first check, about 2.6 years to a typical pass and 4.6 years to the limit.
- **The lower rows are more likely.** Slot 1 was picked as the best of many, and made only +0.025R a trade in 2013-2016 at baseline costs.
- **Threshold 20 instead of 40** would lift the top row to about 70%, but only if no second strategy is ever tested.

## 9. Decisions for the owner

1. **Adopt the rule** in section 1, and accept that it applies to every future strategy.
2. **Look-alikes:** handle them at registration, as proposed, or keep the ranking rule as a mandatory gate. The second choice leaves no candidate.
3. **Error budget:** halving shares starting at threshold 40, as proposed, or a route limited to one strategy ever at 20.

Then, each needing its own approval: code changes with tests, the warm-up check, a data source and its cost, and the registration itself.
