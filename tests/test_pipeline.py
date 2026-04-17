"""Pipeline integration tests."""

from __future__ import annotations

import json
from pathlib import Path

from pdf2md.config import load_config
from pdf2md.pipeline import run


def _write_simple_text_pdf(path: Path, text: str) -> None:
    """Write a small PDF with one text draw operation."""
    pdf_bytes = (
        b"%PDF-1.4\n"
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
        b"3 0 obj\n"
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 144] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\n"
        b"endobj\n"
        b"4 0 obj\n<< /Length 64 >>\nstream\nBT\n/F1 18 Tf\n72 72 Td\n("
        + text.encode("latin-1")
        + b") Tj\nET\nendstream\nendobj\n"
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n"
        b"xref\n0 6\n"
        b"0000000000 65535 f \n"
        b"0000000010 00000 n \n"
        b"0000000062 00000 n \n"
        b"0000000122 00000 n \n"
        b"0000000248 00000 n \n"
        b"0000000350 00000 n \n"
        b"trailer\n<< /Size 6 /Root 1 0 R >>\n"
        b"startxref\n420\n%%EOF\n"
    )
    path.write_bytes(pdf_bytes)


def test_pipeline_writes_obsidian_markdown(tmp_path: Path) -> None:
    source = tmp_path / "hello.pdf"
    output_dir = tmp_path / "out"
    _write_simple_text_pdf(source, "Hello Pipeline")

    cfg = load_config(
        {
            "source_pdf": str(source),
            "output_path": str(output_dir),
            "overwrite": True,
            "manifest": False,
        }
    )
    result = run(cfg)

    assert result.total == 1
    assert result.succeeded == 1
    out_file = output_dir / "hello.md"
    assert out_file.is_file()
    content = out_file.read_text(encoding="utf-8")
    assert "title: hello" in content
    assert "source: hello.pdf" in content
    assert "Hello Pipeline" in content


def test_pipeline_disambiguates_duplicate_stems(tmp_path: Path) -> None:
    src = tmp_path / "in"
    (src / "a").mkdir(parents=True)
    (src / "b").mkdir(parents=True)
    _write_simple_text_pdf(src / "a" / "report.pdf", "A")
    _write_simple_text_pdf(src / "b" / "report.pdf", "B")

    cfg = load_config(
        {
            "source_pdf": str(src),
            "output_path": str(tmp_path / "out"),
            "recursive": True,
            "overwrite": True,
        }
    )
    result = run(cfg)

    assert result.succeeded == 2
    produced = sorted((tmp_path / "out").glob("*.md"))
    assert len(produced) == 2
    assert produced[0].name != produced[1].name


def test_pipeline_writes_manifest(tmp_path: Path) -> None:
    source = tmp_path / "sample.pdf"
    output_dir = tmp_path / "out"
    _write_simple_text_pdf(source, "Manifest test")

    cfg = load_config(
        {
            "source_pdf": str(source),
            "output_path": str(output_dir),
            "manifest": True,
            "overwrite": True,
        }
    )
    result = run(cfg)

    assert result.succeeded == 1
    manifest_path = output_dir / "manifest.json"
    assert manifest_path.is_file()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["summary"]["total"] == 1
    assert manifest["summary"]["succeeded"] == 1
