# Proposal: a prospective validation route

**DRAFT 4, 2026-12-22. Not adopted, not registered, not implemented.** It changes no code, criterion, score, verdict, snapshot, ranking or trial count. Every "must" below applies only if the owner adopts it.

- **Decision A:** approved in principle, for a narrow registration exception only.
- **Decisions B, C and the three-registration cap:** pending (section 9).
- **Earlier papers:** the [audit](PROSPECTIVE_VALIDATION_AUDIT.md) and the [mathematical review](PROSPECTIVE_VALIDATION_MATH_REVIEW.md). Where they differ from this draft, for example on scoring lost data at -4R, this draft replaces them.

## Status of every claim

**This document does not establish the complete false-pass guarantee.** The proofs were written by the assistant that wrote the proposal, and nobody independent has checked them. They also rest on assumptions, some of which cannot be enforced. **Independent review of the information set, daily aggregation, loss correction, terminal-outcome rules and data rules is required before any registration.**

### Proved, given the assumptions, and awaiting independent review

| Result | Where |
|---|---|
| With no scored day losing more than 5R, the chance that the score reaches T while the average expected result so far is zero or less is at most 1/T | Section 2 |
| With the fail rule, larger losses multiply that limit by at most `exp(0.2 x D)` | Section 5; proof in the review, section 2 |
| If no trade has a positive expected result when decided, neither does the day's total | Section 2 |
| Ending a test before a pass, for any reason, cannot add a false pass | Section 4 |
| Withdrawing a pass does not undo a false pass that was already declared. The limit on declared passes needs records no better than the truth **at that time** | Section 4 |
| Skipping an entry because of something known at its decision time leaves the guarantee intact | Section 5 |
| A recorded result that is lower than the true one, and still at least -4R, cannot create a false pass | Review, section 5 |
| Three registrations at 40, 80 and 160 total at most 4.375%, before the correction for losses beyond 5R, even with adaptive selection and retests | Section 3 |

### Assumed

The assumptions are listed in section 2. Those that cannot be enforced are in section 6.

### Proposed operational rules

Sections 3 to 6: the budget, the order of checks, the evidence classes, the recovery procedure, corrections, the record and the overdue limits. They are design choices. None is a mathematical result, and none is in force. Section 5 ends with a table that labels every data rule.

### Unresolved, for independent review or later decision

**Mathematical**

1. The size of `D`, the cap on expected daily losses beyond 5R.
2. The chance that a recorded result is better than the truth when a pass is declared. It adds to the false-pass limit and has no estimate.
3. A valid range for the size of the edge at a pass.
4. Pass odds under the full protocol, including terminated tests.

**Implementation**

1. **Evidence.** The bar file alone cannot confirm a quiet minute, an interruption or a gap. The extra records needed, their price and their coverage are unknown.
2. **Decision record.** Captured or reconstructed (section 5). The owner must choose one before registration.
3. **How often a test would be terminated.** Unknown. The saved report's 56 absent cash minutes in 2013-2022 are a description only. They have not been classified, and no rate should be read from them.
4. **Overnight gaps and the contract choice.** The contract traded depends on the previous day's total volume. How much overnight absence can be tolerated there is open.
5. **Whether a pass should be provisional** for a fixed period, so that errors can surface before it is announced.
6. **Rounding** when a score is very close to its threshold.
7. **The 0.114R floor** comes from prices rescaled to 28,000, while new trades use actual prices.
8. **An outside timestamp** for the log, and a lock against two programs writing at once.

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

Whether a strategy that the ranking leaves out as a near-duplicate may register is **decision A**, approved in principle on 2026-12-22 for registration only (section 9). Today only slot 1 on LucidDirect meets items 1 to 4, and it is left out that way. It is not registered.

## 2. The null hypothesis and the guarantee

### Terms

- `r_i`: result of scored day `i`, in units of planned risk (R), at adverse costs. A scored day is one with at least one entry **decision**. Its trades are added together. An entry that was decided but genuinely never filled counts as 0. Days are numbered by market date, not by when their files arrive.
- `G_i`: the information set of day `i`, defined below.
- `m_i`: the expected value of `r_i` given `G_i`. It is assumed to be finite.
- `A_n`: the average of `m_1` to `m_n`.
- `E_n`: the score. For each stake `s` in 0.02, 0.04, 0.08, 0.12, 0.16 and 0.20, multiply `(1 + s r_i)` over all scored days, then average the six products. It starts at 1.
- `T`: the threshold.

