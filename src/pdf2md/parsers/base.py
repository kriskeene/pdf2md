"""Parser base: function signature and ExtractedDocument dataclass.

This defines the contract between the pipeline and any parser backend.
The boundary is a single function signature, not a class hierarchy.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Protocol


@dataclass
class ExtractedImage:
    """An image extracted from a PDF."""

    page: int
    sequence: int
    data: bytes
    format: str = "png"


@dataclass
class ExtractedDocument:
    """The output of a parser backend."""

    markdown: str
    images: list[ExtractedImage] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    page_count: int = 0


# The parser function signature: takes a PDF path and config dict,
# returns an ExtractedDocument.
ParseFn = Callable[[Path, dict[str, Any]], ExtractedDocument]
