"""One bounded research round: sixteen steps, then stop. Nothing here starts another round."""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from ..config import CONFIG_DIR, ROOT, file_sha256, fingerprint, load_yaml
from . import champions, datasets, lineage, mutate, rank, safety, trials
from .lab import Lab, from_research, gates
from .measure import measure, paired
from .store import EVENTS, Events, only_grew

ROUNDS = ROOT / "research" / "rounds"
POPULATION = ROOT / "research" / "vault" / "population.json"
ACCOUNTS = ("pro", "direct")


class LimitReached(RuntimeError):
    pass


@dataclass
class Vault:
    """Where everything lives. Tests point this at a temporary folder."""

    events: Path = EVENTS
    ledger: Path = trials.LEDGER
    challengers: Path = lineage.CHALLENGERS
    champions: Path = champions.CHAMPIONS
    rounds: Path = ROUNDS
    population: Path = POPULATION
    safe: Path = safety.SAFETY
    pin: str = safety.PINNED_LOCK
    cfg: dict[str, Any] = field(default_factory=lambda: load_yaml("vault.yaml"))
    live: bool = True  # False only in tests: skips the checks that need git

    def ev(self) -> Events:
        return Events(self.events)

    def rule_hash(self) -> str:
        return file_sha256(CONFIG_DIR / "vault.yaml")[:16]


def integrity(v: Vault, data: Path | None = None, run: bool = True) -> dict[str, Any]:
    """Steps 1 and 2. Raises on the first problem, which stops the round."""
    ev = v.ev()
    if v.live:
        for p in (v.events, v.ledger, ROOT / "research" / "verdicts.jsonl", ROOT / "research" / "holdout_log.jsonl"):
            only_grew(p)
    return {"safety": safety.verify(v.safe, v.pin, run, data), "champions": champions.verify(ev, v.champions, run, data), "trials": trials.count(ev, v.ledger)}


def limits(v: Vault, plan: dict[str, Any]) -> int:
    """Step 4. Refuse before spending anything. Returns the number of settings the plan will use."""
    L, C = v.cfg["limits"], v.cfg["challengers"]
    done = v.ev().of("ROUND_FINISHED")
    if len(done) >= L["max_rounds"]:
        raise LimitReached(f"{len(done)} rounds have run on this data, the most allowed. New data is needed, not another round")
    flat = 0
    for r in reversed(done):
        if r["improved"]:
            break
        flat += 1
    if flat >= L["max_rounds_without_improvement"]:
        raise LimitReached(f"the last {flat} rounds improved nothing. This direction is closed until there is new data")
    if any(r["round"] == plan["round"] for r in v.ev().of("ROUND_STARTED")):
        raise LimitReached(f"{plan['round']} has already started once. A second look needs a new round")
    ids = plan["challengers"]
    if len(set(ids)) != len(ids) or not ids or len(ids) > L["max_challengers_per_round"]:
        raise LimitReached(f"a round takes 1 to {L['max_challengers_per_round']} different challengers")
    n = 0
    for c in ids:
        k = len(mutate.configs(lineage.load_spec(c, v.challengers)["search_space"]))
        if k > C["max_settings"]:
            raise LimitReached(f"{c} has {k} settings, at most {C['max_settings']}")
        n += k
    if n > min(L["max_trials_per_round"], plan["trial_budget"]):
        raise LimitReached(f"{n} settings, over the budget of {min(L['max_trials_per_round'], plan['trial_budget'])}")
    return n


def registered(v: Vault, plan_path: Path, plan: dict[str, Any]) -> str:
    """The plan and every challenger must already be on GitHub, unchanged, and the ranking rule must be the one the plan names."""
    if plan["ranking_rule"] != v.rule_hash():
        raise PermissionError("configs/vault.yaml changed after this round was planned")
    for c in plan["challengers"]:
        s = lineage.load_spec(c, v.challengers)
        if s["hashes"]["changes_code"] != lineage.code_hash():
            raise PermissionError(f"{c}: the change code moved after registration")
        up = lineage.resolve(s["parent"], champions.paths(v.ev(), v.champions), s["parent_params"], v.challengers, v.safe)
        if up.digest != s["hashes"]["parent"]:
            raise PermissionError(f"{c}: its parent is not the one it was registered against")
    if not v.live:
        return "test"
    from ..experiments import pushed_commit

    for c in plan["challengers"]:
        pushed_commit(v.challengers / c / "spec.yaml")
    pushed_commit(CONFIG_DIR / "vault.yaml")
    return pushed_commit(plan_path)


