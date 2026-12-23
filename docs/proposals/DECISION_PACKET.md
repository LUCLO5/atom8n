# Decision packet and roadmap

2026-12-22, second version. Companion to the [validity assessment](VALIDITY_ASSESSMENT.md). The first version is at commit `6e09b62`; what changed is listed at the end.

**Approved in principle by the owner:** decision A, and decision E with the clarification in section 1. **Everything else here is proposed.** B, C, the registration cap and the choice of inputs are pending.

## Recommendation in short

- **Provisional no-go** on funding or building any of the four existing strategies under standard E. The owner has accepted this.
- **The target is not impossible.** It is unlikely to be *shown* for these four within a practical time. A strategy with a true Sharpe near 2.2 to 2.6 could show it in five years.
- **A better test helps little.** A better candidate, or a smaller dollar risk per trade, helps a lot.
- **The paper screen found no qualifying idea** (section 5). Recommended next action: stop, and reopen only on the conditions in section 4.

## 1. Decision E: the joint claim

**The claim:** for one named strategy, account type and size, under account rules frozen at registration, the chance of a payout is at least 60% **and** the chance of losing the account first is at most 35%.

"95% confidence" here means the procedure would declare this wrongly at most 5% of the time. It is not a 95% probability that the claim is true.

### Two separate tests are enough for the decision

**Rule:** declare only if the payout test **and** the loss test each reject at level `a`.

