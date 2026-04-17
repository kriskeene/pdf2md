"""Unit tests for preprocessing, postprocessing, and Obsidian formatting."""

from __future__ import annotations

from pathlib import Path

import pytest

from pdf2md.config import Config
from pdf2md.errors import NotAPDFError
from pdf2md.obsidian import format_for_obsidian
from pdf2md.postprocess import clean
from pdf2md.preprocess import preprocess


def test_preprocess_rejects_non_pdf(tmp_path: Path) -> None:
    fake = tmp_path / "fake.pdf"
    fake.write_text("not really a pdf")
    cfg = Config(source_pdf=fake)

    with pytest.raises(NotAPDFError):
        preprocess(fake, cfg)


def test_postprocess_aggressive_normalizes_lists_and_setext_headings() -> None:
    raw = "Section Title\n-----\n\n• item one\n1) item two\n"
    cleaned = clean(raw, mode="aggressive")
    assert "## Section Title" in cleaned
    assert "- item one" in cleaned
    assert "1. item two" in cleaned


def test_obsidian_formatter_handles_markdown_image_style() -> None:
    md = format_for_obsidian(
        "content",
        title="Test",
        source_filename="input.pdf",
        image_paths=["assets/img.png"],
        link_style="markdown",
        created_date="2026-01-01",
    )
    assert "title: Test" in md
    assert "![](assets/img.png)" in md


def test_obsidian_body_wikilink_injection() -> None:
    """Body text containing [[...]] must be escaped to prevent Obsidian links."""
    md = format_for_obsidian(
        "See [[malicious-link]] for details",
        title="test",
        source_filename="test.pdf",
        created_date="2026-01-01",
    )
    # The raw [[ should be escaped — no live Obsidian link
    assert "[[malicious-link]]" not in md or "\\[[" in md


def test_obsidian_determinism_with_fixed_date() -> None:
    """Same input + same created_date = identical output."""
    kwargs = dict(
        title="report",
        source_filename="report.pdf",
        tags=("pdf-import",),
        created_date="2026-04-17",
    )
    out1 = format_for_obsidian("Hello world", **kwargs)
    out2 = format_for_obsidian("Hello world", **kwargs)
    assert out1 == out2


def test_conservative_mode_no_semantic_changes() -> None:
    """Conservative cleanup must not add headings or change structure."""
    raw = "First paragraph\n\nSecond paragraph"
    cleaned = clean(raw, mode="conservative")
    assert "##" not in cleaned
    assert "First paragraph" in cleaned
    assert "Second paragraph" in cleaned


def test_preprocess_accepts_offset_header(tmp_path: Path) -> None:
    """PDFs with leading bytes before %PDF- header should be accepted."""
    pdf = tmp_path / "offset.pdf"
    # Some PDFs have leading whitespace/garbage before the header
    pdf.write_bytes(b"\x00\x00\x00%PDF-1.4\n" + b"1 0 obj\nendobj\n")
    cfg = Config(source_pdf=pdf)
    # Should NOT raise NotAPDFError
    result = preprocess(pdf, cfg)
    assert result.path == pdf
