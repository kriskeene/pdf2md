"""pypdf parser backend.

Extracts text, images, and metadata from born-digital PDFs using pypdf.
This is the default parser for v1. Docling support is planned for a
future phase to handle OCR, table extraction, and complex layouts.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import pypdf

from pdf2md.parsers.base import ExtractedDocument, ExtractedImage

log = logging.getLogger(__name__)


def parse(pdf_path: Path, config: dict[str, Any]) -> ExtractedDocument:
    """Parse a PDF using pypdf and return structured content.

    Parameters
    ----------
    pdf_path:
        Path to the (possibly repaired) PDF file.
    config:
        Parser options from the global config. Currently accepted keys:
        ``ocr`` (str) and ``timeout`` (int). OCR is not yet supported
        by this backend and will be ignored with a warning.
    """
    ocr_mode = config.get("ocr", "auto")
    if ocr_mode == "always":
        log.warning(
            "OCR mode 'always' requested but pypdf backend does not support OCR. "
            "Scanned PDFs may produce empty output. Install docling extras for OCR."
        )

    reader = pypdf.PdfReader(str(pdf_path))
    page_texts: list[str] = []
    images: list[ExtractedImage] = []

    for idx, page in enumerate(reader.pages, start=1):
        page_text = (page.extract_text() or "").strip()
        if page_text:
            page_texts.append(page_text)

        # Extract images (pypdf >= 3.x exposes page.images)
        page_images = getattr(page, "images", None)
        if page_images is not None:
            for seq, image_obj in enumerate(page_images, start=1):
                data = getattr(image_obj, "data", b"")
                if not isinstance(data, bytes) or not data:
                    continue
                name = str(getattr(image_obj, "name", ""))
                ext = Path(name).suffix.lstrip(".").lower()
                if ext == "jpeg":
                    ext = "jpg"
                if ext not in {"png", "jpg"}:
                    ext = "png"
                images.append(
                    ExtractedImage(page=idx, sequence=seq, data=data, format=ext)
                )

    # Extract metadata
    metadata: dict[str, Any] = {}
    for key, value in (reader.metadata or {}).items():
        if value is None:
            continue
        clean_key = str(key).lstrip("/").lower()
        metadata[clean_key] = str(value)

    # Join page texts with double newline — no injected headings.
    # The body is faithful to extracted content only.
    markdown = "\n\n".join(page_texts).strip()

    return ExtractedDocument(
        markdown=markdown,
        images=images,
        metadata=metadata,
        page_count=len(reader.pages),
    )
