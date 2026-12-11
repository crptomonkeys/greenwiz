import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Self
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "greenwiz"))

from cogs import wax as wax_cog
from cogs.wax import Wax
from utils.util import WaxNFT
from wax_chain.asset_reservations import AssetReservations
from wax_chain.wax_util import WaxConnection


class FakeResponse:
    def __init__(self, payload: dict[str, Any]) -> None:
        self._payload = payload

    async def json(self) -> dict[str, Any]:
        return self._payload

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *args: object) -> bool:
        return False


class FakeSession:
    closed = False

    def __init__(self, asset_ids: list[int]) -> None:
        self.asset_ids = asset_ids

    def get(self, url: str) -> FakeResponse:
        return FakeResponse({"data": [{"asset_id": str(asset_id), "data": {}} for asset_id in self.asset_ids]})


def test_cache_refresh_does_not_return_an_asset_picked_for_an_in_flight_send(monkeypatch: Any) -> None:
    monkeypatch.setattr(wax_cog, "collections", {"crptomonkeys": {"drop_ac": "tipbot", "collection": "crptomonkeys"}})
    wax_con = object.__new__(WaxConnection)
    wax_con.cl_reentrancy_guard = False
    wax_con.reservations = AssetReservations(ttl_seconds=30 * 60)
    bot = SimpleNamespace(
        log=Mock(),
        cached_cards={"crptomonkeys": [WaxNFT(asset_id=1, ipfs_hash="")]},
        wax_con=wax_con,
    )
    wax_con.bot = bot
    cog = object.__new__(Wax)
    cog.bot = bot
    cog.session = FakeSession(asset_ids=[1])

    async def run() -> None:
        picked = await wax_con.get_random_assets_to_send(user="someone", num=1)
        assert [asset.asset_id for asset in picked] == [1]

        # The send has not landed yet, so the chain still reports asset 1 in the bot account.
        await cog.update_bot_known_assets.coro(cog)

    asyncio.run(run())

    assert bot.cached_cards["crptomonkeys"] == []
