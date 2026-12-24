"""
Compares the speed of the Python and Rust engines.

Run it with `make benchmark`.
"""

import timeit
from collections.abc import Callable
from datetime import datetime
from zoneinfo import ZoneInfo

from easy_leasy import _engine, parse_easy_leasy

NOW = datetime(2024, 11, 8, 18, 45, tzinfo=ZoneInfo("Europe/Paris"))

BUSINESS_HOURS = """
let hours be when 9:30~13:30 | 14:30~18:30
let business be when hours & (mon | tue | wed | thu | fri)
let holidays be when (25 & dec) | (1 & jan) | (1 & may) | (8 & may)
    | (14 & jul) | (15 & aug) | (1 & nov) | (11 & nov)
"""

REUSED = "let x0 be when mon | 9:00~10:00\n" + "".join(
    f"let x{i} be when (x{i - 1} & ~{i}) | (x{i - 1} & {i + 10}:00~{i + 11}:00)\n"
    for i in range(1, 9)
)

EXPRESSIONS = {
    "Single rule": "return mon",
    "Business hours": f"{BUSINESS_HOURS} return business",
    "Business hours minus 8 holidays": f"{BUSINESS_HOURS} return business - holidays",
    "Variables reused over 8 levels": f"{REUSED} return x8",
    "Two timezones": """
        timezone be Europe/Paris
        let work be when 9:00~18:00
        { timezone be America/New_York let night be when 20:00~00:00 }
        return work - night
    """,
    "Next February 29th, 9:00": "return 29 & feb & 9:00~10:00",
    "Never true, days": "return mon & wed",
    "Never true, hours": "return 9:00~10:00 & 11:00~12:00",
}


def measure(function: Callable) -> float:
    """Give the best time in microseconds, which is the least noisy."""

    function()  # Load the timezones
    timer = timeit.Timer(function)
    number, _ = timer.autorange()

    return min(timer.repeat(5, number)) / number * 1e6


def main() -> None:
    """Print the results as a Markdown table."""

    rust = _engine.rust

    if rust is None:
        msg = "The Rust engine is not installed"
        raise SystemExit(msg)

    for method in ("next_change", "previous_change", "value_at"):
        print(f"\n| `{method}()` | Python | Rust | Speedup |")
        print("| --- | ---: | ---: | ---: |")

        for name, source in EXPRESSIONS.items():
            function = getattr(parse_easy_leasy(source), method)
            _engine.rust = None
            python_time = measure(lambda f=function: f(NOW))
            _engine.rust = rust
            rust_time = measure(lambda f=function: f(NOW))
            print(
                f"| {name} | {python_time:,.1f} µs | {rust_time:,.1f} µs "
                f"| {python_time / rust_time:.1f}x |"
            )


if __name__ == "__main__":
    main()
