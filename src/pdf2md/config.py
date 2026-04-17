"""Configuration loading: TOML file + CLI merge + built-in defaults.

Discovery order:
    1. --config CLI flag (explicit path)
    2. ./config.toml (current working directory)
    3. ~/.config/pdf2md/config.toml (XDG-compliant)
    4. Built-in defaults

Precedence: CLI flags > config file > defaults
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib  # type: ignore[import-not-found]

from pdf2md.errors import ConfigError


# ── Defaults ────────────────────────────────────────────────────────────────

_DEFAULTS: dict[str, Any] = {
    "output": {
        "default_path": ".",
        "link_style": "wiki",
        "overwrite": False,
    },
    "frontmatter": {
        "enabled": True,
        "fields": ["title", "source", "created", "tags"],
        "default_tags": ["pdf-import"],
        "include_pdf_metadata": False,
    },
    "parser": {
        "backend": "pypdf",
        "ocr": "auto",
        "timeout": 300,
        "max_file_size_mb": 500,
    },
    "images": {
        "extract": True,
        "format": "png",
        "assets_suffix": "_assets",
    },
    "cleanup": {
        "mode": "conservative",
    },
    "logging": {
        "level": "info",
    },
}


# ── Config dataclass ────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Config:
    """Immutable, typed configuration for a single pdf2md run."""

    # Input
    source_pdf: Path
    recursive: bool = False

    # Output
    output_path: Path = field(default_factory=lambda: Path("."))
    link_style: str = "wiki"
    overwrite: bool = False

    # Frontmatter
    frontmatter_enabled: bool = True
    frontmatter_fields: tuple[str, ...] = ("title", "source", "created", "tags")
    frontmatter_default_tags: tuple[str, ...] = ("pdf-import",)
    frontmatter_include_pdf_metadata: bool = False

    # Parser
    parser_backend: str = "pypdf"
    ocr: str = "auto"
    timeout: int = 300
    max_file_size_mb: int = 500

    # Images
    images_extract: bool = True
    images_format: str = "png"
    images_assets_suffix: str = "_assets"

    # Cleanup
    cleanup_mode: str = "conservative"

    # Logging
    log_level: str = "info"

    # Operational
    dry_run: bool = False
    manifest: bool = False
    no_repair: bool = False
    verbose: bool = False
    quiet: bool = False

    def __post_init__(self) -> None:
        _validate(self)


def _validate(cfg: Config) -> None:
    """Raise ConfigError on invalid values."""
    if cfg.parser_backend not in ("pypdf", "docling"):
        raise ConfigError(
            f"Invalid parser backend: {cfg.parser_backend!r} "
            "(expected 'pypdf' or 'docling')"
        )
    if cfg.link_style not in ("wiki", "markdown"):
        raise ConfigError(f"Invalid link_style: {cfg.link_style!r} (expected 'wiki' or 'markdown')")
    if cfg.ocr not in ("auto", "always", "never"):
        raise ConfigError(f"Invalid ocr mode: {cfg.ocr!r} (expected 'auto', 'always', or 'never')")
    if cfg.cleanup_mode not in ("conservative", "aggressive"):
        raise ConfigError(f"Invalid cleanup mode: {cfg.cleanup_mode!r} (expected 'conservative' or 'aggressive')")
    if cfg.log_level not in ("debug", "info", "warning", "error"):
        raise ConfigError(f"Invalid log level: {cfg.log_level!r}")
    if cfg.images_format not in ("png", "jpg"):
        raise ConfigError(f"Invalid image format: {cfg.images_format!r} (expected 'png' or 'jpg')")
    if cfg.timeout < 1:
        raise ConfigError(f"Timeout must be >= 1, got {cfg.timeout}")
    if cfg.max_file_size_mb < 1:
        raise ConfigError(f"Max file size must be >= 1 MB, got {cfg.max_file_size_mb}")


# ── TOML loading ────────────────────────────────────────────────────────────


def _discover_config(explicit_path: str | None) -> Path | None:
    """Find the config file using the discovery order."""
    if explicit_path is not None:
        p = Path(explicit_path)
        if not p.is_file():
            raise ConfigError(f"Config file not found: {p}")
        return p

    # CWD
    cwd_config = Path.cwd() / "config.toml"
    if cwd_config.is_file():
        return cwd_config

    # XDG
    xdg_config = Path.home() / ".config" / "pdf2md" / "config.toml"
    if xdg_config.is_file():
        return xdg_config

    return None


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Recursively merge override into base (override wins)."""
    result = dict(base)
    for key, val in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(val, dict):
            result[key] = _deep_merge(result[key], val)
        else:
            result[key] = val
    return result


def _load_toml(path: Path) -> dict[str, Any]:
    """Load and parse a TOML file."""
    try:
        with open(path, "rb") as f:
            return tomllib.load(f)
    except Exception as exc:
        raise ConfigError(f"Failed to parse config file {path}: {exc}") from exc


def _flat(merged: dict[str, Any]) -> dict[str, Any]:
    """Flatten nested TOML sections into Config field names."""
    return {
        "output_path": Path(merged["output"]["default_path"]),
        "link_style": merged["output"]["link_style"],
        "overwrite": merged["output"]["overwrite"],
        "frontmatter_enabled": merged["frontmatter"]["enabled"],
        "frontmatter_fields": tuple(merged["frontmatter"]["fields"]),
        "frontmatter_default_tags": tuple(merged["frontmatter"]["default_tags"]),
        "frontmatter_include_pdf_metadata": merged["frontmatter"]["include_pdf_metadata"],
        "parser_backend": merged["parser"]["backend"],
        "ocr": merged["parser"]["ocr"],
        "timeout": merged["parser"]["timeout"],
        "max_file_size_mb": merged["parser"]["max_file_size_mb"],
        "images_extract": merged["images"]["extract"],
        "images_format": merged["images"]["format"],
        "images_assets_suffix": merged["images"]["assets_suffix"],
        "cleanup_mode": merged["cleanup"]["mode"],
        "log_level": merged["logging"]["level"],
    }


# ── Public API ──────────────────────────────────────────────────────────────


def load_config(cli_args: dict[str, Any]) -> Config:
    """Build a Config by merging defaults, TOML file, and CLI args.

    Parameters
    ----------
    cli_args:
        Dict of parsed CLI arguments. Keys use the same names as Config
        fields. ``None`` values are treated as "not provided" and do not
        override the config file or defaults.
    """
    # 1. Start with defaults
    merged = dict(_DEFAULTS)

    # 2. Overlay TOML if found
    config_path = _discover_config(cli_args.get("config"))
    if config_path is not None:
        toml_data = _load_toml(config_path)
        merged = _deep_merge(merged, toml_data)

    # 3. Flatten to Config-field namespace
    flat = _flat(merged)

    # 4. Overlay CLI args (non-None values win)
    cli_overrides = {
        k: v for k, v in cli_args.items() if v is not None and k != "config"
    }
    flat.update(cli_overrides)

    # Ensure Path types
    if "source_pdf" in flat and not isinstance(flat["source_pdf"], Path):
        flat["source_pdf"] = Path(flat["source_pdf"])
    if "output_path" in flat and not isinstance(flat["output_path"], Path):
        flat["output_path"] = Path(flat["output_path"])

    return Config(**flat)
