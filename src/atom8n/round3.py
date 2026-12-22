"""Round 3: pre-registered experiments judged on statistics first, then on being paid under Lucid's own rules."""

from __future__ import annotations

import json
from dataclasses import asdict, replace
from typing import Any

import numpy as np

from . import stats, validation
from .config import code_fingerprint
from .costs import CostModel
from .experiments import RESULTS, verify
from .kernel import simulate as trade
from .montecarlo import DayTable, day_table, draw_days, scaled
from .orchestrator import SIM_VERSION, Research, git_head, now
from .payout import PRODUCTS, Policy, edge_scaled, simulate, summary
from .rules import RuleSet
from .strategies import REGISTRY, Strategy

NO_VOL = {"enabled": False}
POLICIES = {f"{n} MNQ": Policy(f"{n} MNQ", contracts=n) for n in (1, 2, 3)}


def tables(R: Research, t: np.ndarray, rows: np.ndarray) -> dict[str, DayTable]:
    def tb(sc: str) -> DayTable:
        return day_table(t, rows, CostModel.load(sc, R.root), R.ref, R.f.atr_pct, NO_VOL)

    b = tb("baseline")
    return {"baseline": b, "adverse": tb("adverse"), "half_edge": edge_scaled(b, 0.5), "no_edge": edge_scaled(b, 0.0)}


def payout_paths(R: Research, t: np.ndarray, rows: np.ndarray, policies: dict[str, Policy] | None = None, paths: int | None = None) -> dict[str, Any]:
    """Every product, policy and scenario on the same resampled days."""
    A, n = R.protocol["payout"], paths or R.protocol["budget"]["mc_paths"]
    idx = draw_days(len(rows), A["horizon_days"], A["block_days"], n, R.seed)
    tbs = tables(R, t, rows)
    out: dict[str, Any] = {}
    for prod, cfg in PRODUCTS.items():
        rules = RuleSet.load(cfg)
        for name, pol in (policies or POLICIES).items():
            out[f"{prod} | {name}"] = {k: summary(simulate(tb, idx, rules, pol, R.root), rules) for k, tb in tbs.items()}
    return out


def payout_gates(x: dict[str, Any], g: dict[str, float]) -> list[validation.Gate]:
    b = x["baseline"]
    return [
        validation.gate("P(payout)", b["p_payout"], g["p_payout_min"], ">="),
        validation.gate("P(account lost before payout)", b["p_fail_before_payout"], g["p_fail_before_payout_max"], "<="),
        validation.gate("P(payout) at adverse costs", x["adverse"]["p_payout"], g["adverse_p_payout_min"], ">="),
        validation.gate("P(payout) above no-edge control", b["p_payout"] - x["no_edge"]["p_payout"], g["p_payout_over_no_edge_min"], ">="),
        validation.gate("expected net cash if half the edge is real", x["half_edge"]["expected_net"], g["half_edge_expected_net_above"], ">"),
    ]


