"""Re-derive trades with the event engine on real data and compare with the research path.

Usage: python scripts/crosscheck_real.py [protocol version, default 2]
"""

import sys

import numpy as np

from atom8n.costs import CostModel
from atom8n.engine import Engine, Sleeve
from atom8n.kernel import simulate
from atom8n.orchestrator import Research
from atom8n.risk import RiskConfig
from atom8n.rules import RuleSet

R = Research(log=lambda *a: None, version=int(sys.argv[1]) if len(sys.argv) > 1 else 2)
rows = R.year_rows(2019, 2022)
rules = RuleSet.load().override(max_loss_limit=1e9, daily_loss_limit_enabled=False, profit_target=1e9, locked_floor=1e9)
cfg = RiskConfig.load(max_daily_loss=1e9, max_consecutive_losses=99, max_trades_per_session=99, no_new_entries_after_ct="15:39")
cm, bad, total = CostModel.load("baseline", "MNQ"), 0, 0
for st in R.library:
    p = R.pick(st, 2019, 2022)
    k = simulate(R.s, st.generate(R.s, R.f, p), st.max_trades)
    k = k[np.isin(k["row"], rows)]
    e = Engine(R.s, [Sleeve(st, p)], rules, cfg, fixed_qty=1).run(rows)
    a = [(int(x["row"]), int(x["in_slot"]), int(x["out_slot"]), float(x["entry"]), float(x["exit"])) for x in k]
    b = [(x["row"], x["in_slot"], x["out_slot"], x["entry"], x["exit"]) for x in e.trades]
    net = float(np.sum((k["gross"] - cm.round_trip_points(k["entry"], k["slip_sides"])) * 2))
    ok = a == b and abs(net - sum(x["pnl"] for x in e.trades)) < 0.01
    bad += not ok
    total += len(a)
    print(f"{'ok ' if ok else 'BAD'} {st.name:<20} trades {len(a):>5} {len(b):>5}  net/MNQ {net:>10,.2f}")
print(f"{total} trades compared, {bad} strategies differ")
raise SystemExit(bad > 0)
