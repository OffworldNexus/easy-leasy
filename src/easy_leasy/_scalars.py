import calendar
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, tzinfo
from enum import Enum, auto
from typing import Literal, get_args
from zoneinfo import ZoneInfo

from dateutil import tz as du_tz
from dateutil.relativedelta import relativedelta

from ._base import BaseTimeSet
from ._evaluation import to_utc

WeekDayName = Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
MonthName = Literal[
    "jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"
]


_WEEKDAYS = {name: i for i, name in enumerate(get_args(WeekDayName))}
_MONTHS = {name: i for i, name in enumerate(get_args(MonthName), start=1)}


def _to_weekday(name: WeekDayName) -> int:
    try:
        return _WEEKDAYS[name]
    except KeyError:
        msg = f"Unknown weekday: {name}"
        raise ValueError(msg) from None


def _to_month(name: MonthName) -> int:
    try:
        return _MONTHS[name]
    except KeyError:
        msg = f"Unknown month: {name}"
        raise ValueError(msg) from None


def _midnight(day: date, tz: tzinfo | None) -> datetime:
    return datetime(day.year, day.month, day.day, tzinfo=tz)


def _add_months(year: int, month: int, months: int) -> tuple[int, int]:
    years, month = divmod(month - 1 + months, 12)
    return year + years, month + 1


def _ensure_aware(dt: datetime) -> datetime:
    """If dt is not aware, fucking die"""

    assert dt.tzinfo  # noqa: S101
    return dt


@dataclass
class WeekDay(BaseTimeSet):
    day: WeekDayName

    def _next_event(self, instant: datetime) -> datetime | None:
        days = (_to_weekday(self.day) - instant.weekday()) % 7
        return _midnight(instant.date() + timedelta(days=days or 1), instant.tzinfo)

    def _previous_event(self, instant: datetime) -> datetime | None:
        days = (instant.weekday() - _to_weekday(self.day)) % 7
        days = max(days - 1, 0)  # The day after the target, or the target itself
        return _midnight(instant.date() - timedelta(days=days), instant.tzinfo)

    def value_at(self, instant: datetime) -> bool:
        return instant.weekday() == _to_weekday(self.day)


@dataclass
class Day(BaseTimeSet):
    day: int

    def __post_init__(self):
        if self.day < 1 or self.day > 31:
            msg = "Day must be between 1 and 31"
            raise ValueError(msg)

    def _next_event(self, instant: datetime) -> datetime | None:
        if instant.day == self.day:
            return _midnight(instant.date() + timedelta(days=1), instant.tzinfo)

        year, month = instant.year, instant.month

        if instant.day > self.day:
            year, month = _add_months(year, month, 1)

        # Skip the months that don't have this day
        while self.day > calendar.monthrange(year, month)[1]:
            year, month = _add_months(year, month, 1)

        return datetime(year, month, self.day, tzinfo=instant.tzinfo)

    def _previous_event(self, instant: datetime) -> datetime | None:
        if instant.day == self.day:
            return _midnight(instant.date(), instant.tzinfo)

        year, month = instant.year, instant.month

        if instant.day < self.day:
            year, month = _add_months(year, month, -1)

        # Skip the months that don't have this day
        while self.day > calendar.monthrange(year, month)[1]:
            year, month = _add_months(year, month, -1)

        end = date(year, month, self.day) + timedelta(days=1)

        return _midnight(end, instant.tzinfo)

    def value_at(self, instant: datetime) -> bool:
        return instant.day == self.day


@dataclass
class Month(BaseTimeSet):
    month: MonthName

    def _next_event(self, instant: datetime) -> datetime | None:
        months = (_to_month(self.month) - instant.month) % 12
        year, month = _add_months(instant.year, instant.month, months or 1)
        return datetime(year, month, 1, tzinfo=instant.tzinfo)

    def _previous_event(self, instant: datetime) -> datetime | None:
        months = (instant.month - _to_month(self.month)) % 12
        months = max(months - 1, 0)  # The month after the target, or the target
        year, month = _add_months(instant.year, instant.month, -months)
        return datetime(year, month, 1, tzinfo=instant.tzinfo)

    def value_at(self, instant: datetime) -> bool:
        return instant.month == _to_month(self.month)


@dataclass(frozen=True, eq=True, order=True)
class Hour:
    hour: int
    minute: int

    def __post_init__(self):
        assert 0 <= self.hour < 24  # noqa: S101
        assert 0 <= self.minute < 60  # noqa: S101

    @classmethod
    def from_datetime(cls, dt: datetime) -> "Hour":
        return cls(dt.hour, dt.minute)

    def seconds(self) -> int:
        return self.hour * 3600 + self.minute * 60


class DstStretch(Enum):
    KEEP_WALL_CLOCK = auto()
    KEEP_DURATION = auto()


class DstStick(Enum):
    STICK_TO_BEGIN = auto()
    STICK_TO_END = auto()


