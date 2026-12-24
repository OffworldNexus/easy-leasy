"""
Checks random expressions against a brute-force scan of the timeline. The scan
only relies on the value of the individual rules, combined by Python itself.
"""

import random
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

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
)
from easy_leasy._base import BaseTimeSet

STEP = timedelta(minutes=30)
SCAN = timedelta(days=21)
TIMEZONES = ["Europe/Paris", "America/New_York", "Asia/Beirut"]

Oracle = Callable[[datetime], bool]


def random_scalar(rng: random.Random) -> BaseTimeSet:
    match rng.randrange(8):
        case 0 | 1 | 2:
            begin, end = sorted(rng.sample(range(49), 2))
            return HourRange(
                Hour(begin // 2, begin % 2 * 30),
                Hour(end // 2 % 24, end % 2 * 30),
                dst_stretch=rng.choice(list(DstStretch)),
                dst_stick=rng.choice(list(DstStick)),
            )
        case 3 | 4:
            return WeekDay(rng.choice(["mon", "tue", "wed", "thu", "fri", "sun"]))
        case 5:
            return Day(rng.choice([1, 2, 15, 27, 28, 29, 30, 31]))
        case 6:
            return Month(rng.choice(["feb", "mar", "apr", "oct", "nov"]))
        case _:
            return rng.choice([Always(), Never()])


def random_expression(rng: random.Random, depth: int) -> tuple[BaseTimeSet, Oracle]:
    if depth == 0 or rng.random() < 0.15:
        scalar = random_scalar(rng)

        if rng.random() < 0.3:
            scalar = InTimezone(scalar, ZoneInfo(rng.choice(TIMEZONES)))

        return scalar, scalar.value_at

    a, oa = random_expression(rng, depth - 1)
    b, ob = random_expression(rng, depth - 1)

    match rng.randrange(5):
        case 0:
            return a | b, lambda t: oa(t) or ob(t)
        case 1:
            return a & b, lambda t: oa(t) and ob(t)
        case 2:
            return a - b, lambda t: oa(t) and not ob(t)
        case 3:
            return a ^ b, lambda t: oa(t) != ob(t)
        case _:
            return ~a, lambda t: not oa(t)


@pytest.mark.parametrize("seed", range(60))
def test_changes_match_scan(seed: int, monkeypatch: pytest.MonkeyPatch):
    # Plenty for the scanned period, and fast on expressions that never change
    monkeypatch.setattr("easy_leasy._base.CHANGE_SAFEGUARD", 500)

    rng = random.Random(seed)  # noqa: S311
    tz = ZoneInfo(rng.choice(TIMEZONES))
    # Around the DST changes
    start = datetime(2024, rng.choice([3, 10]), rng.randint(1, 31), tzinfo=UTC)
    expression, oracle = random_expression(rng, depth=3)

    instants = [start + STEP * i for i in range(SCAN // STEP)]
    values = [oracle(t.astimezone(tz)) for t in instants]
    changes = [
        t for t, a, b in zip(instants[1:], values, values[1:], strict=False) if a != b
    ]

    for instant, value in zip(instants[::17], values[::17], strict=True):
        local = instant.astimezone(tz)
        expected = next((t for t in changes if t > instant), None)
        actual = expression.next_change(local)

        assert expression.value_at(local) is value

        if expected is None:
            assert actual is None or actual.astimezone(UTC) > instants[-1]
        else:
            assert actual is not None
            assert actual.astimezone(UTC) == expected

        expected = next((t for t in reversed(changes) if t < instant), None)
        actual = expression.previous_change(local)

        if expected is None:
            assert actual is None or actual.astimezone(UTC) <= instants[0]
        else:
            assert actual is not None
            assert actual.astimezone(UTC) == expected
