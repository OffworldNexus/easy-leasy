# Easy Leasy

Easy Leasy is a Python library for defining time-based rules and manipulating
time sets.

The idea is to express easily things like "open from 9am to 5pm from Monday to
Friday" as a single expression, and then use it both to know if a given time
is in the time set, and to compute the next or previous time change.

## Usage

You can use the `parse_easy_leasy` function to parse an expression into a
`BaseTimeSet` object, which will allow you query that time set.

```python
from easy_leasy import parse_easy_leasy
from datetime import datetime
from zoneinfo import ZoneInfo

p = parse_easy_leasy(
    """
    from context import has_pr

    let work_hour be when 9:30~13:30 | 14:30~18:30
    let work_day be when mon | tue | wed | thu | fri
    let business_hour be when work_hour & work_day

    let xmas be when 25 & dec
    let ny be when 1 & jan
    let work be when 1 & may
    let holiday be when xmas | ny | work

    return business_hour - holiday
    """,
    dict(has_pr=True),
)

now = datetime.now(tz=ZoneInfo("Europe/Paris"))
print(p.value_at(now))
print(p.next_change(now))
```

The `parse_easy_leasy` function takes two arguments: the expression to parse,
and a dictionary of context variables which can either be a boolean or a
`BaseTimeSet` object.

## Rust engine

Searches are 10 to 30 times faster with the optional Rust engine:

```bash
pip install "easy-leasy[rust]"
```

It is pre-built for Linux on amd64 and arm64, and used automatically. Results are
the same, and other platforms use the Python engine.

## Language reference

The language is simple and has 4 different statements:

- `from <namespace> import <name>`: import a variable from the context.
- `let <name> be when <expression>`: declare a new variable `<name>` with the 
  value of `<expression>`.
- `timezone be <timezone>`: evaluate the rules in this timezone, see below.
- `return <expression>`: return the value of `<expression>`.

The only statement that is mandatory is `return`, which is the expression that
will be evaluated to determine the value of the time set.

Expressions are composed of the different types:

- **Hour ranges**: `hour:minute~hour:minute`, within a day. A range can end at
  midnight, for example `20:00~00:00`
- **Days of the week**: `mon | tue | wed | thu | fri | sat | sun`
- **Days of the month**: `1 | 2 | ... | 31`
- **Months**: `jan | feb | ... | dec`
- **Absolutes**: `always | never`

These expressions can be combined using the same operators as the Python sets:

- `|`: union
- `&`: intersection
- `-`: difference
- `~`: complement

### Timezones

By default, rules are evaluated in the timezone of the `datetime` you provide.
Use `timezone be` to choose another one, and a block to limit it to some of the
variables:

```
timezone be Europe/Paris

let work be when 9:00~18:00

{
    timezone be America/New_York
    let night be when 20:00~00:00
}

return work - night
```

- The timezone applies to the whole block it is in, and to the blocks inside of it
- Variables declared in a block can be used outside of it, and keep the timezone
  of the place where they are declared
- Results are still expressed in the timezone of the `datetime` you provide

## API reference

Everything is based on the `BaseTimeSet` class, which can also be used directly
from Python.

It has different implementations, which are:

- `Always`: always true
- `Never`: always false
- `HourRange`: a range of hours
- `Day`: a single day of the week
- `WeekDay`: a single day of the month
- `Month`: a single month
- `Constant`: a constant value
- `InTimezone`: evaluates another time set in a given timezone

As they are subclasses of `BaseTimeSet`, they can be used with the standard
Python set operators, for example:

```python
from easy_leasy import Always, Month

p = Always() & Month("jan")
```

Once you have a `BaseTimeSet` object, you can use the `value_at`, `next_change`
and `previous_change` methods to query the time set.

```python
from easy_leasy import Always
from datetime import datetime
from zoneinfo import ZoneInfo

p = Always()

# Check if the time set is true at a given instant
p.value_at(datetime.now(tz=ZoneInfo("Europe/Paris")))

# Get the next time change
p.next_change(datetime.now(tz=ZoneInfo("Europe/Paris")))

# Get the previous time change
p.previous_change(datetime.now(tz=ZoneInfo("Europe/Paris")))
```

Both return `None` if the value never changes, and never return the instant you
provided even if a change happens right there. This way you can call them again
with their own result to walk through the changes.

## Development

The project is managed with [uv](https://docs.astral.sh/uv/):

- `make test` runs the tests with both engines, it needs a Rust toolchain. Use
  `uv run pytest` to only test the Python one
- `make benchmark` compares the speed of both engines
- `make clean` formats and lints the code

## Releasing

Releases are published to PyPI by the `release.yml` GitHub workflow, through
[trusted publishing](https://docs.pypi.org/trusted-publishers/):

1. Bump the version of both packages, `scripts/check_versions.py` tells if one is
   missing, and merge it
2. Tag that commit as `v<version>` and push the tag
