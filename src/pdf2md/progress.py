"""Progress reporting line formatting for batch mode."""

from __future__ import annotations

from pathlib import Path


def report_progress(
    index: int,
    total: int,
    pdf_name: str,
    output_name: str,
    elapsed: float,
    success: bool,
    skipped: bool = False,
    reason: str = "",
) -> str:
    """Format a single-file progress line.

    Returns a formatted string like:
        [3/15] ✓ annual-report.pdf → annual-report.md (3.2s)
        [4/15] ✗ corrupted.pdf — skipped: malformed PDF
    """
    status = "✓" if success else "✗"
    line = f"[{index}/{total}] {status} {pdf_name}"
    if success:
        line += f" → {output_name} ({elapsed:.1f}s)"
    else:
        state = "skipped" if skipped else "failed"
        line += f" — {state}: {reason}"
    return line
