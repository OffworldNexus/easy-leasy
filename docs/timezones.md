# Timezones and DST

## The default timezone

Without any indication, rules use the timezone of the `datetime` you provide. The same
expression then means 9:00 in Paris for one caller, and 9:00 in Tokyo for another.

## Set the timezone

`timezone be` attaches the rules to a place:

```pycon
>>> from datetime import datetime
>>> from zoneinfo import ZoneInfo
>>> from easy_leasy import parse_easy_leasy
>>> office = parse_easy_leasy("""
...     timezone be Europe/Paris
...     return 9:00~18:00
... """)
>>> now = datetime(2024, 11, 7, 7, 0, tzinfo=ZoneInfo("UTC"))
>>> print(office.next_change(now))
2024-11-07 08:00:00+00:00
```

The office opens at 9:00 in Paris, which is 8:00 UTC. Results always use the timezone of
the `datetime` you provide.

Names come from the [IANA database](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones),
like those of `ZoneInfo`. Once an expression has a timezone, it refuses naive
`datetime` objects.

## Several timezones

A block limits a timezone to the variables it contains:

```pycon
>>> overlap = parse_easy_leasy("""
...     timezone be Europe/Paris
...     let paris be when 9:00~18:00
...
...     {
...         timezone be America/New_York
...         let new_york be when 9:00~18:00
...     }
...
...     return paris & new_york
... """)
>>> now = datetime(2024, 11, 7, 7, 0, tzinfo=ZoneInfo("Europe/Paris"))
>>> start = overlap.next_change(now)
>>> print(start, "to", overlap.next_change(start))
2024-11-07 15:00:00+01:00 to 2024-11-07 18:00:00+01:00
```

- Variables declared in a block can be used outside of it, and keep the timezone of the
  block
- A timezone applies to its whole block, whatever the position of the statement, and to
  the blocks inside of it
- It can only be set once per block
- An imported variable takes the timezone of the block which imports it

## Daylight saving time

Days don't always last 24 hours. When the clock changes, an hour range can't keep both
its hours and its duration.

By default, a range **starts on time and keeps its duration**. In Paris, on March 31st
2024, the clock jumped from 2:00 to 3:00. A two-hour range starting at 1:30 then ends at
4:30:

```pycon
>>> maintenance = parse_easy_leasy("return 1:30~3:30")
>>> night = datetime(2024, 3, 31, 0, 0, tzinfo=ZoneInfo("Europe/Paris"))
>>> start = maintenance.next_change(night)
>>> print(start, "to", maintenance.next_change(start))
2024-03-31 01:30:00+01:00 to 2024-03-31 04:30:00+02:00
```

From Python, `HourRange` lets you choose with two options:

| Option | Value | Effect |
| --- | --- | --- |
| `dst_stretch` | `DstStretch.KEEP_DURATION` (default) | The duration stays the same, one end moves |
| | `DstStretch.KEEP_WALL_CLOCK` | Both ends stay on time, the duration changes |
| `dst_stick` | `DstStick.STICK_TO_BEGIN` (default) | When keeping the duration, the end moves |
| | `DstStick.STICK_TO_END` | When keeping the duration, the beginning moves |

```pycon
>>> from easy_leasy import DstStretch, Hour, HourRange
>>> maintenance = HourRange(
...     Hour(1, 30), Hour(3, 30), dst_stretch=DstStretch.KEEP_WALL_CLOCK
... )
>>> print(maintenance.next_change(start))
2024-03-31 03:30:00+02:00
```

If a range starts at a time which is skipped, it starts later by the duration of the
jump: 2:30 becomes 3:30.
