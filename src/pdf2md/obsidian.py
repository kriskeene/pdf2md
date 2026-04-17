"""Obsidian-specific markdown formatting helpers."""

from __future__ import annotations

from datetime import datetime, timezone

from pdf2md.sanitize import escape_wikilinks, escape_yaml_value, sanitize_link_target


def _render_frontmatter(
    *,
    fields: tuple[str, ...],
    title: str,
    source_filename: str,
    tags: tuple[str, ...],
    metadata: dict[str, str] | None,
    created_date: str | None = None,
) -> str:
    lines = ["---"]
    include = set(fields)

    if "title" in include:
        lines.append(f"title: {escape_yaml_value(title)}")
    if "source" in include:
        lines.append(f"source: {escape_yaml_value(source_filename)}")
    if "created" in include:
        # Use provided date for determinism; fall back to current UTC date
        created = created_date or datetime.now(timezone.utc).date().isoformat()
        lines.append(f"created: {created}")
    if "tags" in include:
        if tags:
            lines.append("tags:")
            for tag in tags:
                lines.append(f"  - {escape_yaml_value(tag)}")
        else:
            lines.append("tags: []")

    if metadata:
        for key, value in sorted(metadata.items()):
            if key in include:
                lines.append(f"{key}: {escape_yaml_value(value)}")

    lines.append("---")
    return "\n".join(lines)


def _render_image_embed(path: str, link_style: str) -> str:
    clean_target = sanitize_link_target(path)
    if link_style == "markdown":
        return f"![]({clean_target})"
    return f"![[{clean_target}]]"


def format_for_obsidian(
    markdown: str,
    *,
    title: str = "",
    source_filename: str = "",
    tags: tuple[str, ...] = ("pdf-import",),
    image_paths: list[str] | None = None,
    frontmatter_enabled: bool = True,
    frontmatter_fields: tuple[str, ...] = ("title", "source", "created", "tags"),
    metadata: dict[str, str] | None = None,
    link_style: str = "wiki",
    created_date: str | None = None,
) -> str:
    """Format markdown for Obsidian vault ingest."""
    blocks: list[str] = []

    # Escape wiki-link syntax in body to prevent injection
    body = escape_wikilinks(markdown.strip())
    if not body:
        body = "_No extractable text was found in this PDF._"

    if frontmatter_enabled:
        blocks.append(
            _render_frontmatter(
                fields=frontmatter_fields,
                title=title or source_filename,
                source_filename=source_filename,
                tags=tags,
                metadata=metadata,
                created_date=created_date,
            )
        )

    blocks.append(body)

    if image_paths:
        image_lines = [_render_image_embed(path, link_style) for path in image_paths]
        blocks.append("\n".join(image_lines))

    return "\n\n".join(blocks).strip() + "\n"
