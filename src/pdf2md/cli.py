"""CLI argument parsing, validation, and entry point.

This module defines the full command surface for pdf2md:
    pdf2md --source-pdf PATH [options]
    pdf2md setup
    pdf2md version
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from pdf2md import __version__
from pdf2md.config import load_config
from pdf2md.errors import FatalError, OutputNotWritableError
from pdf2md.pipeline import PlannedFile, build_plan, run
from pdf2md.progress import report_progress


def _build_parser() -> argparse.ArgumentParser:
    """Build the argparse parser with all flags and subcommands."""
    parser = argparse.ArgumentParser(
        prog="pdf2md",
        description="Convert PDF files to Obsidian-optimized Markdown.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
examples:
  pdf2md --source-pdf paper.pdf
  pdf2md --source-pdf ~/Downloads/pdfs/ --output-path ~/vault/imported/
  pdf2md --source-pdf paper.pdf --ocr always --verbose
  pdf2md --source-pdf ~/docs/ --recursive --dry-run
  pdf2md setup
""",
    )

    sub = parser.add_subparsers(dest="subcommand")
    sub.add_parser("setup", help="Download models for offline use")
    sub.add_parser("version", help="Print version info")

    # ── Input ───────────────────────────────────────────────────────────
    parser.add_argument(
        "--source-pdf", "-s",
        dest="source_pdf",
        type=str,
        help="Path to a PDF file or directory of PDFs (required for conversion)",
    )

    # ── Output ──────────────────────────────────────────────────────────
    parser.add_argument(
        "--output-path", "-o",
        dest="output_path",
        type=str,
        default=None,
        help="Output directory for .md files (default: current directory)",
    )

    # ── Parser / OCR ────────────────────────────────────────────────────
    parser.add_argument(
        "--ocr",
        choices=["auto", "always", "never"],
        default=None,
        help="OCR mode: auto-detect, force, or skip (default: auto)",
    )

    # ── Cleanup ─────────────────────────────────────────────────────────
    parser.add_argument(
        "--cleanup",
        dest="cleanup_mode",
        choices=["conservative", "aggressive"],
        default=None,
        help="Markdown cleanup mode (default: conservative)",
    )

    # ── Operational flags ───────────────────────────────────────────────
    parser.add_argument(
        "--dry-run", "-n",
        dest="dry_run",
        action="store_true",
        default=None,
        help="Show what would be processed without writing files",
    )
    parser.add_argument(
        "--manifest", "-m",
        action="store_true",
        default=None,
        help="Generate manifest.json after run",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        default=None,
        help="Overwrite existing output files",
    )
    parser.add_argument(
        "--no-repair",
        dest="no_repair",
        action="store_true",
        default=None,
        help="Skip qpdf repair on malformed PDFs",
    )
    parser.add_argument(
        "--recursive", "-r",
        action="store_true",
        default=None,
        help="Recurse into subdirectories when source is a directory",
    )

    # ── Verbosity ───────────────────────────────────────────────────────
    verbosity = parser.add_mutually_exclusive_group()
    verbosity.add_argument(
        "--verbose", "-v",
        action="store_true",
        default=None,
        help="Verbose output",
    )
    verbosity.add_argument(
        "--quiet", "-q",
        action="store_true",
        default=None,
        help="Suppress all output except errors",
    )

    # ── Config ──────────────────────────────────────────────────────────
    parser.add_argument(
        "--config", "-c",
        type=str,
        default=None,
        help="Path to config.toml (default: auto-discover)",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"pdf2md {__version__}",
    )

    return parser


def _validate_source(path: Path) -> None:
    """Validate that --source-pdf points to an existing file or directory."""
    if not path.exists():
        raise FatalError(f"Source not found: {path}")
    if not path.is_file() and not path.is_dir():
        raise FatalError(f"Source is neither a file nor a directory: {path}")
    if path.is_file() and not path.suffix.lower() == ".pdf":
        raise FatalError(f"Source file does not have .pdf extension: {path}")


def _validate_output(path: Path) -> None:
    """Validate that the output directory is writable (or can be created)."""
    if path.exists():
        if not path.is_dir():
            raise OutputNotWritableError(f"Output path is not a directory: {path}")
        # Test writability
        test_file = path / ".pdf2md_write_test"
        try:
            test_file.touch()
            test_file.unlink()
        except OSError as exc:
            raise OutputNotWritableError(f"Output directory not writable: {path} — {exc}") from exc
    else:
        # Try to create it
        try:
            path.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise OutputNotWritableError(f"Cannot create output directory: {path} — {exc}") from exc


