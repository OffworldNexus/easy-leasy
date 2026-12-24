# Contributing

The project uses [uv](https://docs.astral.sh/uv/). You also need a
[Rust toolchain](https://rustup.rs/) to work on the Rust engine.

## Commands

| Command | What it does |
| --- | --- |
| `uv run pytest` | Runs the tests, with the engines which are installed |
| `make test` | Builds the Rust engine, and runs the tests with both engines |
| `make clean` | Formats and lints the code |
| `make benchmark` | Compares the speed of both engines |
| `make docs` | Builds this documentation |
| `make docs-serve` | Previews this documentation while you edit it |

## Layout

| Path | Content |
| --- | --- |
| `src/easy_leasy/_parser.py` | The language |
| `src/easy_leasy/_scalars.py` | The rules |
| `src/easy_leasy/_operations.py` | The operators |
| `src/easy_leasy/_evaluation.py` | The [search](how-it-works.md#spans) |
| `src/easy_leasy/_engine.py` | The bridge to the Rust engine |
| `rust/` | The Rust engine, published as `easy-leasy-rust` |
| `docs/` | This documentation, whose Python examples are run by the tests |
| `docs/brand/` | The [mascot](brand/mascot-artwork.md) |

A change of behaviour has to be made in both engines. All the tests run with both, and a
test fails if Rust lets Python do the work, unless it has the `fallback` marker.

If the Rust engine needs something new from Python, or the other way around, increase
`PROTOCOL` on both sides: a mismatch disables the Rust engine.

## Release

Both packages are released together, with the same version:

1. Change the version in `pyproject.toml` (twice, the `fast` extra has it too),
   `rust/pyproject.toml` and `rust/Cargo.toml`. Then update the lock files with `uv lock`
   and `cargo update -p easy-leasy-rust` in `rust/`.
2. Check with `python scripts/check_versions.py`, and merge it.
3. Tag the merge commit as `v<version>`, and push the tag.

GitHub Actions then tests, builds and publishes everything to PyPI with
[trusted publishing](https://docs.pypi.org/trusted-publishers/).
