"""Compares the Rust engine, if it is installed, with the Python one."""

import random
from datetime import UTC, datetime, timedelta, timezone, tzinfo
from zoneinfo import ZoneInfo, available_timezones

import pytest

from easy_leasy import (
    Always,
    Day,
    DstStick,
    DstStretch,
    Hour,
    HourRange,
    InTimezone,
    Month,
    Never,
    WeekDay,
    _engine,
    active_engine,
)
from tests.test_random import random_expression

NOW = datetime(2024, 11, 8, 18, 45, tzinfo=UTC)
RULES = [
    WeekDay("mon"),
    Day(31),
    Month("mar"),
    *(
        HourRange(begin, end, dst_stretch=stretch, dst_stick=stick)
        for begin, end in [
            (Hour(0, 0), Hour(0, 30)),
            (Hour(1, 30), Hour(2, 30)),
            (Hour(2, 30), Hour(23, 30)),
            (Hour(20, 0), Hour(0, 0)),
        ]
        for stretch in DstStretch
        for stick in DstStick
    ),
]


@pytest.fixture
def compare(engine: str, monkeypatch: pytest.MonkeyPatch):
    if engine != "rust":
        pytest.skip("Needs the Rust engine")

    rust = _engine.rust

    def query(time_set, instant):
        changes = time_set.next_change(instant), time_set.previous_change(instant)
        return time_set.value_at(instant), *(c and c.isoformat() for c in changes)

    def check(time_set, instant):
        # Make sure that it does not silently fall back to Python
        assert rust.value_at(time_set, instant) is not NotImplemented
        actual = query(time_set, instant)

        with monkeypatch.context() as m:
            m.setattr(_engine, "rust", None)
            assert actual == query(time_set, instant), (time_set, instant)

    return check


@pytest.mark.parametrize("key", sorted(available_timezones()))
def test_all_timezones(key: str, compare):
    rng = random.Random(key)  # noqa: S311
    tz = ZoneInfo(key)

    for rule in RULES:
        for _ in range(4):
            days = rng.uniform(-80 * 365, 20 * 365)
            compare(rule, (NOW + timedelta(days=days)).astimezone(tz))


@pytest.mark.parametrize("seed", range(300))
def test_random_expressions(seed: int, compare):
    rng = random.Random(seed)  # noqa: S311
    expression, _ = random_expression(rng, depth=4)
    tz = rng.choice([UTC, ZoneInfo("Europe/Paris"), timezone(timedelta(hours=-3.5))])

    for _ in range(3):
        days = rng.uniform(-3000, 3000)
        compare(expression, (NOW + timedelta(days=days)).astimezone(tz))


class CustomTimezone(tzinfo):
    def utcoffset(self, dt):
        return timedelta(hours=1)

    def dst(self, dt):
        return timedelta(0)

    def tzname(self, dt):
        return "custom"


class Weekend(WeekDay):
    def _next_event(self, instant):
        days = (
            7 - instant.weekday() if self.value_at(instant) else 5 - instant.weekday()
        )
        return (instant + timedelta(days=days)).replace(hour=0, minute=0)

    def value_at(self, instant):
        return instant.weekday() >= 5


@pytest.mark.fallback
def test_fallback_to_python():
    """What the engine doesn't support works all the same."""

    saturday = datetime(2024, 11, 9, tzinfo=UTC)
    assert (Weekend("sat") & Always()).next_change(NOW) == saturday
    assert WeekDay("sat").next_change(NOW.astimezone(CustomTimezone())) == datetime(
        2024, 11, 8, 23, tzinfo=UTC
    )
    assert WeekDay("sat").next_change(NOW.replace(tzinfo=None)) == datetime(  # noqa: DTZ001
        2024, 11, 9
    )


def test_modified_time_set():
    """Time sets are mutable, results must follow."""

    time_set = WeekDay("sat") | Never()
    assert time_set.next_change(NOW) == datetime(2024, 11, 9, tzinfo=UTC)
    time_set.a.day = "sun"
    assert time_set.next_change(NOW) == datetime(2024, 11, 10, tzinfo=UTC)


def test_deep_expression():
    time_set = WeekDay("sat")

    for _ in range(150):
        time_set = ~(time_set | Never())

    assert time_set.next_change(NOW) == datetime(2024, 11, 9, tzinfo=UTC)


def test_shared_operand_in_two_timezones():
    saturday = WeekDay("sat")
    tokyo = InTimezone(saturday, ZoneInfo("Asia/Tokyo"))
    time_set = saturday | tokyo | (saturday & InTimezone(tokyo, UTC))

    assert time_set.next_change(NOW - timedelta(hours=6)) == datetime(
        2024, 11, 8, 15, tzinfo=UTC
    )


def test_active_engine(engine: str):
    assert active_engine() == engine
