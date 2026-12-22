# Audit of the prospective validation draft

2026-12-22, of [PROSPECTIVE_VALIDATION.md](PROSPECTIVE_VALIDATION.md) at commit `56acfca`. The draft is unchanged and not adopted. This audit used the code, saved results and arithmetic. No simulation was run.

## Verdict

**Revise. Do not adopt as written, and do not register.** The scoring formula and the error budget are sound. The draft words its guarantee too loosely, leaves several outcomes ambiguous, and quotes pass odds that cover only part of its own protocol.

If the owner does not want to commit about five years for one candidate, stopping is also reasonable.

## 1. The null and what is guaranteed

**Setup.** `r_i` is the result of scored trade `i` in units of planned risk, after assumed adverse costs. `m_i` is its expected value given everything known when the trade was decided. `A_n` is the average of `m_1` to `m_n`. `E_n` is the score, which starts at 1. `T` is the threshold.

| Null | Meaning | Is the false-pass limit 1/T valid? |
|---|---|---|
| **Conditional no-edge** | Every `m_i` is zero or less | **Yes** |
| **No edge so far** | `A_n` is zero or less at the moment of the pass | **Yes** |
| **Long-run no-edge** | The unconditional average is zero or less, but `m_i` may be positive for long stretches | **No** |

**Exact guarantee:** the chance that the score ever reaches T at a moment when `A_n` is zero or less is at most 1/T.

**Proof.** For each stake `s`, dividing the product of `(1 + s r_i)` by the product of `(1 + s m_i)` gives a nonnegative martingale starting at 1. Since `1 + x` never exceeds `e^x`, the second product is at most `exp(s n A_n)`, which is 1 or less when `A_n` is zero or less. At those moments the score is no larger than the average of six such martingales. Ville's inequality limits that average to reaching T with probability 1/T.

**Why the long-run null fails.** If two trades each average zero but always share the same sign, the product averages `1 + s^2 x variance`, which is above 1. Long good and bad spells do the same. The earlier synthetic run gave 28.5% at threshold 20. No version of this test can fix that in 400 trades without assuming how long such spells last.

**Error in the draft:** it calls this "the null". `A_n` depends on what happens during the test, so it is an error guarantee at the time of a pass, not a fixed hypothesis about the strategy. It also says clustered results are "allowed" without saying that this fails for the long-run claim.

### Condition by condition

| Issue | Valid? | Limit |
|---|---|---|
| **Serial dependence** | Yes, for the first two nulls | Not for the long-run null |
| **Variable trade frequency** | Yes, if each decision to trade or skip uses only earlier information | The average is per trade, not per month or per dollar. A positive R average can still lose dollars if losses fall on high-risk days |
| **Calendar limits** | Yes | They are stopping rules based on past information |
| **Adverse costs** | Only for results after the assumed cost | It covers real results only if real costs average no more than assumed. There is no MNQ data to check that |
| **Optional stopping** | Yes. Extra pass conditions and early stops can only lower the false-pass rate | Data must not be left out because of its outcome |
| **Losses beyond the floor** | Nearly | The product can go negative below -5R. Setting the score to zero there adds at most 0.2 times the expected loss beyond 5R per trade. State the null for results capped at -5R |
| **Lost data scored as a full stop** | Not strictly | The true loss may have been larger. Scoring it at -4R is strict |

**A pass is not a probability that the edge is real.** It limits how often a no-edge strategy passes.

## 2. Error budget

**Allocation.** Registration number `k`, counted across the whole route, gets `5% / 2^k` and threshold `40 x 2^(k-1)`.

| Registration | Threshold | Share | Total used | Left |
|--:|--:|--:|--:|--:|
| 1 | 40 | 2.5% | 2.5% | 2.5% |
| 2 | 80 | 1.25% | 3.75% | 1.25% |
| 3 | 160 | 0.625% | 4.375% | 0.625% |
| All later ones | 320 and up | 0.625% together | 5% | 0 |

**Derivation.** Given everything known at registration `k`, the chance of a false pass is at most its share. The shares are fixed by position, so the chance of any false pass is at most their sum. This is the union bound. It holds when tests overlap, are related, or were chosen after seeing earlier ones.

**For thresholds 40, 80 and 160 alone, the bound is 4.375%.** For any number of registrations it is 5%.

| Event | Shares used |
|---|---|
| One strategy, both accounts, identical scored trades | 1 |
| Accounts with different scored trades, for example a different size | 1 each |
| A second candidate | 1 |
| Restart after void or inconclusive | 1 more, with the score back at 1 |
| Changed, renamed or lapsed strategy registered again | 1 more |
| Registered but cancelled before the first scored day | 1. Nothing is refunded |
| Pass | 1. Nothing is returned |

