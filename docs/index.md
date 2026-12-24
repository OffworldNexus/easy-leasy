---
description: "Say when things are open, and know when that changes: a small language and Python library for time sets."
hide:
  - toc
---

# Say when things are open. Know when that changes.

![](brand/mascot.svg){ align=right width=260 }

**easy-leasy is a small language to describe periods of time**, like "from 9:30 to
18:30, Monday to Friday, except on Christmas". Write the rules once, then ask three
questions about any instant: is it included, when does that change next, and when did
it last change?

[Get started](getting-started.md){ .md-button .md-button--primary } [Language](language.md){ .md-button }

```text title="The rules"
timezone be Europe/Paris

let work_hour be when 9:30~13:30 | 14:30~18:30
let work_day be when mon | tue | wed | thu | fri
let holiday be when (25 & dec) | (1 & jan) | (1 & may)

return (work_hour & work_day) - holiday
```

```python title="The questions"
p.value_at(now)  # Are we open?
p.next_change(now)  # Until when?
p.previous_change(now)  # Since when?
```

## What you get

- **Rules that read like rules.** Hours, days and months, combined with `|`, `&`, `-`
  and `~`. Your users can write them, and you can store them as text.
- **Exact answers.** You get the instant of the change, not a grid to scan. A shop
  closed for the week-end reopens on Monday at 9:30, straight away.
- **Timezones and DST.** Each rule can have its [own timezone](timezones.md), and hour
  ranges survive the nights when the clock jumps.
- **Speed.** Usual questions take a fraction of a millisecond, and an optional
  [Rust engine](performance.md) makes them 10 to 30 times faster.

## Install

```bash
pip install easy-leasy            # or: uv add easy-leasy
pip install "easy-leasy[fast]"    # with the Rust engine
```

It needs Python 3.11 or newer.
