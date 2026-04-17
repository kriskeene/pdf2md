"""Parser backend package.

Provides a factory function to get the configured parser backend.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from pdf2md.errors import ConfigError

if TYPE_CHECKING:
    from pdf2md.parsers.base import ParseFn


def get_parser(backend: str = "pypdf") -> "ParseFn":
    """Return the parse function for the named backend.

    Supported backends:
        - 'pypdf' (default): born-digital text PDFs via pypdf
        - 'docling': advanced extraction (future — requires docling extras)
    """
    if backend == "pypdf":
        from pdf2md.parsers.pypdf_backend import parse
        return parse

    if backend == "docling":
        try:
            from pdf2md.parsers.docling_backend import parse  # type: ignore[import-not-found]
            return parse
        except ImportError:
            raise ConfigError(
                "Docling backend requested but not installed. "
                "Install with: pip install pdf2md[docling]"
            )

    raise ConfigError(
        f"Unknown parser backend: {backend!r}. Supported: 'pypdf', 'docling'"
    )
