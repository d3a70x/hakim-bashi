"""Unit tests for HTTP-independent slug generation."""

import pytest

from examples.stateless_module.service import EmptySlugError, SlugService


def test_generates_ascii_slug() -> None:
    assert SlugService().generate("  Crème brûlée! 101 ") == "creme-brulee-101"


def test_truncates_without_a_trailing_separator() -> None:
    assert SlugService().generate("a" * 79 + " bbb") == "a" * 79


def test_rejects_text_without_a_slug() -> None:
    with pytest.raises(EmptySlugError, match="letter or digit"):
        SlugService().generate("?!—")
