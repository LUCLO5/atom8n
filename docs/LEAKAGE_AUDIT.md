# Leakage audit

Ten ways a backtest can flatter itself, and what guards each one here. "Partly" means a limit remains.

| Risk | Covered | How it is checked |
|---|---|---|
| Look-ahead | Yes | Erase all data after a moment and rebuild the signals. Every earlier signal must be unchanged. Runs on every strategy. A deliberately leaky strategy is caught by the same test |
| Future data in indicators | Yes | Same test: indicators are rebuilt from the cut data. Averages and ATR use finished days or bars only |
| Higher-timeframe alignment | Yes | A 15-minute or longer bar is used only after its last minute has closed. The erase test cuts at the signal minute and the minute before |
| Same-bar execution | Yes | Entry is on a later bar than the signal. If stop and target both fall in one bar, the stop is taken |
| Contract roll | Yes | The roll uses past volume only. Prior-day figures come from the same contract, so roll gaps are not profits |
| Session and time zone | Yes | The cash open stays at 8:30 CT across clock changes. Half days are excluded. No entries during halts |
| Fills | Partly | Gaps through a stop fill at the worse price, and targets need a trade through. One-minute bars show no queue or order book |
| Commissions and slippage | Partly | Charged on both sides, at three severities. **MNQ slippage is an assumption**: the data is NQ only |
| Drawdown | Partly | The payout simulator matches a separately written reference account. Lucid's limit trails the closing balance, but whether an intraday touch ends the account is read from its help pages, not tested |
| Development and validation overlap | **Partly** | Settings are chosen on the prior four years only. But 2017-2022 has been scored in three rounds, and ideas were shaped by those scores |

The last row matters most. The 2017-2022 figures are **not independent evidence** any more. The trial count corrects for part of this, and only unseen data can settle it.

Tests: `tests/test_engine.py`, `tests/test_library2.py`, `tests/test_data.py`, `tests/test_payout.py`. Real-data check: `scripts/crosscheck_real.py`.
