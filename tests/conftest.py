import pytest

from easy_leasy import _engine

ENGINES = {"python": None}

if _engine.rust is not None:
    ENGINES["rust"] = _engine.rust


@pytest.fixture(params=ENGINES, autouse=True)
def engine(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> str:
    """Run every test with all the engines which are installed."""

    monkeypatch.setattr(_engine, "rust", ENGINES[request.param])
    return request.param
