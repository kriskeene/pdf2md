"""Image asset extraction and file output helpers."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from pdf2md.sanitize import sanitize_link_target

if TYPE_CHECKING:
    from pdf2md.parsers.base import ExtractedDocument


@dataclass
class ImageAsset:
    """An extracted image and its output path."""

    source_page: int
    sequence: int
    output_path: Path
    wiki_link: str


def extract_images(
    doc: "ExtractedDocument",
    output_dir: Path,
    stem: str,
    assets_suffix: str = "_assets",
    fmt: str = "png",
) -> list[ImageAsset]:
    """Extract images from a parsed document and save to disk."""
    if not doc.images:
        return []

    assets_dir = output_dir / f"{stem}{assets_suffix}"
    assets_dir.mkdir(parents=True, exist_ok=True)
    assets: list[ImageAsset] = []

    for img in doc.images:
        ext = (img.format or fmt).lower()
        if ext == "jpeg":
            ext = "jpg"
        if ext not in {"png", "jpg"}:
            ext = fmt

        # Architecture contract: image_<page>_<seq>.<ext> for determinism
        filename = f"image_{img.page:03d}_{img.sequence:03d}.{ext}"
        output_path = assets_dir / filename
        output_path.write_bytes(img.data)
        rel_target = sanitize_link_target(f"{assets_dir.name}/{filename}")
        assets.append(
            ImageAsset(
                source_page=img.page,
                sequence=img.sequence,
                output_path=output_path,
                wiki_link=rel_target,
            )
        )

    return assets
