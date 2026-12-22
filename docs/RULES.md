# LucidPro 50K rules

Read from Lucid's help centre on 2026-12-21. Generated from `configs/lucidpro50k.yaml`. Rules change, so check again before you buy.

**VERIFIED** means an official page states it. **UNVERIFIED** means the page is silent or contradicts another. The value shown is then our cautious assumption, and it blocks live trading.

| Rule | Value | Status | Source | Note |
|---|---|---|---|---|
| profit target | 3000 | VERIFIED | [eval](https://support.lucidtrading.com/en/articles/12890029-lucidpro-evaluation-account) |  |
| max loss limit | 2000 | VERIFIED | [eval](https://support.lucidtrading.com/en/articles/12890029-lucidpro-evaluation-account) |  |
| drawdown type | eod_trailing | VERIFIED | [drawdown](https://support.lucidtrading.com/en/articles/12890136-lucidpro-drawdown) |  |
| initial trail balance | 52100 | VERIFIED | [drawdown](https://support.lucidtrading.com/en/articles/12890136-lucidpro-drawdown) |  |
| locked floor | 50100 | VERIFIED | [drawdown](https://support.lucidtrading.com/en/articles/12890136-lucidpro-drawdown) |  |
| mll counts unrealized | True | UNVERIFIED | [drawdown](https://support.lucidtrading.com/en/articles/12890136-lucidpro-drawdown) | Page says a breach occurs when the account balance reaches the MLL. It does not say whether open losses count. We assume they do (worst case). |
| daily loss limit enabled | True | VERIFIED | [customization](https://support.lucidtrading.com/en/articles/16226068-lucidpro-customization) | Chosen at checkout and fixed for the life of the account. ON is cheaper. Set false if you buy without it. |
| daily loss limit | 1200 | VERIFIED | [dll](https://support.lucidtrading.com/en/articles/12890122-lucidpro-daily-loss-limit) |  |
| daily loss limit is soft | True | VERIFIED | [dll](https://support.lucidtrading.com/en/articles/12890122-lucidpro-daily-loss-limit) |  |
| scaling dll fraction | 0.6 | VERIFIED | [dll](https://support.lucidtrading.com/en/articles/12890122-lucidpro-daily-loss-limit) | After an EOD close above 52,100 the DLL becomes 60% of peak EOD profit and only rises. |
| dll counts unrealized | True | UNVERIFIED | [dll](https://support.lucidtrading.com/en/articles/12890122-lucidpro-daily-loss-limit) | Page is silent. Conservative assumption. |
| min trading days eval | 0 | VERIFIED | [eval](https://support.lucidtrading.com/en/articles/12890029-lucidpro-evaluation-account) | The page lists passing in one day as a feature. |
| consistency eval | none | VERIFIED | [consistency](https://support.lucidtrading.com/en/articles/12890109-lucidpro-consistency-percentage) | Requirement applies only during the funded stage. |
| consistency funded | 0.4 | VERIFIED | [consistency](https://support.lucidtrading.com/en/articles/12890109-lucidpro-consistency-percentage) |  |
| max minis | 4 | VERIFIED | [eval](https://support.lucidtrading.com/en/articles/12890029-lucidpro-evaluation-account) |  |
| max micros | 40 | VERIFIED | [eval](https://support.lucidtrading.com/en/articles/12890029-lucidpro-evaluation-account) |  |
| micros per mini | 10 | VERIFIED | [eval](https://support.lucidtrading.com/en/articles/12890029-lucidpro-evaluation-account) |  |
| news trading allowed | True | VERIFIED | [permitted](https://support.lucidtrading.com/en/articles/11404728-permitted-activities) | Prohibition applies to LucidDaily only. |
| flatten time ct | 15:45 | VERIFIED | [times](https://support.lucidtrading.com/en/articles/11404729-allowed-trading-times) | 4:45 PM Eastern; open positions are auto-closed and that is not a breach. |
| session open ct | 17:00 | VERIFIED | [times](https://support.lucidtrading.com/en/articles/11404729-allowed-trading-times) |  |
| automation allowed | True | VERIFIED | [permitted](https://support.lucidtrading.com/en/articles/11404728-permitted-activities) |  |
| hft prohibited | True | VERIFIED | [hft](https://support.lucidtrading.com/en/articles/11404736-prohibited-high-frequency-trading) |  |
| microscalp seconds | 5 | VERIFIED | [microscalping](https://support.lucidtrading.com/en/articles/11404742-prohibited-microscalping) | Flagged when over 50% of profit comes from trades held 5 seconds or less. |
| inactivity days | 30 | VERIFIED | [inactivity](https://support.lucidtrading.com/en/articles/11404632-inactivity-policy) |  |
| hedging prohibited | True | VERIFIED | [hedging](https://support.lucidtrading.com/en/articles/11404734-prohibited-hedging) | Long NQ and short MNQ in one account is permitted by the page; this system forbids it anyway. |
| payout buffer balance | 52100 | VERIFIED | [payouts](https://support.lucidtrading.com/en/articles/12890092-lucidpro-payouts) |  |
| payout min cycle profit | 500 | VERIFIED | [payouts](https://support.lucidtrading.com/en/articles/12890092-lucidpro-payouts) |  |
| payout min request | 500 | VERIFIED | [payouts](https://support.lucidtrading.com/en/articles/12890092-lucidpro-payouts) |  |
| payout caps | [2000, 2500] | UNVERIFIED | [payouts](https://support.lucidtrading.com/en/articles/12890092-lucidpro-payouts) | The payouts page lists caps of 2,000 then 2,500, but the funded-account page advertises no simulated payout caps. We use the caps. |
| payout goals | [500, 500] | VERIFIED | [payouts](https://support.lucidtrading.com/en/articles/12890092-lucidpro-payouts) |  |
| consistency strict | False | VERIFIED | [payouts](https://support.lucidtrading.com/en/articles/12890092-lucidpro-payouts) |  |
| max payouts | 5 | UNVERIFIED | [live](https://support.lucidtrading.com/en/articles/16558826-new-live-structure) | Payout 5 is the maximum level. Lucid may move an account to live review sooner. |
| min trading days | 0 | VERIFIED | [payouts](https://support.lucidtrading.com/en/articles/12890092-lucidpro-payouts) | None listed. |
| payout split | 0.9 | VERIFIED | [payouts](https://support.lucidtrading.com/en/articles/12890092-lucidpro-payouts) |  |
| commission per side | {'NQ': 1.75, 'MNQ': 0.5} | VERIFIED | [commissions](https://support.lucidtrading.com/en/articles/11508978-approved-products-and-commissions) |  |
| commission includes exchange fees | True | UNVERIFIED | [commissions](https://support.lucidtrading.com/en/articles/11508978-approved-products-and-commissions) | The page does not say. The adverse and severe cost scenarios add exchange fees on top. |
| purchase price | 180 | UNVERIFIED | [fees](https://support.lucidtrading.com/en/articles/11404620-simulated-account-fees) | Undiscounted price with the daily loss limit on, reported by several reviewers who read Lucid's pricing cards in December 2026. |
| reset price | 126 | UNVERIFIED | [fees](https://support.lucidtrading.com/en/articles/11404620-simulated-account-fees) | Reported the same way. |
| api access | none | UNVERIFIED | [platforms](https://support.lucidtrading.com/en/articles/11404614-supported-platforms) | The platforms page lists NinjaTrader, Tradovate, TradingView (CQG) and several Rithmic front ends. It says nothing about direct API access. |

## How the drawdown works

- The floor starts at $48,000. After each session it moves to the highest closing balance minus $2,000. It never falls.
- Once a close reaches $52,100 the floor locks at $50,100.
- Open profit never moves the floor.
- We assume an open loss that touches the floor ends the account. Lucid does not say.

## Evaluation and funded stage

| | Evaluation | Funded |
|---|---|---|
| Goal | $3,000 profit | Payouts |
| Drawdown and size limits | Same | Same |
| Consistency | None | Best day at most 40% of cycle profit |
| Payout | n/a | Balance of $52,600 or more, $500 cycle profit, 90% to you |

## Prohibited

- High-frequency trading. No numeric threshold is given.
- Microscalping: over half of profit from trades held five seconds or less.
- Hedging across accounts, users or firms, including NQ against ES.
- Exploiting simulated fills, system errors or delays ([source](https://support.lucidtrading.com/en/articles/11404732-trade-with-integrity)).

## Ask Lucid before going live

- **mll counts unrealized.** Page says a breach occurs when the account balance reaches the MLL. It does not say whether open losses count. We assume they do (worst case).
- **dll counts unrealized.** Page is silent. Conservative assumption.
- **payout caps.** The payouts page lists caps of 2,000 then 2,500, but the funded-account page advertises no simulated payout caps. We use the caps.
- **max payouts.** Payout 5 is the maximum level. Lucid may move an account to live review sooner.
- **commission includes exchange fees.** The page does not say. The adverse and severe cost scenarios add exchange fees on top.
- **purchase price.** Undiscounted price with the daily loss limit on, reported by several reviewers who read Lucid's pricing cards in December 2026.
- **reset price.** Reported the same way.
- **api access.** The platforms page lists NinjaTrader, Tradovate, TradingView (CQG) and several Rithmic front ends. It says nothing about direct API access.