**Is it exhausted?** No. None is used today, and halving never reaches zero. In practice it runs down: at 400 trades, a pass needs an observed average near 0.22R at threshold 40, 0.24R at 80, 0.25R at 160 and 0.27R at 320, using slot 1's spread and a second-order approximation.

**What it does not cover**

- **EXP-401** has its own separate 5% test, based on an approximate interval.
- **The sealed holdout** and any one-shot test registered elsewhere.
- **Plans opened directly in `vault/forward.py`,** which accept any error rate.

The 5% is a limit for this route, not for the project. If any of those is later called validation, the project-wide limit is the sum.

**Revisions:** state that the budget can never be reset, close the route after three registrations, and count position from an append-only log.

## 3. What the scorer must enforce

### Gaps in the draft

1. **Order of checks** is not stated, so a pass and a stop on the same trade is ambiguous.
2. **Five-year limit:** it is unclear whether a last check happens on that date.
3. **"More than 5% of days unusable"** would end a test on day one after a single bad day.
4. **Void** has no retest rule, so a losing test could be voided and restarted.
5. **"At least half the historical average"** has no number, and the historical figure is rescaled to a 28,000 index while new trades are not.
6. **"100 trades"** is undefined for strategies scored by day.
7. **A failed strategy** could return as a near-copy.

### Required behaviour

**One fixed order for each scored day:**

1. Refuse bad input: sealed or unregistered date, wrong strategy hash, wrong order, duplicate day. Nothing is recorded as an outcome.
2. Append the observation.
3. Loss worse than 4R: **fail**.
4. Total at or below -15R: **fail**.
5. At 100, 125, 150 ... 400 scored days, and only after 12 months: **pass** if every condition holds.
6. At 400 scored days, or on the last scheduled day of year five: **fail** if the average is zero or less, otherwise **inconclusive**. There is no extra pass check at year five.

| Property | Rule |
|---|---|
| **Final outcomes** | Pass, fail, inconclusive and void are written once. After that, no observation can be added |
| **Observations** | Computed from the bar file by the frozen snapshot. Typed results are refused. Rows are never edited; a correction is a new entry that does not change the score |
| **Every scheduled day recorded** | Traded, no signal, input missing at 9:30, or holiday |
| **Trade or skip** | Uses only bars up to 9:30 CT. Later gaps cannot remove a trade |
| **Lost data after entry** | Refill once from the same vendor within 30 days. If still unresolved, score at -4R |
| **Unusable days** | Counted at a pass check and at the end. Above 5% of scheduled days, a pass is refused and the end is inconclusive |
| **Void** | Uses its share. One retest at most per strategy, whatever the reason. The score at the time is published |
| **Threshold** | Computed from the registration's position, never typed in |

**Each record holds:** position, date, status, bar-file hash, strategy hash, scorer hash, side, entry, stop, exit, gross result, costs, result at adverse and severe costs, running total, score, outcome, and the previous record's hash.

**Known limits of the existing log.** `vault/store.py` detects an edited or removed line inside the chain, but not lines cut from the end. `only_grew` catches that only against the last commit. Two programs appending at once can break it. So the scorer needs a file lock, and each batch's bar hashes and closing hash must be pushed to GitHub. An owner who rewrites GitHub history could still defeat this. Only an outside timestamp would prevent it.

### Tests needed

| Group | Must show |
|---|---|
| **Finality** | After each of the four outcomes, no later data changes it. The two known failures, a stop turning into a pass and a pass after 400, are kept as tests |
| **Prefix** | Scoring the first n days gives the same state whatever follows |
| **Order** | Each boundary: exactly -15R, exactly -4R and just below, day 99, 100, 101 and 400, month 12, year five, stop and check on one day |
| **Immutability** | An edited, removed, reordered, duplicated or cut-off record is refused. Two writers cannot corrupt the log |
| **Provenance** | A changed strategy, scorer, bar file or typed result is refused. A rebuild from bars gives identical records |
| **Dates** | Sealed days, 19 to 22 December 2026, warm-up days and days before registration can never be scored |
| **Missing data** | Each row of the table above, including a gap after entry on a losing day |
| **Budget** | Shares by position, no refund, no reset, no typed threshold, one share for two accounts, refusal of a fourth registration |
| **Formula** | Matches a separately written version, including a loss below -5R |
| **Error rate** | The full protocol under the first two nulls stays within its share, and the long-run failure is reported. This needs a new simulation and approval |

## 4. The near-duplicate rule

**In the code it is a ranking restriction, not one of the 16 gates. It still blocks automatic promotion.**

