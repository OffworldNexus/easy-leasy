# How it works

## A tree of rules

An expression becomes a tree, with rules as leaves and operators as branches.
`(9:00~18:00 & mon) - (25 & dec)` gives:

```mermaid
graph TD
    D["-"] --> I["&"]
    D --> H["&"]
    I --> R["9:00~18:00"]
    I --> M["mon"]
    H --> C["25"]
    H --> X["dec"]
```

Knowing the value at a given instant is easy: ask the leaves, then combine the answers.
Finding the next change is the interesting part.

## Spans

Asking every rule for its next change and testing them one by one would be slow: hours
change several times a day, even if the result only changes once a year.

Instead, each part of the tree gives its value **and how long this value is guaranteed
to hold**. That's a span, and operators combine them without searching anything. For
`a & b`:

| `a` | `b` | The result holds for |
| --- | --- | --- |
| false | true | As long as `a` does, whatever `b` becomes |
| true | false | As long as `b` does |
| false | false | The longest of both, since one is enough |
| true | true | The shortest of both |

In January, `dec` is false until December 1st. So `9:00~18:00 & dec` is false until then
too, and none of the hundreds of opening and closing times in between are looked at.

A loop then jumps from the end of a span to the next one, until the value is different.
Spans are kept until they expire, and a variable used several times is only computed once
per step. The cost of a step depends on the number of rules, not on how they are nested.

Looking for the previous change is the same thing in reverse.

## Two engines

The search exists in Python and in Rust. Python is the reference, and takes over for
everything that Rust doesn't support, such as custom `tzinfo` classes.

Both have to agree, including on obscure timezones:

- The Rust engine doesn't have its own timezone database. It reads the same files as
  `zoneinfo`.
- Tests compare both engines on every timezone, from 1944 to 2044, and on hundreds of
  random expressions.
- Random expressions are also compared with a scan of the timeline, around DST changes.
