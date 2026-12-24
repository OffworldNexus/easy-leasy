"""
Bridge to the optional Rust engine, from the easy-leasy-rust package.

It is used automatically when installed. The Python implementation remains the
reference and takes over for everything that the engine doesn't support.
"""

import os
from datetime import UTC, datetime, timedelta, timezone, tzinfo
from importlib import resources
from pathlib import Path
from typing import TYPE_CHECKING, Literal
from zoneinfo import TZPATH, ZoneInfo

from ._evaluation import from_utc, to_utc

if TYPE_CHECKING:
    from ._base import BaseTimeSet

# Has to match the one of the installed engine
PROTOCOL = 1

EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def _read_timezone(key: str) -> bytes | None:
    """Read the same file as ZoneInfo does, but it doesn't give access to it."""

    for root in TZPATH:
        path = Path(root, key)

        if path.is_file():
            return path.read_bytes()

    try:
        return resources.files("tzdata").joinpath("zoneinfo", key).read_bytes()
    except (ModuleNotFoundError, OSError):
        return None


def load_timezone(tz: tzinfo) -> int | tuple[str, bytes] | None:
    """
    Describe a timezone to the engine: either a fixed offset in seconds, or a
    name with its data. None means that only Python can deal with it.
    """

    if type(tz) is timezone:
        seconds, rest = divmod(tz.utcoffset(None), timedelta(seconds=1))
        return None if rest else seconds

    # ZoneInfo objects can also be created from an arbitrary file, make sure that
    # this one really is what its key says
    if type(tz) is ZoneInfo and tz.key is not None and ZoneInfo(tz.key) is tz:
        data = _read_timezone(tz.key)
        return None if data is None else (tz.key, data)

    return None


class RustEngine:
    """
    Calls the engine with the types it understands. Methods give NotImplemented
    when Python has to do the work.
    """

    def __init__(self, module):
        import easy_leasy

        self._engine = module.Engine(easy_leasy, load_timezone)

    def value_at(self, time_set: "BaseTimeSet", instant: datetime) -> bool:
        if instant.tzinfo is None:
            return NotImplemented

        return self._engine.value_at(time_set, _to_micros(instant), instant.tzinfo)

    def find_change(
        self,
        time_set: "BaseTimeSet",
        instant: datetime,
        *,
        backwards: bool,
        max_steps: int,
        horizon: timedelta,
    ) -> datetime | None:
        if instant.tzinfo is None:
            return NotImplemented

        change = self._engine.find_change(
            time_set,
            _to_micros(instant),
            instant.tzinfo,
            backwards,
            max_steps,
            horizon // timedelta.resolution,
        )

        if change is None or change is NotImplemented:
            return change

        return from_utc(EPOCH + timedelta(microseconds=change), instant.tzinfo)


def _to_micros(instant: datetime) -> int:
    return (to_utc(instant) - EPOCH) // timedelta.resolution


def _load() -> RustEngine | None:
    if os.environ.get("EASY_LEASY_ENGINE") == "python":
        return None

    try:
        import easy_leasy_rust
    except ImportError:
        return None

    if easy_leasy_rust.PROTOCOL != PROTOCOL:
        return None

    return RustEngine(easy_leasy_rust)


# Filled at the end of the import of the package, because the engine needs all
# the classes
rust: RustEngine | None = None


def activate() -> None:
    """Use the Rust engine if it is available."""

    global rust
    rust = _load()


def active_engine() -> Literal["rust", "python"]:
    """Tell which engine is being used."""

    return "python" if rust is None else "rust"
