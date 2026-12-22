"""Resumable research loop. Append-only ledger, frozen protocol, holdout opened at most once."""

from __future__ import annotations

import datetime as dt
import json
import subprocess
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

import numpy as np

from . import stats, validation
from .config import CONFIG_DIR, ROOT, code_fingerprint, data_dir, file_sha256, fingerprint, load_yaml
from .costs import CostModel
from .data import Sessions
from .features import Features
from .kernel import TRADE, simulate
from .montecarlo import day_table, draw_days, run_paths, scaled, summarize
from .risk import RiskConfig
from .rules import RuleSet
from .strategies import LIBRARY, REGISTRY, Strategy

RESEARCH = ROOT / "research"
RESULTS = ROOT / "reports" / "results"
SIM_VERSION = 2  # bump when trade generation changes; old ledger rows stay. See docs/AMENDMENTS.md


def now() -> str:
    return dt.datetime.now(dt.UTC).isoformat(timespec="seconds")


def git_head() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


class Ledger:
    """One JSON object per line. Records are only ever added."""

    def __init__(self, path: Path) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        self.rows = [json.loads(x) for x in path.read_text().splitlines() if x] if path.exists() else []

    def add(self, rec: dict[str, Any]) -> None:
        self.rows.append(rec)
        with self.path.open("a") as f:
            f.write(json.dumps(rec, default=float) + "\n")