| Where | What it does |
|---|---|
| `vault.lab.gates` | Returns the 16 gates. No duplicate check |
| `vault.rank.rank` | Leaves out a strategy that correlates at 0.80 or more with a **higher-scoring** one |
| `vault.round.run` | Considers only ranked strategies for champion status, so a left-out one is never considered |
| `vault.champions.freeze` | Checks the gates, slots and existing snapshots. No duplicate check |
| `configs/vault.yaml` | Lists the 0.80 limit under "eligibility", described as what a candidate must meet "to be ranked" |

So it is a **precondition for automatic promotion that acts through the ranking.** My draft called it "a rule about list space", which understated this.

**It is unsuited to deciding who may be tested:**

- The higher score wins even if it fails gates. On Direct, slot 2's family scores 88.7 and fails three gates. It blocks slot 1, which scores 83.9 and fails one.
- It compares slot 2's walk-forward record, not its exact 2R setting.
- Slot 4 is not in the ranking at all.

### Proposed registration policy, the same for everyone

1. **Prerequisites first.** Only a strategy that meets every prerequisite for its exact setting and account may register. One that does not cannot block another.
2. **Other ranking minimums stay:** trades, effective trades, Sharpe, net, costs, account loss and drawdown, all from `vault.yaml`.
3. **Look-alikes:** 0.80 or more between saved daily results of the exact settings, over the same dates. If that figure is not on record, it must be computed with approval before registering.
4. **One at a time.** If several look-alikes qualify, the owner names one in writing before any forward bar is seen. The others wait.
5. **A fail closes the group.** No look-alike of a failed strategy may register.

**Changes to existing eligibility, each needing separate approval**

- **A.** A strategy left out of the ranking as a duplicate may still register for this route.
- **B.** A prospective pass may count in place of the deflated Sharpe gate.
- **C.** A strategy that passes may enter any champion list. Today's code would still refuse slot 1 on Direct twice: for the failed gate and for its place in the ranking.

## 5. The pass odds do not cover the full protocol

The simulation behind the draft included threshold 40, checks every 25 trades from 100 to 400, and the 15R stop. Everything below was left out.

| Condition | Effect on the 60% / 31% / 11% / 0.6% pass rates | Size for slot 1 |
|---|---|---|
| **12 months** | Can only lower them | Small. No year on record had more than 98 trades, so 100 trades normally take over a year |
| **Half the historical average, 0.114R** | Can only lower them | Probably none. A pass already needs about 0.22R or more |
| **Positive at severe costs** | Can only lower them | Probably none. It needs about 0.04R |
| **Five years** | Can only lower them | Small. About 3% chance of fewer than 400 trades, if years are independent |
| **Average zero or less at the end** | None. Moves inconclusive to fail | Under 0.1 points as measured, 1 point at half, 3.5 points at none |
| **Loss beyond 4R** | Can only lower them | **Unknown.** The simulated trades could not lose that much |
| **Unusable days, lost data, void** | Can only lower them | **Unknown** |
| **Edge that comes and goes** | Could go either way | **Unknown** |

Sizes are arithmetic on saved numbers with a normal approximation, not simulation.

**So the pass rates are upper limits for the simplified model:** at most about 60% if the edge is as measured, 31% at three quarters, 11% at half and 0.6% at none. They are not estimates for the real protocol.

**Not estimated at all**

- False passes at threshold 40 when the edge comes and goes, or costs are understated. In the same setups they cannot exceed the figures at 20: 28.5% and 10.4%.
- Pass odds at thresholds 80 and 160, and for a retest.
- How far the observed average overstates the true one at a pass. Stopping early on good results always flatters it.
- Pass odds for any other strategy.

## 6. A gap the draft misses: payouts

The test covers the average trade. The payout gates were computed on the same history that flattered the strategy, and a prospective pass does not refresh them.

**At half its measured edge, slot 1 on Direct reaches a payout in 30% of simulated accounts. The gate needs 60%.** Yet the draft lets a strategy pass with half the historical average.

**Revision:** limit the status to "average trade confirmed". Do not call the strategy eligible on an account until its payout gates also hold on the new trades. That second step needs its own approved design, because 100 to 400 trades give wide payout ranges.

## 7. Before any registration

**Decisions**

1. Accept the narrower claim in section 1, or stop.
2. Approve or reject changes A, B and C separately.
3. Accept the revised status in section 6.
4. Close the route after three registrations, or leave it open.
5. Commit about five years to one candidate, with better odds of no pass than a pass unless the full measured edge is real.

**Evidence, each step needing its own approval**

1. A revised draft with every gap in section 3 closed.
2. The scorer, with all tests above passing.
3. A full-protocol simulation of false passes and pass odds, on synthetic numbers only.
4. The 25-session warm-up check on 2013-2022 signals.
5. A data source, its price, and a sample proving it matches the research data's format.
6. The registration, pushed before the first scored day.