def _configure_logging(*, log_level: str, verbose: bool, quiet: bool) -> None:
    """Configure runtime logging, including noisy third-party loggers."""
    level_map = {
        "debug": logging.DEBUG,
        "info": logging.INFO,
        "warning": logging.WARNING,
        "error": logging.ERROR,
    }

    if quiet:
        level = logging.ERROR
    elif verbose:
        level = logging.DEBUG
    else:
        level = level_map.get(log_level, logging.INFO)

    logging.basicConfig(level=level, format="%(message)s", force=True)

    # Keep third-party parser noise out of normal runs.
    # Even in --verbose mode, suppress third-party debug spam — users want
    # *our* debug output, not PIL/pypdf internals.
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    logging.getLogger("PIL").setLevel(logging.ERROR)
    logging.getLogger("PIL.PngImagePlugin").setLevel(logging.ERROR)


def _print_dry_run(source: Path, output: Path, plan: list[PlannedFile]) -> None:
    """Print dry-run output showing what would be processed."""
    print(f"pdf2md {__version__} (dry run)")

    if source.is_file():
        print(f"Would process 1 PDF: {source}")
    else:
        print(f"Would process {len(plan)} PDF(s) from {source}")

    print(f"Output would go to: {output.resolve()}")
    print()

    if not plan:
        print("  (no PDF files found)")
    else:
        for planned in plan:
            print(f"  {planned.source.name:<40} → {planned.output.name}")

    print()
    print("No files written.")


def _print_run_summary(total: int, succeeded: int, skipped: int, failed: int) -> None:
    """Print a concise conversion summary."""
    print()
    print(f"Processed: {total} PDF(s)")
    print(f"  Succeeded: {succeeded}")
    print(f"  Skipped:   {skipped}")
    print(f"  Failed:    {failed}")


def _entry_point() -> None:
    """Console script entry point (wraps main with sys.exit)."""
    sys.exit(main())


def main(argv: list[str] | None = None) -> int:
    """Entry point for the pdf2md CLI.

    Returns an exit code: 0, 1, 2, or 130.
    """
    parser = _build_parser()
    args = parser.parse_args(argv)

    # ── Subcommands ─────────────────────────────────────────────────────
    if args.subcommand == "version":
        print(f"pdf2md {__version__}")
        return 0

    if args.subcommand == "setup":
        print(
            "pdf2md setup — pypdf is installed by default.\n"
            "For advanced extraction (OCR, tables), install docling:\n"
            "  pip install pdf2md[docling]"
        )
        return 0

    # ── Main conversion path ────────────────────────────────────────────
    if args.source_pdf is None:
        parser.error("--source-pdf is required")

    try:
        # Build config (TOML + CLI merge)
        cli_dict = {k: v for k, v in vars(args).items() if k != "subcommand"}
        cfg = load_config(cli_dict)
        _configure_logging(log_level=cfg.log_level, verbose=cfg.verbose, quiet=cfg.quiet)

        # Validate inputs
        _validate_source(cfg.source_pdf)
        _validate_output(cfg.output_path)

        # Dry-run mode
        if cfg.dry_run:
            _print_dry_run(cfg.source_pdf, cfg.output_path, build_plan(cfg))
            return 0

        # Pipeline execution
        run_result = run(cfg)

        if not cfg.quiet:
            print(f"pdf2md {__version__}")
            print(f"Source: {cfg.source_pdf}")
            print(f"Output: {cfg.output_path.resolve()}")

            if cfg.verbose:
                print()
                for index, file_result in enumerate(run_result.files, start=1):
                    output_name = file_result.output.name if file_result.output else "-"
                    reason = file_result.reason or "failed"
                    print(
                        report_progress(
                            index=index,
                            total=run_result.total,
                            pdf_name=file_result.source.name,
                            output_name=output_name,
                            elapsed=file_result.elapsed_sec,
                            success=file_result.success,
                            skipped=file_result.skipped,
                            reason=reason,
                        )
                    )

            _print_run_summary(
                total=run_result.total,
                succeeded=run_result.succeeded,
                skipped=run_result.skipped,
                failed=run_result.failed,
            )

            if cfg.manifest:
                manifest_path = cfg.output_path / "manifest.json"
                print(f"Manifest: {manifest_path}")

        if run_result.failed > 0:
            return 1
        return 0

    except FatalError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except ImportError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        return 130
