"""Docling parser backend.

Stub for Phase 1. Implementation in Phase 2.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pdf2md.parsers.base import ExtractedDocument


def parse(pdf_path: Path, config: dict[str, Any]) -> ExtractedDocument:
    """Parse a PDF using Docling and return structured content.

    Stub — raises NotImplementedError until Phase 2.
    """
    raise NotImplementedError("Docling backend not yet implemented (Phase 2)")
