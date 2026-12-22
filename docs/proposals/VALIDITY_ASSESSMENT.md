# Validity assessment of Draft 4

2026-12-22. Baseline: [PROSPECTIVE_VALIDATION.md](PROSPECTIVE_VALIDATION.md) at commit `1e873c3`, which stays frozen. By derivation only: no simulation, market data or code change.

**Status of everything here: proposed. Not approved, not implemented, not independently reviewed.** Written by the assistant that wrote Draft 4, so it does not replace independent review. "Proved" means a proof is given below for a specialist to check.

## Result

1. **The core statistic is sound.** The crossing-time limit holds for true daily results under conditions listed here (Theorem 1).
2. **Draft 4 as written does not support its limit in practice.** Its rule that no recorded result may ever be better than the truth is almost certain to be broken by tiny differences, and its loss cap `D` can never be known.
3. **Both are repairable.** Measuring losses only down to -5R removes `D` from the error limit. Asking that recording errors are not favourable **on average** replaces "never favourable".
4. **Draft 4 misses one hazard:** a recording error made by someone who already knows later prices can break the limit even if errors average zero.
5. **A pass would justify less than the label suggests.** It says nothing about payouts, account loss, real fills or the future.

## 1. What a pass could justify

With repairs R1 to R3 and their assumptions:

> By a procedure that would wrongly say this in at most 2.5% of cases, the average daily result expected at entry, over the entry days of this watch, was above zero. Results are simulated on vendor bars, at assumed adverse costs, with daily losses counted only down to -5R.

It would **not** justify any of these:

- the average was at least 0.114R, or any other size
- the strategy would have done as well on days that were skipped
- real fills would match
- the edge continues
- a payout is likely, or an account loss is unlikely
- there is a 97.5% chance that the edge is real

"Average trade confirmed" overstates this. It is evidence, per entry day, at a stated error rate.

## 2. Setup

- `F_t`: everything known at time `t`, publicly or to the operator. It only grows.
- `tau_i`: time of the first entry decision on the i-th entry day. Whether to enter uses only `F_t`, so `tau_i` is a stopping time. If there is no i-th entry day, the result is 0.
- `G_i = F_(tau_i)`.
- `r_i`: that day's true total, settled by the market before `tau_(i+1)`. `c_i = max(r_i, -5)`.
- `mu_i = E[c_i | G_i]`, assumed finite. `A_n` is the average of `mu_1` to `mu_n`.
- `E_n(y)`: the average over stakes `s` in {0.02, 0.04, 0.08, 0.12, 0.16, 0.20} of the product of `(1 + s y_i)`.

Every `y` used below is at least -5, so no factor is negative.

## 3. Theorems

**Theorem 1, true results.** `P(for some n: E_n(c) >= T and A_n <= 0) <= 1/T`.

*Proof.* Fix `s`. Since `c_i >= -5`, both `1 + s c_i` and `1 + s mu_i` are nonnegative. The product of their ratios is a nonnegative martingale starting at 1. If some `1 + s mu_i` is 0, then `1 + s c_i` is 0 with certainty; set that ratio to 1. Because `1 + x <= e^x`, the product of `(1 + s mu_i)` is at most `exp(s n A_n)`, which is at most 1 when `A_n <= 0`. So then `E_n(c)` is at most the average of six such martingales. Apply Ville's inequality. ∎

**Theorem 2, anything that only lowers the score.** Suppose the score used is never above `E_n(c)`, whatever the reason and whatever later knowledge caused it. Then the chance of a pass while `A_n <= 0` is at most 1/T.

*Proof.* Such a pass lies inside the event of Theorem 1. ∎

The same holds after Theorem 4, with `E_n(x)` in place of `E_n(c)`. This covers fails, stops, voids, terminations, withdrawals, extra pass conditions, check days and any lowering of a recorded result. **Termination is safe even if it depends on the lost result.**

**Theorem 3, skips and pauses.** Any rule that skips entries or pauses, using only `F_t` when it acts, leaves Theorem 1 true, with `A_n` taken over the days actually entered.

*Proof.* The entry times under the rule are still stopping times. Theorem 1 uses nothing else about them. ∎

**Theorem 4, recording errors.** Let the recorded value be `x_i = c_i + e_i >= -5`. Let `H_i` be `G_i` plus all errors on earlier days. Suppose:

- **(E1)** `E[e_i | H_i] <= 0`: errors are not favourable on average.
- **(E2)** `E[c_i | H_i] = E[c_i | G_i]`: earlier errors reveal nothing about later results.

Then `P(for some n: E_n(x) >= T and A_n <= 0) <= 1/T`.

