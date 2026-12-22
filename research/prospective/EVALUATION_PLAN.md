# Plan for a real evaluation

For the owner to use, if and when he decides to. **No version is chosen, nothing has been bought and nothing here can trade.**

## Before buying

1. Pick one version from [the list](TREND_COMMITTEE.md) and write down its hash.
2. Run `atom8n vault verify`.
3. Confirm with Lucid: the price, whether open losses count toward the loss limits, the payout caps, and the rules on automated trading.
4. Write down the start date and the most you will spend on attempts.

## What one evaluation can show

| Pro, one MNQ, simulated | Passes evaluation | Reaches payout |
|---|--:|--:|
| Trend committee, edge as measured | 71% | 50% |
| Half that edge | 49% | 21% |
| No edge at all | 26% | 5% |

**One pass proves little:** a strategy with no edge passes about one time in four. One failure proves little too. What a real run does show is fills, slippage and whether the rules can be followed.

## What to record

| Record | Fields |
|---|---|
| Header | Strategy, hash, account, rule version, start date |
| Signal | Date, time, side, planned entry and stop |
| Fill | Date, time, side, contracts, price, signal price, entry or exit |
| Fee | Date, kind, amount |
| Day | Closing balance, loss limit, drawdown, whether every rule was followed |
| Missed trade | Date and reason |
| Outcome | Date; passed, failed or abandoned |
| Payout received | Date and amount |

`atom8n.vault.prospective` checks and stores these in `state/prospective/`. That folder stays off GitHub, because this repository is public. Leave out account numbers.

## Rules during the evaluation

- The strategy stays frozen. The recorder refuses entries under a different hash.
- Take every signal, or record why one was missed.
- No change after a bad week. A change is a new challenger and a new evaluation.
- Real results never enter the simulated tables, and simulated payouts are never called income.
