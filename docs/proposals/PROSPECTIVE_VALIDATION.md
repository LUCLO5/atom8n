# Proposal: a prospective validation route

**DRAFT 2, 2026-12-22. Not adopted, not registered, not implemented.** It replaces the draft at commit `56acfca`, after its [audit](PROSPECTIVE_VALIDATION_AUDIT.md). Corrected the same day after a [mathematical review](PROSPECTIVE_VALIDATION_MATH_REVIEW.md), which also lists rule changes not made here. The guarantee in section 2 needs three of them. It changes no code, criterion, score, verdict, snapshot, ranking or trial count. Every "must" below applies only if the owner adopts it. Decision A is **approved in principle, with a narrow scope**. Decisions B, C and the three-registration cap are **pending** (section 9).

## 1. What this route would test

One question: **over the period watched, did a frozen strategy's trades have a positive expected result, after assumed adverse costs?**

A pass would earn the label **"average trade confirmed, period watched"**. It would not mean eligible for payouts, ready for paper trading or ready for real money. Those need separate evidence (section 7).

**Old records stay as they are.** The failed deflated Sharpe, its score and the "not eligible" verdict would stay on display beside any new status.

### Who could register

1. The strategy is a protected snapshot, with code, setting and costs fixed.
2. Every historical gate except the deflated Sharpe is passed for that exact setting on that account. A missing gate counts as not passed. Walk-forward results count only if every year used the frozen setting.
3. Those results were on file before registration.
4. It meets the ranking minimums in `configs/vault.yaml`: trades, effective trades, Sharpe, net, net at adverse costs, account loss and drawdown.
5. The registration was pushed to GitHub before the first scored day.

Whether a strategy that the ranking leaves out as a near-duplicate may register is **decision A**, approved in principle on 2026-12-22 for registration only. Today only slot 1 on LucidDirect meets items 1 to 4, and it is left out that way. It is not registered.

## 2. The null hypothesis and the guarantee

### Terms

- `r_i`: result of scored day `i`, in units of planned risk (R), at adverse costs. A scored day is one with at least one trade; its trades are added together.
- `m_i`: the expected value of `r_i`, given everything known at the first entry decision of day `i`: all market data to that moment, earlier results and project records. It is assumed to be finite.
- `A_n`: the average of `m_1` to `m_n`.
- `E_n`: the score. For each stake `s` in 0.02, 0.04, 0.08, 0.12, 0.16 and 0.20, multiply `(1 + s r_i)` over all scored days, then average the six products. It starts at 1.
- `T`: the threshold.

### Null and alternative

- **Null (conditional no edge):** every `m_i` is zero or less.
- **Alternative:** at least some `m_i` are positive. The test has power only when they are positive on average.

### Guarantee

Under the assumptions below, **the chance that the score ever reaches T is at most 1/T if the null is true.**

A stronger statement also holds, whatever the pattern of `m_i`: the chance that the score ever reaches T **at a moment when `A_n` is zero or less** is at most 1/T.

### Proof

1. For each stake, let `M_n` be the product of `(1 + s r_i) / (1 + s m_i)`. With results of -4R or better and stakes of 0.20 or less, every factor is positive.
2. Given the past, each factor averages exactly 1. So `M_n` is a nonnegative martingale that starts at 1.
3. Because `1 + x` never exceeds `e^x`, the product of `(1 + s m_i)` is at most `exp(s n A_n)`. That is 1 or less whenever `A_n` is zero or less.
4. So at any such moment, `E_n` is no larger than the average of the six martingales, which is itself a nonnegative martingale starting at 1.
5. Ville's inequality says such a martingale ever reaches T with probability at most 1/T. Under the null, `A_n` is always zero or less, so the first statement follows too.

The proof above is what supports the guarantee. Listing every outcome of a few short examples, 8 to 12 trades, agreed with it. That is an illustration, not evidence for the general result.

### Assumptions

| Assumption | If it fails |
|---|---|
| Each trade-or-skip decision uses only earlier information | The guarantee is lost |
| Results are scored in order, each closed before the next is decided | The guarantee is lost |
| No recorded result is better than the true result at adverse costs | A pass may describe the records, not the trades |
| Results are -4R or better, or the test ends (section 5) | A correction applies. Its size is not known |
| Strategy, stakes, costs and threshold were fixed before the first scored day | The guarantee is lost |

