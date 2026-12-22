"""Command line: atom8n <command>."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from .config import ROOT, data_dir, state_dir


def _params(st, text):  # type: ignore[no-untyped-def]
    if not text:
        return st.configs()[0]
    p = json.loads(text)
    if p not in st.configs():
        raise SystemExit(f"parameters are not in the frozen grid. Choices: {json.dumps(st.configs())}")
    return p


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="atom8n", description="NQ/MNQ research and paper trading for LucidPro 50K")
    sub = ap.add_subparsers(dest="cmd", required=True)
    x = sub.add_parser("ingest", help="import a Databento ohlcv-1m archive")
    x.add_argument("--archive", type=Path, required=True)
    sub.add_parser("rules", help="show account rules and what is still unverified")
    sub.add_parser("strategies", help="list strategies and parameter grids")
    x = sub.add_parser("backtest", help="event-driven backtest with account rules (pre-holdout dates only)")
    x.add_argument("--strategy", required=True)
    x.add_argument("--params", help="JSON; must be in the strategy's grid")
    x.add_argument("--start", default="2019-01-01")
    x.add_argument("--end", default="2022-12-31")
    x.add_argument("--root", choices=["MNQ", "NQ"], default="MNQ")
    x.add_argument("--costs", choices=["baseline", "adverse", "severe"], default="baseline")
    x = sub.add_parser("research", help="run or inspect the research loop")
    x.add_argument("action", choices=["run", "status"])
    x.add_argument("--limit", type=int, help="judge at most this many strategies, then stop")
    x.add_argument("--protocol", type=int, choices=[1, 2], default=2)
    x.add_argument("--jobs", type=int, default=1)
    x.add_argument("--rejudge", action="store_true", help="append fresh verdicts; old ones are kept")
    x = sub.add_parser("report", help="rebuild reports and RESEARCH_STATE.md")
    x.add_argument("--protocol", type=int, choices=[1, 2], default=2)
    x = sub.add_parser("paper", help="paper trading")
    x.add_argument("mode", choices=["replay", "follow", "reset"])
    x.add_argument("--strategy", default="orb")
    x.add_argument("--params")
    x.add_argument("--start", default="2022-11-01")
    x.add_argument("--end", default="2022-11-30")
    x.add_argument("--csv", type=Path, help="follow: growing CSV of ts,open,high,low,close,volume with UTC offsets")
    x.add_argument("--symbol", default="NQH7")
    x.add_argument("--prev", help="follow: prior cash open,high,low,close and prior session close")
    x = sub.add_parser("live", help="show what blocks live trading (always refuses)")
    x.add_argument("--strategy", required=True)
    x = sub.add_parser("vault", help="SAFETY, champions, ranking and bounded research rounds")
    x.add_argument("action", choices=["verify", "round", "dashboard", "status"])
    x.add_argument("--plan", type=Path, help="round: the registered plan, e.g. research/rounds/ROUND-004.yaml")
    x.add_argument("--data", action="store_true", help="verify: also rebuild every trade from the development data")
    sub.add_parser("kill", help="create the kill file; paper trading flattens and stops")
    a = ap.parse_args(argv)
    try:
        return _run(a)
    except (FileNotFoundError, PermissionError, ValueError, RuntimeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


def _run(a: argparse.Namespace) -> int:
    from .rules import RuleSet

    sessions = data_dir() / "sessions.npz"
    if a.cmd == "ingest":
        from .ingest import ingest

        rep = ingest(a.archive, sessions, ROOT / "reports" / "data_quality.json")
        print(json.dumps({k: v for k, v in rep.items() if k not in ("rolls", "degraded_dates")}, indent=1))
        return 0
    if a.cmd == "rules":
        for k, v in RuleSet.load().raw["rules"].items():
            print(f"{v['status']:<11}{k:<36}{v['value']}")
        print(f"\n{len(RuleSet.load().unverified())} unverified rules block live trading. Retrieved {RuleSet.load().raw['retrieved']}.")
        return 0
    if a.cmd == "kill":
        k = state_dir() / "paper" / "KILL"
        k.parent.mkdir(parents=True, exist_ok=True)
        k.touch()
        print(f"kill file created: {k}")
        return 0
    if a.cmd == "vault":
        return _vault(a, sessions)
    from .strategies import LIBRARIES, REGISTRY

    if a.cmd == "strategies":
        for v, s in ((v, s) for v, lib in LIBRARIES.items() for s in lib):
            print(f"v{v}  {s.name:<21}{s.origin:<10}{len(s.configs()):>3} settings  {s.title}")
        return 0
    if a.cmd in ("research", "report"):
        from .orchestrator import Research

        R = Research(version=a.protocol)
        if a.cmd == "report":
            if a.protocol == 1:
                from .reporting import build
            else:
                from .reporting_v2 import build
            print(json.dumps(build(R), indent=1))
        elif a.action == "run":
            print(f"{R.run_trials()} new trials, {R.run_judgements(a.limit, a.rejudge, a.jobs)} new verdicts. Finished; nothing is left running.")
        else:
            for r in R.latest():
                print(f"{r['status']:<18}{r['strategy']:<21}{'; '.join(r['reasons'])}")
        return 0
    if a.strategy not in REGISTRY:
        raise ValueError(f"unknown strategy {a.strategy}; see: atom8n strategies")
    st = REGISTRY[a.strategy]
    if a.cmd == "live":
        from .live import live_gate

        p = ROOT / "reports" / ("results" if st in LIBRARIES[1] else "results_v2") / f"{a.strategy}.json"
        if st in LIBRARIES[3]:
            p = next((q for q in (ROOT / "research" / "results").glob("EXP-*.json") if json.loads(q.read_text()).get("strategy") == a.strategy), p)
        print("Live trading refused:")
        for b in live_gate(json.loads(p.read_text()) if p.exists() else None, RuleSet.load()):
            print(f"  - {b}")
        return 3
    from .config import load_yaml
    from .data import Sessions
    from .engine import Engine, Sleeve
    from .risk import RiskConfig

    if a.cmd == "paper" and a.mode == "reset":
        import shutil

        shutil.rmtree(state_dir() / "paper", ignore_errors=True)
        print("paper state cleared")
        return 0
    if not sessions.exists():
        raise FileNotFoundError(f"{sessions} missing; run atom8n ingest first")
    full = Sessions.load(sessions)
    if a.cmd == "backtest":
        if a.end >= load_yaml("protocol.yaml")["partitions"]["holdout"][0]:
            raise PermissionError("those dates are inside the sealed holdout")
        rows = full.between(a.start, a.end)
        rows = rows[full.tradable[rows]]
        cut = Sessions(**{k: getattr(full, k)[: rows[-1] + 1] for k in ("dates", "symbols", "o", "h", "l", "c", "v", "prev", "tradable")})
        res = Engine(cut, [Sleeve(st, _params(st, a.params), a.root)], RuleSet.load(), RiskConfig.load(), a.costs).run(np.asarray(rows))
        ac = res.account
        print(json.dumps({
            "strategy": st.name, "root": a.root, "costs": a.costs, "account": str(ac.status), "why": ac.fail_reason,
            "balance": round(ac.balance, 2), "floor": round(ac.floor, 2), "trades": len(res.trades), "sessions": len(res.equity),
            "last_date": res.equity[-1][0], "worst_intraday_drawdown": round(ac.worst_equity_dd, 2),
            "worst_closing_drawdown": round(ac.worst_eod_dd, 2), "orders_refused": res.refusals,
            "note": "one historical path at original prices; not evidence of an edge",
        }, indent=1))
        return 0
    from .live import follow_csv, replay

    sl = Sleeve(st, _params(st, a.params))
    if a.mode == "replay":
        replay(full, sl, a.start, a.end, state_dir() / "paper")
        return 0
    if not a.csv or not a.prev:
        raise ValueError("follow needs --csv and --prev")
    follow_csv(a.csv, full, sl, state_dir() / "paper", a.symbol, [float(v) for v in a.prev.split(",")])
    return 0


def _vault(a: argparse.Namespace, sessions: Path) -> int:
    from .vault import dashboard
    from .vault import round as rounds

    v = rounds.Vault()
    if a.action == "round":
        if not a.plan:
            raise ValueError("round needs --plan")
        o = rounds.run(a.plan.resolve(), v)
        dashboard.write(v)
        print(json.dumps({k: o[k] for k in ("round", "settings", "trials_after", "improved", "frozen", "active", "stopped")}, indent=1))
        print("Commit the results. No further round will start by itself.")
        return 0
    ok = rounds.integrity(v, sessions if a.data else None)
    if a.action == "dashboard":
        dashboard.write(v, ok["safety"])
        print(f"wrote {dashboard.OUT.name}")
    elif a.action == "verify":
        for i, x in ok["safety"].items():
            print(f"ok  slot {x['slot']}  SAFETY/{i}  {x['digest'][:16]}  {x['files']} files  {', '.join(k for k, z in x['checks'].items() if z)}")
        print(f"ok  {len(ok['champions'])} champions, {ok['trials']} trials, history intact")
    else:
        P = json.loads(v.population.read_text())
        print(json.dumps({"round": P["round"], "trials": ok["trials"], "champions": len(ok["champions"]), **{k: P["ranking"][k]["leaders"] for k in rounds.ACCOUNTS}}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
