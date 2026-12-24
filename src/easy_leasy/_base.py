from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta

from ._evaluation import Evaluation, Span, ValueGetter, to_utc

# Maximum number of steps to perform when computing the next change
NEXT_CHANGE_SAFEGUARD = 10_000

# The Gregorian calendar repeats itself every 400 years, a value which held for
# that long will never change.
NEXT_CHANGE_HORIZON = timedelta(days=146_097)


@dataclass
class BaseTimeSet(ABC):
    @abstractmethod
    def _next_event(self, instant: datetime) -> datetime | None:
        """
        Give an instant, strictly after the provided one, until which the value
        is guaranteed not to change. None means that it never changes.
        """

        raise NotImplementedError

    @abstractmethod
    def value_at(self, instant: datetime) -> bool:
        raise NotImplementedError

    def _value(self, instant: datetime, get: ValueGetter) -> bool:
        """Same as value_at(), but operations use get() to read their operands."""

        return self.value_at(instant)

    def _span(self, evaluation: Evaluation) -> Span:
        """Compute the current value and until when it holds."""

        event = self._next_event(evaluation.instant)

        return Span(
            self.value_at(evaluation.instant),
            None if event is None else to_utc(event),
        )

    def next_change(self, instant: datetime) -> datetime | None:
        """
        Find the first instant after the provided one at which the value
        changes, or None if there is none.
        """

        evaluation = Evaluation(instant)
        span = evaluation.span(self)
        start_value = span.value
        start = to_utc(instant)

        for _ in range(NEXT_CHANGE_SAFEGUARD):
            if span.until is None or span.until - start > NEXT_CHANGE_HORIZON:
                return None

            evaluation.move_to(span.until)
            span = evaluation.span(self)

            if span.value != start_value:
                return evaluation.instant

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
