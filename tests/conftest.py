import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from atom8n.data import synthetic
from atom8n.features import Features
from atom8n.rules import RuleSet


@pytest.fixture(scope="session")
def market():
    s = synthetic(130, seed=11)
    return s, Features(s)


@pytest.fixture
def rules():
    return RuleSet.load()
