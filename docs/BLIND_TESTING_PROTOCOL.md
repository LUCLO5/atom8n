# Blind-testing protocol

In force from round 3. The numbers live in [`configs/protocol_v3.yaml`](../configs/protocol_v3.yaml).

## Data

| Period | Role | Status |
|---|---|---|
| 2013-2018 | Development | Seen many times |
| 2019-2022 | Validation | **Reused.** Rounds 1 and 2 examined it. For any idea those results influenced, it is development data |
| 2017-2022 | Walk-forward scoring | Each year uses settings chosen on the four years before it. Also reused |
| 2023-01-01 to 2026-12-18 | Blind holdout | **Sealed.** No strategy has ever been run on it |

No clean validation period is left before 2023. That is why the trial count is never reset, and why a pass here only earns a blind test.

## How the seal works

1. Ingestion drops every bar from 2023 on before computing anything. The research data file does not contain the holdout.
2. The loader refuses any file that does.
3. Unsealing needs all of these: an experiment marked eligible, its specification on GitHub, no earlier unsealing, and the owner's approval in a fixed sentence.
4. The access log is written before the data is released.

The original archive still holds those years, so this prevents accidents. It is not protection against someone determined.

What has been seen of the holdout is listed in [`research/holdout_log.jsonl`](../research/holdout_log.jsonl): yearly median price and daily range from a data check, and the current index level. No returns or strategy results.

## One experiment

1. **Register.** Write `research/experiments/EXP-nnn.yaml`: hypothesis, rules, grid, sizing, costs, tests, success and rejection criteria, and a hash of the strategy's code.
2. **Push.** The runner checks that the file is on GitHub and unchanged, and that the code matches the hash. Otherwise it stops.
3. **Run once.** Every setting goes into `research/ledger.jsonl`. A second judgement of the same experiment is refused.
4. **Record.** Results go to `research/results/`, with the specification's commit and the code's commit.
5. **Change nothing.** A new idea, setting or criterion is a new experiment.

## Bar for a blind test

All of the following, on walk-forward trades:

- Every single-strategy gate from rounds 1 and 2.
- New: still profitable without the best 5% of trades.
- Deflated Sharpe probability of at least 0.95, and a family-wise p-value of at most 0.10, counting every trial ever run.
- On LucidDirect or LucidPro, with one fixed policy: at least 60% chance of being paid, at most 35% of losing the account first, at least 50% paid at adverse costs, at least 10 points above a no-edge control, and positive expected cash if only half the edge is real.

## The blind test

One strategy, one setting, one sizing policy, written down first. It passes if the 90% interval is above zero, the profit factor is at least 1.05 and it survives adverse costs. Pass or fail, the holdout is then used up and marked so. Anything later needs a new unseen period, most likely forward paper trading.
