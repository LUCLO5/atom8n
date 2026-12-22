from .base import EXIT, INTENT, Signals, Strategy
from .library import LIBRARY
from .library import REGISTRY as _V1
from .library2 import LIBRARY2

REGISTRY = _V1 | {s.name: s for s in LIBRARY2}
assert len(REGISTRY) == len(LIBRARY) + len(LIBRARY2), "strategy names must be unique"
LIBRARIES = {1: LIBRARY, 2: LIBRARY2}

__all__ = ["EXIT", "INTENT", "LIBRARIES", "LIBRARY", "LIBRARY2", "REGISTRY", "Signals", "Strategy"]
