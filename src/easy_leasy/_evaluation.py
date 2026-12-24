"""
Evaluation of a tree of time sets at a given instant.

The naive way to find the next change of an expression is to ask each operand
for its own next change, which each ask their own operands, etc. The searches
get nested into each other and the cost explodes with the size of the
expression.

Instead, each time set gives its value together with how far this value is
guaranteed to hold: a span. Operations deduce their span from the ones of their
operands without searching anything, and a single loop at the root jumps from
span to span until the value changes.

Everything is expressed as a distance from the starting point, so that searching
the past or the future is the same thing.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, tzinfo
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ._base import BaseTimeSet


def to_utc(instant: datetime) -> datetime:
    """
    Convert to UTC, because Python compares the wall clocks of datetimes which
    share a timezone, giving wrong results around DST changes. Naive datetimes
    are taken as-is.
    """

    if instant.tzinfo is None:
        return instant.replace(tzinfo=UTC)

    return instant.astimezone(UTC)


def from_utc(instant: datetime, tz: tzinfo | None) -> datetime:
    """Reverse of :func:`to_utc`."""

    if tz is None:
        return instant.replace(tzinfo=None)

    return instant.astimezone(tz)


@dataclass(frozen=True, slots=True)
class Span:
    """
    A value and the distance from the starting point up to which it holds for
    sure (None if it is forever). The value does not necessarily change there.
    """

    value: bool
    reach: timedelta | None

    @classmethod
    def any_of(cls, a: "Span", b: "Span") -> "Span":
        """
        Span of ``a or b``. A single true operand is enough to settle the
        value, so it holds for as long as the most durable of them.
        """

        if a.value and b.value:
            return a if _outlasts(a, b) else b
        elif a.value:
            return a
        elif b.value:
            return b
        else:
            return b if _outlasts(a, b) else a

    @classmethod
    def differ(cls, a: "Span", b: "Span") -> "Span":
        """Span of ``a != b``, which both operands can change at any time."""

        shortest = b if _outlasts(a, b) else a
        return cls(a.value != b.value, shortest.reach)

    def negate(self) -> "Span":
        """Span of the opposite value."""

        return Span(not self.value, self.reach)


def _outlasts(a: Span, b: Span) -> bool:
    if a.reach is None:
        return True

    return b.reach is not None and a.reach > b.reach


class Evaluation:
    """
    Computes the spans of time sets while moving away from a starting point,
    towards the future or the past.

    Spans are remembered until they expire. This way a step only computes what
    has changed since the previous one, and an operand which is used several
    times is only computed once.
    """

    def __init__(self, start: datetime, *, backwards: bool = False):
        self.backwards = backwards
        self._start = to_utc(start)
        self._tz = start.tzinfo
        self._spans: dict[int, Span] = {}
        self.move_to(timedelta(0))

    def move_to(self, distance: timedelta) -> None:
        """Move to a given distance from the starting point."""

        self._distance = distance
        self.instant = self.instant_at(distance)

        # A change belongs to the period which follows it. When going backwards
        # we want the period which precedes it, hence look right before.
        if self.backwards:
            self.instant = from_utc(
                to_utc(self.instant) - datetime.resolution, self._tz
            )

    def instant_at(self, distance: timedelta) -> datetime:
        """Convert a distance into an instant, in the original timezone."""

        utc = self._start - distance if self.backwards else self._start + distance
        return from_utc(utc, self._tz)

    def distance_to(self, instant: datetime) -> timedelta:
        """Reverse of :meth:`instant_at`."""

        distance = to_utc(instant) - self._start
        return -distance if self.backwards else distance

    def span(self, time_set: "BaseTimeSet") -> Span:
        """Give the span of this time set at the current instant."""

        span = self._spans.get(id(time_set))

        if span is None or (span.reach is not None and span.reach <= self._distance):
            span = time_set._span(self)
            self._spans[id(time_set)] = span

        return span


def lookup_value(time_set: "BaseTimeSet", instant: datetime) -> bool:
    """
    Compute the value of a tree at a given instant, going only once through the
    operations which are used several times.
    """

    values: dict[int, bool] = {}

    def get(ts: "BaseTimeSet") -> bool:
        if (value := values.get(id(ts))) is None:
            value = values[id(ts)] = ts._value(instant, get)

        return value

    return get(time_set)


ValueGetter = Callable[["BaseTimeSet"], bool]
