"""Runs the examples of the documentation, which are the `pycon` blocks."""

import doctest
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
PAGES = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]


# Defines a time set, which Rust can't run
FALLBACK = {"api.md"}


@pytest.mark.parametrize(
    "page",
    [
        pytest.param(
            page,
            id=page.name,
            marks=[pytest.mark.fallback] if page.name in FALLBACK else [],
        )
        for page in PAGES
    ],
)
def test_examples(page: Path):
    source = page.read_text()
    blocks = re.findall(r"^```pycon.*?\n(.*?)^```", source, re.MULTILINE | re.DOTALL)
    # The blocks of a page follow each other, like in a single session
    test = doctest.DocTestParser().get_doctest(
        "\n".join(blocks), {}, page.name, str(page), 0
    )
    result = doctest.DocTestRunner(optionflags=doctest.ELLIPSIS).run(test)

    assert result.failed == 0
