"""Exercise dependency integrations without credentials or external services."""

import importlib
import sys
from pathlib import Path

import pytest

PACKAGE_ROOT = Path(__file__).resolve().parents[1] / "greenwiz"
sys.path.insert(0, str(PACKAGE_ROOT))


@pytest.mark.parametrize("path", sorted((PACKAGE_ROOT / "cogs").glob("*.py")), ids=lambda path: path.stem)
def test_active_cog_imports(path: Path) -> None:
    importlib.import_module(f"cogs.{path.stem}")


def test_wax_claimlink_keys_and_salt() -> None:
    from aioeosabi import EosAccount, EosKey

    from wax_chain.wax_contracts import atomictoolsx, monkeysmatch

    account = EosAccount(name="testaccount1")
    claim_key = EosKey()
    action = atomictoolsx.announcelink(
        creator=account.name,
        key=claim_key.to_public(),
        asset_ids=[123],
        memo="test claimlink",
        authorization=[account.authorization("claimlink")],
    )
    assert action.data["key"] == EosKey(private_key=claim_key.to_wif()).to_public()
    assert action.authorization[0].permission == "claimlink"
    salt = monkeysmatch.gen_salt()
    assert salt.startswith("SIG_K1_")
    assert salt != monkeysmatch.gen_salt()