### The information set

`G_i` is everything known at the **first entry decision** of scored day `i`. For slot 1 that is the close of the 9:29 bar, 9:30 CT.

| In `G_i` | Not in `G_i` |
|---|---|
| Every bar closed by that moment, on that day and earlier | The entry fill, which happens on the next bar |
| The results of all earlier scored days, as fixed by their bars, even if computed later | Any later bar, exit or result of that day |
| The fact that a trade is being placed, its side and its stop | Later vendor flags or revised files |
| The calendar, the registration and every project record to that moment | Whether lost data will be recovered |
| Anything else known by then to whoever chose, registered or runs the test | |

**Trade decisions.** Each entry must depend only on what was known when it was decided. If a day has several entries, let `G_ij` be the information at entry `j`. The first is `G_i`, and later ones add what happened in between, including results of earlier trades that day.

**One unit throughout: the scored day.** The score, the -4R limit, the -15R total, the 5R correction and the proof all use the day's total. No limit applies to a single trade. So a day of -4.5R and +1R totals -3.5R and does not fail.

**Daily scoring.** The score uses one number a day, `r_i`, the sum of that day's trades. Its expected value `m_i` is taken at the **first** entry, not at the end of the day and not trade by trade. If every trade has an expected result of zero or less given its own `G_ij`, then `m_i` is zero or less too. The reverse does not hold: a day can average zero or less while one of its trades is favourable.

**Order.** `r_i` must be fixed by the market before the first entry of day `i + 1`. `G_i` contains `G_(i-1)` and `r_(i-1)`.

A different information set would give different `m_i` and `A_n`. The registration must therefore repeat this definition.

### Null and alternative

- **Null (conditional no edge):** every `m_i` is zero or less.
- **Alternative:** at least some `m_i` are positive. The test has power only when they are positive on average.

### Guarantee

Under the assumptions below, **the chance that the score ever reaches T is at most 1/T if the null is true.**

A stronger statement also holds, whatever the pattern of `m_i`: the chance that the score ever reaches T **at a moment when `A_n` is zero or less** is at most 1/T.

### Proof, for results of -4R or better

1. For each stake, let `M_n` be the product of `(1 + s r_i) / (1 + s m_i)`. With results of -4R or better and stakes of 0.20 or less, every factor is positive.
2. Given the past, each factor averages exactly 1. So `M_n` is a nonnegative martingale that starts at 1.
3. Because `1 + x` never exceeds `e^x`, the product of `(1 + s m_i)` is at most `exp(s n A_n)`. That is 1 or less whenever `A_n` is zero or less.
4. So at any such moment, `E_n` is no larger than the average of the six martingales, which is itself a nonnegative martingale starting at 1.
5. Ville's inequality says such a martingale ever reaches T with probability at most 1/T. Under the null, `A_n` is always zero or less, so the first statement follows too.

Section 5 covers larger losses. The proof above is what supports the guarantee, pending independent review. Listing every outcome of a few short examples, 8 to 12 trades, agreed with it. That is an illustration, not evidence for the general result.

### Assumptions

| Assumption | If it fails |
|---|---|
| Each trade-or-skip decision uses only its own information set | The guarantee is lost |
| Everything used to choose or register the strategy is in `G_1` | The guarantee is lost |
| Results are scored in market order, with no earlier day unresolved | The guarantee is lost |
| No recorded result is better than the true result at adverse costs. Real costs are no higher than assumed, on average given `G_i` | A pass may describe the records, not the trades |
| Each scored day's total is -4R or better, or the test ends (section 5) | A correction applies. Its size is not known |
| Every absent interval treated as a quiet minute or an interruption really was one | A recorded result may be better than the truth |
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
| Restart after void or terminated | 1 more. The score starts again at 1, on new days only |
| Retest after inconclusive | 1 more, on the same terms |
| Changed, renamed or lapsed strategy | 1 more |
| Cancelled after registration, even before the first scored day | 1. No refund |
| Pass, fail, inconclusive, void or terminated | The share stays used, permanently |
| Correction, withdrawal, missing data or recovery failure | No refund. The share stays used |

