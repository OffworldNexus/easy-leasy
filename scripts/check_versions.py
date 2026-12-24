"""
Checks that easy-leasy, easy-leasy-rust and the dependency from one to the other
all have the same version, because they are always released together.
"""

import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).parent.parent


def main() -> None:
    """Fail if any version is different."""

    main_project, rust_project, crate = (
        tomllib.loads((ROOT / path).read_text())
        for path in ("pyproject.toml", "rust/pyproject.toml", "rust/Cargo.toml")
    )
    version = main_project["project"]["version"]
    [extra] = main_project["project"]["optional-dependencies"]["fast"]
    others = {
        "rust/pyproject.toml": rust_project["project"]["version"],
        # Cargo writes pre-releases as 1.0.0-rc1, and Python as 1.0.0rc1
        "rust/Cargo.toml": crate["package"]["version"].replace("-", ""),
        "the fast extra": extra.split(";")[0].removeprefix("easy-leasy-rust=="),
    }
    wrong = {name: other for name, other in others.items() if other != version}

    if wrong:
        sys.exit(f"The version is {version} but found: {wrong}")


if __name__ == "__main__":
    main()
