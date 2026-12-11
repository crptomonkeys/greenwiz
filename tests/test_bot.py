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


def test_cog_readiness_starts_empty() -> None:
    bot = Bot()

    assert bot.cogs_ready == {}
    assert bot.cogs_initialized == {}


def test_wait_for_cogs_ready_waits_for_every_cog_without_spinning() -> None:
    async def run() -> None:
        bot = SimpleNamespace(cogs_ready={}, extensions_to_load=2)
        waiter = asyncio.create_task(Bot.wait_for_cogs_ready(bot, poll_seconds=0.01))

        bot.cogs_ready["Wax"] = True
        await asyncio.sleep(0.05)
        assert not waiter.done()

        bot.cogs_ready["Basics"] = True
        await asyncio.wait_for(waiter, timeout=1)

    asyncio.run(run())


def test_wait_for_cogs_ready_sleeps_between_checks() -> None:
    async def run() -> None:
        bot = SimpleNamespace(cogs_ready={}, extensions_to_load=1)
        delays: list[float] = []

        async def fake_sleep(delay: float) -> None:
            delays.append(delay)
            bot.cogs_ready["Wax"] = True

        with patch("bot.asyncio.sleep", fake_sleep):
            await Bot.wait_for_cogs_ready(bot)

        assert delays == [0.5]

    asyncio.run(run())
