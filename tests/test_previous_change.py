from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from easy_leasy import (
    Always,
    Constant,
    Day,
    Hour,
    HourRange,
    Month,
    Never,
    WeekDay,
    parse_easy_leasy,
)

TZ = ZoneInfo("Europe/Paris")


@pytest.mark.parametrize(
    ("time_set", "expected"),
    [
        # From thursday 2024-11-07, 11:03
        (WeekDay("thu"), datetime(2024, 11, 7)),  # noqa: DTZ001
        (WeekDay("wed"), datetime(2024, 11, 7)),  # noqa: DTZ001
        (WeekDay("fri"), datetime(2024, 11, 2)),  # noqa: DTZ001
        (Day(7), datetime(2024, 11, 7)),  # noqa: DTZ001
        (Day(3), datetime(2024, 11, 4)),  # noqa: DTZ001
        (Day(30), datetime(2024, 10, 31)),  # noqa: DTZ001
        (Day(31), datetime(2024, 11, 1)),  # noqa: DTZ001
        (Month("nov"), datetime(2024, 11, 1)),  # noqa: DTZ001
        (Month("oct"), datetime(2024, 11, 1)),  # noqa: DTZ001
        (Month("dec"), datetime(2024, 1, 1)),  # noqa: DTZ001
        (HourRange(Hour(9, 0), Hour(12, 0)), datetime(2024, 11, 7, 9)),  # noqa: DTZ001
        (HourRange(Hour(9, 0), Hour(10, 0)), datetime(2024, 11, 7, 10)),  # noqa: DTZ001
        (HourRange(Hour(13, 0), Hour(14, 0)), datetime(2024, 11, 6, 14)),  # noqa: DTZ001
        (Always(), None),
        (Never(), None),
        (Constant(True), None),
        (WeekDay("mon") & WeekDay("tue"), None),
    ],
)
def test_previous_change(time_set, expected):
    instant = datetime(2024, 11, 7, 11, 3, 42, 7, tzinfo=TZ)
    expected = expected and expected.replace(tzinfo=TZ)

    assert time_set.previous_change(instant) == expected
    assert (~time_set).previous_change(instant) == expected


def test_strictly_before():
    hours = HourRange(Hour(9, 0), Hour(12, 0))
    begin = datetime(2024, 11, 7, 9, tzinfo=TZ)

    assert hours.previous_change(begin) == datetime(2024, 11, 6, 12, tzinfo=TZ)
    assert hours.previous_change(begin + timedelta(microseconds=1)) == begin


def test_walk_both_ways():
    """Walking to the past finds the changes seen when walking to the future."""

    p = parse_easy_leasy(
        """
        let work_hour be when 9:30~13:30 | 14:30~18:30 | 1:30~3:30
        let holiday be when (25 & dec) | (1 & jan) | (1 & may)
        return (work_hour - (sat | wed)) - holiday
        """
    )
    first = p.next_change(datetime(2024, 1, 1, tzinfo=TZ))
    changes = [first]

    while changes[-1].year == 2024:
        changes.append(p.next_change(changes[-1]))

    walked = [changes[-1]]

    while walked[-1] != first:
        walked.append(p.previous_change(walked[-1]))

    assert [c.timestamp() for c in reversed(walked)] == [c.timestamp() for c in changes]


def test_leap_day():
    p = parse_easy_leasy("return 29 & feb & 9:00~10:00")
    instant = datetime(2023, 6, 1, tzinfo=TZ)
    assert p.previous_change(instant) == datetime(2020, 2, 29, 10, tzinfo=TZ)
