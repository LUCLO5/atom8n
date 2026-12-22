"""Write research/registry_v2.json: every v2 hypothesis, rule and grid, fixed before testing."""

import json

from atom8n.config import CONFIG_DIR, ROOT, file_sha256
from atom8n.strategies import LIBRARY2

out = {
    "protocol": "protocol_v2.yaml", "protocol_sha256": file_sha256(CONFIG_DIR / "protocol_v2.yaml"),
    "hypotheses": len(LIBRARY2), "configurations": sum(len(s.configs()) for s in LIBRARY2),
    "strategies": [{
        "name": s.name, "title": s.title, "family": s.family, "source": s.source, "hypothesis": s.rationale, "entry": s.entry, "exit": s.exits,
        "conditions": s.regime, "proxy": s.proxy, "grid": s.grid, "configurations": len(s.configs()), "max_trades_per_day": s.max_trades,
        "position_size": "risk manager: floor(risk budget / (stop + cost)), at most 20 MNQ",
    } for s in LIBRARY2],
}
(ROOT / "research" / "registry_v2.json").write_text(json.dumps(out, indent=1))
print(out["hypotheses"], "hypotheses,", out["configurations"], "configurations")
