"""Obsidian-specific formatting: frontmatter, wiki-links, structure.

Stub for Phase 1. Implementation in Phase 3.
"""

from __future__ import annotations


def format_for_obsidian(
    markdown: str,
    *,
    title: str = "",
    source_filename: str = "",
    tags: tuple[str, ...] = ("pdf-import",),
    image_paths: list[str] | None = None,
    frontmatter_enabled: bool = True,
) -> str:
    """Format markdown for Obsidian vault ingest.

    Stub — returns input unchanged until Phase 3.
    """
    return markdown