Independent trades are **not** required. Neither is a steady number of trades: days without a trade leave the score unchanged. Checking often, or stopping early, cannot raise the limit.

### Why this does not show a lasting edge

A **long-run null** says the unconditional average is zero, but allows long good and bad spells. The guarantee does not cover it.

- **Two trades:** if each averages zero but they move together, the expected product is `1 + s^2 x their covariance`. That is above 1. Step 2 still holds, but step 3 does not apply: after a good first trade, `A_n` can be above zero.
- **A hidden spell:** suppose a strategy earns +0.26R a trade for the whole test half the time, and -0.26R otherwise. Its long-run average is zero. At a stake of 0.10, the expected product after 400 trades is about 14,000, not 1. As the test gets longer, the chance that its score reaches the threshold approaches at least one half, if the score tends to grow in the good spell. The 15R stop and the 400-day limit lower the chance of passing by an amount not worked out.

In the good spell the pass is correct for the period watched: trades did have a positive expected result. **It says nothing about the next period.** No fixed-length test can rule this out without assuming how long spells last, and this draft makes no such claim.

A pass is also not the probability that an edge is real. It only limits how often a no-edge strategy passes.

## 3. Error budget

**At most three registrations, ever, across the whole route.** The cap is pending.

| Registration | Threshold | Share of error | Total used |
|--:|--:|--:|--:|
| 1 | 40 | 2.5% | 2.5% |
| 2 | 80 | 1.25% | 3.75% |
| 3 | 160 | 0.625% | **4.375%** |

**Bound:** the chance of one or more false passes is at most the sum of the shares, 4.375%. Each limit holds given everything known at registration, and shares depend only on position. So the sum holds even if strategies are related, overlap in time or were chosen after earlier results. The remaining 0.625% is never used.

| Event | Shares used |
|---|---|
| One strategy on both accounts, with identical scored trades | 1 |
| Accounts with different scored trades, for example a different size | 1 each |
| A related or look-alike strategy | 1 of its own |
| Restart after void | 1 more. The score starts again at 1, on new days only |
| Retest after inconclusive | 1 more, on the same terms |
| Changed, renamed or lapsed strategy | 1 more |
| Cancelled after registration, even before the first scored day | 1. No refund |
| Pass, fail, inconclusive or void | The share stays used |

- **One further attempt per strategy at most,** whether the first ended void or inconclusive. None after a fail.
- **No reset.** Not after a loss, a fail, a new version of this document, a new name for the route or a new owner decision.
- **Raising the cap later** would be a new decision. It must be published with the new total, which stays within 5% only if later thresholds are 320, 640 and so on.
- **Position** comes from the log, in the order registrations were pushed. Nobody types a threshold.

**Not covered:** EXP-401, the sealed holdout, one-shot tests registered elsewhere, and plans opened directly in `vault/forward.py`. If any is later called validation, the project-wide limit is the sum.

## 4. Outcomes and the order of checks

### Four final outcomes

| Outcome | Condition, at adverse costs |
|---|---|
| **Pass** | At a check, all of these: score at or above the threshold that day; at least 100 scored days over at least 12 months; average at or above the frozen floor; average at severe costs above zero; no more than 5% of scheduled days unusable |
| **Fail** | A scored day worse than -4R; or total at or below -15R; or an average of zero or less at the end |
| **Inconclusive** | The end is reached without a pass or a fail |
| **Void** | The strategy, scorer or protocol changed, sealed data was opened, or the record is broken |

- **Checks:** at 100, 125, 150 and so on to 400 scored days. A score that reaches the threshold between checks does not count unless it is still there at the check.
- **The end:** 400 scored days, or the last scheduled day of the fifth year, whichever comes first. There is no extra pass check at year five.
- **Average floor:** half the frozen historical average at adverse costs, written as a number in the registration. For slot 1 that is 0.114R. It limits the observed average only. A pass gives no error limit for the claim that the expected average is that high.
- **A fail is a stopping decision,** not proof that there is no edge.

### Order for each scheduled day

The first line that applies decides the outcome.

1. **Refuse bad input:** sealed or unregistered date, wrong hash, duplicate or out-of-order day. The day is not recorded until corrected.
2. **Record the day.** No signal or an unusable day: go to step 6.
3. **Day worse than -4R:** fail.
4. **Total at or below -15R:** fail.
5. **Check day:** pass if every condition holds.
6. **End reached:** fail if the average is zero or less, otherwise inconclusive.

