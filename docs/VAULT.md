# The research vault

Tests small changes to existing strategies in bounded rounds, without losing the originals or the history. **It ranks and records. It cannot make worn-out data new.**

## Commands

```bash
atom8n vault verify            # SAFETY, champions, trial count and history
atom8n vault verify --data     # also rebuild every protected trade, and the payout figures of slots 1 to 3
atom8n vault dashboard         # rewrite DASHBOARD.md
atom8n vault round --plan research/rounds/ROUND-004.yaml   # one round, then stop
```

## Labels

| Label | Meaning |
|---|---|
| SAFETY | Protected by the owner. Says nothing about quality |
| Research leader | Ranks in the top three on used data |
| Active | In the top 10% of eligible candidates |
| Frozen champion | Met every gate, then copied and locked. Three slots per account, often empty |
| Independently validated | A frozen strategy that passed one registered test on unseen data |

## One round

1. Check SAFETY, champions and history. Any problem stops the round.
2. Check that the data holds no sealed or unregistered dates.
3. Check that the plan, every challenger and the ranking rule are on GitHub and unchanged, and that the limits allow it.
4. Run each challenger. Every setting reaches the ledger before anything is judged.
5. Compare each with its unchanged parent, on the same days, costs and simulated accounts.
6. Judge every candidate again at the new trial count. Rank, archive, and freeze any that meet every gate.
7. Write the report and a list of untried ideas. Stop.

A crash uses the round up. Trials already run stay counted.

## Limits

| Limit | Value |
|---|--:|
| Settings in a round | 12 |
| Challengers in a round | 8 |
| Settings per challenger | 4 |
| Minutes | 60 |
| Rounds on the 2013-2022 data, ever | 4 |
| Rounds in a row that improve nothing | 2 |
| Share of challengers that are copies | 50% |

The last three close the direction. Only new data should reopen it.

## Better than its parent

A challenger must net at least $250 more per attempt, with a one-sided p-value of at most 0.05 divided by every setting in the round. Otherwise the parent stays and the challenger is archived.

## Ranking

The rule is [`configs/vault.yaml`](../configs/vault.yaml), and its hash is recorded with each round. Everyone is measured with one MNQ.

- **To be ranked:** 200 trades, 100 effective trades, a Sharpe ratio of 0.5, positive net at normal and higher costs, at most 75% of accounts lost before a payout, and a worst historical fall under $6,000.
- **Score:** a weighted average of percentile ranks. The heaviest weight is on the low end of the net range, then net at half the edge. Headline net is not used.
- **SAFETY is separate.** Adding or changing a slot does not change scores, eligibility or champion rules.
- **Copies:** if two candidates' daily results correlate at 0.80 or more, only the higher score is ranked.
- **Top 10%:** rounded up, so at least one stays active if anyone is eligible.

I chose the weights by judgement, knowing the earlier results. They order candidates and prove nothing.

## Adding a challenger

`atom8n.vault.lineage.create` needs a new id, a parent, a hypothesis, an expected effect and a small grid. [`make_challenger_plan.py`](../scripts/make_challenger_plan.py) shows a full example. Commit and push it with its plan before running.

Allowed changes: profit target, stop distance, trailing stop, earlier exit, volatility range, trend agreement and gap size. Anything else means adding a tested change to `vault/mutate.py`.

## Data

| Kind | Dates | Ordinary research |
|---|---|---|
| Development and reused validation | 2013-2022 | Allowed |
| Sealed holdout | 2023 to 2026-12-18 | Refused |
| Independent, not bought | 2010-06 to 2012 | Refused. Reserved for EXP-401 |
| Forward | From 2026-12-23 | Refused |

A dataset only moves from unseen to used. Renaming it does not help: overlapping dates are refused.

**One-shot test:** `vault/oneshot.py` will not register one without the strategy's hash, dates, metrics, thresholds, minimum trades and decision rule. It runs once. Then the data is marked used, whatever the result.

## Watching a frozen strategy forward

1. Freeze it, then write a plan that starts on a later day.
2. Add each day's simulated trade. Checkpoints every 25 trades.
3. The test keeps a running evidence score. A pass needs a score of 20, and checking often does not raise the 5% false-pass rate. In 3,000 simulated strategies with no edge, fewer than 5% ever passed.
4. Stop at 400 trades as inconclusive, or after a 15R loss.
5. Any change is a new challenger with a new plan.

**This is slow.** At about 87 trades a year, the trend committee would need a median of 183 trades, or about two years, if its edge is as large as measured. At half that edge it would take over nine years.

## What it does not protect against

- Someone with write access changing SAFETY, its lock and its pin in one commit. Git history would show it.
- Bias already in the choice of the protected strategies.
- A numerical library changing behaviour. The checks would catch that and stop.
