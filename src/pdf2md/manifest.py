"""Manifest (run report) generation."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pdf2md.pipeline import RunResult


def generate(result: "RunResult", output_dir: Path) -> str:
    """Generate a JSON manifest for a completed run."""
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "output_dir": str(output_dir.resolve()),
        "summary": {
            "total": result.total,
            "succeeded": result.succeeded,
            "failed": result.failed,
            "skipped": result.skipped,
        },
        "files": [
            {
                "source": str(file.source),
                "output": str(file.output) if file.output is not None else None,
                "success": file.success,
                "skipped": file.skipped,
                "reason": file.reason,
                "elapsed_sec": round(file.elapsed_sec, 3),
            }
            for file in result.files
        ],
    }
    return json.dumps(payload, indent=2, sort_keys=True)
