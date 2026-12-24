.PHONY: clean lint format test benchmark docs docs-serve

clean: format lint

lint:
	uv run ruff check --fix .
	cd rust && cargo clippy --all-targets -- -D warnings

format:
	uv run ruff format .
	cd rust && cargo fmt

# Runs with both engines
test:
	EASY_LEASY_ENGINE=rust uv run --extra fast pytest
	cd rust && cargo test

benchmark:
	uv run --extra fast python benchmarks/engines.py

# Pinned, because what counts as a warning can change with each version
ZENSICAL := uvx zensical==0.1.8

docs:
	$(ZENSICAL) build --strict

docs-serve:
	$(ZENSICAL) serve
