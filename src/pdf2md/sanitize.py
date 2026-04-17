"""Sanitization utilities for safe output generation.

Covers:
- Filename sanitization (path traversal, control chars, Unicode NFC)
- YAML frontmatter value escaping (injection prevention)
- Wiki-link syntax escaping in extracted content
"""

from __future__ import annotations

import re
import unicodedata
from hashlib import sha256


# ── Filename sanitization ───────────────────────────────────────────────────

# Characters unsafe in filenames across macOS/Linux/Windows
_UNSAFE_FILENAME_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

# Path traversal patterns
_PATH_TRAVERSAL_RE = re.compile(r"(^|/)\.\.(/|$)")


def sanitize_filename(name: str) -> str:
    """Sanitize a string for use as a filename.

    - Applies Unicode NFC normalization
    - Strips control characters and filesystem-unsafe characters
    - Blocks path traversal (../)
    - Collapses multiple dots/spaces
    - Returns empty string as '_unnamed'
    """
    # NFC normalize
    name = unicodedata.normalize("NFC", name)

    # Strip unsafe chars (includes path separators)
    name = _UNSAFE_FILENAME_RE.sub("_", name)

    # Remove path traversal — strip any remaining ".." sequences
    name = _PATH_TRAVERSAL_RE.sub("_", name)
    name = name.replace("..", "")

    # Strip leading/trailing dots and spaces (problematic on many FSes)
    name = name.strip(". ")

    # Replace whitespace with hyphens (spaces are problematic on Linux/BSD)
    name = re.sub(r"\s+", "-", name)

    # Collapse runs of underscores
    name = re.sub(r"_+", "_", name)

    # Collapse runs of hyphens
    name = re.sub(r"-+", "-", name)

    # Strip leading/trailing hyphens and underscores left over from prior steps
    name = name.strip("-_")

    # Lowercase for consistent, filesystem-safe output
    name = name.lower()

    # Fallback for empty result
    if not name:
        name = "_unnamed"

    return name


def make_stem(pdf_filename: str) -> str:
    """Derive a safe .md stem from a PDF filename.

    Strips the .pdf extension and sanitizes the remainder.
    """
    stem = pdf_filename
    if stem.lower().endswith(".pdf"):
        stem = stem[:-4]
    return sanitize_filename(stem)


def collision_suffix(source_path: str) -> str:
    """Generate a short hash suffix for filename deduplication.

    Returns first 4 hex chars of SHA-256 of the full source path.
    """
    return sha256(source_path.encode("utf-8")).hexdigest()[:4]


def detect_case_collision(names: list[str]) -> dict[str, list[str]]:
    """Detect case-insensitive collisions in a list of names.

    Returns a dict mapping lowered name → list of original names that collide.
    Only entries with 2+ collisions are included.
    """
    buckets: dict[str, list[str]] = {}
    for name in names:
        buckets.setdefault(name.lower(), []).append(name)
    return {k: v for k, v in buckets.items() if len(v) > 1}


# ── YAML frontmatter escaping ──────────────────────────────────────────────

# Characters that require YAML quoting
_YAML_NEEDS_QUOTING = re.compile(r'[:{}\[\]&*?|>!%@`#,\n\r"]')


def escape_yaml_value(value: str) -> str:
    """Escape a string for safe inclusion as a YAML scalar value.

    - Always wraps in double quotes if the value contains special chars
    - Escapes internal double quotes and backslashes
    - Blocks multiline injection
    - Escapes wiki-link syntax that could be interpreted by Obsidian
    """
    # Strip null bytes
    value = value.replace("\0", "")

    # Escape wiki-link syntax
    value = escape_wikilinks(value)

    # Check if quoting needed
    if _YAML_NEEDS_QUOTING.search(value) or value != value.strip() or not value:
        # Escape backslashes first, then double quotes
        value = value.replace("\\", "\\\\")
        value = value.replace('"', '\\"')
        # Replace newlines with literal \n
        value = value.replace("\n", "\\n")
        value = value.replace("\r", "\\r")
        return f'"{value}"'

    # Simple unquoted value if it's clean
    return value


# ── Wiki-link escaping ──────────────────────────────────────────────────────

# Matches Obsidian embed/link patterns
_WIKILINK_RE = re.compile(r"(!?\[\[)")
_WIKILINK_CLOSE_RE = re.compile(r"(\]\])")


def escape_wikilinks(text: str) -> str:
    """Escape wiki-link syntax to prevent unintended Obsidian links.

    Converts [[ to \\[\\[ and ]] to \\]\\] so Obsidian does not
    interpret extracted content as links or embeds.
    """
    text = _WIKILINK_RE.sub(r"\\\1", text)
    text = _WIKILINK_CLOSE_RE.sub(r"\\\1", text)
    return text


# ── Path sanitization ──────────────────────────────────────────────────────


def sanitize_link_target(path: str) -> str:
    """Sanitize a path used as a wiki-link or markdown link target.

    Blocks path traversal and strips dangerous characters.
    """
    # Split on /, remove ".." components, rejoin
    parts = path.split("/")
    parts = [p for p in parts if p != ".."]
    path = "/".join(parts)
    # Strip null bytes and control chars
    path = re.sub(r"[\x00-\x1f]", "", path)
    return path
