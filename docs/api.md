# Python API

Everything can be imported from `easy_leasy`.

## Parse an expression

### `parse_easy_leasy(expr, context=None)`

Converts an [expression](language.md) into a time set. `context` is a dictionary with the
values that the expression can import, either booleans or time sets.

Errors in the values, such as an unknown variable or timezone, raise a `ValueError`.
Syntax errors raise the exceptions of [Lark](https://lark-parser.readthedocs.io/), which
inherit from `lark.exceptions.LarkError`.

Parsing takes longer than asking a question, so keep the result if you need it again.

## Query a time set

### `value_at(instant)`

Tells if the instant is included.

### `next_change(instant)`

Gives the first instant **strictly after** the provided one at which the value changes,
or `None` if there isn't any.

### `previous_change(instant)`

Gives the last instant **strictly before** the provided one at which the value changed,
or `None` if there isn't any.

In both directions, the returned instant is the first one having the new value, and uses
the timezone you provided:

```pycon
>>> from datetime import datetime
>>> from zoneinfo import ZoneInfo
>>> from easy_leasy import Day, Hour, HourRange, Month, WeekDay
>>> monday = WeekDay("mon")
>>> now = datetime(2024, 11, 7, 12, 0, tzinfo=ZoneInfo("Europe/Paris"))
>>> start = monday.next_change(now)
>>> print(start, monday.value_at(start))
2024-11-11 00:00:00+01:00 True
>>> print(monday.previous_change(now))
2024-11-05 00:00:00+01:00
```

!!! note "`None` can also mean that the search gave up"

    The search stops after 10,000 steps, or 400 years. This is enough for usual rules,
    but a change which is extremely rare may not be found.

## Build time sets

You can do without the language, using the same operators:

```pycon
>>> hours = HourRange(Hour(9, 0), Hour(18, 0))
>>> christmas = Day(25) & Month("dec")
>>> shop = (hours & ~WeekDay("sun")) - christmas
>>> shop.value_at(now)
True
```

| Class | Language | Included |
| --- | --- | --- |
| `HourRange(Hour(9, 0), Hour(18, 0))` | `9:00~18:00` | A range of hours, with [options for DST](timezones.md#daylight-saving-time) |
| `WeekDay("mon")` | `mon` | A day of the week |
| `Day(25)` | `25` | A day of the month |
| `Month("dec")` | `dec` | A month |
| `Always()` | `always` | Everything |
| `Never()` | `never` | Nothing |
| `Constant(True)` | | Everything or nothing, depending on the value |
| `InTimezone(time_set, tz)` | `timezone be` | Another time set, in a given timezone |

| Operator | Class |
| --- | --- |
| `a | b` | `Union(a, b)` |
| `a & b` | `Intersection(a, b)` |
| `a - b` | `Difference(a, b)` |
| `a ^ b` | `SymmetricDifference(a, b)`, for what is in only one of them. Not available in the language |
| `~a` | `Complement(a)` |

`InTimezone` is the equivalent of a [timezone block](timezones.md#several-timezones):

```pycon
>>> from easy_leasy import InTimezone
>>> tokyo = InTimezone(hours, ZoneInfo("Asia/Tokyo"))
>>> print(tokyo.next_change(now))
2024-11-08 01:00:00+01:00
```

## Write your own time set

Inherit from `BaseTimeSet` to cover what the library can't express, such as the two
hours which follow an event:

```pycon
>>> from dataclasses import dataclass
>>> from datetime import timedelta
>>> from easy_leasy import parse_easy_leasy
>>> from easy_leasy._base import BaseTimeSet
>>> @dataclass
... class After(BaseTimeSet):
...     event: datetime
...     duration: timedelta
...
...     def value_at(self, instant):
...         return self.event <= instant < self.event + self.duration
...
...     def _next_event(self, instant):
...         for bound in (self.event, self.event + self.duration):
...             if instant < bound:
...                 return bound
>>> deployed = After(
...     datetime(2024, 11, 7, 17, 0, tzinfo=ZoneInfo("UTC")), timedelta(hours=2)
... )
>>> preview = parse_easy_leasy(
...     "from context import deployed return deployed | 9:00~18:00",
...     {"deployed": deployed},
... )
>>> print(preview.next_change(now))
2024-11-07 20:00:00+01:00
```

- `value_at(instant)` tells if the instant is included
- `_next_event(instant)` gives a later instant until which the value can't change, or
  `None` if it never changes again
- `_previous_event(instant)` is the reverse: an instant since which the value is the same,
  at the latest the provided one. It is only needed to use `previous_change()`

The Rust engine can't run such classes, so expressions which contain one are entirely
computed in Python.

## Check the engine

### `active_engine()`

Gives `"rust"` if the [Rust engine](performance.md#rust-engine) is used, or `"python"`.