- **One further attempt per strategy at most,** whether the first ended void, terminated, withdrawn or inconclusive. It needs a fresh share. None after a fail, including a corrected fail.
- **No reset.** Not after a loss, a fail, a new version of this document, a new name for the route or a new owner decision.
- **Raising the cap later** would be a new decision. It must be published with the new total, which stays within 5% only if later thresholds are 320, 640 and so on.
- **Position** comes from the log, in the order registrations were pushed. Nobody types a threshold.

**Not covered:** EXP-401, the sealed holdout, one-shot tests registered elsewhere, and plans opened directly in `vault/forward.py`. If any is later called validation, the project-wide limit is the sum.

## 4. Outcomes and the order of checks

### Five final outcomes

| Outcome | Condition, at adverse costs |
|---|---|
| **Pass** | At a check, all of these: score at or above the threshold that day; at least 100 scored days over at least 12 months; average at or above the frozen floor; average at severe costs above zero; no more than 5% of scheduled days unusable |
| **Fail** | A scored day's total worse than -4R; or the running total at or below -15R; or an average of zero or less at the end. Also when surviving evidence proves one of these without giving an exact result (section 5) |
| **Inconclusive** | The end is reached without a pass or a fail |
| **Void** | The strategy, scorer or protocol changed, sealed data was opened, the record is broken, or a correction lowers a recorded result before any outcome |
| **Terminated** | Required data could not be recovered or classified under section 5, and no fail is proved. Ends without a pass |

- **Checks:** at 100, 125, 150 and so on to 400 scored days. A score that reaches the threshold between checks does not count unless it is still there at the check.
- **The end:** 400 scored days, or the last scheduled day of the fifth year, whichever comes first. There is no extra pass check at year five.
- **Average floor:** half the frozen historical average at adverse costs, written as a number in the registration. For slot 1 that is 0.114R. It limits the observed average only. A pass gives no error limit for the claim that the expected average is that high.
- **A fail is a stopping decision,** not proof that there is no edge.

### Order for each scheduled day

Days are handled in market order. The first line that applies decides.

1. **Outcome already written:** stop. Nothing more is scored.
2. **An earlier scheduled day is unresolved, or this day needs indicator state that is unresolved:** wait. The one exception is a day that a captured record already settles as no entry because of its state; once every earlier day is resolved, it is recorded as barred. No later day is scored, and no pass, fail or end check is made.
3. **Bad input:** refuse a sealed or unregistered date, a wrong hash, or a duplicate or out-of-order day. The day stays unresolved until corrected.
4. **Resolve the day** (section 5). If a fail is proved by surviving evidence: **fail**. If the day cannot be resolved in time: **terminated**.
5. **Record the day.** No entry decision, or a day barred from entry: go to step 9.
6. **Day's total worse than -4R:** fail.
7. **Running total at or below -15R:** fail.
8. **Check day:** pass if every condition holds.
9. **End reached:** fail if the average is zero or less, otherwise inconclusive.

**Why step 2 matters.** If later days were scored first, a pass could be declared before an earlier loss was known.

### When conditions coincide

| Together | Result |
|---|---|
| Pass and a day worse than -4R | **Fail** |
| Pass and a total of -15R | **Fail** by the order above. It cannot happen: a score of 40 needs a total of at least +18.4R. If it is ever computed, the scorer is broken and must stop |
| Pass and the end | **Pass**, if day 400 is a check day and every condition holds |
| Pass and over 5% unusable days | **No pass.** Continue, or inconclusive at the end |
| Void and a fail already reached by the recorded days | **Fail.** A void cannot rescue a losing test |
| Terminated and a fail already reached by the recorded days | **Fail.** Every earlier day is settled first, so the fail is written before the lost day is reached |
| Void or terminated, and no outcome yet | **Void or terminated,** whichever is recorded first. The score and total at that point are published |
| A pass already written, and lost data on a later day | **Pass stands.** Days after an outcome are not scored |

### Irreversible

