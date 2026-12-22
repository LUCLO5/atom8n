# Mathematical review of the prospective validation proposal

2026-12-22, of [PROSPECTIVE_VALIDATION.md](PROSPECTIVE_VALIDATION.md) draft 2, commit `1bf4792`. By derivation only: no simulation, enumeration, market data or code change. The assistant that wrote the proposal wrote this review, so a statistician should check it before any registration.

**Labels:** **Proved** follows from the stated conditions. **Assumption** is needed and not proved. **Unresolved** has no answer yet. **Policy** is a choice for the owner, and none is adopted here.

## Result

- **The core guarantee is proved** for the process described, under its assumptions.
- **Three statements in draft 2 were wrong or too loose** and are corrected there: which step fails under a long-run null, what the hidden-spell example shows, and how the loss correction is defined.
- **Two gaps in the rules can break the guarantee** as written: a check while an earlier day is still unresolved, and a correction that lowers a recorded result.
- **The 0.114R floor adds no statistical guarantee.** It limits the observed average only.
- **Finite enumeration** in draft 2 was an illustration. Every general claim below rests on a proof.

## 1. Filtration and daily results

**Definitions**

- Scored days are numbered `i = 1, 2, ...`. A scored day has at least one trade.
- `G_i` is everything known at the **first entry decision** of scored day `i`: all market data to that moment, all earlier results, and every project record. It includes the fact that a trade is being placed.
- `r_i` is the day's total at adverse costs. It is known before `G_(i+1)`.
- `m_i = E[r_i | G_i]`, and `A_n` is the average of `m_1` to `m_n`.
- `G_0` is everything known at registration.

| Label | Finding |
|---|---|
| **Proved** | Days without a trade can be skipped. They multiply every product by 1, and whether day `i` is traded is already in `G_i` |
| **Proved** | With several trades a day, if no single trade has a positive expected result when it is decided, then `m_i` is zero or less. This is the tower rule, with the number of trades allowed to depend on the day. The reverse is not true: a day's total can average zero or less while one of its trades is favourable |
| **Proved** | The guarantee holds for any filtration that contains the earlier results and the trade decision. But `m_i` and `A_n` differ between filtrations, so a claim about `A_n` means nothing until one is named |
| **Assumption** | Each `r_i` has a finite average |
| **Assumption** | Everything used to decide a trade is in `G_i`. No later information is used |
| **Policy** | Name the filtration above in the registration |
| **Policy** | For strategies with several trades a day, choose whether the -4R limit applies to the day or to each trade. Four ordinary full stops could reach -4R in a day. Slot 1 trades once a day, so it is unaffected |

**Corrected in draft 2:** it conditioned on when "the trade" was decided, which is not defined for a day with several trades.

## 2. Losses below -4R and -5R

Write `x+` for `x` when positive and 0 otherwise. `B_n` is the sum over days 1 to n of `E[(-5 - r_i)+ | G_i]`, the expected loss beyond 5R.

**Theorem 1, no loss beyond 5R.** If every `r_i` is at least -5, then for any T:

`P(for some n: A_n <= 0 and E_n >= T) <= 1/T`

*Proof.* For a stake `s` of 0.20 or less, `1 + s r_i` is never negative. Dividing the product of `(1 + s r_i)` by the product of `(1 + s m_i)` gives a nonnegative martingale starting at 1. Since `1 + x <= e^x`, the divisor is at most `exp(s n A_n)`, which is at most 1 when `A_n <= 0`. So at those moments `E_n` is no larger than the average of six such martingales. Ville's inequality finishes the proof. If some `m_i` is exactly -5, that day's factor at stake 0.20 is zero and stays zero, which changes nothing. ∎

**Theorem 2, any loss, with the fail rule.** Let a day below -4R end the test without a pass. Then for any fixed number `b`:

`P(for some n: A_n <= 0, B_n <= b, and the test passes at n) <= exp(0.2 b) / T`

*Proof.* Set the score to zero from the first day below -4R; a pass is then impossible, as the rule requires. For stake `s`, the day's average factor is

`E[(1 + s r_i) 1{r_i >= -4} | G_i] = 1 + s m_i - E[(1 + s r_i) 1{r_i < -4} | G_i]`

The last term helps when `r_i` is between -5 and -4, because `1 + s r_i` is not negative there. It hurts only below `-1/s`, by at most `0.2 (-5 - r_i)+`. So the average factor is at most `exp(s m_i + 0.2 E[(-5 - r_i)+ | G_i])`. Multiply over days and repeat the proof of Theorem 1 with the extra factor `exp(0.2 B_n)`. ∎

| Label | Finding |
|---|---|
| **Proved** | Losses between -4R and -5R need **no** correction |
| **Proved** | Losses below -5R need the factor `exp(0.2 b)`, where `b` caps the **running sum of conditional expectations**. If `B_n` could exceed `b`, the chance of that must be added |
| **Proved** | With results capped at -4R, Theorem 1 holds exactly, for the average of capped results. That average is never lower than the true one, so this alone does not cover the true average |
| **Assumption** | Any value of `b`. Nothing in the data establishes one |
| **Unresolved** | The size of `b`. The worst day in 2017-2022, -1.1R, gives no useful limit on rare gaps |
| **Policy** | Either state the guarantee with `b` unknown, or name a `b` in the registration and raise each threshold by `exp(0.2 b)` |

