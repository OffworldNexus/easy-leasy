from abc import abstractmethod
from dataclasses import dataclass
from datetime import datetime

from . import _engine
from ._base import BaseTimeSet
from ._evaluation import Evaluation, Span, ValueGetter, lookup_value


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
        evaluation = Evaluation(instant)
        reach = evaluation.span(self).reach
        return None if reach is None else evaluation.instant_at(reach)

    def _previous_event(self, instant: datetime) -> datetime | None:
        # Going backwards looks right before the starting point, but here the
        # instant itself has to be part of the period.
        evaluation = Evaluation(instant + datetime.resolution, backwards=True)
        reach = evaluation.span(self).reach
        return None if reach is None else evaluation.instant_at(reach)

    def value_at(self, instant: datetime) -> bool:
        if _engine.rust is not None:
            value = _engine.rust.value_at(self, instant)

            if value is not NotImplemented:
                return value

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