@dataclass
class HourRange(BaseTimeSet):
    hour_begin: Hour
    hour_end: Hour
    dst_stretch: DstStretch = DstStretch.KEEP_DURATION
    dst_stick: DstStick = DstStick.STICK_TO_BEGIN

    @property
    def duration(self) -> relativedelta:
        return relativedelta(seconds=self._duration_seconds)

    @property
    def _ends_at_midnight(self) -> bool:
        """As an end, 00:00 is the midnight which closes the day."""

        return self.hour_end == Hour(0, 0)

    @property
    def _duration_seconds(self) -> int:
        end = 24 * 3600 if self._ends_at_midnight else self.hour_end.seconds()
        return end - self.hour_begin.seconds()

    def __post_init__(self):
        # For a whole day, there is Always
        if self._duration_seconds <= 0 or self.hour_begin == self.hour_end:
            msg = "hour_end must be greater than hour_begin"
            raise ValueError(msg)

    def _adjust_datetime_range(self, instant: datetime) -> tuple[datetime, datetime]:
        dt_begin = instant + relativedelta(
            hour=self.hour_begin.hour,
            minute=self.hour_begin.minute,
            second=0,
            microsecond=0,
        )
        dt_end = instant + relativedelta(
            days=1 if self._ends_at_midnight else 0,
            hour=self.hour_end.hour,
            minute=self.hour_end.minute,
            second=0,
            microsecond=0,
        )

        if not du_tz.datetime_exists(dt_begin):
            dt_begin = du_tz.resolve_imaginary(dt_begin)
            if self.dst_stretch == DstStretch.KEEP_DURATION:
                dt_end = dt_begin + self.duration
        elif du_tz.datetime_ambiguous(dt_begin):
            dt_begin = du_tz.enfold(dt_begin, fold=0)

        if not du_tz.datetime_exists(dt_end):
            dt_end = du_tz.resolve_imaginary(dt_end)
        elif du_tz.datetime_ambiguous(dt_end):
            dt_end = du_tz.enfold(dt_end, fold=1)

        utc_end = dt_end.astimezone(ZoneInfo("UTC"))
        utc_begin = dt_begin.astimezone(ZoneInfo("UTC"))

        dt_duration = (utc_end - utc_begin).total_seconds()
        normal_duration = self._duration_seconds

        if (
            dt_duration != normal_duration
            and self.dst_stretch == DstStretch.KEEP_DURATION
        ):
            if self.dst_stick == DstStick.STICK_TO_BEGIN:
                utc_end = utc_begin + self.duration
            else:
                utc_begin = utc_end - self.duration

            dt_begin = utc_begin.astimezone(dt_begin.tzinfo)
            dt_end = utc_end.astimezone(dt_begin.tzinfo)

        return dt_begin, dt_end

    def _range_on(self, day: date, tz: tzinfo | None) -> tuple[datetime, datetime]:
        """Compute the range of a given day, with DST adjustments if required."""

        midnight = _midnight(day, tz)
        next_day = day + timedelta(days=1)
        next_midnight = _midnight(next_day, tz)

        # Adjustments are expensive but most days don't have a DST change
        if tz is None or midnight.utcoffset() != next_midnight.utcoffset():
            return self._adjust_datetime_range(midnight)

        return (
            datetime.combine(
                day, time(self.hour_begin.hour, self.hour_begin.minute), tz
            ),
            datetime.combine(
                next_day if self._ends_at_midnight else day,
                time(self.hour_end.hour, self.hour_end.minute),
                tz,
            ),
        )

    def _locate(self, instant: datetime) -> tuple[bool, datetime]:
        """
        Tell if the instant is within a range, and when this range ends or else
        when the next one begins.

        DST adjustments can push a range over midnight, on either side, so the
        ranges of the surrounding days have to be considered as well.
        """

        utc_instant = to_utc(instant)
        day = instant.date() - timedelta(days=1)

        while True:
            begin, end = self._range_on(day, instant.tzinfo)

            if utc_instant < to_utc(end):
                if utc_instant < to_utc(begin):
                    return False, begin

                return True, end

            day += timedelta(days=1)

    def _next_event(self, instant: datetime) -> datetime:
        return self._locate(instant)[1]

    def _previous_event(self, instant: datetime) -> datetime:
        """Same as _locate(), but going through the days in reverse."""

        utc_instant = to_utc(instant)
        day = instant.date() + timedelta(days=1)

        while True:
            begin, end = self._range_on(day, instant.tzinfo)

            if utc_instant >= to_utc(end):
                return end
            elif utc_instant >= to_utc(begin):
                return begin

            day -= timedelta(days=1)

    def value_at(self, instant: datetime) -> bool:
        return self._locate(instant)[0]


@dataclass()
class Always(BaseTimeSet):
    def value_at(self, instant: datetime) -> bool:
        return True

    def _next_event(self, instant: datetime) -> datetime | None:
        return None

    def _previous_event(self, instant: datetime) -> datetime | None:
        return None


@dataclass()
class Never(BaseTimeSet):
    def value_at(self, instant: datetime) -> bool:
        return False

    def _next_event(self, instant: datetime) -> datetime | None:
        return None

    def _previous_event(self, instant: datetime) -> datetime | None:
        return None


@dataclass()
class Constant(BaseTimeSet):
    value: bool

    def value_at(self, instant: datetime) -> bool:
        return self.value

    def _next_event(self, instant: datetime) -> datetime | None:
        return None

    def _previous_event(self, instant: datetime) -> datetime | None:
        return None
