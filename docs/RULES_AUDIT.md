# Account-rules audit

Official pages read on 2026-12-21. Every constraint this project has used, sorted by where it comes from.

## LucidDirect against LucidPro, 50K

| | LucidDirect | LucidPro |
|---|---|---|
| Evaluation | None | $3,000 profit |
| Drawdown | $2,000, trails the closing balance, locks at $50,100 | Same, in both stages |
| Daily loss limit | $1,200, soft, cannot be removed | $1,200, soft, optional at checkout |
| Profit before the first payout | $3,000 | $3,000 to pass, then at least $2,600 on a new account |
| Best day | Below 20% of cycle profit | At most 40% of cycle profit |
| Later cycles | $2,500 | $500, above a $52,100 buffer |
| Payout caps | $2,000 for the first three, then $2,500 | $2,000, then $2,500 |
| Your share | 90% | 90% |
| Minimum days | Unclear. The product page says 10, the help centre lists none | None |
| Price, undiscounted | About $515 | About $180, and $126 to reset |

**In short:** Direct removes one $3,000 hurdle and adds a strict 20% rule at almost three times the price.

Sources: [Direct account](https://support.lucidtrading.com/en/articles/12890148-luciddirect-funded-account), [Direct payouts](https://support.lucidtrading.com/en/articles/12890164-luciddirect-payout-objectives), [Direct consistency](https://support.lucidtrading.com/en/articles/12890178-luciddirect-consistency-percentage), [Direct daily loss](https://support.lucidtrading.com/en/articles/12890185-luciddirect-daily-loss-limit), [Direct drawdown](https://support.lucidtrading.com/en/articles/12890192-luciddirect-drawdown), [product page](https://lucidtrading.com/product/luciddirect-50k/), [Pro payouts](https://support.lucidtrading.com/en/articles/12890092-lucidpro-payouts). LucidPro in full: [RULES.md](RULES.md).

## Official rules, kept

Maximum loss limit, soft daily loss limit and its 60% scaling, consistency, profit goals, buffer, payout caps and split, 4 minis or 40 micros, flat by 15:45 CT, 30-day inactivity.

## Realistic execution, kept

Commissions, slippage, worst-case order of events inside a bar, no fills in halts, NQ prices standing in for MNQ.

## Internal preferences, removed from the official simulator

These are ours, not Lucid's. They remain available in `configs/risk.yaml` for paper trading.

| Preference | Value |
|---|---|
| Risk per trade | $250, and 10% of remaining room |
| Private daily stop | $500 |
| Stop trading below | $250 of room |
| Contracts | 20 micros |
| Trades per session, losses in a row | 4, 3 |
| Smaller size in high volatility | Down to half |
| Last entry and flat time | 15:30 and 15:40 CT |

## Unsupported or wrong, corrected

| Was | Problem | Now |
|---|---|---|
| An account that cannot afford a trade for 40 sessions counted as failed | Not a Lucid rule | Replaced by Lucid's own: 30 calendar days without a $1 result deletes the account |
| Paths stopped at 250 days and the rest were "unresolved" | Lucid sets no time limit | Paths run up to 750 days. Unfinished ones are reported, not failed |
| Pro was judged on passing the evaluation | Passing pays nothing | Judged on the first payout |

## Unclear, assumed the worse way

Each blocks live trading until Lucid confirms it.

- Whether open losses count toward the maximum or daily loss limit. The page says "account balance". We count them.
- Whether exactly 20% passes on Direct. We require less.
- Direct's minimum days. We use 10.
- Payout caps. Lucid's payout and account pages disagree. We apply the caps.
- Prices. Taken from reviewers who read Lucid's pricing cards, because the pages we could read show none. We use undiscounted prices.
- Whether commissions include exchange fees. Adverse costs add them.

## Added on 2026-12-22

| Item | Finding |
|---|---|
| Activation fee | None from evaluation to funded, by [Lucid's fees page](https://support.lucidtrading.com/en/articles/11404620-simulated-account-fees) |
| Resets | Not used. Every attempt is a new full-price purchase, which is the dearer assumption on Pro |
| Rule version | Every new result carries the account name, reading date and a hash of the rule file |
| Account drawdown | Now recorded: the largest fall from an account's peak, payouts not counted as losses |
| Uncertainty | Published intervals covered simulation noise only. See the [statistics audit](STATISTICS_AUDIT.md) |
| Inactivity | Modelled as 21 trading days without a trade, for Lucid's 30 calendar days |
| Left out | Taxes, platform fees and data fees |

No rule value was changed. The simulator still gives every earlier payout figure exactly.
