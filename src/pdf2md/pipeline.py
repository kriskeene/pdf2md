"""Pipeline orchestrator — per-file processing loop.

Stub for Phase 1. Implementation in Phase 2.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pdf2md.config import Config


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


def run(config: "Config") -> RunResult:
    """Execute the pipeline for all input PDFs.

    Stub — raises NotImplementedError until Phase 2.
    """
    raise NotImplementedError("Pipeline not yet implemented (Phase 2)")
