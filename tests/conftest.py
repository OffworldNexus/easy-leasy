import os

import pytest

from easy_leasy import _engine

ENGINES = ["python", "rust"]


class StrictEngine:
    """
    The Rust engine, but it refuses to let Python do the work. Otherwise tests
    would pass without testing it.
    """

    def __init__(self, engine: _engine.RustEngine):
        self._engine = engine

    def value_at(self, *args, **kwargs):
        return self._check(self._engine.value_at(*args, **kwargs))

    def find_change(self, *args, **kwargs):
        return self._check(self._engine.find_change(*args, **kwargs))

    def _check(self, result):
        if result is NotImplemented:
            pytest.fail("Rust fell back to Python, use @pytest.mark.fallback if needed")

        return result


# EASY_LEASY_ENGINE=rust makes sure that it doesn't get skipped, such as in CI
RUST = _engine.rust


def pytest_configure(config: pytest.Config):
    config.addinivalue_line(
        "markers", "fallback: the Rust engine is expected to let Python do the work"
    )

    if RUST is None and os.environ.get("EASY_LEASY_ENGINE") == "rust":
        msg = "The Rust engine has to be tested, but it is not installed"
        raise pytest.UsageError(msg)


@pytest.fixture(params=ENGINES, autouse=True)
def engine(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> str:
    """Run every test with both engines."""

    rust = None

    if request.param == "rust":
        if RUST is None:
            pytest.skip("The Rust engine is not installed")

        fallback = request.node.get_closest_marker("fallback")
        rust = RUST if fallback else StrictEngine(RUST)

    monkeypatch.setattr(_engine, "rust", rust)
    return request.param
