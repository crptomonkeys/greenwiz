import asyncio
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "greenwiz"))

from cogs import upland_data
from utils.exceptions import InvalidInput, InvalidResponse
from utils.upland_dates import parse_upland_date

NOW = datetime(2026, 10, 22, 12, 34, 56, tzinfo=timezone.utc)
# Captured from parsedatetime 2.6 before removing it; tests use only the recorded results.
CASES = json.loads((Path(__file__).parent / "fixtures" / "upland_date_cases.json").read_text())


@pytest.mark.parametrize("case", CASES, ids=lambda case: f"{case['text']} at {case['now']}")
def test_command_date_preserves_legacy_boundaries(case: dict[str, str]) -> None:
    result = parse_upland_date(case["text"], now=datetime.fromisoformat(case["now"]))
    assert result == datetime.fromisoformat(case["expected"])
    assert result.tzinfo == timezone.utc


@pytest.mark.parametrize("text", ["", "  ", "not a date", "today gibberish", "2026-02-30", "next Friday nonsense"])
def test_command_date_rejects_unrecognized_or_invalid_input(text: str) -> None:
    with pytest.raises(InvalidInput):
        parse_upland_date(text, now=NOW)


def test_command_date_normalizes_reference_timezone() -> None:
    reference = datetime.fromisoformat("2026-10-21T22:00:00-04:00")
    assert parse_upland_date("today", now=reference) == datetime(2026, 10, 22, 9, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    ("timestamp", "expected"),
    [
        ("2026-10-22T12:34:56Z", "2026-10-22T12:34:56+00:00"),
        ("2026-10-22T12:34:56.123456Z", "2026-10-22T12:34:56.123456+00:00"),
        ("2026-10-22T01:30:00+02:00", "2026-10-21T23:30:00+00:00"),
        ("2026-10-22T12:34:56-04:00", "2026-10-22T16:34:56+00:00"),
        ("2026-10-22T12:34:56", "2026-10-22T12:34:56+00:00"),
        (" 2026-10-22T12:34:56Z ", "2026-10-22T12:34:56+00:00"),
    ],
)
def test_api_timestamp_is_precise_and_normalized_to_utc(timestamp: str, expected: str) -> None:
    result = upland_data.time_stamp({"created_at": timestamp})
    assert result == datetime.fromisoformat(expected)
    assert result.tzinfo == timezone.utc


@pytest.mark.parametrize("item", [{}, {"created_at": None}, {"created_at": 123}, {"created_at": "not a date"}])
def test_api_timestamp_rejects_invalid_payloads(item: dict[str, object]) -> None:
    with pytest.raises(InvalidResponse):
        upland_data.time_stamp(item)


@pytest.fixture
def frozen_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    class FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None) -> datetime:
            return NOW.astimezone(tz) if tz is not None else NOW.replace(tzinfo=None)

    monkeypatch.setattr(upland_data, "datetime", FrozenDatetime)


def make_session(visits: list[dict[str, str]]) -> SimpleNamespace:
    response = SimpleNamespace(json=AsyncMock(return_value=visits))
    return SimpleNamespace(get=AsyncMock(return_value=response))


def test_visitors_preserves_start_inclusive_end_exclusive_window(frozen_clock: None) -> None:
    session = make_session(
        [
            {"username": "early", "created_at": "2026-10-21T08:59:59.999999Z"},
            {"username": "alice", "created_at": "2026-10-21T09:00:00Z"},
            {"username": "alice", "created_at": "2026-10-21T11:00:00+02:00"},
            {"username": "bob", "created_at": "2026-10-22T08:59:59.999999Z"},
            {"username": "late", "created_at": "2026-10-22T09:00:00Z"},
        ]
    )

    result = asyncio.run(upland_data.visitors(session, 123, start="yesterday", end="today"))

    assert result == Counter({"alice": 2, "bob": 1})
    session.get.assert_awaited_once_with(upland_data.UPLAND_QUERY_URL + "123")


def test_visitors_default_end_is_current_time(frozen_clock: None) -> None:
    session = make_session(
        [
            {"username": "alice", "created_at": "2026-10-22T12:34:55Z"},
            {"username": "late", "created_at": "2026-10-22T12:34:56Z"},
        ]
    )

    assert asyncio.run(upland_data.visitors(session, 123)) == Counter({"alice": 1})


@pytest.mark.parametrize(
    ("start", "end"),
    [("nonsense", "today"), ("yesterday", "nonsense"), ("today", "yesterday"), ("now", "now")],
)
def test_visitors_rejects_bad_ranges_before_requesting_data(start: str, end: str, frozen_clock: None) -> None:
    session = make_session([])

    with pytest.raises(InvalidInput):
        asyncio.run(upland_data.visitors(session, 123, start=start, end=end))

    session.get.assert_not_awaited()
