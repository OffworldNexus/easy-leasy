# Getting started

Let's find out when a shop is open.

## Install

=== "uv"
    ```bash
    uv add easy-leasy
    ```

=== "pip"
    ```bash
    pip install easy-leasy
    ```

On Linux you can also install the [Rust engine](performance.md#rust-engine), which
changes nothing but the speed.

## Write the rules

An expression declares variables with `let`, and gives its result with `return`:

```pycon
>>> from easy_leasy import parse_easy_leasy
>>> shop = parse_easy_leasy("""
...     let hours be when 9:30~13:30 | 14:30~18:30
...     let days be when mon | tue | wed | thu | fri
...     let holidays be when (25 & dec) | (1 & jan)
...
...     return (hours & days) - holidays
... """)
```

Read `|` as "or", `&` as "and", and `-` as "except". So `25 & dec` is what is both a
25th and in December: Christmas.

## Ask questions

Pass a `datetime` with a timezone. Here is the morning of Christmas Eve, a Tuesday:

```pycon
>>> from datetime import datetime
>>> from zoneinfo import ZoneInfo
>>> now = datetime(2024, 12, 24, 10, 0, tzinfo=ZoneInfo("Europe/Paris"))
>>> shop.value_at(now)
True
>>> print(shop.next_change(now))
2024-12-24 13:30:00+01:00
>>> print(shop.previous_change(now))
2024-12-24 09:30:00+01:00
```

The shop is open, since 9:30 and until the lunch break. Asked in the evening, the next
change skips Christmas:

```pycon
>>> evening = now.replace(hour=20)
>>> shop.value_at(evening)
False
>>> print(shop.next_change(evening))
2024-12-26 09:30:00+01:00
```

## Walk through the changes

`next_change()` never returns the instant you provide, so you can call it with its own
result:

```pycon
>>> change = evening
>>> for _ in range(4):
...     change = shop.next_change(change)
...     print(change, "opens" if shop.value_at(change) else "closes")
2024-12-26 09:30:00+01:00 opens
2024-12-26 13:30:00+01:00 closes
2024-12-26 14:30:00+01:00 opens
2024-12-26 18:30:00+01:00 closes
```

`previous_change()` does the same towards the past.

## Use values from your code

`from context import` gives an expression access to what you provide, either booleans or
other time sets:

```pycon
>>> support = parse_easy_leasy(
...     """
...     from context import shop
...     from context import is_premium
...
...     return shop | is_premium
...     """,
...     {"shop": shop, "is_premium": True},
... )
>>> support.value_at(evening)
True
>>> print(support.next_change(evening))
None
```

Premium customers always have support, hence there is no next change.

## Next steps

- [Language](language.md) lists everything an expression can contain
- [Timezones and DST](timezones.md) covers rules in several timezones
- [Python API](api.md) shows how to build time sets without the language
