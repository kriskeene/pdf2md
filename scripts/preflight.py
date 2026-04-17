#!/usr/bin/env python3
"""Preflight checks for pdf2md installation.

Validates:
    - Python version >= 3.11
    - qpdf availability
    - pdf2md importable
    - pypdf availability
    - Docling availability (optional)
"""

from __future__ import annotations

import shutil
import sys


def _check(label: str, ok: bool, detail: str = "") -> bool:
    status = "✓" if ok else "✗"
    msg = f"  [{status}] {label}"
    if detail:
        msg += f" — {detail}"
    print(msg)
    return ok


def main() -> int:
    all_ok = True
    print("pdf2md preflight checks:")
    print()

    # Python version
    v = sys.version_info
    ok = v >= (3, 11)
    all_ok &= _check(
        "Python >= 3.11",
        ok,
        f"found {v.major}.{v.minor}.{v.micro}" if ok else f"found {v.major}.{v.minor}.{v.micro} — too old",
    )

    # qpdf
    qpdf = shutil.which("qpdf")
    all_ok &= _check(
        "qpdf available",
        qpdf is not None,
        qpdf or "not found (optional but recommended)",
    )

    # pdf2md importable
    try:
        import pdf2md  # noqa: F401
        all_ok &= _check("pdf2md importable", True, f"v{pdf2md.__version__}")
    except ImportError as e:
        all_ok &= _check("pdf2md importable", False, str(e))

    # pypdf (recommended default backend)
    try:
        import pypdf  # noqa: F401
        all_ok &= _check("pypdf available", True, "(recommended)")
    except ImportError:
        all_ok &= _check(
            "pypdf available",
            False,
            "not installed (install with: pip install pypdf)",
        )

    # Docling (optional)
    try:
        import docling  # noqa: F401
        _check("docling available", True, "(optional)")
    except ImportError:
        _check("docling available", False, "not installed (install with: pip install pdf2md[docling])")

    print()
    if all_ok:
        print("All required checks passed.")
        return 0
    else:
        print("Some checks failed. See above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
