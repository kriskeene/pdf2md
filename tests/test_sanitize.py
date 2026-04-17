"""Tests for pdf2md sanitization: filenames, YAML, wiki-links."""

from __future__ import annotations

import pytest

from pdf2md.sanitize import (
    sanitize_filename,
    make_stem,
    collision_suffix,
    detect_case_collision,
    escape_yaml_value,
    escape_wikilinks,
    sanitize_link_target,
)


class TestFilename:
    """Test filename sanitization."""

    def test_normal_filename(self) -> None:
        assert sanitize_filename("report-2024") == "report-2024"

    def test_strips_path_traversal(self) -> None:
        result = sanitize_filename("../../etc/passwd")
        assert ".." not in result
        assert "/" not in result

    def test_strips_control_chars(self) -> None:
        result = sanitize_filename("file\x00name\x1f.txt")
        assert "\x00" not in result
        assert "\x1f" not in result

    def test_strips_unsafe_chars(self) -> None:
        result = sanitize_filename('file<>:"/\\|?*name')
        assert "<" not in result
        assert ">" not in result
        assert '"' not in result

    def test_unicode_nfc_normalization(self) -> None:
        # ñ as n + combining tilde → NFC
        nfd = "n\u0303"
        result = sanitize_filename(nfd)
        assert result == "ñ"

    def test_empty_returns_unnamed(self) -> None:
        assert sanitize_filename("") == "_unnamed"
        assert sanitize_filename("...") == "_unnamed"
        assert sanitize_filename("   ") == "_unnamed"

    def test_leading_trailing_dots_stripped(self) -> None:
        assert sanitize_filename(".hidden") == "hidden"
        assert sanitize_filename("file.") == "file"

    def test_collapses_underscores(self) -> None:
        result = sanitize_filename("a___b___c")
        assert result == "a_b_c"

    def test_whitespace_replaced_with_hyphens(self) -> None:
        assert sanitize_filename("AI Content Automation") == "ai-content-automation"
        assert sanitize_filename("hello  world") == "hello-world"
        # \t is a control char (caught by unsafe regex → underscore), not a space
        assert sanitize_filename("tab\there") == "tab_here"
        assert sanitize_filename("multi   space   file") == "multi-space-file"


class TestMakeStem:
    """Test PDF stem derivation."""

    def test_strips_pdf_extension(self) -> None:
        assert make_stem("report.pdf") == "report"

    def test_case_insensitive_extension(self) -> None:
        assert make_stem("REPORT.PDF") == "report"

    def test_sanitizes_stem(self) -> None:
        result = make_stem("../../evil.pdf")
        assert ".." not in result


class TestCollisionSuffix:
    """Test hash-based collision suffix."""

    def test_consistent_hash(self) -> None:
        a = collision_suffix("/path/to/file.pdf")
        b = collision_suffix("/path/to/file.pdf")
        assert a == b

    def test_different_paths_differ(self) -> None:
        a = collision_suffix("/path/a/file.pdf")
        b = collision_suffix("/path/b/file.pdf")
        assert a != b

    def test_length_is_four(self) -> None:
        assert len(collision_suffix("anything")) == 4


class TestCaseCollision:
    """Test case-insensitive collision detection."""

    def test_no_collision(self) -> None:
        result = detect_case_collision(["alice", "bob", "charlie"])
        assert result == {}

    def test_detects_collision(self) -> None:
        result = detect_case_collision(["Report", "report", "REPORT"])
        assert "report" in result
        assert len(result["report"]) == 3

    def test_mixed(self) -> None:
        result = detect_case_collision(["A", "a", "B", "C"])
        assert "a" in result
        assert "b" not in result


class TestYAMLEscaping:
    """Test YAML frontmatter value escaping."""

    def test_plain_string(self) -> None:
        assert escape_yaml_value("Simple Title") == "Simple Title"

    def test_colon_quoted(self) -> None:
        result = escape_yaml_value("Key: Value")
        assert result.startswith('"')
        assert result.endswith('"')

    def test_double_quote_escaped(self) -> None:
        result = escape_yaml_value('He said "hello"')
        assert '\\"' in result

    def test_newline_escaped(self) -> None:
        result = escape_yaml_value("line1\nline2")
        assert "\\n" in result
        assert "\n" not in result

    def test_null_byte_stripped(self) -> None:
        result = escape_yaml_value("clean\x00value")
        assert "\x00" not in result

    def test_wikilink_injection_blocked(self) -> None:
        result = escape_yaml_value("[[evil-link]]")
        # Should not contain unescaped wiki-link
        assert "[[" not in result or "\\[[" in result or "\\[\\[" in result

    def test_empty_string(self) -> None:
        result = escape_yaml_value("")
        assert result == '""'

    def test_yaml_special_chars(self) -> None:
        for char in "{}[]&*?|>!%@`#,":
            result = escape_yaml_value(f"test{char}value")
            assert result.startswith('"')


class TestWikilinkEscaping:
    """Test wiki-link syntax escaping."""

    def test_basic_wikilink(self) -> None:
        result = escape_wikilinks("See [[some note]] for details")
        assert "[[" not in result or result.count("\\") > 0

    def test_embed_wikilink(self) -> None:
        result = escape_wikilinks("![[image.png]]")
        assert "![[" not in result or result.count("\\") > 0

    def test_no_wikilinks_unchanged(self) -> None:
        text = "Normal text without wiki links"
        assert escape_wikilinks(text) == text


class TestLinkTargetSanitization:
    """Test link target path sanitization."""

    def test_blocks_traversal(self) -> None:
        result = sanitize_link_target("../../etc/passwd")
        assert ".." not in result

    def test_strips_control_chars(self) -> None:
        result = sanitize_link_target("image\x00.png")
        assert "\x00" not in result

    def test_normal_path_unchanged(self) -> None:
        assert sanitize_link_target("assets/image_001.png") == "assets/image_001.png"
