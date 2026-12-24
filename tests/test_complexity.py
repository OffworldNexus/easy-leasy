"""Makes sure that the cost stays proportional to the size of the expression."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from easy_leasy import Day, HourRange, Month, WeekDay, parse_easy_leasy

NOW = datetime(2024, 11, 8, 18, 45, tzinfo=ZoneInfo("Europe/Paris"))


@pytest.fixture
def count_events(engine: str, monkeypatch: pytest.MonkeyPatch):
    if engine != "python":
        pytest.skip("Only the Python rules can be spied on")

    calls = []

    for cls in (Day, HourRange, Month, WeekDay):

        def spy(self, instant, original=cls._next_event):
            calls.append(self)
            return original(self, instant)

        monkeypatch.setattr(cls, "_next_event", spy)

    return calls


def test_many_rules(count_events: list):
    holidays = " | ".join(f"({day} & dec)" for day in range(1, 32))
    p = parse_easy_leasy(f"return (9:00~17:00 & (mon | tue)) - ({holidays})")

    assert p.next_change(NOW) == datetime(2024, 11, 11, 9, tzinfo=NOW.tzinfo)
    assert len(count_events) < 200


def test_reused_variables(count_events: list):
    """Each level uses the previous one twice, for a total of 2^50 paths."""

    levels = "".join(
        f"let x{i} be when (x{i - 1} & ~jan) | (x{i - 1} & feb)\n" for i in range(1, 51)
    )
    p = parse_easy_leasy(f"let x0 be when mon\n{levels} return x50")

    assert p.value_at(NOW) is False
    assert p.next_change(NOW) == datetime(2024, 11, 11, tzinfo=NOW.tzinfo)
    assert len(count_events) < 500


def test_never_true_operand(count_events: list):
    p = parse_easy_leasy("return (9:00~10:00 & 11:00~12:00) | (29 & feb)")

    assert p.next_change(NOW) == datetime(2028, 2, 29, tzinfo=NOW.tzinfo)
    assert len(count_events) < 10_000


def test_impossible_date():
    assert parse_easy_leasy("return 30 & feb").next_change(NOW) is None