**Corrected in draft 2:** it used the plain expected loss over the test. A cap on the running conditional sum is needed. The audit's "at most 0.2 times the expected loss" is also superseded.

**Effect on the total for three registrations:** with `b` of 0.1R, 0.5R and 1R on each, 4.375% becomes 4.46%, 4.84% and 5.34%. At 1R the total passes 5% unless the thresholds are raised.

## 3. Does the crossing-time guarantee cover this exact process?

| Label | Finding |
|---|---|
| **Proved** | **Yes.** Theorems 1 and 2 hold for all `n` at once. A pass can happen only when the score is at or above T, so it lies inside the event they limit |
| **Proved** | Checking only at 100, 125 and so on, the 12-month and five-year limits, the 15R stop, the severe-cost condition, the floor, the unusable-day limit, a void and a withdrawal can only remove passes. This is true even if the decision to stop used later information |
| **Proved** | The limit holds given everything known at registration |
| **Proved** | It covers `A_n` at the check where the pass happens, not only at the first crossing |
| **Not implied** | The chance that `A_n` is zero or less **given a pass**. That needs a prior view of how likely an edge is |
| **Not implied** | Anything after the pass, or any long-run average |
| **Assumption** | The scorer computes this exact formula, with stakes fixed at registration |
| **Policy** | Rounding: a computed score must not be rounded up to reach T |

**On the wording "null".** The fixed hypothesis is "every `m_i` is zero or less". The statement about `A_n` is stronger, but `A_n` depends on what happens. It is an error guarantee at the time of a pass, not a hypothesis fixed in advance.

**Long-run null, corrected.** Draft 2 said the martingale step fails. It does not: that step holds for any pattern of `m_i`. What fails is the next one. During a good spell `A_n` is above zero, so nothing limits the score.

**Hidden spell, corrected.** Draft 2 said the chance of **passing** approaches one half. The provable statement concerns the score: if some stake has a positive average log growth in the good spell, the score reaches any threshold there eventually. So the chance of **reaching the threshold** approaches at least one half. The 15R stop and the 400-day limit lower the chance of passing by an amount not worked out.

## 4. Positive expected average versus the 0.114R floor

| | `A_n > 0` | Observed average of at least 0.114R |
|---|---|---|
| **About** | The average of conditional expectations over the watched days | The plain average of recorded results |
| **Seen directly?** | No | Yes |
| **Error limit** | 1/T, by the theorems | None |
| **What it supports** | "The trades had a positive expected result over this period" | "The results averaged at least this much" |

| Label | Finding |
|---|---|
| **Proved** | A pass gives **no** error limit for the claim "the expected average is at least 0.114R" |
| **Proved** | A score of T needs a total of at least `ln(T) / 0.2`, which is 18.4R at T = 40. So the floor is met automatically at the checks at 100, 125 and 150 days. From 175 it could matter in principle |
| **Proved** | The floor can only remove passes, so it does no harm to the guarantee |
| **Proved** | A real guarantee for a fixed level `c` is possible: use `1 + s (r_i - c)` with `c` set at registration. The same proof then limits passes while `A_n` is at or below `c`. For `c` below 1R, the daily floor of -4R and stakes up to 0.20 still keep every factor positive. The loss correction would then start at `5 - c` instead of 5R |
| **Unresolved** | A valid range for the size of `A_n` at a pass. Trying many values of `c` after the fact is not covered by this proof |
| **Unresolved** | The 0.114R figure comes from prices rescaled to 28,000. New trades would use actual prices |
| **Policy** | Keep the floor as a plain screen, drop it, or replace it with the guaranteed version. The last would need much stronger results to pass; the odds are not estimated |

## 5. Missing data and final outcomes

**Theorem 3, worse records are safe.** Suppose every recorded result is no better than the true one, and recorded results are at least -4R. Then the recorded score never exceeds the score from true results. So the guarantee for the true `A_n` still holds, **whatever caused the gaps, even if they depend on the outcome.**

*Proof.* Every factor `1 + s r` is nonnegative and rises with `r`, so each product, and their average, can only fall. A recorded crossing is therefore a true crossing. ∎

| Rule in draft 2 | Label | Finding |
|---|---|---|
| **Lost data after entry scored -4R** | **Proved**, if the true loss was no worse than -4R | Otherwise the record is better than the truth, and the test should have failed |
| | **Assumption** | That the unseen loss was no worse than -4R |
| **Later vendor flags ignored** | **Proved** | No trade is removed because of later information |
| **Input missing at 9:30: no trade** | **Assumption** | Safe only if the gap was present at 9:30 and unrelated to what followed. Files arrive later, so this cannot be shown |
| **First complete file stands** | **Assumption** | The claim is about results computed from that file. A later revision could show it was too favourable |
| **Assumed costs** | **Proved**, under a condition | It is enough that real costs are no higher than assumed **on average given `G_i`**. A long-run average is not enough |
| **Fail, void, inconclusive, withdrawn** | **Proved** | They only remove passes |
| **5% unusable limit** | **Proved** | It only removes passes |

