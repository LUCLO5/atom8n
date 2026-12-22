# Architecture

```
bars -> features -> strategy -> portfolio -> RISK MANAGER -> order manager -> broker -> account
                    (no size,                (sizes, approves,  (journal,       (paper)   (Lucid
                     no account)              signs)             idempotent)               rules)
```

| Module | Job |
|---|---|
| `ingest`, `data`, `calendar`, `instruments` | Read, clean, roll and grid the data |
| `features` | Causal indicators |
| `strategies/` | Turn features into order intents |
| `portfolio` | Choose between strategies that fire together. NQ and MNQ are one exposure |
| `risk` | Size, approve or refuse. Holds the kill switch |
| `oms` | Fixed order ids, SQLite journal, reconciliation |
| `brokers/` | Paper broker. NinjaTrader order-file adapter for simulation accounts, untested against NinjaTrader |
| `rules` | LucidPro account state |
| `engine` | Event-driven backtest |
| `kernel` | Fast research path, checked against `engine` |
| `costs`, `fills` | One cost model and one set of fill rules for everything |
| `montecarlo`, `stats`, `validation` | Account paths, statistics, gates |
| `vault/` | SAFETY checks, snapshots, challengers, ranking, champions, rounds and the dashboard |
| `payout` | LucidDirect and LucidPro paths from purchase to payout, official rules only |
| `experiments`, `round3` | Registration checks and the round 3 judge |
| `holdout` | The seal on 2023-2026 |
| `orchestrator` | Resumable research loop and ledgers |
| `live`, `monitoring` | Paper runner, logs, alerts, health checks |
| `reporting`, `cli` | Reports and commands |

**Why nothing bypasses risk.** A strategy returns intents with no size. The broker accepts only an approval that the risk manager issued, once. Tests cover forged, replayed and raw orders, and check that no strategy imports a broker.

**When something is uncertain, trading stops.** Stale data, a lost connection, an unknown order state or a position mismatch halts the system until a person clears it.