*Proof.* `E[1 + s x_i | H_i] <= 1 + s mu_i`. The product of `(1 + s x_i)` divided by its conditional averages is a nonnegative martingale starting at 1. The product of those averages is at most `exp(s n A_n)`. Finish as in Theorem 1. ∎

**Theorem 5, several trades in a day.** Suppose the number of trades in a day is bounded and each has a finite expected size. If each has an expected result of zero or less when decided, so does the day's total.

*Proof.* Write the total as a sum over trade slots, each multiplied by the indicator that the slot is used. That indicator is known when the trade is decided. Take expectations in turn. ∎

**Theorem 6, budget.** Let registration `k` have a threshold `T_k` fixed by position, and fix its rules before its first scored day. If Theorem 1, 2 or 4 applies to each given everything known at its registration, the chance of any false pass is at most the sum of `1/T_k`: 4.375% for 40, 80 and 160.

*Proof.* Apply the limit given what was known at each registration, average, and add. ∎

**Theorem 7, a chosen level.** Fix `b` from 0 to 1 at registration, count losses only down to -4R, and score `x_i - b` instead of `x_i`. Shifted values are then at least -5, and the same proof limits passes while `A_n <= b`.

## 4. Counterexamples

**A. Tiny errors defeat Draft 4's error term.** Draft 4 adds the chance that **any** recorded result was better than the truth. Suppose each day's recorded result differs from the true one by plus or minus one hundredth of an R with equal chance. After 100 days that chance is `1 - 2^-100`. Draft 4's limit is then above 1 and says nothing. Under Theorem 4, the same errors cost nothing.

**B. Hindsight.** Let days 1 and 2 be fair and independent, each +1R or -1R. The operator records day 1 after seeing day 2, and adds 0.1R if day 2 won and subtracts 0.1R if it lost. The error averages zero on its own. But the expected product at stake `s` is `1 + 0.1 s^2`, which is above 1, so the martingale step fails and no limit follows.

*How bad could it be?* Let each day's error be a share `h` of the **next** day's fair result. Treat the log score as Brownian motion with drift, which is accurate for small stakes and a long watch. The chance of ever reaching T becomes `T^(-q)`, with `q = (1 + h^2) / (1 + h)^2`. At T = 40 that is 4.6% for `h = 0.1`, against a limit of 2.5%. This is an approximation, and a watch of 400 days would give less.

**(E1) alone is not enough; (E2) is needed.** Draft 4 does not state (E2).

**C. Skipping changes what was tested.** Suppose signal days come in two kinds, known beforehand and equally common: +0.3R and -0.3R expected. The strategy averages zero. An operator who pauses on the bad kind can earn a correct pass, because the days entered did average +0.3R. The strategy as frozen has no edge. The limit survives; a claim about "the strategy" does not. Draft 4's 5% allowance is not small here: 63 skipped days in five years, each avoiding a 1.1R loss, would add up to 0.17R a day to a 400-day average.

**D. A pass declared, then withdrawn.** Theorem 4 limits declared passes only if (E1) and (E2) hold for the records at that moment. If errors lean favourable and are fixed only later, false passes can be declared more often than 1/T. Withdrawal cannot undo them.

## 5. Verdicts on the claims in the review brief

| # | Claim, shortened | Verdict on Draft 4 as written | Assumptions or problem | Smallest repair |
|---|---|---|---|---|
| C1 | Limit under the conditional null | Proof given, for true results | Finite averages; decisions use only past information | State the setup in section 2 |
| C2 | Crossing-time limit | Proof given, for true results | Same | Same |
| C3 | Trades to daily total | Proof given | Needs a bounded number of trades, not stated | State it |
| C4 | Correction `exp(0.2 x D)` | Proof given, but **not usable** | `D` cannot be known or estimated here | R1: count losses only to -5R |
| C5 | Add the chance of exceeding `D` | Proof given, but **not usable** | Same | R1 |
| C6 | Early ending adds no false pass | Proof given, Theorem 2 | One registration. A retry uses its own share | None |
| C7 | Skips on known information are safe | Proof now given, Theorem 3 | Counterexample C limits what may be claimed | R4 |
| C8 | Lower records are safe | Proof given, Theorem 2 | Every losing day must be present | None |
| C9 | Limit plus the chance of any favourable error | **True but empty** | Counterexample A | R2 |
| C10 | Three registrations total 4.375% | Proof given, on condition that each single limit holds | Fails with C4 and C9 as they stand. Private tests break it | R1, R2 |
| C11 | One share for two accounts | Proof given | Scored results must be identical | None |
| C12 | A 25-session pause is safe | Proof now given, Theorem 3 | Captured inputs only. Restarted indicators must match the frozen ones closely, not checked | Warm-up check, needs approval |
| C13 | No cover for a long-run average of zero | Confirmed | | None |
| C14 | The 0.114R floor has no error limit | Confirmed | Theorem 7 gives one, at a cost in power | None |