def run_challenger(v: Vault, lab: Lab, cid: str, m: int, rnd: str, known: dict[str, np.ndarray]) -> tuple[dict[str, Any], dict[str, Any], np.ndarray]:
    """Steps 6 to 9 for one challenger. Every setting reaches the ledger before anything is judged."""
    spec, ev = lineage.load_spec(cid, v.challengers), v.ev()
    line = lineage.resolve(spec["parent"], champions.paths(ev, v.champions), spec["parent_params"], v.challengers, v.safe)
    grid = mutate.configs(spec["search_space"])
    tried = [line.trades(lab.s, lab.f, c) for c in grid]
    daily = [lab.bench.daily_r(t[np.isin(t["row"], lab.bench.rows)]) for t in tried]
    from ..orchestrator import now
    from ..stats import sharpe

    for c, d, t in zip(grid, daily, tried):
        trials.add({"id": fingerprint([cid, c, lab.data_id, rnd]), "strategy": cid, "params": c, "experiment": spec["experiment"], "parent": spec["parent"], "root": spec["root"], "round": rnd, "at": now(),
                    "data": lab.data_id, "trades": len(t), "sharpe_daily": sharpe(d), "note": "development data; not evidence of an edge"}, v.ledger)
    trials.mark(ev, v.ledger)
    for i, d in enumerate(daily):
        lab.later[f"{cid}#{i}"] = d
    child, chosen, final = lab.walk(line, grid, tried)
    parent = line.trades(lab.s, lab.f)
    parent = parent[np.isin(parent["row"], lab.bench.rows)]
    cd, pd = lab.bench.daily_r(child), lab.bench.daily_r(parent)
    copy = next((k for k, x in {**known, spec["parent"]: pd}.items() if np.allclose(x, cd)), None)
    met = measure(lab.bench, child)
    pm = measure(lab.bench, parent)
    met["same_period_parent"] = {"history": pm["history"], "accounts": pm["accounts"]}
    C = v.cfg["challengers"]
    vs = {p: paired(lab.bench, child, parent, p) for p in ACCOUNTS} if met["accounts"] and pm["accounts"] else {}
    better = {p: x["gain"] >= C["min_gain_dollars"] and x["p_value"] <= C["alpha"] / m for p, x in vs.items()}
    days = lab.s.dates[lab.bench.rows]
    res = {
        "id": cid, "round": rnd, "at": now(), "parent": spec["parent"], "root": spec["root"], "settings_tried": len(grid), "chosen_by_year": chosen, "final_change": final,
        "copy_of": copy, "against_parent": vs, "improved": {p: bool(b) and not copy for p, b in better.items()}, "needed_p_value": C["alpha"] / m, **met,
        "daily_r": [{str(days[i]): round(float(d[i]), 5) for i in np.flatnonzero(d)} for d in daily],
        "neighbours": float(np.mean([d.sum() > 0 for d in daily])), "random_direction_p": lab.random_direction(line, chosen, met["history"].get("mean_r", 0.0)),
    }
    return res, {"line": line, "chosen": chosen, "final": final}, cd


def regate(pop: dict[str, dict[str, Any]], daily: dict[str, np.ndarray], lab: Lab, n: int, cfg: dict[str, Any]) -> None:
    """Judge everyone again at today's trial count. Saved results stay as they were; these are current values."""
    spa = lab.spa({k: v for k, v in daily.items() if k not in lab.walk_forwards})
    for i, c in pop.items():
        dsr = lab.deflated(daily[i], n)
        c["now"] = {"deflated_sharpe": dsr, "spa_p": spa[i], "trials": n}
        c["gates"] = gates(c, lab.protocol, dsr, spa[i], c["neighbours"], c["random_direction_p"], cfg["champions"]["net_low_above"])


def order(v: Vault, ev: Events, pop: dict[str, dict[str, Any]], daily: dict[str, np.ndarray], rnd: str, drop: dict[str, str] | None = None) -> dict[str, Any]:
    """Steps 10, 11 and 13. Moves labels only: nothing is deleted, and SAFETY is not consulted or touched."""
    corr = rank.correlations(daily)
    last = {r["account"]: r for r in ev.of("RANKED")}
    out = {}
    for prod in ACCOUNTS:
        out[prod] = rank.rank({k: x for k, x in pop.items() if k not in (drop or {})}, corr, prod, v.cfg, frozenset(last.get(prod, {}).get("active", [])))
        for k, why in (drop or {}).items():
            out[prod]["archived"][k] = [why, "failed_statistics"]
        ev.add("RANKED", round=rnd, account=prod, rule=v.rule_hash(), eligible=out[prod]["eligible"], active=out[prod]["active"], leaders=out[prod]["leaders"], archived=out[prod]["archived"])
    return out