### When conditions coincide

| Together | Result |
|---|---|
| Pass and a day worse than -4R | **Fail** |
| Pass and a total of -15R | **Fail** by the order above. It cannot happen: a score of 40 needs a total of at least +18.4R. If it is ever computed, the scorer is broken and must stop |
| Pass and the end | **Pass**, if day 400 is a check day and every condition holds |
| Pass and over 5% unusable days | **No pass.** Continue, or inconclusive at the end |
| Void and a fail already reached by the recorded days | **Fail.** A void cannot rescue a losing test |
| Void and no outcome yet | **Void.** The score and total at that point are published |

### Irreversible

- An outcome is written once. After it, the scorer accepts no more days for that registration.
- Rows are never edited or removed. A correction is a new row that explains the error and leaves the score alone.
- If a pass is later found to rest on a broken rule, a **withdrawn** row is added. The original stays, the share stays used, and it counts as void.

**The current code does not do this.** A stopped test can turn into a pass, a pass can appear after 400 trades, any error rate is accepted, results are typed in, and a loss beyond 4R breaks the file. None of it may be used as it stands.

## 5. Data

### Source and warm-up

- **Usable:** bars from 23 December 2026 on. The sealed holdout ends on 18 December 2026. No dataset covers 19 to 22 December, so those days are not used.
- **Same format as the research data:** Databento `GLBX.MDP3`, `ohlcv-1m`, `NQ.FUT`. Any purchase needs separate approval.
- **Warm-up:** 25 complete sessions that set the indicators. They are never scored or summarised. Slot 1 looks back 20 sessions at most. Any other strategy must state its own longest lookback.
- **Batches are allowed,** because the rule is already frozen. Each bar file's hash is pushed before that file is scored.
- **Prices:** as they were on the day, not rescaled.

### Missing data

| Situation | Treatment |
|---|---|
| Holiday or early close on the published calendar | Not a scheduled day |
| An input missing at 9:30 CT | No trade. Recorded as unusable |
| Bars missing after entry | Refill once from the same vendor within 30 days. Still unresolved: **score -4R** |
| Day later marked poor by the vendor | Scored as normal |
| Vendor revises a day already scored | The first complete file stands. The difference is recorded |

**Why -4R:** the recorded result is then never better than the true one, unless the true loss was even larger. A normal full stop would not guarantee that.

**Why gaps cannot remove a trade:** today's data filter drops a day with more than 15 missing cash minutes, or one the vendor flags later, even if a trade had started. That uses information from after the decision and breaks the first assumption.

### Losses beyond 4R

- **A day worse than -4R ends the test as a fail.** The true figure is recorded. Exactly -4R does not end it.
- **Effect on the guarantee:** losses between -4R and -5R need no correction. For losses beyond 5R, let `D` be a fixed cap on the running sum, over scored days, of the expected loss beyond 5R given what was known at that day's first entry decision. The limit is then multiplied by at most `exp(0.2 x D)`. If the sum could exceed `D`, the chance of that must be added. If `D` were 0.5R, 2.5% would become about 2.8%. This replaces the figure in the audit.
- **`D` cannot be measured from this data.** The worst day in 2017-2022 was -1.1R, which says little about rare gaps.

## 6. The record

Each scheduled day gets one row, traded or not. It holds position, date, status, bar-file hash, strategy hash, scorer hash, side, entry, stop, exit, gross result, costs, result at adverse and severe costs, running total, score, outcome and the previous row's hash.

### Detecting a shortened log

A hash chain catches edits and gaps, but not rows cut from the end. Today `vault verify` also compares the log with the last commit. A log that was shortened **and then committed** would still pass.

| Check | What it catches |
|---|---|
| **Closing record** per batch: last position, row count and closing hash, in a separate file pushed to GitHub | A shortened log, against the last push |
| **Each batch opens with** the previous closing hash | A cut between batches |
| **Calendar check:** one row for every scheduled day since registration | Missing days at any point, including the end |
| **Bar-file list:** every pushed file must be scored | A batch dropped because of its result |
| **Comparison with GitHub,** not only the local copy | A cut hidden by a local commit |

**Overdue batches:** if the newest row is more than 100 days old, the registration is shown as overdue. If it is more than 180 days old, the test is void.

### Assumptions that cannot be enforced