- An outcome is written once. After it, the scorer accepts no more days for that registration.
- Rows are never edited or removed.
- No outcome, correction, withdrawal or data loss refunds a share.

### Corrections

A correction is any later finding that a recorded result was wrong, including one from a revised vendor file or a changed classification of an absent interval. It is a new row that names the old row, both figures and the reason. The original row stays.

**First, replay.** Put the corrected figure in place and go through the recorded days again, in order, up to the day of the original outcome. If a fail condition was reached on or before that day, the test has a **corrected fail**.

| The correction | No outcome yet | Pass already written | Inconclusive, void or terminated already written | Fail already written |
|---|---|---|---|---|
| **Shows a fail condition was reached** | **Corrected fail** | **Withdrawn, then corrected fail** | **Corrected fail** added | Noted. The fail stands |
| **Lowers** a result, at adverse or severe costs, but no fail | **Void** | **Withdrawn** | Noted. The outcome stands | Noted |
| **Raises** a result, or changes nothing | Noted. The score is not changed | Noted. The pass stands | Noted | Noted. The fail stands |

- **A corrected fail** is an added row. Every original row stays visible. It counts as a fail, so no further attempt is allowed. If a further attempt is already running, it ends as void and its share stays used.
- **A missed losing trade** lowers the record, because the day was recorded without it.
- **Withdrawn** means a new row is added to a pass. The label is lost, the share stays used, and it counts as void for further attempts. A pass later found to rest on a broken rule is withdrawn the same way.

### Preventing a pass is not the same as withdrawing one

| | Test ended before a pass | Pass declared, then withdrawn |
|---|---|---|
| **Was a pass ever announced?** | No | Yes. Someone may have acted on it |
| **Effect on the chance of a declared false pass** | Can only lower it | None. It has already happened |
| **Effect on the chance of a false pass still standing** | Can only lower it | Lowers it, but only for errors that are found |

**Proved, pending review.** A false pass can be declared only if the true results crossed the threshold while the average expected result was zero or less, or if some recorded result was better than the truth. So:

`P(false pass declared) <= limit from sections 2 and 5 + P(a recorded result was better than the truth by then)`

The second term is **not known**. Withdrawal does not reduce it. A false pass that still stands has the same first term, plus the chance of such an error that nobody has found.

**The current code does not do this.** A stopped test can turn into a pass, a pass can appear after 400 trades, any error rate is accepted, results are typed in, and a loss beyond 4R breaks the file. None of it may be used as it stands.

## 5. Data

### Source and warm-up

- **Usable:** bars from 23 December 2026 on. The sealed holdout ends on 18 December 2026. No dataset covers 19 to 22 December, so those days are not used.
- **Same format as the research data:** Databento `GLBX.MDP3`, `ohlcv-1m`, `NQ.FUT`. Any purchase needs separate approval.
- **Warm-up:** 25 complete sessions that set the indicators. They are never scored or summarised. Slot 1 looks back 20 sessions at most. Any other strategy must state its own longest lookback.
- **Batches are allowed,** because the rule is already frozen. Each bar file's hash is pushed before that file is scored.
- **Prices:** as they were on the day, not rescaled.

### Absent bars are not missing data

