.PHONY: clean lint format test benchmark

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
