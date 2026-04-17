"""Pre-processing: PDF validation, qpdf decrypt/repair, size checks.

Stub for Phase 1. Implementation in Phase 4.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pdf2md.config import Config


@dataclass
class PreprocessResult:
    """Result of pre-processing a PDF."""

    path: Path
    repaired: bool = False
    repair_note: str = ""


def preprocess(pdf_path: Path, config: "Config") -> PreprocessResult:
    """Validate and optionally repair a PDF before parsing.

    Stub — returns pass-through result until Phase 4.
    """
    return PreprocessResult(path=pdf_path)