The vendor prints a one-minute bar only if a trade happened ([Databento](https://databento.com/docs/schemas/ohlcv)). So an absent bar has several possible meanings, and the bar file cannot tell them apart. **An absent bar is unresolved until evidence says otherwise.**

An **absent interval** is one or more expected minutes in a row without a bar. Expected minutes come from the published calendar and trading hours.

| Class | Evidence required | Not enough |
|---|---|---|
| **Confirmed no-trade** | Proof that the feed was working and nothing traded: either unbroken exchange sequence numbers across the interval with no trade, or an exchange volume count that is the same before and after. The market must also have been open | An absent bar. An absent trade record from the same vendor, because its bars are [built from its trades](https://databento.com/docs/examples/basics-historical/custom-ohlcv), so both share one gap. A day marked "available" |
| **Confirmed interruption** | An exchange status message or notice with start and end times that cover the interval. The vendor publishes [status records](https://databento.com/blog/status-schema-cme) for CME | News reports. Large price moves. Other markets halting |
| **Confirmed vendor gap** | Proof that trades happened in the interval, or a vendor notice that names it | A day-level "degraded" flag, which does not say which minutes |
| **Unresolved** | None. This is the starting class, and the class whenever evidence conflicts or covers only part of the interval | |

- A second source may be used **to classify** an interval. It may never supply a price.
- Each classification is logged with its evidence, source, time and file hash.
- The needed records are extra data. Any purchase needs separate approval.

**Treatment once confirmed.** In a no-trade minute the last price stands and volume is zero. In an interruption nothing can fill, and an exit waits for the first trade after it. Both match the frozen simulator. A vendor gap or an unresolved interval goes to recovery.

**The simulator must not run on unclassified data.** It fills absent bars without warning. In particular, if the five minutes after a signal are all absent, it records no trade, and it can close a trade at the last price it saw. Both would turn lost data into a result.

### Three places a gap can matter

One interval can be in more than one of these.

| Place | Meaning | For slot 1 |
|---|---|---|
| **Before entry** | An input the day's decision needs | Today's cash bars from 8:30 to 9:29 CT, and the prior cash close of the same contract |
| **After entry** | Anything between the entry decision and a certain exit. It starts at the **decision**, not the fill | From 9:30 CT until the stop, or 14:59 CT |
| **Indicator state** | An input that later days' decisions need | Cash highs and lows for 14 sessions, closes for 20 sessions, the last bar of each 15-minute block, the prices used at a contract change, and the previous day's volume by contract |

A gap that touches **only** indicator state does not stop its own day from being scored, because that day's result is certain. Until the state is settled, no later day can have an entry: with a captured record those days are recorded as barred, and with a reconstructed one they wait. A gap that touches none of the three is logged and blocks nothing. Each registration must list its strategy's inputs this way.

### What was known at the decision, and what came later

| Record | Contents | Use |
|---|---|---|
| **Decision record** | What the strategy could see at its decision time | Decides whether an entry was made |
| **Later files** | Vendor files, notices, revisions and evidence received afterwards | Classify intervals, recover data and score results. Never used to add or remove an entry that the decision record settles |

**The registration must choose one kind of decision record, and cannot change it:**

- **Captured.** A live feed saved before each decision, with its own timestamps and hash. This needs a feed and software that do not exist yet.
- **Reconstructed.** No live capture. The decision is what the frozen code gives on the market's own bars up to 9:29 CT, taken from later files. With this kind, nobody can show that an input was unavailable at the time.

### No-entry rule

**An entry may be skipped only because of something known at its decision time.** Everything else is recovered, or ends the test.

| Condition at the decision time | Captured | Reconstructed |
|---|---|---|
| Holiday or early close on the published calendar | Not a scheduled day | Not a scheduled day |
| A required input is absent from the capture and is not known by then to be a quiet minute or an interruption | **No entry.** Final, even if the data arrives later | Cannot be shown. Go to recovery |
| Indicator state is unresolved | **No entry** until restored | Go to recovery. No later day is scored meanwhile |
| Quiet minutes or an interruption, confirmed | Decide as the frozen code does | Decide as the frozen code does |

- **An entry decision is never undone.** Missing outcome data cannot turn it into a no-trade day.
- **An unfilled entry** counts as 0 only if the minutes in which it could have filled are all present or confirmed as quiet or interrupted.
- **Days barred from entry** count toward the 5% limit on unusable days.

### Recovery procedure

It applies to every absent interval that touches one of the three places, unless the captured record already settled it as no entry.

1. Log the interval, with its date, minutes and file hash, before any result for that day is computed.
2. Ask the same vendor for the same dataset, contract and date. Gather classification evidence at the same time.
3. Allow 30 calendar days from the logged gap. Log each request and the hash of each file received.
4. Use the first file without the gap. Do not use another vendor's prices, a typed price, an estimate or an assumed loss.
5. Nobody may shorten or extend the period.

| After recovery | Treatment |
|---|---|
| Recovered, or confirmed as quiet or interrupted | Score the day as normal |
| Not resolved, before entry | Captured: already no entry. Reconstructed: **terminated**, because whether a trade was due is unknown |
| Not resolved, after entry | **Fail** if surviving evidence proves it. Otherwise **terminated** |
| Not resolved, indicator state only | The gap's own day stays scored. Captured: rebuild (below). Reconstructed: **terminated** before any later day is scored |
| Day later marked poor by the vendor | Scored as normal, unless the notice names an interval that touches one of the three places. Then it is a possible correction |
| Revised file obtained for a scored day | The recorded result stays. If the revised one differs, follow the correction rules (section 4) |

A termination uses its share permanently. Any retry follows section 3.

### When surviving evidence proves a fail

Work out the **best result still possible** for the day, using only the surviving bars and the frozen exit rules, and assuming nothing about the lost minutes.

- **Proved:** if even that best result breaks the -4R day limit or the -15R total, or leaves the average at zero or less at the end, record a **fail**. The row says "result unknown, at most X", and never gives X as the result.
- **Not proved:** if any possible path avoids the fail, record what is known, say that the result is unknown, and end as **terminated**.

*Example.* The running total is -14.5R. After a gap, the surviving bars show the price reaching the stop. The trade was stopped either inside the gap or then, so the best possible result is a full stop, about -1.05R. The total is at most -15.55R: a fail. At a running total of -10R, the same evidence proves nothing, so the test is terminated.

### Restoring indicator state

State is never typed in or estimated. There are two ways to restore it:

1. **Recompute** it from complete bars, in order, after recovery. The hash of the restored state is logged.
2. **Rebuild** it from 25 new complete sessions after the gap, as in the first warm-up. The history before the gap is dropped. No entry is allowed until it is done.

- **No entry is allowed while required state is unresolved,** under either kind of decision record.
- **Rebuilding is only for the captured kind,** where the gap is known at the time and the pause is fixed in advance. In the reconstructed kind the pause would depend on whether later files arrive, after the market has moved, so the test is terminated instead.
- **A rebuild is costly.** Its 25 days are barred from entry. That is 5% of 500 scheduled days, so one rebuild delays any pass until about two years into the test.

### What kind of rule each one is

| Rule | Kind | What supports it, or what is missing |
|---|---|---|
| An absent bar is unresolved until shown otherwise | Operational policy | |
| The evidence listed really does confirm a class | **Assumption** | A classification error can make a recorded result better than the truth. Sequence numbers and volume counts come from the same exchange feed and could be wrong together |
| Skipping an entry on information known at the decision | **Proved, pending review** | The skip is in the information set, so the day's factor is 1 |
| Captured records were not altered or started late | **Assumption** | Cannot be fully enforced |
| Reconstructed decisions equal what a live user would have seen | **Not claimed** | A pass describes the rule on the vendor's bars, not live use |
| Terminating instead of skipping, in the reconstructed kind | Operational policy | Removes the earlier assumption that gaps before 9:30 are unrelated to what followed |
| Termination cannot add a false pass | **Proved, pending review** | It happens before any pass |
| Termination alone gives the false-pass limit | **False** | The limit comes from section 2 and its assumptions |
| No result is imputed | Operational policy | |
| Best-possible-result test for a fail | Operational policy | It can only remove passes, so an error there costs power, not validity |
| 30-day period, 25-session rebuild | Operational policy | The numbers are choices |
| A rebuild pause fixed at the time of the gap | **Proved, pending review**, for the captured kind | Same reason as skipping |
| Corrected fail and withdrawal | Operational policy | They do not undo a declared pass (section 4) |
| Limits apply to the scored day | Policy that **the proof requires** | Score and proof use the same unit |
| Best evidence sources, their cost and coverage | **Unresolved** | Needs a priced sample and approval |
| Whether the whole scheme preserves the guarantee | **Unresolved** | Needs the independent review |

### Losses beyond 4R

**Every limit here is on the scored day's total, the same unit as the score and the proof.**

- **A day's total worse than -4R ends the test as a fail.** The true figure is recorded, if known. Exactly -4R does not end it.
- **Effect on the guarantee (proved, pending independent review):** daily totals between -4R and -5R need no correction. For totals below -5R, let `D` be a fixed cap on the running sum, over scored days, of the expected daily loss beyond 5R given `G_i`. The limit is then multiplied by at most `exp(0.2 x D)`. If the sum could exceed `D`, the chance of that must be added. If `D` were 0.5R, 2.5% would become about 2.8%.
- **`D` cannot be measured from this data.** The worst day in 2017-2022 was -1.1R, which says little about rare gaps.
- **For a strategy with several trades a day,** ordinary losses can add up to -4R. That makes a fail more likely, but does not affect the proof.

## 6. The record

Each scheduled day gets one row, traded or not. Absent intervals, classifications with their evidence, recovery requests, state restorations, corrections, withdrawals and outcomes get rows of their own. A day's row holds position, date, status, bar-file hash, strategy hash, scorer hash, side, entry, stop, exit, gross result, costs, result at adverse and severe costs, running total, score, outcome and the previous row's hash.

### Detecting a shortened log

A hash chain catches edits and gaps, but not rows cut from the end. Today `vault verify` also compares the log with the last commit. A log that was shortened **and then committed** would still pass.

| Check | What it catches |
|---|---|
| **Closing record** per batch: last position, row count and closing hash, in a separate file pushed to GitHub | A shortened log, against the last push |
| **Each batch opens with** the previous closing hash | A cut between batches |
| **Calendar check:** one row for every scheduled day since registration | Missing days at any point, including the end |
| **Bar-file list:** every pushed file must be scored | A batch dropped because of its result |
| **Comparison with GitHub,** not only the local copy | A cut hidden by a local commit |

**Overdue batches:** if the newest row is more than 100 days old, the registration is shown as overdue. If it is more than 180 days old, the test is void, unless the recorded days already reached a fail.

### Assumptions that cannot be enforced

| Assumption | Why not |
|---|---|
| Nobody rewrites the log, the closing records and GitHub history together | The owner controls all three. Only an outside timestamp would expose it |
| No parallel tests are run in private and only the best registered or published | Nothing can detect them |
| Sealed data was never opened elsewhere | The project's loader can refuse it. Another program could read it |
| Absent intervals are classified correctly | The evidence may be wrong or incomplete |
| A captured decision record was really saved before the decision | Its clock and files belong to the owner. An outside timestamp would help |
| Real MNQ costs average no more than the assumed adverse costs | There is no MNQ data |
| Every gap and every correction is reported | A gap nobody logs, or an error nobody reports, leaves no trace |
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
| Tests terminated for unresolved data | Fewer passes. The size could be large |
| Voids, withdrawals and corrected fails | Fewer passes |
| Over 5% unusable days, including rebuilds | Fewer passes |
| Voids for any other reason | Fewer passes |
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
- **The mechanism it covers** is the near-duplicate step in `vault.rank.rank`, and nothing else. It does not cover a strategy left out for a missed ranking minimum, an invalid result, an exact copy or no improvement over its parent.
- **`failed_statistics` is a descriptive label,** accepted as such by the owner on 2026-12-22. The code adds it to a strategy that is already left out. It never leaves one out. So slot 1 on Direct, labelled `duplicate` and `failed_statistics`, was left out only as a near-duplicate.
- **Slot 1's historical deflated Sharpe failure is unchanged,** at 0.087 against 0.95. The label describes that failure and does not excuse it.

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
| 3 | **Independent review** of the information set, daily aggregation, loss correction, terminal-outcome rules and data rules, by someone other than the assistant that wrote them | **Not started** |
| 4 | The unresolved questions near the top settled in writing, or accepted as limits | **Open** |
| 5 | Scorer built to sections 3 to 6, with the audit's tests passing, updated for this draft | **Not started, needs approval** |
| 6 | Full-protocol simulation of false passes and pass odds, on synthetic numbers | **Not started, needs approval** |
| 7 | Warm-up check: 25 sessions give the same signals as full history on 2013-2022 bars | **Not started, needs approval** |
| 8 | Data source and classification evidence: price, coverage and a sample proving the format matches | **Not started, needs approval** |
| 9 | Look-alike correlations on record for the exact settings | **Incomplete** |
| 10 | Decision record chosen: captured or reconstructed | **Pending** |
| 11 | Registration text approved, then pushed before the first scored day | **Not started, needs approval** |

**Stopping is a valid choice at every line.**