### Two gaps that can break the guarantee

1. **Unresolved days.** Draft 2 allows 30 days to refill lost data but does not say what happens meanwhile. If later days are scored first, a pass could come before a -4R is entered. **Theorem 3 then does not apply.**
   - **Policy, recommended:** nothing after an unresolved day is scored, and no check is made, until it is settled.
2. **Corrections.** Draft 2 says a correction "leaves the score alone". If the true result was lower than recorded, the record is too favourable and the guarantee is lost.
   - **Policy, recommended:** a correction that would lower any recorded result voids the test, or withdraws the pass. One that would raise it is noted only.

### Safer options

- **Policy:** end the test without a pass if data after entry cannot be recovered. This removes the assumption about the unseen loss, at the cost of ending tests over a data fault.
- **Policy:** score a day with inputs missing at 9:30 as -4R. This is proved safe if no loss beyond 4R was possible, but it would cost many honest tests a pass. Otherwise keep "no trade" and list the assumption.

## 6. Adaptive selection and retesting

**Theorem 4, budget.** Let the thresholds 40, 80 and 160 be fixed by position. Suppose registration `k` fixes its strategy, costs and stakes using anything known at that time, and scores only later days. Then the chance that any registration passes while its own `A_n` is zero or less is at most `1/40 + 1/80 + 1/160 = 4.375%`.

*Proof.* Given everything known at registration `k`, Theorem 1 limits a false pass to `1/T_k`. Average over that information, then add the three limits. No independence is needed. ∎

With losses beyond 5R, each term is multiplied by its own `exp(0.2 b)`, as in section 2.

| Label | Finding |
|---|---|
| **Proved** | The strategy may be chosen after seeing earlier tests, their results, or market data up to registration |
| **Proved** | A retest after void or inconclusive is covered, because it uses its own share, a new score and later days only |
| **Proved** | Tests may overlap in time and be related |
| **Proved** | Both accounts can share one share **if** the scored results are identical, because it is then one event |
| **Proved** | **Decision A does not affect the budget.** Who may register is settled with information known at registration |
| **Proved** | Not refunding cancelled registrations, and closing look-alikes after a fail, are stricter than the proof needs |
| **Assumption** | Every test is registered before its first scored day, and counted. Private tests, or publishing only the best, break the bound |
| **Assumption** | The push time on GitHub is genuine |
| **Assumption** | Raising the cap follows the fixed series 320, 640 and so on. A new allocation chosen after seeing results is not covered |
| **Not covered** | Any other validation test, including EXP-401 and the sealed holdout |
| **Policy** | The three-registration cap, one further attempt per strategy, and closing look-alikes |

## 7. Decision A: exact scope

**Approved in principle by the owner on 2026-12-22.** It is an exception for registration on this route, not approval to register, build or promote anything.

**"Solely by the near-duplicate rule" must match the code.** The saved ranking gives slot 1 on Direct two labels: `duplicate` and `failed_statistics`. Only the first removed it. The code adds `failed_statistics` to any strategy that is already left out and misses a gate. It never leaves a strategy out for that reason: all nine ranked strategies on each account miss gates too.

**Proposed test for the exception, all required**

1. The strategy is not in the ranked list for that account.
2. It appears there as a near-duplicate of a ranked strategy.
3. It meets every ranking minimum.
4. It is not excluded for another reason: an invalid result, an exact copy, or no improvement over its parent.
5. It meets every other registration requirement in the proposal.

Slot 1 on Direct is the only current strategy that meets items 1 to 4 and has every other historical gate passed for its exact setting. **It is not registered, and every condition in section 9 of the proposal is still open, in whole or in part.**

- **Unresolved:** whether the owner agrees that `failed_statistics` is a label and not an exclusion. If it counts as one, the exception covers nobody.

## 8. For the owner to decide

| # | Choice | Recommendation | Needed for the guarantee? |
|--:|---|---|---|
| 1 | Stop scoring and checks while an earlier day is unresolved | Adopt | **Yes** |
| 2 | A correction that lowers a result voids the test or withdraws the pass | Adopt | **Yes** |
| 3 | Name the filtration in section 1 | Adopt | **Yes,** or `A_n` has no fixed meaning |
| 4 | Reading of `failed_statistics` for decision A | A label, not an exclusion | No |
| 5 | Unrecoverable data after entry | End the test without a pass | Removes one assumption |
| 6 | Loss correction | State `b` as unknown, in plain words, beside every result | No, but the claim must say so |
| 7 | The 0.114R floor | Keep as a screen, described as having no guarantee | No |
| 8 | -4R limit for strategies with several trades a day | Decide only if one is proposed | No |

**Pending, unchanged:** decisions B and C, and the three-registration cap.
