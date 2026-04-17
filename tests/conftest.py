"""Shared test fixtures and configuration for pdf2md tests."""

from __future__ import annotations

from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"
GOLDEN_DIR = Path(__file__).parent / "golden"


@pytest.fixture
def fixtures_dir() -> Path:
    """Path to test fixtures directory."""
    return FIXTURES_DIR


@pytest.fixture
def tmp_output(tmp_path: Path) -> Path:
    """Temporary output directory for tests."""
    out = tmp_path / "output"
    out.mkdir()
    return out


@pytest.fixture
def sample_pdf(tmp_path: Path) -> Path:
    """Create a minimal valid-ish PDF file for testing.

    This is a minimal PDF that passes magic-byte checks but is not
    a fully valid PDF. Use fixture PDFs for parser tests.
    """
    pdf = tmp_path / "sample.pdf"
    # Minimal PDF structure (valid header + minimal body)
    pdf.write_bytes(
        b"%PDF-1.4\n"
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
        b"2 0 obj\n<< /Type /Pages /Kids [] /Count 0 >>\nendobj\n"
        b"xref\n0 3\n"
        b"0000000000 65535 f \n"
        b"0000000009 00000 n \n"
        b"0000000058 00000 n \n"
        b"trailer\n<< /Size 3 /Root 1 0 R >>\n"
        b"startxref\n109\n%%EOF\n"
    )
    return pdf


@pytest.fixture
def non_pdf_file(tmp_path: Path) -> Path:
    """Create a non-PDF file for testing validation."""
    f = tmp_path / "not_a_pdf.pdf"
    f.write_text("This is not a PDF file.")
    return f


@pytest.fixture
def sample_config_toml(tmp_path: Path) -> Path:
    """Create a sample config.toml for testing."""
    cfg = tmp_path / "config.toml"
    cfg.write_text(
        '[output]\ndefault_path = "."\noverwrite = true\n\n'
        '[frontmatter]\nenabled = true\n\n'
        '[parser]\nocr = "never"\ntimeout = 60\n\n'
        '[images]\nextract = false\n\n'
        '[cleanup]\nmode = "aggressive"\n\n'
        '[logging]\nlevel = "debug"\n'
    )
    return cfg
