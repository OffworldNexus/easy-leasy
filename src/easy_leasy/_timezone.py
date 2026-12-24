from dataclasses import dataclass
from datetime import datetime, tzinfo

from ._base import BaseTimeSet


@dataclass
class InTimezone(BaseTimeSet):
    """
    Evaluates a time set in a given timezone, instead of the timezone of the
    datetime which is provided when querying it.
    """

    a: BaseTimeSet
    timezone: tzinfo

    def _localize(self, instant: datetime) -> datetime:
        if instant.tzinfo is None:
            msg = "Rules with a timezone can only be used with aware datetimes"
            raise ValueError(msg)

        return instant.astimezone(self.timezone)

    def _next_event(self, instant: datetime) -> datetime | None:
        event = self.a._next_event(self._localize(instant))
        return None if event is None else event.astimezone(instant.tzinfo)

    def _previous_event(self, instant: datetime) -> datetime | None:
        event = self.a._previous_event(self._localize(instant))
        return None if event is None else event.astimezone(instant.tzinfo)

    def value_at(self, instant: datetime) -> bool:
        return self.a.value_at(self._localize(instant))
