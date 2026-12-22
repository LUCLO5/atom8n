"""Markdown view of SAFETY, the vault and the evidence. Built only from saved files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from ..config import ROOT
from ..experiments import RESULTS
from . import champions, datasets, lineage, oneshot, rank, safety, trials
from .round import ACCOUNTS, Vault

OUT = ROOT / "DASHBOARD.md"
NAME = {"pro": "LucidPro 50K", "direct": "LucidDirect 50K"}


def usd(x: float | None) -> str:
    return "n/a" if x is None else f"{'-' if x < 0 else ''}${abs(x):,.0f}"


def pct(x: float | None) -> str:
    return "n/a" if x is None else f"{100 * x:.0f}%"


def rng(x: list[float], f: Any = usd) -> str:
    return f"{f(x[0])} to {f(x[1])}"


def row(i: str, c: dict[str, Any], prod: str, score: float | None) -> str:
    a = c["accounts"][prod]
    g = c["gates"][prod]
    return (f"| {c['title']} (`{i}`) | {'' if score is None else f'{score:.0f}'} | {pct(a['p_pass'])} | {pct(a['p_payout'])} ({rng(a['p_payout_90'], pct)}) | {pct(a['p_lost'])} | {usd(a['net'])} ({rng(a['net_90'])}) | "
            f"{usd(a['net_adverse'])} | {usd(a['net_half_edge'])} | {usd(a['drawdown']['median'])} / {usd(a['drawdown']['p95'])} | {sum(x['ok'] for x in g)}/{len(g)} |")


def own_gates(sid: str, folder: Path = RESULTS) -> dict[str, Any] | None:
    """Gates evaluated for this exact protected setting. Never borrowed from a ranked strategy with a similar name."""
    found = [x for p in sorted(folder.glob("EXP-*.json")) for x in [json.loads(p.read_text())] if x.get("safety_id") == sid and "gates" in x]
    return found[-1] if found else None


def missed(gates: dict[str, list[dict[str, Any]]]) -> str:
    miss = {p: [g["name"] for g in gates[p] if not g["ok"]] for p in ACCOUNTS}
    both = [g for g in miss["pro"] if g in miss["direct"]]
    return f"{'; '.join(both) or 'none in common'}." + "".join(f" {NAME[p]} also: {'; '.join(x for x in miss[p] if x not in both)}." for p in ACCOUNTS if set(miss[p]) - set(both))


HEAD = ["| Strategy | Score | Passes evaluation | Reaches payout (90%) | Lost first | Net per attempt (90%) | Net, higher costs | Net, half edge | Drawdown, median / 95th | Gates met |", "|---|--:|--:|---|--:|---|--:|--:|---|--:|"]


def build(v: Vault | None = None, check: dict[str, Any] | None = None) -> str:
    v = v or Vault()
    ev = v.ev()
    check = check or safety.verify(v.safe, v.pin)
    P = json.loads(v.population.read_text())
    pop, T = P["candidates"], P["ranking"]
    champs, data = champions.current(ev), datasets.view(ev)
    n, done = trials.count(ev, v.ledger), ev.of("ROUND_FINISHED")
    specs = [lineage.load_spec(p.parent.name, v.challengers) for p in sorted(v.challengers.glob("*/spec.yaml"))]
    validated = [i for i, c in champs.items() if c.get("validated")]
    L = ["# Research dashboard", "", "**Every dollar and percentage here is simulated. No evaluation has been bought, no real trade made and no payout received.**", "",
         f"- **Validated strategies:** {len(validated) or 'none'}. **Frozen champions:** {len(champs) or 'none'}.", f"- **SAFETY:** {len(check)} strategies, all checks passed.",
         f"- **Trials so far:** {n}. **Vault rounds run:** {len(done)} of {v.cfg['limits']['max_rounds']} allowed on this data.",
         f"- **2023-2026 holdout:** {'sealed' if data['nq_2023_2026']['unseen'] else 'USED'}. **EXP-401:** not run.", "",
         "## SAFETY", "", "Protected by the owner's choice. None is proven. No ranking can remove them.", "", "| Slot | Strategy | Setting | Snapshot | Check | Experiment | Statistically validated | Independently validated |", "|--:|---|---|---|---|---|---|---|"]
    for sid, c in check.items():
        m = safety.manifest(sid, v.safe)
        won = [r for r in ev.of("INDEPENDENT_RESULT") if r["id"] == sid]
        L.append(f"| {c['slot']} | [{m['title']}](SAFETY/{sid}/README.md) | `{json.dumps(m['frozen_params'])}` | `{c['digest'][:16]}` | passed, {c['files']} files | {m['experiment']} | no | {'no, never tested' if not won else won[-1]['outcome']} |")
    L += ["", "| Strategy | Account | Original net | Passes evaluation | Reaches payout | Lost first |", "|---|---|--:|--:|--:|--:|"]
    for sid in check:
        m = safety.manifest(sid, v.safe)
        for p in ACCOUNTS:
            a = m["simulated_account"][p]
            L.append(f"| {m['title']} | {NAME[p]} | {usd(a['net_per_attempt'])} | {pct(a['p_pass'])} | {pct(a['p_payout'])} | {pct(a['p_lost_before_payout'])} |")
    L += ["", f"**Gates missed, judged at {P['trials']} trials**", ""]
    for sid in check:
        m = safety.manifest(sid, v.safe)
        c = pop[m["function"]]
        own = own_gates(sid)
        if own:
            L.append(f"- **{m['title']}:** {missed(own['gates'])} From [{own['experiment']}](research/results/{own['experiment']}.md) at {own['trials']} trials, on data partly used to select it. "
                     f"`{m['function']}` in the rankings below is a sequence of other settings.")
            continue
        if c["setting"] != m["frozen_params"] or m["statistics"].get("standalone_luck_tests") == "UNAVAILABLE":
            L.append(f"- **{m['title']}:** not evaluated. No gate or luck test was ever run for this exact setting. `{m['function']}` in the rankings below is a sequence of other settings.")
            continue
        L.append(f"- **{c['title']}:** {missed(c['gates'])}")
    L += ["", "## Active research", "", f"Rule: [`configs/vault.yaml`](configs/vault.yaml), hash `{P['rule']}`. The top 10% of eligible candidates, rounded up, stays active. A high rank is not evidence of an edge.", ""]
    for p in ACCOUNTS:
        t = T[p]
        L += [f"### {NAME[p]}", "", f"{t['eligible']} of {len(pop)} candidates are eligible. Active: {', '.join(f'`{i}`' for i in t['active'])}.", "", "Research leaders:", "", *HEAD,
              *[row(i, pop[i], p, t["scores"][i]) for i in t["leaders"]], ""]
        if t["related"]:
            L += ["Related, so not separate discoveries: " + "; ".join(f"`{a}` and `{b}` ({c})" for a, b, c in t["related"][:6]) + ".", ""]
        if t["duplicates"]:
            L += ["Near-duplicates left out: " + "; ".join(f"`{a}` of `{b}`" for a, b in t["duplicates"].items()) + ".", ""]
    L += ["### Champions", "", "| Account | Slot | Strategy | Independently validated |", "|---|--:|---|---|"]
    for p in ACCOUNTS:
        held = [i for i, c in champs.items() if c["account"] == p]
        L += [f"| {NAME[p]} | {k + 1} | {held[k] if k < len(held) else 'empty'} | {('yes' if champs[held[k]].get('validated') else 'no') if k < len(held) else ''} |" for k in range(v.cfg["champions"]["slots_per_account"])]
    L += ["", "### Challengers", ""]
    if specs:
        L += ["| Challenger | Parent | Change | Settings | Result |", "|---|---|---|--:|---|"]
        for x in specs:
            r = lineage.load_result(x["id"], v.challengers)
            say = "registered, not run" if not r else f"copy of {r['copy_of']}" if r["copy_of"] else "better than its parent" if any(r["improved"].values()) else "no reliable improvement; parent kept"
            L.append(f"| `{x['id']}` | `{x['parent']}` | {x['change']} | {x['settings']} | {say} |")
        L += ["", "Family tree:", "", *[f"- `{k}`: {', '.join(f'`{c}`' for c in cs)}" for k, cs in lineage.tree(specs).items()], ""]
    else:
        L += ["None registered.", ""]
    why: dict[str, dict[str, int]] = {}
    for p in ACCOUNTS:
        for rs in T[p]["archived"].values():
            for r in rs:
                why.setdefault(r, {"pro": 0, "direct": 0})[p] += 1
    L += ["## Archive", "", "Nothing is deleted. A candidate can have several reasons. Full list: [`population.json`](research/vault/population.json).", "", "| Reason | LucidPro | LucidDirect |", "|---|--:|--:|",
          *[f"| {rank.REASONS[k]} | {x['pro']} | {x['direct']} |" for k, x in sorted(why.items(), key=lambda z: -sum(z[1].values()))], "",
          "## Data", "", "| Dataset | Dates | Kind | Still unseen | Used by |", "|---|---|---|---|---|"]
    for k, d in data.items():
        used = d["consumed_by"] or ([f"reserved for {d['reserved_for']}"] if d.get("reserved_for") else ["nobody"])
        L.append(f"| `{k}` | {d['start']} to {d['end'] or 'open'} | {d['kind']} | {'yes' if d['unseen'] else '**no**'} | {', '.join(used)} |")
    tests = [yaml.safe_load(p.read_text())["id"] for p in sorted(oneshot.FOLDER.glob("*.yaml"))] if v.live else []
    L += ["", f"One-shot tests registered here: {', '.join(tests) or 'none'}. EXP-401 is registered in [`research/experiments`](research/experiments/EXP-401.yaml).", "",
          "## Trials", "", f"- {n} counted, across every round and descendant. The count cannot go down.", f"- This round: {done[-1]['trials_after'] - done[-1]['trials_before'] if done else 0} settings.",
          f"- Each strategy was also viewed on {2 * 3} account and size combinations. Those views are not in the count, so payout figures are somewhat flattering.", "",
          "## Gaps in the evidence", "", "- No strategy has been tested on data that did not shape it.", "- There is no MNQ data, so slippage is assumed.", "- Prices and several account rules still need Lucid's confirmation.",
          "- The payout ranges come from resampling the same six years. They cannot show what a different market would do.", ""]
    return "\n".join(L)


def write(v: Vault | None = None, check: dict[str, Any] | None = None) -> None:
    OUT.write_text(build(v, check))
