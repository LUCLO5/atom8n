import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_solana_address import valid  # noqa: E402

ADDRESS = "138nU4rsn45XxCLmZdp2MDjhhEY446j7fZCMBhVg4FE5"


def test_payment_address_is_well_formed_and_identical_everywhere():
    assert valid(ADDRESS)
    assert not valid(ADDRESS[:-1] + "0") and not valid(ADDRESS + "zz")
    for f in ("LICENSE", "docs/LICENSING.md"):
        found = re.findall(r"\b[1-9A-HJ-NP-Za-km-z]{40,46}\b", (ROOT / f).read_text())
        assert found and set(found) == {ADDRESS}


def test_no_data_or_secrets_are_tracked():
    import subprocess
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    bad = (".zst", ".npz", ".npy", ".csv", ".dbn", ".zip", ".env", ".pem", ".key", ".db")
    assert not [f for f in files if f.endswith(bad)]
