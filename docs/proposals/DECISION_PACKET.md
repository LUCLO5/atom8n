# Decision packet and roadmap

2026-12-22. Companion to the [validity assessment](VALIDITY_ASSESSMENT.md). **Every recommendation here is proposed. None is approved.** Decision A stands as already approved in principle, within its narrow scope.

## Recommendation in short

**No-go on the current end goal with the current candidates, if the 60% and 35% targets must be shown with 95% confidence.** The statistics can be repaired. The payout targets cannot be demonstrated in a practical time, even if the measured edge is entirely real.

**The first decision is E, a new one: what evidence the payout targets require.** Until it is made, spending on review, code or data is hard to justify.

## 1. Can the payout targets be demonstrated?

Arithmetic on saved results only ([EXP-300](../../research/results/EXP-300.json), [EXP-507](../../research/results/EXP-507.json), `research/vault/population.json`). It assumes the shape of daily results stays the same and only the average is uncertain. It reads between the saved edge levels in a straight line, takes 2% of accounts as still open at the end, and uses normal approximations. The payout rates are simulated and selection-affected.

**Slot 1 on LucidDirect, one MNQ**

| Average trade, baseline costs | Reaches a payout |
|---|--:|
| Half the measured edge, 0.13R | 30% |
| Three quarters, 0.19R | 49% |
| As measured, 0.26R | 66% |
| 1.25 times, 0.32R | 78% |

- Meeting **both** targets needs a true average near **0.25R**, about 95% of the measured edge. There is almost no slack.
- A five-year watch gives about 430 trades. A 95% lower limit would then sit about 0.13R below the observed average.

| Standard at five years | Average that must be observed | Chance if the measured edge is fully real |
|---|--:|--:|
| 95% confidence in both targets | 0.375R | **7%** |
| 90% confidence in both targets | 0.347R | 13% |
| Point estimate only | 0.25R | 56% |

- **Adding the sealed 2023-2026 data** would lift the 95% figure only to about 8%, because the measured edge sits just above the requirement.
- **For an 80% chance** at 95% confidence in five years, the true average would have to be about 0.44R, a Sharpe near 2.6. The best of 82 strategies on record reached 1.5, on data that flattered it.
- **A second method agrees.** Scaling slot 1's saved payout range, five years would need an observed payout rate of at least 84%. The chance is about 11% for the payout target alone.
- **Watching real accounts does not help.** A first payout takes a median of 295 trading days in simulation, so five years holds about four attempts in a row.

**The other slots**

| Slot, Direct | Simulated payout / loss | Chance of 95% confidence in five years, if measured results are real |
|---|---|--:|
| 2, walk-forward | 63% / 36% | Misses the loss target already |
| 3 | 56% / 41% | Misses both already |
| 4 | 73% / 25% | At most about 22%. Also the most selection-affected, and it fails two of the 16 historical gates |

On LucidPro, slot 1 would need about 0.32R, above its measured edge. Its chance is under 1%.

**A point-estimate standard is weak evidence.** At three quarters of the measured edge, where the true payout rate is 49%, slot 1 would still meet it about 25% of the time.

## 2. Decisions

### E. What evidence do the payout targets require? (new, decide first)

| | |
|---|---|
| **Decision** | Must the 60% and 35% targets be shown with stated confidence on unselected data, or by a point estimate? |
| **Recommended** | **Confidence: a one-sided 95% limit on each target, on new trades only.** "Independently defensible evidence" is hard to square with less |
| **Consequence** | No-go for all four slots as a route to the end goal |
| **Alternative 1: point estimate on new trades** | Feasible in about five years, but it would often approve a strategy that misses the target. That must be stated wherever it is used |
| **Alternative 2: a smaller goal** | Test only whether there is a positive average result. Useful as research. It would not support buying or trading an account |
| **Uncertain** | The normal approximation, and whether daily results keep their shape |
| **Smallest evidence to settle it** | A specialist's check of this arithmetic. No new data |
| **Would authorise** | Nothing beyond the standard itself |
| **Would not authorise** | Changing the 60% or 35% figures, or any test |

### B. May a pass stand in for the failed deflated Sharpe gate?

| | |
|---|---|
| **Recommended** | **Hold until E is decided and the proofs are independently reviewed.** Then approve narrowly: it may answer that one gate, with the old score still shown as failed |
| **Why** | The gate asks whether a historical result is luck from many tries. A registered test on new days answers that question directly. But the other 15 gates still rest on the selected history |
| **If approved now** | A rule would exist before its proof is checked |
| **If rejected** | A pass is recorded as information only |
| **Uncertain** | Whether the limit survives real recording (E1, E2) |
| **Smallest evidence** | Independent review, with repairs R1 and R2 accepted |
| **Would authorise** | Treating one gate as met by other evidence |
| **Would not authorise** | Eligibility, promotion, paper or live trading |