def judge(R: Research, st: Strategy, shared: dict[str, Any], eid: str, spec_commit: str) -> dict[str, Any]:
    w, g, B = R.protocol["walk_forward"], R.protocol["gates"], R.protocol["budget"]
    rows = R.year_rows(w["first_test_year"], w["last_test_year"])
    t, chosen = R.walk_forward(st)
    m = validation.metrics(t, rows, R.root, R.ref, R.seed, B["bootstrap"])
    rec: dict[str, Any] = dict(
        experiment=eid, strategy=st.name, title=st.title, at=now(), spec_commit=spec_commit, run_commit=git_head(), code=code_fingerprint(),
        protocol=R.protocol_hash, data=R.data_hash, sim_version=SIM_VERSION, configs_tried=len(st.configs()), chosen_by_year=chosen,
        final_params=R.pick(st, w["last_test_year"] - w["train_years"] + 1, w["last_test_year"]),
        oos_dates=[str(R.s.dates[rows[0]]), str(R.s.dates[rows[-1]])], oos=m, holdout="sealed", eligible_for_blind_test=False)
    if m["trades"] < 30:
        return rec | {"status": validation.INSUFFICIENT, "reasons": [f"only {m['trades']} trades"], "gates": [], "stages": {}}
    r = scaled(t, CostModel.load("baseline", R.root), R.ref)["r"]
    rec["regimes"] = validation.regimes(t, r, R.s, R.f, R.train_rows)
    d = R.daily_r(t, rows)
    dsr = stats.deflated_sharpe(d, shared["trial_sharpes"], shared["n_trials"])
    grid = [float(R.daily_r(R.trades(st, p), rows).sum()) for p in st.configs()]
    pr = R.random_direction_p(st, chosen, m["mean_r"])
    late = []
    for y, p in chosen.items():
        sig = st.generate(R.s, R.f, p)
        late.append(trade(R.s, replace(sig, intents=sig.intents[np.isin(sig.intents["row"], R.year_rows(y, y))]), st.max_trades, latency=1))
    lt = np.concatenate(late)
    top = np.sort(r)[: len(r) - int(np.ceil(0.05 * len(r)))]
    rec["robustness"] = dict(
        deflated_sharpe=dsr, spa_p=shared["spa"][st.name], grid_total_r=grid, grid_positive_share=float(np.mean([x > 0 for x in grid])),
        random_direction_p=pr, mean_r_without_best_5pct=float(top.mean()),
        one_bar_late_mean_r=float(scaled(lt, CostModel.load("baseline", R.root), R.ref)["r"].mean()) if len(lt) else None)
    v = validation.pre_holdout(m, rec["regimes"], dsr, shared["spa"][st.name], rec["robustness"]["grid_positive_share"], pr, g["statistical"])
    gates = list(v.gates)
    if gates:
        gates.append(validation.gate("mean R without the best 5% of trades", float(top.mean()), g["statistical"]["mean_r_without_best_5pct_above"], ">"))
    single = bool(gates) and all(x.ok for x in gates if "Sharpe" not in x.name and "SPA" not in x.name)
    multi = bool(gates) and all(x.ok for x in gates if "Sharpe" in x.name or "SPA" in x.name)
    rec["payout"] = payout_paths(R, t, rows)
    pg = {k: payout_gates(x, g["payout"]) for k, x in rec["payout"].items()}
    best = max(pg, key=lambda k: (sum(z.ok for z in pg[k]), rec["payout"][k]["baseline"]["p_payout"]))
    paid = all(z.ok for z in pg[best])
    rec["best_path"] = best
    rec["stages"] = {"single_strategy": single, "multiple_testing": multi, "payout": paid}
    reasons = [x.text() for x in gates if not x.ok] + v.reasons * (not gates) + [f"{best}: {x.text()}" for x in pg[best] if not x.ok]
    ok = single and multi and paid
    status = v.status if v.status == validation.INSUFFICIENT else ("ELIGIBLE" if ok else validation.FAIL)
    return rec | {"status": status, "reasons": reasons, "eligible_for_blind_test": ok,
                  "gates": [asdict(x) for x in gates] + [asdict(replace(x, name=f"{best}: {x.name}")) for x in pg[best]]}


_CTX: Any = None


def _one(a: tuple[str, str, str]) -> dict[str, Any]:
    R, shared = _CTX
    return judge(R, REGISTRY[a[1]], shared, a[0], a[2])


def run(ids: list[str], jobs: int = 2, log: Any = print) -> list[dict[str, Any]]:
    """Check every registration first, then log every trial, then judge. Refuses to judge the same experiment twice."""
    import multiprocessing as mp

    global _CTX
    specs = {e: verify(e) for e in ids}
    for e in ids:
        if (RESULTS / f"{e}.json").exists():
            raise FileExistsError(f"{e} already has a result; a new look needs a new experiment")
    R = Research(log=lambda *a: None, version=3)
    R.registered = True
    n = R.run_trials()
    shared = R.shared_tests()
    log(f"{n} new trials; {shared['n_trials']} trials counted")
    _CTX = (R, shared)
    RESULTS.mkdir(parents=True, exist_ok=True)
    out = []
    with mp.get_context("fork").Pool(jobs) as pool:
        for rec in pool.imap(_one, [(e, s["strategy"], c) for e, (s, c) in specs.items()]):
            rec["trials_counted"] = shared["n_trials"]
            (RESULTS / f"{rec['experiment']}.json").write_text(json.dumps(rec, indent=1, default=float))
            R.verdicts.add({k: rec.get(k) for k in ("experiment", "strategy", "status", "reasons", "at", "protocol", "data", "code", "spec_commit",
                                                    "run_commit", "final_params", "trials_counted", "eligible_for_blind_test")})
            p = rec.get("payout", {}).get(rec.get("best_path", ""), {}).get("baseline", {})
            log(f"{rec['experiment']} {rec['status']:<18}{rec['strategy']:<20} {rec['oos'].get('mean_r', float('nan')):+.3f}R "
                f"DSR {rec.get('robustness', {}).get('deflated_sharpe', float('nan')):.2f} payout {p.get('p_payout', float('nan')):.0%} via {rec.get('best_path')}")
            out.append(rec)
    return out
