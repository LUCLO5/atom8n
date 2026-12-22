"""Self-contained, content-addressed copies of a strategy.

A snapshot holds its own copy of every module and setting that affects its behaviour, so later changes to the
shared code cannot reach it. It is checked three ways: file hashes, a synthetic run, and a run on the research data.
"""

from __future__ import annotations

import ast
import hashlib
import importlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from types import ModuleType
from typing import Any

from ..config import ROOT

RUNNER = Path(__file__).with_name("reproduce_template.py")
ENTRY = ("strategies", "kernel", "payout", "montecarlo", "validation", "costs", "data", "features")  # what a run touches
CONFIGS = ("costs.yaml", "lucidpro50k.yaml", "luciddirect50k.yaml", "protocol_v3.yaml", "risk.yaml")


class IntegrityError(RuntimeError):
    """A protected snapshot is not what was locked. Research must stop."""


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def files(d: Path) -> dict[str, str]:
    """Every file under a snapshot with its hash. Symlinks are refused: they could point at shared code."""
    out = {}
    for p in sorted(d.rglob("*")):
        if "__pycache__" in p.parts:
            continue
        if p.is_symlink():
            raise IntegrityError(f"{p} is a symlink")
        if p.is_file():
            out[p.relative_to(d).as_posix()] = sha(p.read_bytes())
    return out


def digest(tree: dict[str, str]) -> str:
    return sha(json.dumps(tree, sort_keys=True).encode())


def show(ref: str, path: str) -> bytes:
    return subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, capture_output=True, check=True).stdout


def closure(ref: str) -> list[str]:
    """All package modules reachable from ENTRY through relative imports, at one commit."""
    names = subprocess.run(["git", "ls-tree", "-r", "--name-only", ref, "src/atom8n"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    have = set(names)
    todo, seen = [f"src/atom8n/{e}.py" if f"src/atom8n/{e}.py" in have else f"src/atom8n/{e}/__init__.py" for e in ENTRY], set()
    todo.append("src/atom8n/__init__.py")
    while todo:
        f = todo.pop()
        if f in seen or f not in have:
            continue
        seen.add(f)
        for node in ast.walk(ast.parse(show(ref, f))):
            if isinstance(node, ast.ImportFrom) and node.level:
                base = Path(f).parent
                for _ in range(node.level - 1):
                    base = base.parent
                if node.module:
                    base = base / node.module.replace(".", "/")
                    todo += [f"{base}.py", f"{base}/__init__.py"]
                todo += [f"{base}/{a.name}.py" for a in node.names]
    return sorted(seen)


def write(dest: Path, ref: str, strategy: dict[str, Any], extra: dict[str, bytes]) -> None:
    """Lay down code, settings, runner and evidence. Refuses to touch an existing snapshot."""
    if dest.exists():
        raise FileExistsError(f"{dest} exists. A snapshot is never rewritten")
    for f in closure(ref):
        p = dest / f
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(show(ref, f))
    (dest / "configs").mkdir()
    for c in CONFIGS:
        (dest / "configs" / c).write_bytes(show(ref, f"configs/{c}"))
    (dest / "reproduce.py").write_bytes(RUNNER.read_bytes())
    (dest / "strategy.json").write_text(json.dumps(strategy, indent=1))
    for name, body in extra.items():
        p = dest / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body)


def reproduce(d: Path, *args: str) -> dict[str, Any]:
    """Run the snapshot's own code in a clean interpreter. Nothing from the live package is importable by mistake."""
    with tempfile.TemporaryDirectory() as tmp:
        env = {k: v for k, v in os.environ.items() if not k.startswith(("ATOM8N_", "PYTHON"))}
        r = subprocess.run([sys.executable, "-I", "-B", "-X", f"pycache_prefix={tmp}", str(d / "reproduce.py"), *args], capture_output=True, text=True, env=env, cwd=tmp)
    if r.returncode not in (0, 1) or not r.stdout.strip():
        raise IntegrityError(f"{d.name}: could not run: {r.stderr.strip()[-400:]}")
    return dict(json.loads(r.stdout.strip().splitlines()[-1]))


def check_files(d: Path, locked: dict[str, str]) -> list[str]:
    if not d.is_dir():
        return [f"{d.name}: snapshot is missing"]
    now = files(d)
    return ([f"{d.name}/{f}: deleted" for f in locked if f not in now] + [f"{d.name}/{f}: added" for f in now if f not in locked]
            + [f"{d.name}/{f}: changed" for f in locked if f in now and now[f] != locked[f]])


_LOADED: dict[str, ModuleType] = {}


def load(d: Path) -> ModuleType:
    """The snapshot's own package under a private name, so it can sit beside the live one."""
    name = f"atom8n_snapshot_{digest(files(d))[:16]}"
    if name in _LOADED:
        return _LOADED[name]
    held = os.environ.pop("ATOM8N_CONFIG_DIR", None)
    flag, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        pkg = d / "src" / "atom8n"
        spec = importlib.util.spec_from_file_location(name, pkg / "__init__.py", submodule_search_locations=[str(pkg)])
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        for m in ("config", "costs", "data", "features", "kernel", "montecarlo", "payout", "rules", "stats", "validation", "strategies"):
            importlib.import_module(f"{name}.{m}")
    finally:
        sys.dont_write_bytecode = flag
        if held is not None:
            os.environ["ATOM8N_CONFIG_DIR"] = held
    _LOADED[name] = mod
    return mod