### C. May a strategy that passes enter a champion list?

| | |
|---|---|
| **Recommended** | **Reject for now.** Keep champions defined by the existing 16 gates. List prospective results separately |
| **Why** | A champion label would suggest payout readiness, which the test does not address. It would also need changes to two existing rules |
| **If approved** | New rule and code, plus an exception to the ranking |
| **If rejected** | Nothing is lost: the result is still published |
| **Uncertain** | Nothing that matters before a first pass |
| **Smallest evidence** | A pass, and a payout evaluation that meets E |
| **Would authorise** | An entry in a list |
| **Would not authorise** | Trading |

### Registration cap

| | |
|---|---|
| **Recommended** | **Approve three, with thresholds 40, 80 and 160,** if the route goes ahead |
| **Why** | The total stays at 4.375%, and a test ended by a data fault can be tried once more |
| **Alternative: one registration at 20** | Total 5%. In the earlier simplified simulation, the pass chance rose from 60% to about 70% if the edge is as measured. A single data fault would end the route |
| **Concern** | Loosening the threshold now, when only one strategy can qualify, would look tailored to it |
| **Uncertain** | How often tests would be terminated |
| **Smallest evidence** | None needed to choose. A rate of unresolved minutes would help |
| **Would authorise** | The budget rule only |
| **Would not authorise** | Any registration |

### Captured or reconstructed inputs

| | |
|---|---|
| **Recommended** | **Captured,** if the route goes ahead. Do not buy or build anything before E |
| **Why** | Entry decisions are fixed at the time, gaps before entry become safe skips, and it is a first step toward showing the rule can be run live |
| **Alternative: reconstructed** | Cheaper and simpler. Valid if early bars match what was sent by 9:30 CT. More tests would end early, and it says nothing about live use |
| **What neither fixes** | Gaps after entry, classification errors and real costs |
| **Uncertain** | Feed price, reliability, and the software needed |
| **Smallest evidence** | A quoted price and a short sample. Both need approval |
| **Would authorise** | The design choice |
| **Would not authorise** | A purchase, a connection or code |

### Repair R6 (small)

Under Draft 4, any correction that lowers a result voids the test, even by one tick. **Recommended:** enter the lower figure and carry on, and withdraw a pass only if it no longer holds. It is safe by Theorem 2 of the assessment. It changes a rule the owner asked for, so it needs approval.

## 3. Roadmap

Each stage starts only when the one before it is complete.

| # | Stage | Status | Needs | Stop if |
|--:|---|---|---|---|
| 0 | Payout evidence standard, E | **Decision ready** | Owner | The confidence standard is chosen: no-go for these slots |
| 1 | Statistical validity | **Author's work done, not reviewed** | | A proof fails and cannot be repaired |
| 2 | Independent review | **Brief ready, nobody contacted** | Owner's approval to share, and terms | The reviewer rejects Theorem 1 or 4 |
| 3 | Rules approved: B, C, cap, inputs, R1 to R6 | **Decisions ready** | Owner, after stage 2 | Any needed repair is rejected |
| 4 | Data source and execution feasibility | Not started | Approval for a quote and a sample | Gaps are too frequent, or (E1) and (E2) cannot be supported |
| 5 | Build and verify the scorer | Not started | Approval for code and synthetic simulation | Tests fail |
| 6 | Register and watch | Not started | Approval, with rules pushed first | Fail, termination or inconclusive |
| 7 | Payout and loss evaluation, on new trades only | No design. Its standard is E | Its own approval | Either target is missed under E |
| 8 | Go or no-go | Not started | All of the above, plus Lucid's written rules and real fill evidence | Anything above is missing |

**Time:** one month of warm-up, 14 months to a first check, about 2.6 years to a typical pass if the edge is as measured, and 4.7 years to the limit.

**Kept separate throughout:** a pass (stage 6), long-run profit (not tested anywhere), payout odds (stage 7) and readiness to trade (stage 8).

## 4. What would change the no-go

- A candidate with a much larger true edge, near 0.44R on slot 1's numbers. None is on record, and more searching on the old data is limited by the project's own rules.
- Account terms that need a smaller edge. This would be a new question with its own rules audit. It must not be a way to relax the target.
- A deliberate choice of alternative 1 or 2 under E, with its weakness stated.

Changing the 60% or 35% figures to fit the strategy is not on this list.