**Proved** (an intersection-union test, [Berger 1982](https://doi.org/10.2307/1267823), [free report version](https://apps.dtic.mil/sti/pdfs/ADA091607.pdf)). If the claim is false, at least one part is false. Say the payout part. Declaring needs the payout test to reject, which happens with chance at most `a`. The same holds for the loss part. So the chance of a wrong declaration is at most `a`, **not** `2a`, whatever the dependence between the two outcomes. ∎

**This does not make both reported limits right 95% of the time.** Two separate 95% limits can miss one or the other up to 10% of the time. To publish both numbers as a joint 95% statement, compute each at 97.5%.

| Issue | Effect | Proposed treatment |
|---|---|---|
| **Dependence** | Harmless to the error rate. Payout, loss and still-open shares add to 100%, so the two results move together, and the harder target decides the odds | None needed. Report the open share too |
| **Repeated looks** | An ordinary 95% limit checked 3, 5 or 10 times is wrong up to 10%, 13% or 17% of the time | Three planned looks with stricter early limits (O'Brien-Fleming), or a test valid at all times |
| **Several registrations** | Errors add up | Each registration gets its own share, for **both** tests. With the pending cap: 2.5%, 1.25%, 0.625% |
| **Two account types** | Different claims, so Draft 4's shared registration **does not carry over**. It holds only for the average trade | Name one account type, or split the share |
| **Several sizes or settings** | Same | Name one |
| **An earlier test for a positive average** | No extra cost, if the payout claim is tested only after the average passes at the same share | Test in that order |

If the 95% is to hold across the whole route, the first registration must work at 97.5%.

### Two ways to run each test

| | Direct attempts | Simulated from new daily results |
|---|---|---|
| **Data** | Whole account attempts, one after another, never overlapping | New daily results, resampled in blocks through the frozen account rules |
| **Validity** | Exact if each attempt's chance of success, given the past, is on the wrong side of the target. No model of daily results | Approximate. Needs stable daily results, a correct account model, and a check of its true error rate |
| **Repeated looks** | Safe with a running score: multiply by `q/0.6` for a payout and `(1-q)/0.4` otherwise, with `q` fixed above 0.6. The loss test works the same way | Planned looks only |
| **Smallest sample at 95%** | **7 attempts, all paid.** At 97.5%, 9 of 9 | About three to five years |
| **Weakness** | Very slow unless payouts come quickly | Rests on assumptions |

### Proposed final wording of E

> A strategy meets the payout goal only if, on trades dated after its registration, tests of "payout chance below 60%" and "loss chance above 35%" both reject, each at that registration's share of a route-wide 5% error budget. The strategy, account type, size, account rules, time limit, looks and test are fixed at registration. Accounts still open count as neither paid nor lost, and their share is reported. No earlier data counts.

**Still open in E**

1. **The time limit.** Today's simulator stops at 750 trading days. Lucid sets no limit. This choice changes both chances and must be fixed first.
2. **The true error rate of the simulated method.** Checking it needs a simulation on synthetic results, not approved.
3. **Independent review.** None yet.

## 2. Audit of the payout figures

Closed-form and exact arithmetic on saved results. Slot 1, LucidDirect, one MNQ, five years, about 430 trades.

| Figure | First version | Audited | Verdict |
|---|--:|--:|---|
| 95% standard, one look | 7% | **7.0%** (6 to 8%) | Holds, but it is a best case |
| 90% standard, one look | 13% | **13.3%** (12 to 15%) | Same |
| Point estimate only | 56% | **57%** (54 to 60%) | Same |
| True average for an 80% chance | 0.44R | **0.44R** (0.43 to 0.45R) | Holds. Sharpe about 2.6 |
| Average needed to meet both targets | 0.2475R | **0.246R** | **Corrected.** The saved levels scale the edge before costs, and the first version treated them as after costs |
| Point estimate met at three quarters of the edge | 25% | **23%** | Corrected for the same reason |

Ranges allow for 93% to 97.5% of the edge being needed, which covers the open share and simulation error.

**Why 7% is a best case**

| Change | Chance at five years |
|---|--:|
| As reported: one look, 5% error, baseline costs | 7% |
| First registration's share of 2.5% | 4% |
| Three planned looks | Almost no loss |
| Draft 4's always-valid score at threshold 20 | About 1% |
| If adverse costs are the true costs | 3% |
| If severe costs are the true costs | 1% |

- It takes the measured edge as fully real, though slot 1 was picked as the best of many. Any shortfall lowers it.
- It treats only the average as uncertain. The spread, shape and dependence of results are uncertain too.
- **It is already a joint figure.** The loss target is the harder one and decides the result.
- **It assumes today's dollar risk.** One R was about $250 for one MNQ at a 28,000 index. By the saved figures for one, two and three contracts, 10% more dollars at risk would raise the needed edge to about the whole measured edge.
- **A check on independent lines:** scaling the saved payout range gives about 8%. Seven direct attempts, all needed, give 5.7%.

## 3. Weak test or weak economics?

| Question | What the evidence says |
|---|---|
| Does slot 1 meet the targets? | **Not established either way.** The simulated payout chance is 66%, with a range of 44% to 89%, on data that flattered it |
| Has any slot been shown to miss them? | **No.** Slots 2 and 3 miss on their best estimates, which is not proof |
| Could slot 1 be shown to meet them in five years? | **Unlikely:** 7% at best. This is low power, a property of the test and the small margin |
| Is slot 1 unprofitable? | **Not shown.** Simulated net is $1,492 an attempt, range $26 to $2,958; about $143 at half the edge; a loss of about $398 with none |
| Is proving it worth the cost? | **Probably not:** years of data and work for a small chance of an answer. That is a judgement about value, not a mathematical limit |
| Is the target impossible? | **No.** It needs a larger true edge or a smaller dollar risk |

**No-go means "do not fund", not "proved to fail".**

## 4. Would a different design help?

Chance for slot 1 if the measured edge is real, and the true yearly Sharpe needed for an 80% chance, at 95% confidence in one look.

| Design | Slot 1 at five years | Sharpe needed |
|---|--:|--:|
| One look, simulated method | 7% | 2.6 |
| Three planned looks | 7% | 2.6. Saves time if the edge is strong |
| Ten years | 8% | 2.2 |
| Twenty years | 10% | 2.0 |
| Direct attempts, 7 of 7 | 6%, and about eight years at the median pace | Depends on speed |
| **Half the dollar risk per trade, same edge** | **About 27%** | **About 2.2** |
| Half the dollar risk, ten years | About 43% | About 1.8 |

- **Changing the test does not fix it.** Slot 1 sits only 5% above what it needs, so more data barely helps.
- **Dollar risk matters most.** With less at risk against the same $2,000 limit, a smaller edge meets the same targets. The half-risk rows extend a straight line beyond the saved sizes of one to three contracts, so they are rough. Smaller risk also takes longer to reach a payout.
- **It is not available for these four.** One MNQ is the smallest NQ size. A tighter stop or another market is a different strategy and needs its own evidence.
- **Independent strategies add up slowly.** Three unrelated strategies with a true Sharpe of 1.5 each would give about 2.6 together.
- **Fast payouts make the direct test practical.** With 20 attempts it needs at least 17 paid and at most 3 lost. A strategy that truly pays 90% and loses 9% would pass 87% of the time. In five years that means a payout about every 60 sessions.

**Conclusion:** no defensible design gives any of the four a practical chance. The provisional no-go stands.

### When to reconsider

Any one of these, without changing the 60%, 35% or 95%:

1. A candidate with independent reason to expect a true Sharpe of about 2.6 at today's dollar risk, or 2.2 at half of it.
2. A listed contract that lets a tested idea run at half the dollar risk or less.
3. Account rules that need a smaller edge for the same targets, checked by a new rules audit.
4. New evidence that a strategy pays out within about 60 sessions, which would allow direct testing.

## 5. Proposed next phase: a requirements-first search

**Stage 1 was approved and is done: all eight ideas were rejected, so the search stops** ([paper screen](PAPER_SCREEN.md)). Stages 2 to 5 were never approved. The aim was to find a materially different candidate, or stop cheaply. Each stage needs its own approval, and passing one does not authorise the next.

| Stage | What happens | Limit | Continue only if |
|---|---|---|---|
| **1. Paper screen** | Write up ideas from public research and account rules. No data, no code, no spending | At most 8 ideas | At least one meets every line below |
| **2. Requirement map** | Run synthetic results through the existing account simulator, to find the edge needed at each dollar risk and speed. No market data | One preregistered run | The idea's expected edge clears its requirement with room |
| **3. Discovery** | Test on market data this project has never used | **24 settings, at most 4 per idea** | See the hurdle below |
| **4. Locked check** | One test on a reserved later period | At most 2 candidates, once | Its Sharpe meets the requirement |
| **5. Prospective test** | Standard E, on new trades only | Within the registration cap, still pending | Both tests reject |

**An idea passes the paper screen only if all of these hold**

- A stated reason why someone would keep paying for it, not just a pattern.
- Evidence from someone else, after costs, that a Sharpe of about 2.2 or more is plausible. Most well-known futures strategies fall well short of this, so an early stop is likely.
- Risk per trade near $125 or less, or a stronger edge to match.
- Enough independent trades to reach a payout in about 60 sessions, or a stated reason to wait longer.
- Allowed by the account rules, including the daily close and the 20% best-day rule.
- Different from the four: another market or another source of profit, not another NQ morning trend rule.

**Discovery hurdle.** With 24 settings over 8 years, the best of them would show a Sharpe near 0.7 by luck alone. A candidate must beat its requirement by 1.0 to allow for all 24. That means an observed Sharpe of about 2.1 at half the dollar risk, or 2.5 at today's, after adverse costs.

**Stop the whole search if**

- no idea passes the paper screen
- none of the first 12 settings stays above zero after allowing for all 24
- 24 settings are used
- both locked checks fail

No stage may be extended or repeated on the same data. Every setting is added to the trial count of 440, and every failure is published. A result in stages 1 to 4 is a filter, never evidence for E.

### Estimated resources

| Item | Estimate |
|---|---|
| Stage 1 | About 10 minutes of the assistant's working time, one decision from the owner, $0 |
| Stage 2 | Similar, plus approval for one simulation. $0 |
| Stage 3 | Unknown data price. A written quote is needed before approval |
| Stage 4 | Included, if the reserved period is bought with stage 3 |
| Independent review, before stage 5 | Fee unknown |
| Stage 5 | Three to five years of new data, price unknown |

## 6. The other decisions

### B. May a pass stand in for the failed deflated Sharpe gate?

| | |
|---|---|
| **Recommended** | **Hold.** With no candidate to test, it has no effect now. After independent review, approve narrowly: it may answer that one gate, with the old score still shown as failed |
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
| **Recommended** | **Hold with the route paused.** If it goes ahead, three, with shares of 2.5%, 1.25% and 0.625%, applied to the joint claim too |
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
| **Recommended** | **Captured,** if the route goes ahead. Do not buy or build anything while the route is paused |
| **Why** | Entry decisions are fixed at the time, gaps before entry become safe skips, and it is a first step toward showing the rule can be run live |
| **Alternative: reconstructed** | Cheaper and simpler. Valid if early bars match what was sent by 9:30 CT. More tests would end early, and it says nothing about live use |
| **What neither fixes** | Gaps after entry, classification errors and real costs |
| **Uncertain** | Feed price, reliability, and the software needed |
| **Smallest evidence** | A quoted price and a short sample. Both need approval |
| **Would authorise** | The design choice |
| **Would not authorise** | A purchase, a connection or code |

### Repair R6 (small)

Under Draft 4, any correction that lowers a result voids the test, even by one tick. **Recommended:** enter the lower figure and carry on, and withdraw a pass only if it no longer holds. It is safe by Theorem 2 of the assessment. It changes a rule the owner asked for, so it needs approval.

## 7. Roadmap

Each stage starts only when the one before it is complete.

| # | Stage | Status |
|--:|---|---|
| 0 | Payout standard, E | **Approved in principle.** Final wording proposed in section 1 |
| 1 | Search for a different candidate, section 5 | **Stopped at the paper screen: no-go.** Everything below is on hold |
| 2 | Independent review of the statistics, including E | Brief drafted, nobody contacted. On hold |
| 3 | Rules approved: B, C, cap, inputs, repairs R1 to R6 | Pending |
| 4 | Data source and execution feasibility | Not started, needs approval |
| 5 | Build and check the scorer | Not started, needs approval |
| 6 | Register and watch | Not started, needs approval |
| 7 | Joint payout and loss decision under E | Procedure proposed in section 1 |
| 8 | Final go or no-go, with Lucid's written rules and real fill evidence | Not started |

**Kept separate throughout:** a positive average trade, long-run profit, payout odds and readiness to trade. A pass on the first is not progress on the others.

## 8. Changes from the first version

| First version | Now |
|---|---|
| Needed 0.2475R, from scaling the edge after costs | 0.246R, scaling it before costs. The headline chances barely move |
| Chances given without saying they were best cases | Labelled, with the effect of costs, error shares and repeated looks |
| "The payout targets cannot be demonstrated in a practical time" | Unlikely to be shown for these four. Not impossible |
| E as two separate 95% limits | One joint decision rule with a proof, and 97.5% limits if both numbers are published |
| One registration could serve both account types | Only for the average trade, not for payouts |
| LucidPro slot 1 needs about 0.32R | About 0.33R. Its chance is still under 1% |

No saved result, verdict, criterion, trial count or snapshot changed.
