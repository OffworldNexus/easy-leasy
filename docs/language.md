# Language

An expression is a list of statements which ends with a `return`. Spaces and line
breaks don't matter.

## Statements

| Statement | What it does |
| --- | --- |
| `let <name> be when <expression>` | Declares a variable |
| `from context import <name>` | Imports a value [provided by Python](getting-started.md#use-values-from-your-code) |
| `timezone be <timezone>` | Sets the [timezone](timezones.md) of the rules |
| `{ ... }` | Limits a timezone to [some of the statements](timezones.md#several-timezones) |
| `return <expression>` | Gives the result. Required, and always last |

Variables can be used before they are declared. A variable which depends on itself is an
error.

## Rules

| Rule | Syntax | Included |
| --- | --- | --- |
| Hour range | `9:30~18:00` | From 9:30, until right before 18:00 |
| Day of the week | `mon` `tue` `wed` `thu` `fri` `sat` `sun` | The whole day |
| Day of the month | `1` to `31` | The whole day, in months which have it |
| Month | `jan` `feb` `mar` `apr` `may` `jun` `jul` `aug` `sep` `oct` `nov` `dec` | The whole month |
| Absolutes | `always` `never` | Everything, or nothing |

## Operators

| Operator | Meaning | Example |
| --- | --- | --- |
| `a | b` | Union: in `a` or in `b` | `sat | sun` |
| `a & b` | Intersection: in both | `25 & dec` |
| `a - b` | Difference: in `a` but not in `b` | `dec - 25` |
| `~a` | Complement: not in `a` | `~sun` |

!!! warning "Use parentheses as soon as there are several operators"

    There is no precedence between operators: each one applies to **everything on its
    right**. This is unlike Python, and often not what you want:

    | Expression | Is read as |
    | --- | --- |
    | `always - sat - sun` | `always - (sat - sun)` |
    | `mon & 9:00~12:00 | tue` | `mon & (9:00~12:00 | tue)` |
    | `~sat & 9:00~12:00` | `~(sat & 9:00~12:00)` |

    Write `always - (sat | sun)`, `(mon & 9:00~12:00) | tue` and `(~sat) & 9:00~12:00`
    instead. Repeating `|` alone, or `&` alone, is fine.

## Hour ranges stay within a day

The end of a range has to be after its beginning. The only exception is `00:00`, which
as an end means midnight:

```pycon
>>> from easy_leasy import parse_easy_leasy
>>> evening = parse_easy_leasy("return 20:00~00:00")
>>> night = parse_easy_leasy("return 22:00~6:00")
Traceback (most recent call last):
    ...
ValueError: hour_end must be greater than hour_begin
```

Other rules start and stop at midnight too, so a range going over it would be confusing:
is `22:00~6:00 & fri` over at midnight, or on Saturday morning? Say which one you mean:

=== "Friday only"
    ```text
    return (0:00~6:00 | 22:00~00:00) & fri
    ```

=== "The night from Friday to Saturday"
    ```text
    return (22:00~00:00 & fri) | (0:00~6:00 & sat)
    ```

## Names of variables

Names are made of letters, digits and underscores, and don't start with a digit.

!!! warning "Avoid names starting like a rule"

    Names starting with a day, a month, `always` or `never` can be declared but not
    used: `monday` is read as `mon` followed by `day`. Pick another name, such as
    `first_day`.
