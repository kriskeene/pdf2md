"""Markdown post-processing for PDF-extracted text."""

from __future__ import annotations

import re

_BULLET_RE = re.compile(r"^\s*[•·‣▪◦]\s+", re.MULTILINE)
_MULTI_BLANK_RE = re.compile(r"\n{3,}")
_SETEXT_H1_RE = re.compile(r"^(?P<title>[^\n]+)\n={3,}\s*$", re.MULTILINE)
_SETEXT_H2_RE = re.compile(r"^(?P<title>[^\n]+)\n-{3,}\s*$", re.MULTILINE)
_NUMBERED_LIST_RE = re.compile(r"^(\s*)(\d+)\)\s+", re.MULTILINE)


def _normalize_whitespace(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\x00", "")
    lines = [line.rstrip() for line in text.split("\n")]
    text = "\n".join(lines)
    text = _MULTI_BLANK_RE.sub("\n\n", text)
    return text.strip()


def _aggressive_cleanup(text: str) -> str:
    # Join words split by line-break hyphenation.
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    # Normalize uncommon bullet symbols to markdown bullets.
    text = _BULLET_RE.sub("- ", text)
    # Normalize numbered list style: "1)" -> "1."
    text = _NUMBERED_LIST_RE.sub(r"\1\2. ", text)
    # Convert Setext headings to ATX.
    text = _SETEXT_H1_RE.sub(r"# \g<title>", text)
    text = _SETEXT_H2_RE.sub(r"## \g<title>", text)
    return text


def clean(raw_md: str, mode: str = "conservative") -> str:
    """Clean extracted markdown in conservative or aggressive mode."""
    normalized = _normalize_whitespace(raw_md)
    if mode == "conservative":
        return normalized
    if mode == "aggressive":
        return _normalize_whitespace(_aggressive_cleanup(normalized))
    raise ValueError(f"Unknown cleanup mode: {mode!r}")