class Research:
    def __init__(self, data: Path | None = None, log: Any = print) -> None:
        self.log = log
        self.protocol = load_yaml("protocol.yaml")
        self.protocol_hash = file_sha256(CONFIG_DIR / "protocol.yaml")[:16]
        path = data or data_dir() / "sessions.npz"
        if not path.exists():
            raise FileNotFoundError(f"{path} not found; run: atom8n ingest --archive <databento zip>")
        self.data_hash = file_sha256(path)[:16]
        self._full = Sessions.load(path)
        P = self.protocol["partitions"]
        end = self._full.between("1900-01-01", P["validation"][1])[-1]
        # Research code sees a copy that ends before the holdout begins: it cannot leak what it does not have.
        self.s = Sessions(**{k: getattr(self._full, k)[: end + 1] for k in
                             ("dates", "symbols", "o", "h", "l", "c", "v", "prev", "tradable")})
        self.f = Features(self.s)
        self.ref, self.root = float(self.protocol["pricing"]["reference_price"]), self.protocol["pricing"]["root"]
        self.trials = Ledger(RESEARCH / "ledger.jsonl")
        self.opened = Ledger(RESEARCH / "holdout_openings.jsonl")
        self.verdicts = Ledger(RESEARCH / "verdicts.jsonl")
        self.cache = data_dir() / "cache"
        self.cache.mkdir(parents=True, exist_ok=True)
        self.seed = int(self.protocol["seed"])
        tr, va = P["train"], P["validation"]
        self.train_rows = self._rows(self.s, *tr)
        self.pre_rows = self._rows(self.s, tr[0], va[1])

    @staticmethod
    def _rows(s: Sessions, a: str, b: str) -> np.ndarray:
        r = s.between(a, b)
        return r[s.tradable[r]]

    def year_rows(self, a: int, b: int) -> np.ndarray:
        return self._rows(self.s, f"{a}-01-01", f"{b}-12-31")

    # ---- stage A: every configuration, pre-holdout data only -------------------------------
    def trial_id(self, st: Strategy, p: dict[str, Any]) -> str:
        return fingerprint([st.name, p, self.data_hash, self.protocol_hash, SIM_VERSION])

    def trades(self, st: Strategy, p: dict[str, Any]) -> np.ndarray:
        path = self.cache / f"{self.trial_id(st, p)}.npy"
        if path.exists():
            return np.load(path)
        t = simulate(self.s, st.generate(self.s, self.f, p), st.max_trades)
        np.save(path, t)
        return t

    def run_trials(self) -> int:
        done = {r["id"] for r in self.trials.rows}
        total = sum(len(st.configs()) for st in LIBRARY)
        if total > self.protocol["budget"]["max_configs"]:
            raise RuntimeError(f"{total} configurations exceed the frozen budget")
        n = 0
        for st in LIBRARY:
            for p in st.configs():
                tid = self.trial_id(st, p)
                if tid in done:
                    continue
                t = self.trades(st, p)
                rec: dict[str, Any] = dict(id=tid, sim_version=SIM_VERSION, at=now(), strategy=st.name, params=p, data=self.data_hash,
                                           protocol=self.protocol_hash, code=code_fingerprint(), commit=git_head())
                for name, rows in (("train", self.train_rows), ("validation", self._rows(self.s, *self.protocol["partitions"]["validation"]))):
                    x = t[np.isin(t["row"], rows)]
                    m = validation.metrics(x, rows, self.root, self.ref, self.seed, 200)
                    rec[name] = {k: m.get(k) for k in ("trades", "gross_mean_r", "mean_r", "profit_factor", "sharpe_daily", "t_stat", "max_dd_r", "adverse_mean_r")}
                rec["note"] = "in-sample record; not evidence of an edge"
                self.trials.add(rec)
                n += 1
                self.log(f"trial {st.name} {p} val mean R {rec['validation']['mean_r']}")
        return n

    # ---- stage B: walk-forward per family ------------------------------------------------------
    def daily_r(self, t: np.ndarray, rows: np.ndarray, scenario: str = "baseline") -> np.ndarray:
        x = t[np.isin(t["row"], rows)]
        if not len(x):
            return np.zeros(len(rows))
        return validation.daily(x, scaled(x, CostModel.load(scenario, self.root), self.ref)["r"], rows)[0]

    def pick(self, st: Strategy, y0: int, y1: int) -> dict[str, Any]:
        rows = self.year_rows(y0, y1)[: -int(self.protocol["purge_days"])]
        return max(st.configs(), key=lambda p: stats.t_stat(self.daily_r(self.trades(st, p), rows)))

    def walk_forward(self, st: Strategy) -> tuple[np.ndarray, dict[int, dict[str, Any]]]:
        w = self.protocol["walk_forward"]
        parts, chosen = [], {}
        for y in range(w["first_test_year"], w["last_test_year"] + 1):
            p = chosen[y] = self.pick(st, y - w["train_years"], y - 1)
            t = self.trades(st, p)
            parts.append(t[np.isin(t["row"], self.year_rows(y, y))])
        return np.concatenate(parts) if parts else np.zeros(0, TRADE), chosen

    def random_direction_p(self, st: Strategy, chosen: dict[int, dict[str, Any]], actual: float) -> float:
        """Same entries, same risk, coin-flip direction. How often does luck do at least as well?"""
        rng = np.random.default_rng(self.seed)
        sims: list[Any] = []
        for y, p in chosen.items():
            sig = st.generate(self.s, self.f, p)
            keep = np.isin(sig.intents["row"], self.year_rows(y, y))
            sims.append(replace(sig, intents=sig.intents[keep]))
        cm, hits, reps = CostModel.load("baseline", self.root), 0, self.protocol["budget"]["random_benchmark"]
        for _ in range(reps):
            r = [scaled(simulate(self.s, g, st.max_trades, flip=rng.choice([-1, 1], len(g.intents))), cm, self.ref)["r"]
                 for g in sims if len(g.intents)]
            hits += np.concatenate(r).mean() >= actual
        return (hits + 1) / (reps + 1)

    def account_sims(self, t: np.ndarray, rows: np.ndarray, atr: np.ndarray, risk_dollars: float | None = None) -> dict[str, Any]:
        A, rules, reps = self.protocol["account_simulation"], RuleSet.load(), self.protocol["budget"]["mc_paths"]
        base_cfg = RiskConfig.load()
        idx_e = draw_days(len(rows), A["eval_horizon_days"], A["block_days"], reps, self.seed)
        idx_f = draw_days(len(rows), A["funded_horizon_days"], A["block_days"], reps, self.seed + 1)

        def table(sc: str):  # type: ignore[no-untyped-def]
            return day_table(t, rows, CostModel.load(sc, self.root), self.ref, atr, base_cfg.vol_scale)

        def cfg(x: float) -> RiskConfig:
            return replace(base_cfg, max_risk_per_trade=x, risk_fraction_of_buffer=min(0.5, x / 2000 * 1.0),
                           max_daily_loss=max(base_cfg.max_daily_loss, 2 * x))

        tb = table("baseline")
        sizes = {}
        for x in A["risk_grid"]:
            r = summarize(run_paths(tb, idx_e, rules, cfg(x), self.root), "evaluation", rules)
            sizes[x] = {k: r[k] for k in ("p_pass", "p_fail_effective", "p_unresolved", "share_of_signals_not_taken", "days_to_pass")}
        if risk_dollars is None:
            risk_dollars = max(sizes, key=lambda k: (sizes[k]["p_pass"], -sizes[k]["p_fail_effective"]))
        c = cfg(risk_dollars)
        gross_r = float(np.nanmean(tb.gross / tb.risk)) if len(t) else 0.0
        flat = replace(tb, net=tb.net - gross_r * tb.risk)
        out: dict[str, Any] = {"risk_dollars": risk_dollars, "size_sensitivity": sizes}
        for name, x in (("baseline", tb), ("adverse", table("adverse")), ("severe", table("severe")), ("no_edge", flat)):
            out[name] = {
                "evaluation": summarize(run_paths(x, idx_e, rules, c, self.root), "evaluation", rules),
                "funded": summarize(run_paths(x, idx_f, rules, c, self.root, "funded"), "funded", rules),
            }
        no_dll = rules.override(daily_loss_limit_enabled=False)
        soft = rules.override(mll_counts_unrealized=False, dll_counts_unrealized=False)
        out["rule_sensitivity"] = {
            "without_daily_loss_limit": summarize(run_paths(tb, idx_e, no_dll, c, self.root), "evaluation", rules)["p_pass"],
            "if_open_losses_do_not_count": summarize(run_paths(tb, idx_e, soft, c, self.root), "evaluation", rules)["p_pass"],
        }
        return out

    def shared_tests(self) -> dict[str, Any]:
        """Family-wise statistics across every configuration and every walk-forward series."""
        w = self.protocol["walk_forward"]
        rows = self.year_rows(w["first_test_year"], w["last_test_year"])
        cols, names = [], []
        for st in LIBRARY:
            cols.append(self.daily_r(self.walk_forward(st)[0], rows))
            names.append(st.name)
        for st in LIBRARY:
            cols += [self.daily_r(self.trades(st, p), rows) for p in st.configs()]
        m = np.column_stack(cols)
        p = stats.spa_test(m, np.random.default_rng(self.seed), self.protocol["budget"]["bootstrap"])
        k = m[:, len(names):]
        sd = k.std(0, ddof=1)
        sh = np.divide(k.mean(0), sd, out=np.zeros(k.shape[1]), where=sd > 0)
        return {"spa": dict(zip(names, map(float, p))), "trial_sharpes": sh, "n_trials": k.shape[1], "best_p": float(p.min())}

    def judge(self, st: Strategy, shared: dict[str, Any]) -> dict[str, Any]:
        w, g, B = self.protocol["walk_forward"], self.protocol["gates"], self.protocol["budget"]
        rows = self.year_rows(w["first_test_year"], w["last_test_year"])
        t, chosen = self.walk_forward(st)
        final = self.pick(st, w["last_test_year"] - w["train_years"] + 1, w["last_test_year"])
        rec: dict[str, Any] = dict(strategy=st.name, title=st.title, origin=st.origin, source=st.source, at=now(),
                                   protocol=self.protocol_hash, data=self.data_hash, code=code_fingerprint(), commit=git_head(),
                                   configs_tried=len(st.configs()), chosen_by_year=chosen, final_params=final,
                                   oos_dates=[str(self.s.dates[rows[0]]), str(self.s.dates[rows[-1]])], holdout_opened=False)
        m = rec["oos"] = validation.metrics(t, rows, self.root, self.ref, self.seed, B["bootstrap"])
        if not len(t):
            return rec | {"status": validation.INSUFFICIENT, "reasons": ["no trades"], "gates": []}
        r = scaled(t, CostModel.load("baseline", self.root), self.ref)["r"]
        rec["regimes"] = validation.regimes(t, r, self.s, self.f, self.train_rows)
        dsr = stats.deflated_sharpe(self.daily_r(t, rows), shared["trial_sharpes"], shared["n_trials"])
        grid = [float(self.daily_r(self.trades(st, p), rows).sum()) for p in st.configs()]
        nb = float(np.mean([x > 0 for x in grid]))
        pr = self.random_direction_p(st, chosen, m["mean_r"])
        late = []
        for y, p in chosen.items():
            sig = st.generate(self.s, self.f, p)
            late.append(simulate(self.s, replace(sig, intents=sig.intents[np.isin(sig.intents["row"], self.year_rows(y, y))]), st.max_trades, latency=1))
        lt = np.concatenate(late)
        rec["robustness"] = dict(deflated_sharpe=dsr, spa_p=shared["spa"][st.name], grid_total_r=grid, grid_positive_share=nb,
                                 random_direction_p=pr,
                                 one_bar_late_mean_r=float(scaled(lt, CostModel.load("baseline", self.root), self.ref)["r"].mean()) if len(lt) else None)
        rec["account"] = self.account_sims(t, rows, self.f.atr_pct)
        v = validation.pre_holdout(m, rec["regimes"], dsr, shared["spa"][st.name], nb, pr, g["pre_holdout"])
        gates, reasons, status = list(v.gates), list(v.reasons), v.status
        if status == "CLEARED":
            h = self.open_holdout(st, final, rec["account"]["risk_dollars"])
            rec |= {"holdout_opened": True, "holdout": h["metrics"], "holdout_account": h["account"]}
            hv, av = validation.holdout(h["metrics"], g["holdout"]), validation.account(h["account"], g["account"])
            gates += hv.gates + av.gates
            reasons += hv.reasons + av.reasons
            status = validation.FAIL if reasons else validation.PASS
            if status == validation.PASS and self.root == "MNQ":
                status = validation.UNVERIFIED
                reasons = ["clears every gate on NQ prices, but MNQ fills cannot be verified without MNQ data"]
        rec |= {"status": status, "reasons": reasons, "gates": [asdict(x) for x in gates]}
        return rec

    def open_holdout(self, st: Strategy, p: dict[str, Any], risk_dollars: float) -> dict[str, Any]:
        """One look per strategy per protocol, logged before the result is computed."""
        key = dict(strategy=st.name, protocol=self.protocol_hash, data=self.data_hash)
        for r in self.opened.rows:
            if all(r[k] == v for k, v in key.items()) and r["params"] != p:
                raise PermissionError(f"holdout already opened for {st.name} with other parameters; a new untouched period is required")
        if not any(all(r[k] == v for k, v in (key | {"params": p}).items()) for r in self.opened.rows):
            self.opened.add(key | {"params": p, "at": now(), "commit": git_head()})
        s, f = self._full, Features(self._full)
        rows = self._rows(s, *self.protocol["partitions"]["holdout"])
        t = simulate(s, st.generate(s, f, p), st.max_trades)
        t = t[np.isin(t["row"], rows)]
        np.save(self.cache / f"holdout-{st.name}.npy", t)
        m = validation.metrics(t, rows, self.root, self.ref, self.seed, self.protocol["budget"]["bootstrap"])
        r = scaled(t, CostModel.load("baseline", self.root), self.ref)["r"]
        m["regimes"] = validation.regimes(t, r, s, f, self.train_rows) if len(t) else {}
        return {"metrics": m, "account": self.account_sims(t, rows, f.atr_pct, risk_dollars)}

    def run_judgements(self, limit: int | None = None, rejudge: bool = False) -> int:
        have = set() if rejudge else {(r["strategy"], r["protocol"], r["data"]) for r in self.verdicts.rows}
        todo = [st for st in LIBRARY if (st.name, self.protocol_hash, self.data_hash) not in have]
        if not todo:
            return 0
        shared = self.shared_tests()
        self.log(f"library-wide best family-wise p = {shared['best_p']:.3f} over {shared['n_trials']} configurations")
        RESULTS.mkdir(parents=True, exist_ok=True)
        for st in todo[:limit]:
            rec = self.judge(st, shared)
            (RESULTS / f"{st.name}.json").write_text(json.dumps(rec, indent=1, default=float))
            self.verdicts.add({k: rec.get(k) for k in ("strategy", "status", "reasons", "at", "protocol", "data", "code", "commit", "final_params", "holdout_opened")})
            self.log(f"{rec['status']:<18}{st.name:<22} OOS mean R {rec['oos'].get('mean_r', float('nan')):+.3f}")
        return len(todo[:limit])

    def latest(self) -> list[dict[str, Any]]:
        out = []
        for st in LIBRARY:
            p = RESULTS / f"{st.name}.json"
            if p.exists():
                r = json.loads(p.read_text())
                if r["protocol"] == self.protocol_hash and r["data"] == self.data_hash:
                    out.append(r)
        return out


def strategy(name: str) -> Strategy:
    return REGISTRY[name]
