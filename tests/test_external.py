"""
Checks time sets which are implemented by users of the library. They only have
to provide `_next_event()` and `value_at()`, and get into expressions through the
context. The Rust engine doesn't know them.
"""

import random
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from easy_leasy import InTimezone, WeekDay, parse_easy_leasy

# Not exported by the package, but this is where existing code imports it from
from easy_leasy._base import BaseTimeSet
from tests import test_random

pytestmark = pytest.mark.fallback

PARIS = ZoneInfo("Europe/Paris")

# A Friday
EVENT = datetime(2024, 11, 8, 17, 0, tzinfo=PARIS)


@dataclass
class After(BaseTimeSet):
    """Covers some time after an event, only once."""

    event: datetime
    duration: timedelta

    def _bounds(self) -> tuple[datetime, datetime]:
        begin = self.event.astimezone(UTC)
        return begin, begin + self.duration

    def _next_event(self, instant: datetime) -> datetime | None:
        for bound in self._bounds():
            if instant.astimezone(UTC) < bound:
                return bound.astimezone(instant.tzinfo)

        return None

    def value_at(self, instant: datetime) -> bool:
        begin, end = self._bounds()
        return begin <= instant.astimezone(UTC) < end


@dataclass
class ReversibleAfter(After):
    """The same, with the optional method to search the past."""

    def _previous_event(self, instant: datetime) -> datetime | None:
        for bound in reversed(self._bounds()):
            if bound <= instant.astimezone(UTC):
                return bound.astimezone(instant.tzinfo)

        return None


@dataclass
class Wrapper(BaseTimeSet):
    """Hides a rule of the library behind an external class."""

    rule: BaseTimeSet

    def _next_event(self, instant: datetime) -> datetime | None:
        return self.rule._next_event(instant)

    def _previous_event(self, instant: datetime) -> datetime | None:
        return self.rule._previous_event(instant)

    def value_at(self, instant: datetime) -> bool:
        return self.rule.value_at(instant)


def changes(time_set: BaseTimeSet, instant: datetime) -> list[str]:
    found = []

    while instant := time_set.next_change(instant):
        found.append(instant.isoformat())

    return found


@pytest.mark.parametrize("event_tz", [UTC, PARIS, ZoneInfo("Asia/Tokyo")])
def test_alone(event_tz):
    after = After(EVENT.astimezone(event_tz), timedelta(hours=2))

    assert changes(after, EVENT - timedelta(days=1)) == [
        "2024-11-08T17:00:00+01:00",
        "2024-11-08T19:00:00+01:00",
    ]
    assert not after.value_at(EVENT - datetime.resolution)
    assert after.value_at(EVENT)
    assert not after.value_at(EVENT + timedelta(hours=2))


def test_duration_across_dst():
    """The duration is exact, even if the clock changes in the meantime."""

    event = datetime(2024, 10, 26, 17, 0, tzinfo=PARIS)

    assert changes(After(event, timedelta(days=1)), event) == [
        "2024-10-27T16:00:00+01:00"
    ]


@pytest.mark.parametrize(
    ("is_leader", "expected"),
    [
        (
            False,
            [
                # Recently deployed, until Friday evening
                "2024-11-08T17:00:00+01:00",
                "2024-11-08T21:00:00+01:00",
                # Worked on for 4 days, but only during working hours
                "2024-11-11T09:00:00+01:00",
                "2024-11-11T18:00:00+01:00",
                "2024-11-12T09:00:00+01:00",
                "2024-11-12T17:00:00+01:00",
            ],
        ),
        (True, []),
    ],
)
def test_from_context(is_leader: bool, expected: list[str]):
    time_set = parse_easy_leasy(
        """
        from context import is_leader
        from context import deployed_recently
        from context import worked_on

        let hours be when 9:00~18:00
        let days be when mon | tue | wed | thu | fri

        return is_leader | deployed_recently | (worked_on & (hours & days))
        """,
        {
            "is_leader": is_leader,
            "deployed_recently": After(EVENT, timedelta(hours=4)),
            "worked_on": After(EVENT, timedelta(days=4)),
        },
    )

    assert changes(time_set, EVENT - timedelta(hours=1)) == expected
    assert time_set.value_at(EVENT)
    assert time_set.value_at(EVENT - timedelta(hours=1)) is is_leader


def test_in_timezone():
    """Rules around it can change timezone, the event remains the same."""

    after = After(EVENT, timedelta(days=1))
    time_set = InTimezone(after & WeekDay("sat"), ZoneInfo("Asia/Tokyo"))

    assert changes(time_set, EVENT - timedelta(days=1)) == [
        # The event itself is already on Saturday in Tokyo
        "2024-11-08T17:00:00+01:00",
        "2024-11-09T16:00:00+01:00",
    ]


def test_previous_change():
    time_set = ReversibleAfter(EVENT, timedelta(days=1)) - WeekDay("sat")
    monday = EVENT + timedelta(days=3)

    end = time_set.previous_change(monday)
    assert end == datetime(2024, 11, 9, tzinfo=PARIS)
    assert time_set.previous_change(end) == EVENT
    assert time_set.previous_change(EVENT) is None


def test_previous_change_not_provided():
    """It is optional, so that classes made before it existed still work."""

    time_set = After(EVENT, timedelta(days=1)) | WeekDay("mon")

    with pytest.raises(NotImplementedError):
        time_set.previous_change(EVENT)


@pytest.mark.parametrize("seed", range(100))
def test_same_as_builtin(seed: int, monkeypatch: pytest.MonkeyPatch):
    """Going through external classes doesn't change the results."""

    monkeypatch.setattr("easy_leasy._base.CHANGE_SAFEGUARD", 500)

    builtin, _ = test_random.random_expression(random.Random(seed), depth=3)  # noqa: S311

    random_scalar = test_random.random_scalar
    monkeypatch.setattr(
        test_random, "random_scalar", lambda rng: Wrapper(random_scalar(rng))
    )
    external, _ = test_random.random_expression(random.Random(seed), depth=3)  # noqa: S311
    assert "Wrapper" in repr(external)

    rng = random.Random(seed)  # noqa: S311

    for _ in range(3):
        instant = EVENT + timedelta(days=rng.uniform(-1000, 1000))

        assert external.value_at(instant) == builtin.value_at(instant)
        assert external.next_change(instant) == builtin.next_change(instant)
        assert external.previous_change(instant) == builtin.previous_change(instant)