def run(plan_path: Path, v: Vault | None = None, lab: Lab | None = None, log: Callable[[str], None] = print) -> dict[str, Any]:
    v = v or Vault()
    plan = yaml.safe_load(plan_path.read_text())
    rnd, t0 = plan["round"], time.monotonic()
    log("1-2  SAFETY and champion integrity")
    check = integrity(v)
    log("3    dataset access")
    if lab is None:
        lab, _ = from_research(v.cfg, v.challengers)
    datasets.check_dates(v.ev(), lab.s.dates)
    log("4    registration and limits")
    n = limits(v, plan)
    commit = registered(v, plan_path, plan)
    ev = v.ev()
    for name in plan["datasets"]:
        datasets.access(ev, name, rnd, "challenger round")
    before = trials.mark(ev, v.ledger)
    ev.add("ROUND_STARTED", round=rnd, plan_commit=commit, settings=n, challengers=plan["challengers"], rule=v.rule_hash())
    saved = json.loads(v.population.read_text())
    pop: dict[str, dict[str, Any]] = saved["candidates"]
    days: dict[str, int] = {str(d): i for i, d in enumerate(lab.s.dates[lab.bench.rows])}
    daily = load_daily(v, days)
    results: dict[str, Any] = {}
    meta: dict[str, Any] = {}
    stopped, copies = "", 0
    log(f"5-9  {len(plan['challengers'])} challengers, {n} settings")
    for k, cid in enumerate(plan["challengers"]):
        if time.monotonic() - t0 > 60 * min(plan["max_minutes"], v.cfg["limits"]["max_runtime_minutes"]):
            stopped = f"time limit reached; {len(plan['challengers']) - k} challengers not run"
            break
        res, meta[cid], cd = run_challenger(v, lab, cid, n, rnd, daily)
        results[cid] = res
        copies += bool(res["copy_of"])
        with (v.challengers / cid / "result.json").open("x") as f:  # "x": a result is written once
            f.write(json.dumps(res, indent=1, default=float))
        pop[cid] = {**{q: res[q] for q in ("history", "robust", "regimes", "accounts", "neighbours", "random_direction_p") if q in res}, "title": cid, "kind": "challenger",
                    "root": res["root"], "parent": res["parent"], "setting": res["final_change"], "experiment": lineage.load_spec(cid, v.challengers)["experiment"], "round": rnd}
        daily[cid] = cd
        log(f"     {cid}: {'copy of ' + res['copy_of'] if res['copy_of'] else 'better than parent' if any(res['improved'].values()) else 'no reliable improvement'}")
        if copies / (k + 1) > v.cfg["limits"]["max_duplicate_share"] and k >= 1:
            stopped = "too many copies"
            break
    log("8    gates at the new trial count")
    total = trials.mark(ev, v.ledger)
    regate(pop, daily, lab, total, v.cfg)
    log("10-11 ranking and top 10%")
    never = saved.get("never_ranked", {})
    drop = never | {c: "duplicate" if r["copy_of"] else "no_improvement" for c, r in results.items() if not any(r["improved"].values())}
    table = order(v, ev, pop, daily, rnd, drop)
    log("12   champions")
    frozen = []
    for prod in ACCOUNTS:
        for i in table[prod]["order"]:
            if all(g["ok"] for g in pop[i]["gates"][prod]) and i not in champions.everything(ev):
                frozen.append(_freeze(v, ev, lab, pop, i, prod, meta.get(i)))
    log("14   ideas for a later round (not registered)")
    ideas = suggest(v, table)
    improved = [c for c, r in results.items() if any(r["improved"].values())]
    save(v, rnd, total, pop, table, daily, days, never)
    ev.add("ROUND_FINISHED", round=rnd, improved=improved, frozen=frozen, trials_before=before, trials_after=total, stopped=stopped)
    out = {"round": rnd, "plan_commit": commit, "integrity": check, "settings": n, "trials_before": before, "trials_after": total, "stopped": stopped,
           "improved": improved, "frozen": frozen, "active": {p: table[p]["active"] for p in ACCOUNTS}, "ideas": ideas, "minutes": round((time.monotonic() - t0) / 60, 1)}
    d = v.rounds / rnd
    d.mkdir(parents=True, exist_ok=True)
    (d / "summary.json").write_text(json.dumps(out, indent=1, default=float))
    (d / "REPORT.md").write_text(report(out, results))
    log("15-16 report written. Stopped.")
    return out


