"""Parse Upland command dates while preserving the existing UTC boundaries."""

import calendar
import re
from datetime import datetime, timedelta, timezone

from dateparser.date import DateData, DateDataParser
from utils.exceptions import InvalidInput

_WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
_WEEKDAY_NAMES = "|".join(f"{day[:3]}(?:{day[3:]})?" for day in _WEEKDAYS)
_CALENDAR_DATE = re.compile(
    rf"^(today|yesterday|tomorrow|(?:last|this|next) (?:day|week|month|year)|"
    rf"(?:(?:last|this|next) )?(?:{_WEEKDAY_NAMES}))(?=\s|$)(.*)$"
)


def _calendar_base(phrase: str, now: datetime) -> datetime:
    """Resolve named calendar periods using the previous command conventions."""
    result = now.replace(hour=9, minute=0, second=0, microsecond=0)
    if phrase in {"today", "yesterday", "tomorrow"}:
        return result + timedelta(days={"today": 0, "yesterday": -1, "tomorrow": 1}[phrase])
    words = phrase.split()
    modifier = words[0] if len(words) == 2 else ""
    unit = words[-1]
    weekday = next((index for index, day in enumerate(_WEEKDAYS) if unit in {day, day[:3]}), None)
    if weekday is not None:
        days = weekday - now.weekday()
        if modifier == "next":
            days += 7
        elif modifier == "last":
            days = days % 7 - 7
        elif not modifier:
            days = days % 7 or 7
            result = now
        return result + timedelta(days=days)
    direction = {"last": -1, "this": 0, "next": 1}[modifier]
    if unit in {"day", "week"}:
        if modifier == "this":
            days = 4 - now.weekday() if unit == "week" else 0
            return result.replace(hour=17) + timedelta(days=days)
        return result + timedelta(days=direction * (7 if unit == "week" else 1))
    if unit == "month":
        year, month = divmod(now.year * 12 + now.month - 1 + direction, 12)
        day = calendar.monthrange(year, month + 1)[1] if modifier == "this" else 1
        return result.replace(year=year, month=month + 1, day=day)
    if modifier == "this":
        return now.replace(month=12, day=31)
    return result.replace(year=now.year + direction, month=1, day=1)


def _parse(text: str, base: datetime, *, relative: bool = False, future: bool = False) -> DateData:
    parser = DateDataParser(
        languages=["en"],
        settings={
            "TIMEZONE": "UTC",
            "TO_TIMEZONE": "UTC",
            "RETURN_AS_TIMEZONE_AWARE": True,
            "RETURN_TIME_AS_PERIOD": True,
            "RELATIVE_BASE": base,
            "PREFER_DATES_FROM": "future" if future else "current_period",
            "PREFER_DAY_OF_MONTH": "first",
            "PARSERS": ["relative-time"] if relative else ["custom-formats", "absolute-time"],
        },
    )
    return parser.get_date_data(text)


def parse_upland_date(text: str, *, now: datetime | None = None) -> datetime:
    """Return a UTC command boundary, rejecting unrecognized input."""
    base = now if now is not None else datetime.now(timezone.utc)
    if base.tzinfo is None:
        base = base.replace(tzinfo=timezone.utc)
    base = base.astimezone(timezone.utc).replace(microsecond=0)
    normalized = " ".join(text.lower().split())
    if not normalized:
        raise InvalidInput("Please provide a valid date or relative date phrase.")
    match = _CALENDAR_DATE.fullmatch(normalized)
    if match:
        base = _calendar_base(match[1], base)
        normalized = f"{base.date().isoformat()}{match[2]}"
    else:
        relative = _parse(normalized, base, relative=True, future=True).date_obj
        if relative is not None:
            return relative.astimezone(timezone.utc)
    parsed = _parse(normalized, base)
    if parsed.date_obj is not None and parsed.date_obj.date() < base.date():
        parsed = _parse(normalized, base, future=True)
    if parsed.date_obj is None:
        raise InvalidInput(f"I couldn't understand the date {text!r}. Try 'yesterday', 'now', or '2026-01-01'.")
    result = parsed.date_obj.astimezone(timezone.utc)
    if parsed.period != "time":
        result = result.replace(hour=base.hour, minute=base.minute, second=base.second)
    return result
