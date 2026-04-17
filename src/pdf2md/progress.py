"""Progress reporting for batch mode.

Stub for Phase 1. Implementation in Phase 5.
"""

from __future__ import annotations

from pathlib import Path


def report_progress(
    index: int,
    total: int,
    pdf_name: str,
    output_name: str,
    elapsed: float,
    success: bool,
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
        line += f" — skipped: {reason}"
    return line
