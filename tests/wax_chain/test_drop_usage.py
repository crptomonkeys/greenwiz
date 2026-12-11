import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "greenwiz"))

from wax_chain.drop_usage import DailyDropUsage


class FakeStore:
    def __init__(self, files: dict[str, dict[str, Any]]) -> None:
        self.files = files
        self.loads: list[str] = []
        self.writes: list[tuple[str, dict[str, Any]]] = []

    def load(self, name: str) -> dict[str, Any]:
        self.loads.append(name)
        return self.files.get(name, {})

    def write(self, name: str, obj: dict[str, Any]) -> None:
        snapshot = {day: dict(counts) for day, counts in obj.items()}
        self.writes.append((name, snapshot))
        self.files[name] = snapshot


def make_usage(store: FakeStore, day: list[str]) -> DailyDropUsage:
    return DailyDropUsage(load=store.load, write=store.write, day=lambda: day[0])


def test_month_file_is_read_once_across_checks_and_increments() -> None:
    store = FakeStore({"card_sends_2026-12": {"2026-12-11": {"42": 3}}})
    usage = make_usage(store, ["2026-12-11"])

    assert usage.get(42) == 3
    usage.increment(42)
    usage.increment(7)
    assert usage.get(42) == 4
    assert usage.get(7) == 1

    assert store.loads == ["card_sends_2026-12"]


def test_writes_go_to_the_month_file_and_keep_earlier_days() -> None:
    store = FakeStore({"card_sends_2026-12": {"2026-12-10": {"42": 5}, "2026-12-11": {"42": 1}}})
    usage = make_usage(store, ["2026-12-11"])

    usage.increment(42)

    assert store.writes == [("card_sends_2026-12", {"2026-12-10": {"42": 5}, "2026-12-11": {"42": 2}})]


def test_new_month_starts_a_new_file_and_leaves_the_old_one_alone() -> None:
    store = FakeStore({})
    day = ["2026-12-31"]
    usage = make_usage(store, day)
    usage.increment(42)

    day[0] = "2027-01-01"

    assert usage.get(42) == 0
    usage.increment(42)
    assert store.files["card_sends_2026-12"] == {"2026-12-31": {"42": 1}}
    assert store.files["card_sends_2027-01"] == {"2027-01-01": {"42": 1}}


def test_month_without_a_file_is_seeded_from_the_legacy_file_which_is_not_modified() -> None:
    legacy = {"2026-11-30": {"42": 8}, "2026-12-11": {"42": 2}}
    store = FakeStore({"card_sends": legacy})
    usage = make_usage(store, ["2026-12-11"])

    assert usage.get(42) == 2
    usage.increment(42)

    assert store.files["card_sends_2026-12"] == {"2026-12-11": {"42": 3}}
    assert store.files["card_sends"] == {"2026-11-30": {"42": 8}, "2026-12-11": {"42": 2}}
    assert all(name != "card_sends" for name, _ in store.writes)
