from abc import abstractmethod
from dataclasses import dataclass
from datetime import datetime

from ._base import BaseTimeSet
from ._evaluation import Evaluation, Span, ValueGetter, from_utc, lookup_value


@dataclass
class Operation(BaseTimeSet):
    """
    Base for the time sets which combine other ones. They only need to say how
    to combine values and spans.
    """

    @abstractmethod
    def _value(self, instant: datetime, get: ValueGetter) -> bool:
        raise NotImplementedError

    @abstractmethod
    def _span(self, evaluation: Evaluation) -> Span:
        raise NotImplementedError

    def _next_event(self, instant: datetime) -> datetime | None:
        until = Evaluation(instant).span(self).until
        return None if until is None else from_utc(until, instant.tzinfo)

    def value_at(self, instant: datetime) -> bool:
        return lookup_value(self, instant)


@dataclass
class Union(Operation):
    a: BaseTimeSet
    b: BaseTimeSet

    def _value(self, instant: datetime, get: ValueGetter) -> bool:
        return get(self.a) or get(self.b)

    def _span(self, evaluation: Evaluation) -> Span:
        return Span.any_of(evaluation.span(self.a), evaluation.span(self.b))


@dataclass
class Intersection(Operation):
    a: BaseTimeSet
    b: BaseTimeSet

    def _value(self, instant: datetime, get: ValueGetter) -> bool:
        return get(self.a) and get(self.b)

    def _span(self, evaluation: Evaluation) -> Span:
        # a & b = ~(~a | ~b)
        return Span.any_of(
            evaluation.span(self.a).negate(),
            evaluation.span(self.b).negate(),
        ).negate()


@dataclass
class Difference(Operation):
    a: BaseTimeSet
    b: BaseTimeSet

    def _value(self, instant: datetime, get: ValueGetter) -> bool:
        return get(self.a) and not get(self.b)

    def _span(self, evaluation: Evaluation) -> Span:
        # a - b = ~(~a | b)
        return Span.any_of(
            evaluation.span(self.a).negate(),
            evaluation.span(self.b),
        ).negate()


@dataclass
class SymmetricDifference(Operation):
    a: BaseTimeSet
    b: BaseTimeSet

    def _value(self, instant: datetime, get: ValueGetter) -> bool:
        return get(self.a) != get(self.b)

    def _span(self, evaluation: Evaluation) -> Span:
        return Span.differ(evaluation.span(self.a), evaluation.span(self.b))


@dataclass
class Complement(Operation):
    a: BaseTimeSet

    def _value(self, instant: datetime, get: ValueGetter) -> bool:
        return not get(self.a)

    def _span(self, evaluation: Evaluation) -> Span:
        return evaluation.span(self.a).negate()
