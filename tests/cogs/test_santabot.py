import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "greenwiz"))

from cogs import santabot


def test_gift_success_does_not_need_manage_messages(monkeypatch) -> None:
    """Regression: clear_reactions raised Forbidden without Manage Messages after the gift was sent."""
    message = SimpleNamespace(
        add_reaction=AsyncMock(),
        remove_reaction=AsyncMock(),
        clear_reactions=AsyncMock(side_effect=discord.Forbidden(MagicMock(status=403), "Missing Permissions")),
    )
    ctx = SimpleNamespace(
        message=message,
        me=object(),
        author=SimpleNamespace(id=1, send=AsyncMock()),
        channel=SimpleNamespace(id=915123315176247316),
    )
    monkeypatch.setattr(santabot, "check_user_opened_today_gift", lambda uid: False)
    monkeypatch.setattr(santabot, "get_luck_threshold_for_user", AsyncMock(return_value=1.0))
    monkeypatch.setattr(santabot, "send_daily_reward", AsyncMock(side_effect=lambda c, *a, **k: santabot.err(c, "ok")))
    cog = santabot.SantaBot.__new__(santabot.SantaBot)
    cog.bot = SimpleNamespace()

    asyncio.run(santabot.SantaBot.gift.callback(cog, ctx))

    message.clear_reactions.assert_not_called()
    removed = [call.args[0] for call in message.remove_reaction.await_args_list]
    assert removed == ["⌛", "❌"]
    message.add_reaction.assert_awaited_with(santabot.success_emoji)
