"""Markdown post-processing: conservative and aggressive cleanup.

Stub for Phase 1. Implementation in Phase 2.
"""

from __future__ import annotations


def clean(raw_md: str, mode: str = "conservative") -> str:
    """Clean extracted markdown.

    Modes:
        conservative: whitespace cleanup only (safe for legal docs)
        aggressive: heading normalization, list fixing, table cleanup

    Stub — returns input unchanged until Phase 2.
    """
    return raw_md
