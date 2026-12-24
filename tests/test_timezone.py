from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

from easy_leasy import Hour, HourRange, InTimezone, WeekDay, parse_easy_leasy

PARIS = ZoneInfo("Europe/Paris")
NEW_YORK = ZoneInfo("America/New_York")
TOKYO = ZoneInfo("Asia/Tokyo")


def test_block():
    p = parse_easy_leasy(
        """
        timezone be Europe/Paris
        let work be when 1:00~18:00

        {
            timezone be America/New_York
            let night be when 20:00~00:00
        }

        return work - night
        """
    )

    # Night in New York is from 2:00 to 6:00 in Paris
    dt = datetime(2024, 11, 7, 0, 30, tzinfo=PARIS)
    changes = []

    for _ in range(4):
        dt = p.next_change(dt)
        assert dt.tzinfo is PARIS
        changes.append(dt.hour)

    assert changes == [1, 2, 6, 18]
    assert p.previous_change(dt) == datetime(2024, 11, 7, 6, tzinfo=PARIS)


def test_result_is_in_the_provided_timezone():
    p = parse_easy_leasy("timezone be Europe/Paris return 9:00~18:00")
    dt = p.next_change(datetime(2024, 11, 7, 0, 0, tzinfo=UTC))

    assert dt.isoformat() == "2024-11-07T08:00:00+00:00"


def test_dst_changes_are_not_simultaneous():
    p = parse_easy_leasy("timezone be America/New_York return 9:00~10:00")

    # New York switched on march 10th, and Paris on march 31st
    for day, hour in [(8, 15), (12, 14), (30, 14)]:
        dt = p.next_change(datetime(2024, 3, day, 11, tzinfo=PARIS))
        assert dt == datetime(2024, 3, day, hour, tzinfo=PARIS)

    dt = p.next_change(datetime(2024, 4, 1, 11, tzinfo=PARIS))
    assert dt == datetime(2024, 4, 1, 15, tzinfo=PARIS)


def test_scopes():
    p = parse_easy_leasy(
        """
        let floating be when mon
        {
            let outer be when tue & floating
            timezone be Europe/Paris
            {
                let inherited be when wed
                { timezone be Asia/Tokyo let inner be when thu & outer }
            }
        }
        return floating | inherited | inner | fri
        """
    )

    # ((floating | inherited) | inner) | fri, whatever the way it is grouped
    found = {}

    def walk(ts, tz=None):
        if isinstance(ts, InTimezone):
            walk(ts.a, ts.timezone)
        elif isinstance(ts, WeekDay):
            found[ts.day] = tz
        else:
            walk(ts.a, tz)
            walk(ts.b, tz)

    walk(p)
    assert found == {
        "mon": None,
        "tue": PARIS,
        "wed": PARIS,
        "thu": TOKYO,
        "fri": None,
    }


def test_import():
    monday = WeekDay("mon")
    p = parse_easy_leasy(
        """
        { timezone be Asia/Tokyo from context import day from context import flag }
        return day & flag
        """,
        {"day": monday, "flag": True},
    )

    assert p.next_change(datetime(2024, 11, 9, tzinfo=UTC)) == datetime(
        2024, 11, 10, 15, tzinfo=UTC
    )
    assert monday == WeekDay("mon")


def test_timezone_is_still_a_valid_name():
    p = parse_easy_leasy("let timezone be when mon return timezone")
    assert p == WeekDay("mon")


@pytest.mark.parametrize("name", ["UTC", "Etc/GMT-5", "America/Argentina/Buenos_Aires"])
def test_names(name: str):
    p = parse_easy_leasy(f"timezone be {name} return mon")
    assert p == InTimezone(WeekDay("mon"), ZoneInfo(name))


@pytest.mark.parametrize("name", ["Europe/Pariss", "Europe", "nope"])
def test_unknown_timezone(name: str):
    with pytest.raises(ValueError, match=f"Unknown timezone '{name}'"):
        parse_easy_leasy(f"timezone be {name} return mon")


def test_timezone_set_twice():
    with pytest.raises(ValueError, match="once per block"):
        parse_easy_leasy("timezone be UTC timezone be Asia/Tokyo return mon")


@pytest.mark.fallback
def test_naive_datetime():
    p = parse_easy_leasy("timezone be UTC return mon")

    with pytest.raises(ValueError, match="aware"):
        p.next_change(datetime(2024, 11, 9))  # noqa: DTZ001


def test_range_until_midnight():
    evening = HourRange(Hour(20, 0), Hour(0, 0))
    dt = datetime(2024, 11, 7, 12, tzinfo=PARIS)

    assert evening.value_at(datetime(2024, 11, 7, 23, 59, tzinfo=PARIS)) is True
    assert evening.value_at(datetime(2024, 11, 8, tzinfo=PARIS)) is False
    assert evening.next_change(dt) == datetime(2024, 11, 7, 20, tzinfo=PARIS)
    assert evening.next_change(evening.next_change(dt)) == datetime(
        2024, 11, 8, tzinfo=PARIS
    )
    assert evening.previous_change(dt) == datetime(2024, 11, 7, tzinfo=PARIS)

    for begin, end in [(Hour(22, 0), Hour(6, 0)), (Hour(0, 0), Hour(0, 0))]:
        with pytest.raises(ValueError, match="greater"):
            HourRange(begin, end)
