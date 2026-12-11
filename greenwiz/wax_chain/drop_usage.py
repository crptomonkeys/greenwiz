"""Daily per-user drop counts, kept in memory and persisted to one res/card_sends_YYYY-MM.json per month."""

from collections.abc import Callable
from typing import Any

from utils.util import load_json_var, today, write_json_var


class DailyDropUsage:
    """Count drops per user per UTC day.

    Each month's counts live in their own file, read once when the month is first used,
    so the file written on every drop stays small. Older files are never modified.
    A month with no file yet is seeded from the legacy single-file history.
    """

    def __init__(
        self,
        name: str = "card_sends",
        load: Callable[[str], dict[str, Any]] = load_json_var,
        write: Callable[[str, dict[str, Any]], None] = write_json_var,
        day: Callable[[], str] = today,
    ) -> None:
        self.name = name
        self._load = load
        self._write = write
        self._day = day
        self._month: str | None = None
        self._days: dict[str, dict[str, int]] = {}

    def _month_file(self, month: str) -> str:
        return f"{self.name}_{month}"

    def _current_month_days(self) -> dict[str, dict[str, int]]:
        month = self._day()[:7]
        if month != self._month:
            days = self._load(self._month_file(month))
            if not days:
                legacy = self._load(self.name)
                days = {day: dict(counts) for day, counts in legacy.items() if day.startswith(month)}
            self._month = month
            self._days = days
        return self._days

    def get(self, uid: int) -> int:
        """Return how many drops a user has given today."""
        return int(self._current_month_days().get(self._day(), {}).get(str(uid), 0))

    def increment(self, uid: int) -> None:
        """Record one more drop for a user today and persist this month's counts."""
        days = self._current_month_days()
        counts = days.setdefault(self._day(), {})
        counts[str(uid)] = int(counts.get(str(uid), 0)) + 1
        self._write(self._month_file(self._month or ""), days)
