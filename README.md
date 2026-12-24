<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/OffworldNexus/easy-leasy/develop/.github/brand/header-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/OffworldNexus/easy-leasy/develop/.github/brand/header-light.svg">
  <img src="https://raw.githubusercontent.com/OffworldNexus/easy-leasy/develop/.github/brand/header-light.svg" alt="easy-leasy — Small bird. Always on time." width="960">
</picture>

<p align="center">
  <a href="https://offworldnexus.github.io/easy-leasy/">Documentation</a> ·
  <a href="https://offworldnexus.github.io/easy-leasy/language/">Language</a> ·
  <a href="https://offworldnexus.github.io/easy-leasy/api/">Python API</a> ·
  <a href="https://offworldnexus.github.io/easy-leasy/contributing/">Contribute</a> ·
  <a href="https://pypi.org/project/easy-leasy/">PyPI</a>
</p>

# Say when things are open. Know when that changes.

easy-leasy is a small language and Python library to describe periods of time, like "from
9:30 to 18:30, Monday to Friday, except on Christmas". Write the rules once, then ask
about any instant.

| `value_at()` | `next_change()` | `previous_change()` |
| --- | --- | --- |
| Are we open? | Until when? | Since when? |

## Getting started

```bash
pip install easy-leasy
```

```pycon
>>> from datetime import datetime
>>> from zoneinfo import ZoneInfo
>>> from easy_leasy import parse_easy_leasy
>>> shop = parse_easy_leasy("""
...     let hours be when 9:30~13:30 | 14:30~18:30
...     let days be when mon | tue | wed | thu | fri
...     let holidays be when (25 & dec) | (1 & jan)
...
...     return (hours & days) - holidays
... """)
>>> christmas_eve = datetime(2024, 12, 24, 20, 0, tzinfo=ZoneInfo("Europe/Paris"))
>>> shop.value_at(christmas_eve)
False
>>> print(shop.next_change(christmas_eve))
2024-12-26 09:30:00+01:00
```

[Getting started](https://offworldnexus.github.io/easy-leasy/getting-started/) continues
from there.

## What you get

- **Rules that read like rules**: hours, days and months, combined with `|`, `&`, `-` and
  `~`. See the [language](https://offworldnexus.github.io/easy-leasy/language/).
- **Values from your code**: expressions can import booleans and other time sets.
- **Timezones and DST**: each rule can have its
  [own timezone](https://offworldnexus.github.io/easy-leasy/timezones/), and hour ranges
  survive the nights when the clock jumps.
- **No scanning**: the search jumps from change to change. See
  [how it works](https://offworldnexus.github.io/easy-leasy/how-it-works/).

## Rust engine

```bash
pip install "easy-leasy[fast]"
```

It makes most searches 10 to 30 times faster, with the same results:

| `next_change()` | Python | Rust |
| --- | ---: | ---: |
| Business hours | 132.7 µs | 9.2 µs |
| Business hours minus 8 holidays | 234.2 µs | 18.2 µs |
| February 29th at 9:00 | 330.9 µs | 11.4 µs |

It is pre-built for Linux on amd64 and arm64, and used automatically. Other platforms use
the Python engine. See the
[full benchmark](https://offworldnexus.github.io/easy-leasy/performance/).

## Development

```bash
make test       # Tests, with both engines
make clean      # Formats and lints
make docs-serve # Previews the documentation
```

[Contributing](https://offworldnexus.github.io/easy-leasy/contributing/) has the rest,
including how to release.
