"""Manifest (run report) generation.

Stub for Phase 1. Implementation in Phase 5.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pdf2md.pipeline import RunResult


def generate(result: "RunResult", output_dir: Path) -> str:
    """Generate a JSON manifest of processing results.

    Stub — returns minimal JSON until Phase 5.
    """
    return json.dumps({"status": "not_implemented"}, indent=2)