def load_daily(v: Vault, days: dict[str, int]) -> dict[str, np.ndarray]:
    out: dict[str, np.ndarray] = {}
    for i, x in json.loads(v.population.with_name("daily_r.json").read_text()).items():
        out[i] = np.zeros(len(days))
        for d, r in x.items():
            out[i][days[d]] = r
    return out


def save(v: Vault, rnd: str, total: int, pop: dict[str, Any], table: dict[str, Any], daily: dict[str, np.ndarray], days: dict[str, int], never: dict[str, str]) -> None:
    """The current view. It is rebuilt every round; the history is in the event log, the ledger and the result files."""
    v.population.parent.mkdir(parents=True, exist_ok=True)
    v.population.write_text(json.dumps({"round": rnd, "trials": total, "rule": v.rule_hash(), "candidates": pop, "ranking": table, "never_ranked": never}, indent=1, default=float))
    names = list(days)
    v.population.with_name("daily_r.json").write_text(json.dumps({i: {names[k]: round(float(x[k]), 5) for k in np.flatnonzero(x)} for i, x in daily.items()}))


def _freeze(v: Vault, ev: Events, lab: Lab, pop: dict[str, Any], i: str, prod: str, meta: dict[str, Any] | None) -> str:
    c = pop[i]
    years = [int(y) for y in lab.folds]
    bench = {"years": [years[0], years[-1]], "reference_price": lab.bench.ref, "seed": lab.bench.seed, "horizon_days": lab.bench.horizon, "block_days": lab.bench.block, "paths": lab.bench.cfg["paths"]}
    if meta:
        line, change, sched = meta["line"], meta["final"], meta["chosen"]
        line = lineage.Line(i, line.root, line.function, line.base_params, line.chain, line.digest, line.home, line.max_trades)
    else:
        line, change, sched = lineage.resolve(f"library:{i}", {}, c["setting"]), {}, c["schedule"]
    champions.freeze(ev, line, change, sched, prod, c["gates"][prod], {k: c[k] for k in ("history", "robust", "accounts", "now", "experiment")},
                     v.cfg["champions"]["slots_per_account"], bench, v.champions, lab.data_path)
    return f"{prod}/{i}"


def suggest(v: Vault, table: dict[str, Any], most: int = 8) -> list[dict[str, Any]]:
    """Untried single changes on protected strategies and leaders. Ideas only: each still needs a hypothesis and registration."""
    used = {(x["parent"], k) for p in v.challengers.glob("*/spec.yaml") for x in [yaml.safe_load(p.read_text())] for k in x["search_space"]}
    own = {safety.manifest(i, v.safe)["function"] for i in safety.IDS}
    extra = {i for p in ACCOUNTS for i in table[p]["leaders"]} - own
    parents = [f"safety:{i}" for i in safety.IDS] + sorted(f"library:{i}" for i in extra if not (v.challengers / i).exists())
    ops = list(mutate.OPS)
    pairs = [(p, ops[(j + k) % len(ops)]) for k in range(len(ops)) for j, p in enumerate(parents)]  # a different change for each parent
    return [{"parent": p, "change": k, "meaning": mutate.OPS[k][1]} for p, k in pairs if (p, k) not in used][:most]


def report(o: dict[str, Any], results: dict[str, Any]) -> str:
    usd = lambda x: f"{'-' if x < 0 else ''}${abs(x):,.0f}"  # noqa: E731
    L = [f"# {o['round']}", "", "Simulated results on reused 2013-2022 data. No real money, and not independent evidence.", "",
         f"- **Settings tried:** {o['settings']}. **Trials so far:** {o['trials_after']}.", f"- **Better than their parent:** {', '.join(o['improved']) or 'none'}.",
         f"- **New champions:** {', '.join(o['frozen']) or 'none'}.", *([f"- **Stopped early:** {o['stopped']}."] if o["stopped"] else []), "",
         "| Challenger | Parent | Account | Net | Parent's net | Gain | p-value | Needed | Better |", "|---|---|---|--:|--:|--:|--:|--:|---|"]
    for c, r in results.items():
        for p, x in r["against_parent"].items():
            L.append(f"| {c} | {r['parent']} | {p} | {usd(r['accounts'][p]['net'])} | {usd(r['same_period_parent']['accounts'][p]['net'])} | {usd(x['gain'])} | {x['p_value']:.3f} | {r['needed_p_value']:.4f} | {'yes' if r['improved'][p] else 'no'} |")
    L += ["", "The gain is averaged over resampled histories, so it can differ a little from the two net columns.", "", "## Ideas for a later round", "", "Not registered and not run.", "",
          *[f"- `{x['parent']}`: {x['meaning']}" for x in o["ideas"]], ""]
    return "\n".join(L)