| Assumption | Why not |
|---|---|
| Nobody rewrites the log, the closing records and GitHub history together | The owner controls all three. Only an outside timestamp would expose it |
| No parallel tests are run in private and only the best registered or published | Nothing can detect them |
| Sealed data was never opened elsewhere | The project's loader can refuse it. Another program could read it |
| Vendor gaps before 9:30 CT do not depend on what happened later that day | The files arrive afterwards |
| Real MNQ costs average no more than the assumed adverse costs | There is no MNQ data |
| A trade with lost data did not lose more than 4R | The data is lost |
| `D` is small | Rare losses cannot be measured in advance |
| The edge continues after the test | See section 2 |

## 7. Average trade is not payout eligibility

| Evidence | What a pass shows | What it does not show |
|---|---|---|
| **Average trade** | Positive expected R over the period watched, at assumed adverse costs | Size of the edge. An observed average at a pass is flattered by stopping on good results |
| **Dollars** | Nothing directly. R counts every trade equally, dollars do not | Whether one MNQ made money |
| **Payout odds** | Nothing. The payout gates still rest on 2017-2022, the history that made the strategy look good | Whether 60% of accounts would reach a payout |
| **Account loss** | Nothing | Whether losses before a payout stay at or below 35% |

**Why it matters:** at half its measured edge, slot 1 on Direct reaches a payout in 30% of simulated accounts. The gate needs 60%.

### New evidence needed for each

| Question | Evidence | Status |
|---|---|---|
| **Payout odds** | One preregistered payout simulation on the new trades alone, at a fixed date, with ranges that reflect how few trades there are. Old and new trades must not be pooled, because the old ones were selected | No design yet |
| **Account loss** | The same simulation, plus the price path inside each trade, and Lucid's written answer on whether open losses count | Rule open in `docs/RULES_AUDIT.md` |
| **Costs** | MNQ bars, plus quotes or real paper fills at 9:30 CT and at stops, compared with the adverse assumption | No MNQ data |
| **Dollars** | Net dollars at one MNQ, reported beside R from the same trades | Possible from the record |
| **Account rules** | Lucid's written confirmation of payout caps, minimum days and the 20% rule | Open |

**A limit to expect:** 516 trades over six years still leave slot 1's Direct payout rate between 44% and 89%. A test of 100 to 400 trades would leave a wider range. It may be unable to confirm 60% at all. How many trades would be enough has not been worked out.

### Four separate labels

| Label | Needs | A pass here gives it? |
|---|---|---|
| **Average trade confirmed, period watched** | This route | Yes |
| **Payout-eligible on an account** | The payout, loss and cost evidence above, under its own approved design | No |
| **Ready for paper trading** | A tested live feed and runner, and fills no worse than assumed | No |
| **Ready for real money** | All of the above, account rules in writing, a tested broker connection, a loss limit and separate written approval | No |

## 8. Pass probabilities: simplified protocol only

These come from the earlier synthetic run at threshold 40. **They are not estimates for the protocol in this document.** Nothing was rerun.

| True average | Pass | Fail | Inconclusive |
|---|--:|--:|--:|
| 0.229R, slot 1 as measured at adverse costs | 60% | 4% | 36% |
| 0.172R, three quarters | 31% | 10% | 59% |
| 0.114R, half | 11% | 21% | 69% |
| Zero | 0.6% | 63% | 36% |

**Included:** threshold 40, checks at 100 to 400 trades, the 15R stop, independent trades with a constant average, and a spread and win rate matched to slot 1.

**Omitted, effect known from arithmetic**

| Condition | Effect for slot 1 |
|---|---|
| 12-month minimum | Lowers passes slightly. No year on record had more than 98 trades |
| Five-year limit | Lowers passes slightly. About a 3% chance of fewer than 400 trades, by a normal approximation |
| Average above zero at severe costs | No effect, if the cost gap stays near its historical 0.043R. A pass needs at least 0.046R a trade |
| Average floor of 0.114R | Probably none. By approximation, a pass at 400 trades needs about 0.22R |
| Average of zero or less at the end | Moves inconclusive to fail: under 0.1 points as measured, about 1 point at half, 3.5 points at zero |

**Omitted, direction known but size not estimated**

| Condition | Direction |
|---|---|
| Days worse than -4R | Fewer passes, more fails |
| Lost data scored at -4R | Fewer passes |
| Over 5% unusable days | Fewer passes |
| Void and withdrawn tests | Fewer passes |
| Thresholds 80 and 160 | Fewer passes than at 40 |

