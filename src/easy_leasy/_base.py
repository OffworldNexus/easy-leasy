from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta

from . import _engine
from ._evaluation import Evaluation, Span, ValueGetter

# Maximum number of steps to perform when searching for a change
CHANGE_SAFEGUARD = 10_000

# The Gregorian calendar repeats itself every 400 years, a value which held for
# that long will never change.
CHANGE_HORIZON = timedelta(days=146_097)


@dataclass
class BaseTimeSet(ABC):
    @abstractmethod
    def _next_event(self, instant: datetime) -> datetime | None:
        """
        Give an instant, strictly after the provided one, until which the value
        is guaranteed not to change. None means that it never changes.
        """

        raise NotImplementedError

    def _previous_event(self, instant: datetime) -> datetime | None:
        """
        Give an instant, before the provided one or equal to it, since which the
        value is guaranteed to be the same. None means that it always was.
        """

        raise NotImplementedError

    @abstractmethod
    def value_at(self, instant: datetime) -> bool:
        raise NotImplementedError

    def _value(self, instant: datetime, get: ValueGetter) -> bool:
        """Same as value_at(), but operations use get() to read their operands."""

        return self.value_at(instant)

    def _span(self, evaluation: Evaluation) -> Span:
        """Compute the current value and how far it holds."""

        instant = evaluation.instant

        if evaluation.backwards:
            event = self._previous_event(instant)
        else:
            event = self._next_event(instant)

        return Span(
            self.value_at(instant),
            None if event is None else evaluation.distance_to(event),
        )

    def next_change(self, instant: datetime) -> datetime | None:
        """
        Find the first instant after the provided one at which the value
        changes, or None if there is none.
        """

        return self._find_change(instant, backwards=False)

    def previous_change(self, instant: datetime) -> datetime | None:
        """
        Find the last instant before the provided one (and different from it) at
        which the value changed, or None if there is none.
        """

        return self._find_change(instant, backwards=True)

    def _find_change(self, instant: datetime, *, backwards: bool) -> datetime | None:
        if _engine.rust is not None:
            change = _engine.rust.find_change(
                self,
                instant,
                backwards=backwards,
                max_steps=CHANGE_SAFEGUARD,
                horizon=CHANGE_HORIZON,
            )

            if change is not NotImplemented:
                return change

        evaluation = Evaluation(instant, backwards=backwards)
        span = evaluation.span(self)
        start_value = span.value

        for _ in range(CHANGE_SAFEGUARD):
            if span.reach is None or span.reach > CHANGE_HORIZON:
                return None

            change = span.reach
            evaluation.move_to(change)
            span = evaluation.span(self)

            if span.value != start_value:
                return evaluation.instant_at(change)

        return None

    def __or__(self, other) -> "BaseTimeSet":
        from ._operations import Union

        assert isinstance(  # noqa: S101
            other, BaseTimeSet
        ), f"Cannot union {self.__class__} with {other.__class__}"

        return Union(self, other)

    def __and__(self, other) -> "BaseTimeSet":
        from ._operations import Intersection

        assert isinstance(  # noqa: S101
            other, BaseTimeSet
        ), f"Cannot intersect {self.__class__} with {other.__class__}"

        return Intersection(self, other)

    def __sub__(self, other) -> "BaseTimeSet":
        from ._operations import Difference

        assert isinstance(  # noqa: S101
            other, BaseTimeSet
        ), f"Cannot subtract {self.__class__} with {other.__class__}"

        return Difference(self, other)

    def __xor__(self, other) -> "BaseTimeSet":
        from ._operations import SymmetricDifference

        assert isinstance(  # noqa: S101
            other, BaseTimeSet
        ), f"Cannot symmetric difference {self.__class__} with {other.__class__}"

        return SymmetricDifference(self, other)

    def __invert__(self) -> "BaseTimeSet":
        from ._operations import Complement

        return Complement(self)
