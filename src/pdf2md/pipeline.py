"""Pipeline orchestration for PDF -> Obsidian Markdown conversion."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from typing import TYPE_CHECKING

from pdf2md.errors import FileSkippedError
from pdf2md.images import extract_images
from pdf2md.manifest import generate as generate_manifest
from pdf2md.obsidian import format_for_obsidian
from pdf2md.parsers import get_parser
from pdf2md.postprocess import clean
from pdf2md.preprocess import PreprocessResult, preprocess
from pdf2md.sanitize import collision_suffix, make_stem

if TYPE_CHECKING:
    from pdf2md.config import Config
    from pdf2md.parsers.base import ParseFn


@dataclass
class FileResult:
    """Result of processing a single PDF."""

    source: Path
    output: Path | None = None
    success: bool = False
    skipped: bool = False
    reason: str = ""
    elapsed_sec: float = 0.0


@dataclass
class RunResult:
    """Aggregated results of a batch run."""

    files: list[FileResult]
    total: int = 0
    succeeded: int = 0
    failed: int = 0
    skipped: int = 0


@dataclass(frozen=True)
class PlannedFile:
    """Planned source->output mapping for one PDF."""

    source: Path
    output: Path


def _collect_pdfs(source: Path, recursive: bool) -> list[Path]:
    """Collect PDF files from a single file or directory source."""
    if source.is_file():
        return [source]

    if recursive:
        candidates = source.rglob("*")
    else:
        candidates = source.iterdir()
    pdfs = [p for p in candidates if p.is_file() and p.suffix.lower() == ".pdf"]
    return sorted(pdfs, key=lambda p: str(p).lower())


def _make_stem_map(pdfs: list[Path]) -> dict[Path, str]:
    """Build deterministic, collision-safe output stems."""
    base_stems: dict[Path, str] = {pdf: make_stem(pdf.name) for pdf in pdfs}
    grouped: dict[str, list[Path]] = {}
    for pdf, stem in base_stems.items():
        grouped.setdefault(stem.lower(), []).append(pdf)

    resolved: dict[Path, str] = {}
    for paths in grouped.values():
        if len(paths) == 1:
            resolved[paths[0]] = base_stems[paths[0]]
            continue
        for path in paths:
            suffix = collision_suffix(str(path.resolve()))
            resolved[path] = f"{base_stems[path]}-{suffix}"

    # Final de-duplication in case of hash collisions.
    used: set[str] = set()
    for pdf in sorted(pdfs, key=lambda p: str(p).lower()):
        stem = resolved.get(pdf, base_stems[pdf])
        candidate = stem
        counter = 2
        while candidate.lower() in used:
            candidate = f"{stem}-{counter}"
            counter += 1
        used.add(candidate.lower())
        resolved[pdf] = candidate

    return resolved


def build_plan(config: "Config") -> list[PlannedFile]:
    """Build a deterministic file conversion plan for the current config."""
    pdfs = _collect_pdfs(config.source_pdf, config.recursive)
    stem_map = _make_stem_map(pdfs)
    return [
        PlannedFile(
            source=pdf_path,
            output=config.output_path / f"{stem_map[pdf_path]}.md",
        )
        for pdf_path in pdfs
    ]


def _parser_config(config: "Config") -> dict[str, object]:
    """Build parser backend options from global config."""
    return {
        "ocr": config.ocr,
        "timeout": config.timeout,
    }


def _finalize_counts(result: RunResult) -> None:
    """Compute aggregate counters from per-file records."""
    result.total = len(result.files)
    result.succeeded = sum(1 for f in result.files if f.success)
    result.skipped = sum(1 for f in result.files if f.skipped)
    result.failed = result.total - result.succeeded - result.skipped


def _process_file(
    pdf_path: Path,
    output_path: Path,
    stem: str,
    config: "Config",
    parse_fn: "ParseFn",
    created_date: str,
) -> FileResult:
    """Process one PDF end-to-end and return per-file status."""
    start = perf_counter()
    prep: PreprocessResult | None = None
    result = FileResult(source=pdf_path, output=output_path)

    try:
        if output_path.exists() and not config.overwrite:
            raise FileSkippedError(
                str(pdf_path),
                f"output exists: {output_path.name} (use --overwrite)",
            )

        prep = preprocess(pdf_path, config)
        parsed = parse_fn(prep.path, _parser_config(config))

        cleaned_md = clean(parsed.markdown, mode=config.cleanup_mode)
        image_assets = []
        if config.images_extract and parsed.images:
            image_assets = extract_images(
                parsed,
                config.output_path,
                stem,
                assets_suffix=config.images_assets_suffix,
                fmt=config.images_format,
            )

        metadata = parsed.metadata if config.frontmatter_include_pdf_metadata else None
        final_md = format_for_obsidian(
            cleaned_md,
            title=stem,
            source_filename=pdf_path.name,
            tags=config.frontmatter_default_tags,
            image_paths=[img.wiki_link for img in image_assets],
            frontmatter_enabled=config.frontmatter_enabled,
            frontmatter_fields=config.frontmatter_fields,
            metadata=metadata,
            link_style=config.link_style,
            created_date=created_date,
        )

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(final_md, encoding="utf-8")
        result.success = True
    except FileSkippedError as exc:
        result.skipped = True
        result.reason = exc.reason
    except Exception as exc:
        result.reason = str(exc) or exc.__class__.__name__
    finally:
        if prep is not None:
            prep.cleanup()
        result.elapsed_sec = perf_counter() - start

    return result


def run(config: "Config") -> RunResult:
    """Execute the pipeline for all input PDFs."""
    plan = build_plan(config)
    parse_fn = get_parser(config.parser_backend)

    # Compute created_date once for the entire run (determinism contract)
    created_date = datetime.now(timezone.utc).date().isoformat()

    run_result = RunResult(files=[], total=len(plan))
    for planned in plan:
        pdf_path = planned.source
        out_path = planned.output
        run_result.files.append(
            _process_file(pdf_path, out_path, out_path.stem, config, parse_fn, created_date)
        )

    _finalize_counts(run_result)

    if config.manifest and not config.dry_run:
        manifest_json = generate_manifest(run_result, config.output_path)
        manifest_path = config.output_path / "manifest.json"
        manifest_path.write_text(manifest_json, encoding="utf-8")

    return run_result
