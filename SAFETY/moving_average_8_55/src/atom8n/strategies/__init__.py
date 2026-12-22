from .base import EXIT, INTENT, Signals, Strategy
from .library import LIBRARY
from .library import REGISTRY as _V1
from .library2 import LIBRARY2
from .library3 import LIBRARY3

REGISTRY = _V1 | {s.name: s for s in [*LIBRARY2, *LIBRARY3]}
assert len(REGISTRY) == len(LIBRARY) + len(LIBRARY2) + len(LIBRARY3), "strategy names must be unique"
LIBRARIES = {1: LIBRARY, 2: LIBRARY2, 3: LIBRARY3}

__all__ = ["EXIT", "INTENT", "LIBRARIES", "LIBRARY", "LIBRARY2", "LIBRARY3", "REGISTRY", "Signals", "Strategy"]
