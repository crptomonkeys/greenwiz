import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import aiohttp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "greenwiz"))

from bot import Bot
from cogs.wax import Wax


def test_shutdown_closes_http_and_redis_clients() -> None:
    async def run() -> None:
        session = aiohttp.ClientSession()
        redis = SimpleNamespace(aclose=AsyncMock())
        bot = SimpleNamespace(
            session=session,
            redis=redis,
            log=Mock(),
            change_presence=AsyncMock(),
        )
        try:
            await Bot.prep_close(bot)
            assert session.closed
            redis.aclose.assert_awaited_once_with()
        finally:
            await session.close()

    asyncio.run(run())


def test_wax_on_ready_reports_readiness() -> None:
    cog = object.__new__(Wax)
    cog.bot = SimpleNamespace(cogs_ready={}, log=Mock())
    cog.session = Mock()

    with patch("cogs.wax.get_card_dict", new_callable=AsyncMock) as get_card_dict:
        asyncio.run(cog.on_ready())

    get_card_dict.assert_awaited_once_with(cog.session)
    assert cog.bot.cogs_ready == {"Wax": True}
