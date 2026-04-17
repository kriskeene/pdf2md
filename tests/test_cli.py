"""Tests for pdf2md CLI argument parsing and validation."""

from __future__ import annotations

from pathlib import Path

import pytest

from pdf2md.cli import main, _build_parser


class TestArgParsing:
    """Test CLI argument parsing."""

    def test_help_exits_zero(self, capsys: pytest.CaptureFixture[str]) -> None:
        with pytest.raises(SystemExit) as exc_info:
            main(["--help"])
        assert exc_info.value.code == 0

    def test_version_flag(self, capsys: pytest.CaptureFixture[str]) -> None:
        with pytest.raises(SystemExit) as exc_info:
            main(["--version"])
        assert exc_info.value.code == 0
        out = capsys.readouterr().out
        assert "pdf2md" in out

    def test_version_subcommand(self, capsys: pytest.CaptureFixture[str]) -> None:
        code = main(["version"])
        assert code == 0
        out = capsys.readouterr().out
        assert "pdf2md" in out

    def test_setup_subcommand(self, capsys: pytest.CaptureFixture[str]) -> None:
        code = main(["setup"])
        assert code == 0

    def test_missing_source_pdf_errors(self) -> None:
        with pytest.raises(SystemExit) as exc_info:
            main([])
        assert exc_info.value.code == 2  # argparse error exit

    def test_source_pdf_not_found(self, capsys: pytest.CaptureFixture[str]) -> None:
        code = main(["--source-pdf", "/nonexistent/file.pdf"])
        assert code == 2
        err = capsys.readouterr().err
        assert "not found" in err.lower() or "Source not found" in err

    def test_source_pdf_not_pdf_extension(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        txt = tmp_path / "readme.txt"
        txt.write_text("hello")
        code = main(["--source-pdf", str(txt)])
        assert code == 2
        err = capsys.readouterr().err
        assert ".pdf" in err

    def test_parser_parses_all_flags(self) -> None:
        parser = _build_parser()
        args = parser.parse_args([
            "--source-pdf", "test.pdf",
            "--output-path", "/out",
            "--ocr", "always",
            "--cleanup", "aggressive",
            "--dry-run",
            "--manifest",
            "--overwrite",
            "--no-repair",
            "--recursive",
            "--verbose",
            "--config", "/my/config.toml",
        ])
        assert args.source_pdf == "test.pdf"
        assert args.output_path == "/out"
        assert args.ocr == "always"
        assert args.cleanup_mode == "aggressive"
        assert args.dry_run is True
        assert args.manifest is True
        assert args.overwrite is True
        assert args.no_repair is True
        assert args.recursive is True
        assert args.verbose is True
        assert args.config == "/my/config.toml"

    def test_short_flags(self) -> None:
        parser = _build_parser()
        args = parser.parse_args(["-s", "test.pdf", "-o", "/out", "-n", "-m", "-r", "-v", "-c", "/cfg"])
        assert args.source_pdf == "test.pdf"
        assert args.output_path == "/out"
        assert args.dry_run is True
        assert args.manifest is True
        assert args.recursive is True
        assert args.verbose is True
        assert args.config == "/cfg"

    def test_verbose_quiet_mutually_exclusive(self) -> None:
        parser = _build_parser()
        with pytest.raises(SystemExit):
            parser.parse_args(["--source-pdf", "t.pdf", "--verbose", "--quiet"])


class TestDryRun:
    """Test dry-run output."""

    def test_dry_run_single_file(
        self, sample_pdf: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        code = main(["--source-pdf", str(sample_pdf), "--dry-run"])
        assert code == 0
        out = capsys.readouterr().out
        assert "dry run" in out.lower()
        assert "No files written" in out

    def test_dry_run_directory(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        # Create some fake PDFs
        for name in ["a.pdf", "b.pdf", "c.pdf"]:
            (tmp_path / name).write_bytes(b"%PDF-1.4\nminimal")
        code = main(["--source-pdf", str(tmp_path), "--dry-run"])
        assert code == 0
        out = capsys.readouterr().out
        assert "3 PDF" in out
        assert "a.pdf" in out
        assert "No files written" in out

    def test_dry_run_empty_directory(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        empty = tmp_path / "empty"
        empty.mkdir()
        code = main(["--source-pdf", str(empty), "--dry-run"])
        assert code == 0
        out = capsys.readouterr().out
        assert "no PDF files found" in out.lower() or "0 PDF" in out

    def test_dry_run_disambiguates_colliding_names(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        (tmp_path / "a").mkdir()
        (tmp_path / "b").mkdir()
        (tmp_path / "a" / "report.pdf").write_bytes(b"%PDF-1.4\nminimal")
        (tmp_path / "b" / "report.pdf").write_bytes(b"%PDF-1.4\nminimal")

        code = main(["--source-pdf", str(tmp_path), "--recursive", "--dry-run"])
        assert code == 0
        out_lines = capsys.readouterr().out.splitlines()
        mapped = [line for line in out_lines if "report.pdf" in line and "→" in line]
        assert len(mapped) == 2
        outputs = {line.split("→", 1)[1].strip() for line in mapped}
        assert len(outputs) == 2


class TestOutputValidation:
    """Test output path validation."""

    def test_output_path_created_if_missing(
        self, sample_pdf: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        out_dir = tmp_path / "new_output"
        assert not out_dir.exists()
        code = main(["--source-pdf", str(sample_pdf), "--output-path", str(out_dir)])
        # Should succeed and create the destination directory.
        assert code == 0
        assert out_dir.is_dir()

    def test_output_path_not_a_dir(
        self, sample_pdf: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        not_dir = tmp_path / "file.txt"
        not_dir.write_text("hi")
        code = main(["--source-pdf", str(sample_pdf), "--output-path", str(not_dir)])
        assert code == 2
        err = capsys.readouterr().err
        assert "not a directory" in err.lower()

    def test_invalid_parser_backend_from_config(
        self, sample_pdf: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        cfg = tmp_path / "bad.toml"
        cfg.write_text('[parser]\nbackend = "bogus"\n')

        code = main(["--source-pdf", str(sample_pdf), "--config", str(cfg)])
        assert code == 2
        err = capsys.readouterr().err
        assert "parser backend" in err.lower()
