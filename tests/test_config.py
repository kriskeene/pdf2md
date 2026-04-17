"""Tests for pdf2md configuration loading and merging."""

from __future__ import annotations

from pathlib import Path

import pytest

from pdf2md.config import Config, load_config, _discover_config, _deep_merge
from pdf2md.errors import ConfigError


class TestDefaults:
    """Test that defaults produce a valid Config."""

    def test_defaults_produce_valid_config(self, tmp_path: Path) -> None:
        pdf = tmp_path / "test.pdf"
        pdf.write_bytes(b"%PDF-1.4\n")
        cfg = load_config({"source_pdf": str(pdf)})
        assert cfg.output_path == Path(".")
        assert cfg.ocr == "auto"
        assert cfg.cleanup_mode == "conservative"
        assert cfg.log_level == "info"
        assert cfg.frontmatter_enabled is True
        assert cfg.images_extract is True
        assert cfg.timeout == 300
        assert cfg.max_file_size_mb == 500

    def test_frontmatter_defaults(self, tmp_path: Path) -> None:
        pdf = tmp_path / "test.pdf"
        pdf.write_bytes(b"%PDF-1.4\n")
        cfg = load_config({"source_pdf": str(pdf)})
        assert cfg.frontmatter_fields == ("title", "source", "created", "tags")
        assert cfg.frontmatter_default_tags == ("pdf-import",)


class TestTOMLLoading:
    """Test TOML config file loading and merging."""

    def test_toml_overrides_defaults(
        self, sample_config_toml: Path, tmp_path: Path
    ) -> None:
        pdf = tmp_path / "test.pdf"
        pdf.write_bytes(b"%PDF-1.4\n")
        cfg = load_config({"source_pdf": str(pdf), "config": str(sample_config_toml)})
        assert cfg.overwrite is True
        assert cfg.ocr == "never"
        assert cfg.timeout == 60
        assert cfg.images_extract is False
        assert cfg.cleanup_mode == "aggressive"
        assert cfg.log_level == "debug"

    def test_cli_overrides_toml(
        self, sample_config_toml: Path, tmp_path: Path
    ) -> None:
        pdf = tmp_path / "test.pdf"
        pdf.write_bytes(b"%PDF-1.4\n")
        cfg = load_config({
            "source_pdf": str(pdf),
            "config": str(sample_config_toml),
            "ocr": "always",  # CLI overrides TOML's "never"
        })
        assert cfg.ocr == "always"

    def test_missing_explicit_config_errors(self) -> None:
        with pytest.raises(ConfigError, match="not found"):
            load_config({"source_pdf": "/tmp/test.pdf", "config": "/nonexistent.toml"})


class TestConfigDiscovery:
    """Test XDG-compliant config file discovery."""

    def test_explicit_path_found(self, sample_config_toml: Path) -> None:
        found = _discover_config(str(sample_config_toml))
        assert found == sample_config_toml

    def test_explicit_path_missing_raises(self) -> None:
        with pytest.raises(ConfigError):
            _discover_config("/nonexistent/config.toml")

    def test_no_config_returns_none(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        # No config.toml in CWD or XDG — should return None
        found = _discover_config(None)
        # Could be None or could find an XDG config; just check no crash
        assert found is None or found.is_file()


class TestConfigValidation:
    """Test Config validation rejects invalid values."""

    def test_invalid_ocr_mode(self, tmp_path: Path) -> None:
        with pytest.raises(ConfigError, match="ocr"):
            Config(source_pdf=tmp_path / "t.pdf", ocr="invalid")

    def test_invalid_cleanup_mode(self, tmp_path: Path) -> None:
        with pytest.raises(ConfigError, match="cleanup"):
            Config(source_pdf=tmp_path / "t.pdf", cleanup_mode="invalid")

    def test_invalid_log_level(self, tmp_path: Path) -> None:
        with pytest.raises(ConfigError, match="log"):
            Config(source_pdf=tmp_path / "t.pdf", log_level="trace")

    def test_invalid_image_format(self, tmp_path: Path) -> None:
        with pytest.raises(ConfigError, match="image"):
            Config(source_pdf=tmp_path / "t.pdf", images_format="bmp")

    def test_invalid_parser_backend(self, tmp_path: Path) -> None:
        with pytest.raises(ConfigError, match="parser backend"):
            Config(source_pdf=tmp_path / "t.pdf", parser_backend="broken")

    def test_invalid_timeout(self, tmp_path: Path) -> None:
        with pytest.raises(ConfigError, match="Timeout"):
            Config(source_pdf=tmp_path / "t.pdf", timeout=0)

    def test_invalid_link_style(self, tmp_path: Path) -> None:
        with pytest.raises(ConfigError, match="link_style"):
            Config(source_pdf=tmp_path / "t.pdf", link_style="broken")


class TestDeepMerge:
    """Test the deep merge utility."""

    def test_simple_merge(self) -> None:
        base = {"a": 1, "b": {"c": 2, "d": 3}}
        override = {"b": {"c": 99}}
        result = _deep_merge(base, override)
        assert result == {"a": 1, "b": {"c": 99, "d": 3}}

    def test_new_key_added(self) -> None:
        base = {"a": 1}
        override = {"b": 2}
        result = _deep_merge(base, override)
        assert result == {"a": 1, "b": 2}

    def test_override_replaces_non_dict(self) -> None:
        base = {"a": {"b": 1}}
        override = {"a": "flat_value"}
        result = _deep_merge(base, override)
        assert result == {"a": "flat_value"}
