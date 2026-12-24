# Performance

Finding the next change of usual expressions takes a fraction of a millisecond, and 10
to 30 times less with the Rust engine.

## Rust engine

```bash
pip install "easy-leasy[fast]"
```

It is used automatically once installed, and [gives the same results](how-it-works.md#two-engines).

- It is pre-built for **Linux on amd64 and arm64**, with glibc 2.28 or newer, or musl
  (Alpine). On other platforms, the command above only installs the Python engine.
- With a Rust toolchain, `pip install easy-leasy-rust` builds it elsewhere.
- Set the `EASY_LEASY_ENGINE=python` environment variable to disable it. Use
  [`active_engine()`](api.md#check-the-engine) to know which one is used.

Expressions which contain [your own time sets](api.md#write-your-own-time-set) always use
Python. The parser is the same in both cases, so parsing isn't faster.

## Python and Rust compared

Time of a single call, best of 5 series, on an Intel Core i7-8700 with Python 3.15. Lower
is better.

### `next_change()`

| Expression | Python | Rust | Speedup |
| --- | ---: | ---: | ---: |
| Single rule | 6.3 µs | 2.5 µs | 2.5x |
| Business hours | 132.7 µs | 9.2 µs | 14.5x |
| Business hours minus 8 holidays | 234.2 µs | 18.2 µs | 12.8x |
| Variables reused over 8 levels | 267.0 µs | 19.1 µs | 14.0x |
| Two timezones | 77.2 µs | 5.6 µs | 13.8x |
| Next February 29th, 9:00 | 330.9 µs | 11.4 µs | 29.1x |
| Never true, days | 60,497.4 µs | 4,025.2 µs | 15.0x |
| Never true, hours | 350,247.1 µs | 13,391.3 µs | 26.2x |

### `previous_change()`

| Expression | Python | Rust | Speedup |
| --- | ---: | ---: | ---: |
| Single rule | 8.2 µs | 2.5 µs | 3.2x |
| Business hours | 73.4 µs | 7.3 µs | 10.1x |
| Business hours minus 8 holidays | 130.4 µs | 13.9 µs | 9.4x |
| Variables reused over 8 levels | 1,394.0 µs | 55.6 µs | 25.1x |
| Two timezones | 57.1 µs | 5.1 µs | 11.1x |
| Next February 29th, 9:00 | 77.0 µs | 5.4 µs | 14.2x |
| Never true, days | 64,874.2 µs | 2,210.3 µs | 29.4x |
| Never true, hours | 392,614.8 µs | 11,201.1 µs | 35.1x |

### `value_at()`

| Expression | Python | Rust | Speedup |
| --- | ---: | ---: | ---: |
| Single rule | 0.2 µs | 0.1 µs | 1.2x |
| Business hours | 20.4 µs | 4.1 µs | 5.0x |
| Business hours minus 8 holidays | 19.1 µs | 9.4 µs | 2.0x |
| Variables reused over 8 levels | 16.9 µs | 12.6 µs | 1.3x |
| Two timezones | 10.1 µs | 2.6 µs | 3.9x |
| Next February 29th, 9:00 | 1.0 µs | 2.3 µs | 0.4x |
| Never true, days | 1.0 µs | 1.3 µs | 0.8x |
| Never true, hours | 9.9 µs | 2.3 µs | 4.3x |

Two things to know:

- **`value_at()` gains less.** Converting the expression for Rust takes most of the time.
  When one rule is enough to get the answer, Python is even faster, by about a
  microsecond.
- **"Never true" expressions are the worst case.** Nothing proves that they never change,
  so the search goes on until it [gives up](api.md#previous_changeinstant).

Run `make benchmark` to measure it on your machine.

## Compared with version 1.0

Version 1.0 nested searches into each other, and the cost exploded with the number of
levels. Here is the time of `next_change()` with the Python engine only, runs being
stopped after 20 seconds:

| Expression | 1.0 | 1.1 |
| --- | ---: | ---: |
| Business hours | 2.9 ms | 0.18 ms |
| Business hours minus 8 holidays | 56 ms | 0.21 ms |
| Variables reused over 3 levels | 258 ms | 0.14 ms |
| Variables reused over 4 levels | 3,560 ms | 0.16 ms |
| Variables reused over 8 levels | > 20 s | 0.27 ms |
| Never true, `mon & wed` | 14 ms | 55 ms |

The last one is slower because the search now tries 10 times harder before giving up.
These are single calls, hence slightly slower than the averages above.
