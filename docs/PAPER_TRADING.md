# Paper trading

Paper mode is the only mode. No strategy has been validated, so use it to test the software, not to judge a strategy.

## Replay recorded sessions

```bash
atom8n paper replay --strategy orb --start 2022-11-01 --end 2022-11-30
```

Dates from 2023 on are refused, because they would reveal the holdout.

## Follow a live file

Have your platform append each closed one-minute bar to a CSV with this header. Times mark the start of the bar and need a UTC offset.

```
ts,open,high,low,close,volume
2027-01-04T14:30:00+00:00,28125.25,28140.00,28120.50,28133.75,1840
```

```bash
atom8n paper follow --strategy orb --csv bars.csv --symbol NQH7 --prev 28010.25,28190.50,27950.00,28126.00,28131.25
```

`--prev` is the prior cash session's open, high, low and close, then the prior full session's close, all for the contract you trade. Restart the command each day with new values.

The recorded history must run up to yesterday for the indicators to be right. **At present it stops at 2022**, because later data is sealed, so `follow` refuses to start. This mode has been tested on recorded bars, not on a live platform feed.

## Safety controls

Limits are in `configs/risk.yaml`.

| Control | Default |
|---|---|
| Risk per trade | $250, and at most 10% of remaining drawdown room |
| Daily loss | $500, against Lucid's $1,200 |
| Exposure | 20 micros, NQ and MNQ combined |
| Trades per session, losses in a row | 4, 3 |
| Last entry, forced flat | 15:30 CT, 15:40 CT (Lucid closes positions at 15:45 CT) |
| Data older than 90 seconds | Halt |

- **Stop:** `atom8n kill` creates `state/paper/KILL`. Positions close on the next bar and no new ones open. Delete the file to resume.
- **Restart:** run the same command. Orders, positions and account state are restored.
- **Reset:** `atom8n paper reset`.
- **Logs:** `state/paper/events.jsonl` and `alerts.jsonl`.

## Before live trading could be considered

1. A strategy reaches PASS.
2. Lucid confirms the open rules in writing ([list](RULES_AUDIT.md)).
3. Someone builds and tests a broker adapter with position read-back.
4. Weeks of paper trading match the backtest's fills.
5. You opt in explicitly.
