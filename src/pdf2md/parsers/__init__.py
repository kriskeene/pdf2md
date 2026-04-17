"""Parser backend package.

Provides a factory function to get the configured parser backend.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pdf2md.parsers.base import ParseFn


def get_parser(backend: str = "docling") -> "ParseFn":
    """Return the parse function for the named backend.

    Only 'docling' is supported in v1.
    """
    if backend == "docling":
        from pdf2md.parsers.docling_backend import parse
        return parse

    raise ValueError(f"Unknown parser backend: {backend!r}. Supported: 'docling'")
