# Easy Leasy

[![CI](https://github.com/OffworldNexus/easy-leasy/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/OffworldNexus/easy-leasy/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/easy-leasy.svg)](https://pypi.org/project/easy-leasy/)
[![Docs](https://img.shields.io/badge/docs-offworldnexus.github.io%2Feasy--leasy-blue.svg)](https://offworldnexus.github.io/easy-leasy/)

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

## Documentation

Everything is on [offworldnexus.github.io/easy-leasy](https://offworldnexus.github.io/easy-leasy/):

- [Getting started](https://offworldnexus.github.io/easy-leasy/getting-started/)
- [Language](https://offworldnexus.github.io/easy-leasy/language/), and its
  [timezones](https://offworldnexus.github.io/easy-leasy/timezones/)
- [Python API](https://offworldnexus.github.io/easy-leasy/api/)
- [Contributing](https://offworldnexus.github.io/easy-leasy/contributing/), including how to release
