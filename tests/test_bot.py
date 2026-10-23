import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import aiohttp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "greenwiz"))

from bot import Bot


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
