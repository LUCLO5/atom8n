"""Configuration loading, validation and fingerprints."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = Path(os.environ.get("ATOM8N_CONFIG_DIR", ROOT / "configs"))


class ConfigError(ValueError):
    """Raised when a configuration file is missing something or is inconsistent."""


def data_dir() -> Path:
    return Path(os.environ.get("ATOM8N_DATA_DIR", ROOT / "data"))


def state_dir() -> Path:
    return Path(os.environ.get("ATOM8N_STATE_DIR", ROOT / "state"))


def load_yaml(name: str) -> dict[str, Any]:
    path = CONFIG_DIR / name if not Path(name).is_absolute() else Path(name)
    if not path.exists():
        raise ConfigError(f"configuration file not found: {path}")
    out = yaml.safe_load(path.read_text())
    if not isinstance(out, dict):
        raise ConfigError(f"{path} must contain a mapping")
    return out


def fingerprint(obj: Any) -> str:
    """Stable short hash of any JSON-serialisable object."""
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()[:16]


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def code_fingerprint() -> str:
    """Hash of the package source, recorded in every experiment manifest."""
    h = hashlib.sha256()
    for p in sorted((ROOT / "src" / "atom8n").rglob("*.py")):
        h.update(p.relative_to(ROOT).as_posix().encode())
        h.update(p.read_bytes())
    return h.hexdigest()[:16]