**Overall:** C1, C2, C3, C6, C7, C8, C11, C12, C13 and C14 stand under their assumptions. C4, C5 and C9 are correct but give no usable number. So **Draft 4's headline limit, 2.5% for a first registration and 4.375% in total, is not established for its real recording process.**

## 6. Which decisions use only past information

| Decision | Uses only the past? | Why it is safe, or what it needs |
|---|---|---|
| Contract choice, from the previous day's volume | Yes | |
| Calendar exclusions | Yes | Published ahead |
| Entry, side, stop | Yes | On captured bars, or on vendor bars that match what was sent by 9:30 CT |
| Skip or pause, captured | Yes | Theorem 3 |
| Today's code dropping days after the fact | **No** | Must not be used. It can remove losing trades |
| Classifying an absent interval | **No**, made later | (E1) and (E2). Needs a fixed automatic rule |
| Recovery, termination | **No** | Safe by Theorem 2, whatever they depend on |
| Correction that lowers a result | **No** | Safe by Theorem 2 |
| Correction that raises a result | **No** | Ignored in the score, so safe |
| Check days, stops, end date | Yes | Theorem 2 |
| Choice of strategy, share and rules at registration | Yes, if scored days come later | Theorem 6 |

## 7. Captured and reconstructed inputs

| | Captured | Reconstructed |
|---|---|---|
| **Entry decision** | Known at the time by construction | Relies on the vendor's early bars equalling what was sent by 9:30 CT |
| **Ways that can fail** | A clock error, or a file altered later | Trades cancelled by the exchange later, vendor corrections, late prints |
| **Evidence that would help** | An outside timestamp | Exchange send times for each input, a record of cancelled trades, and a sample compared with a live capture |
| **Gap before entry** | No entry. Safe | Terminated. Safe, and no assumption about the gap is needed |
| **Results** | Still come from later files, so (E1) and (E2) remain | Same |
| **Shows it can be traded?** | Partly | No |

**Captured inputs fix the entry decision only.** They do not fix gaps after entry, classification errors, cost assumptions or `D`.

## 8. Realistic conditions

| Condition | Effect |
|---|---|
| Real costs or fills worse than assumed | The limit still holds for simulated results. It says nothing about real ones |
| Halt or gap past the stop | A real loss can pass -4R and ends the test. The cap at -5R keeps the limit free of `D` |
| Quiet or missing minutes | Safe if unresolved ones terminate. How often that happens is unknown |
| One-tick vendor differences | Break Draft 4's error term. Harmless under Theorem 4 if they do not lean favourable |
| Private parallel tests | Break the total limit. Cannot be detected |

## 9. Proposed repairs

None is adopted. Draft 4 is unchanged.

| # | Repair | What it does | Conflict with an earlier instruction? |
|---|---|---|---|
| **R1** | Score `max(result, -5R)` and define the claim on that basis. Keep the -4R fail rule. Report the true loss separately | Removes `D` from the error limit, which becomes at most 1/T with no unknown factor. The true average is lower than the capped one by the average expected loss beyond 5R, which is still unknown and must be stated | No |
| **R2** | Replace "no recorded result better than the truth" with (E1) and (E2) | Gives a limit with no unknown added term. The assumptions still need evidence | No |
| **R3** | Classify gaps by a fixed automatic rule, chosen before registration. No human choice after prices are known | Supports (E1) and (E2). Answers counterexample B | No |
| **R4** | Skips and pauses must be automatic and logged. Limit the claim to days entered | Answers counterexample C | No |
| **R5** | Announce a pass only after a fixed settling period, proposed 60 days, with files requested again once | Lowers the chance of announcing a pass on bad records. It does not remove it | No |
| **R6** | When a correction lowers a result, put the lower figure in the score and carry on. Withdraw a pass only if it no longer holds | Safe by Theorem 2. Under Draft 4, a one-tick correction voids the whole test | **Yes.** The owner asked for void or withdrawal. Needs approval |

## 10. Still unresolved

1. Evidence for (E1) and (E2) with this vendor.
2. How often tests would be terminated.
3. The size of expected losses beyond 5R.
4. Whether assumed adverse costs cover real MNQ fills.
5. Pass odds for the full protocol.
6. Independent review of every proof above.
