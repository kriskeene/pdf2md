"""Image extraction, saving, and naming.

Stub for Phase 1. Implementation in Phase 3.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class ImageAsset:
    """An extracted image and its output path."""

    source_page: int
    sequence: int
    output_path: Path
    wiki_link: str


def extract_images(
    doc: object,
    output_dir: Path,
    stem: str,
    assets_suffix: str = "_assets",
    fmt: str = "png",
) -> list[ImageAsset]:
    """Extract images from a parsed document and save to disk.

    Stub — returns empty list until Phase 3.
    """
    return []