**Omitted, not estimated at all**

- An edge that comes and goes, or a spread that changes over time.
- Real costs different from the assumed ones.
- Prices not rescaled to 28,000, while the historical figures were.
- The combined chance of passing across a first test and a retest.
- How much a pass overstates the true average.
- Any strategy other than slot 1.

**Earlier false-pass figures** (28.5% for an edge that comes and goes, 10.4% for costs understated by 0.07R) were run at threshold 20, without the full protocol. In the same setups they are upper limits at 40, not estimates.

**Time:** about 86 trades a year, so 14 months to the first check and 4.7 years to 400 trades.

## 9. Decisions

### The ranking rule today

This is an existing rule and this document does not change it.

- `vault.rank.rank` leaves out a strategy whose daily results correlate at 0.80 or more with a **higher-scoring** one. The limit is `eligibility.duplicate_correlation` in `configs/vault.yaml`.
- `vault.round.run` considers only ranked strategies for champion status.
- It is **not** one of the 16 gates, and `champions.freeze` does not check it. It still blocks automatic promotion.
- On LucidDirect it leaves out slot 1, because slot 2's walk-forward record scores higher. Slot 2's record fails three gates; slot 1 fails one.

### What decision A would change

**The existing precondition is that only ranked strategies are considered.** Decision A, approved in principle on 2026-12-22, makes one exception: being left out of the ranking **only** as a near-duplicate does not prevent registration on this route, if every other registration requirement is met. It is not approval to register, build, run, buy data or promote anything.

- **Unchanged under A:** the 0.80 limit, the scores, the ranking, the leaderboard, the seven ranking minimums and champion selection, all historical gate results and the trial count.
- **No code enforces this for registration today,** because the route does not exist. A settles only how the existing precondition applies to it.
- **A does not allow promotion.** That is decision C.

### Proposed registration policy, separate from the ranking

It would apply equally to every strategy. Apart from decision A, it is not yet approved.

1. Only a strategy that meets every item in section 1 may register. One that does not cannot block another.
2. Look-alikes are strategies whose saved daily results, for the exact settings over the same dates, correlate at 0.80 or more. If the figure is not on record, it must be computed with approval first.
3. One look-alike at a time. If several qualify, the owner names one in writing before any forward bar is seen.
4. A fail closes the route to its look-alikes too.

### Decision table

| Decision | Existing rule affected | If approved | If rejected | Status |
|---|---|---|---|---|
| **A.** A strategy left out only as a near-duplicate may register | Only ranked strategies are considered (`vault.round.run`, `configs/vault.yaml`) | Slot 1 on Direct could register, once every condition below is met | No strategy could register today | **Approved in principle**, 2026-12-22, registration exception only |
| **B.** A pass may stand in for the deflated Sharpe gate | Every gate must pass (`vault.lab.gates`, `champions.freeze`) | That one gate could be met by a pass, shown as such. Payout eligibility would still need section 7 | A pass is recorded as information only | **Pending** |
| **C.** A strategy that passes may enter a champion list | Champions must be ranked and pass all 16 gates | A new rule and code would be needed. Slot 1 on Direct would also need B, and an exception to the ranking rule | No champion comes from this route | **Pending** |
| **Cap.** Three registrations, ever | None. New rule | Total false-pass limit 4.375% | Needs another allocation before any registration | **Pending** |

The decisions are separate. Approving one does not imply another.

### Conditions before any registration

| # | Condition | Status |
|--:|---|---|
| 1 | Owner accepts the narrow claim in section 2 and the label in section 7 | **Pending** |
| 2 | A, B, C and the cap decided in writing | **A approved in principle. B, C and the cap pending** |
| 3 | Scorer built to sections 3 to 6, with the audit's tests passing | **Not started, needs approval** |
| 4 | Full-protocol simulation of false passes and pass odds, on synthetic numbers | **Not started, needs approval** |
| 5 | Warm-up check: 25 sessions give the same signals as full history on 2013-2022 bars | **Not started, needs approval** |
| 6 | Data source, price and a sample proving the format matches | **Not started, needs approval** |
| 7 | Look-alike correlations on record for the exact settings | **Incomplete** |
| 8 | Registration text approved, then pushed before the first scored day | **Not started, needs approval** |

**Stopping is a valid choice at every line.**
