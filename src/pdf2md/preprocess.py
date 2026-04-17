"""Pre-processing: validation, size checks, and optional qpdf repair."""

from __future__ import annotations

import logging
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from pdf2md.errors import FileTooLargeError, NotAPDFError, PDFEncryptedError, PDFMalformedError

if TYPE_CHECKING:
    from pdf2md.config import Config

log = logging.getLogger(__name__)
_QPDF_MISSING_LOGGED = False


@dataclass
class PreprocessResult:
    """Result of pre-processing a PDF."""

    path: Path
    original_path: Path
    repaired: bool = False
    repair_note: str = ""
    temp_path: Path | None = None

    def cleanup(self) -> None:
        """Remove temporary repaired files created during preprocessing."""
        if self.temp_path is None:
            return
        try:
            self.temp_path.unlink(missing_ok=True)
        except OSError:
            return


def _magic_header_ok(path: Path) -> bool:
    """Return True if %PDF- appears in the first 1KB.

    Some valid PDFs have leading bytes before the header.
    """
    with open(path, "rb") as f:
        header = f.read(1024)
    return b"%PDF-" in header


def _is_encrypted(pdf_path: Path) -> bool:
    """Check encryption using pypdf for reliable detection."""
    try:
        import pypdf
        reader = pypdf.PdfReader(str(pdf_path))
        return reader.is_encrypted
    except Exception:
        # Fall back to byte scan if pypdf fails on the file
        with open(pdf_path, "rb") as f:
            prefix = f.read(2 * 1024 * 1024)
        return b"/Encrypt" in prefix


def _repair_with_qpdf(path: Path) -> PreprocessResult:
    """Attempt structural repair using qpdf and return the repaired path."""
    qpdf = shutil.which("qpdf")
    if qpdf is None:
        raise PDFMalformedError(str(path))

    with tempfile.NamedTemporaryFile(
        suffix=".pdf",
        prefix="pdf2md-repaired-",
        delete=False,
    ) as tmp:
        repaired_path = Path(tmp.name)

    repair_cmd = [qpdf, str(path), str(repaired_path)]
    proc = subprocess.run(repair_cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        repaired_path.unlink(missing_ok=True)
        raise PDFMalformedError(str(path))

    return PreprocessResult(
        path=repaired_path,
        original_path=path,
        repaired=True,
        repair_note="repaired with qpdf",
        temp_path=repaired_path,
    )


def _qpdf_check(path: Path) -> bool:
    """Return True if qpdf validates the PDF structure, False on problems.

    If qpdf is not installed, logs once at debug and returns True (optimistic).
    """
    global _QPDF_MISSING_LOGGED
    qpdf = shutil.which("qpdf")
    if qpdf is None:
        if not _QPDF_MISSING_LOGGED:
            log.debug(
                "qpdf not found — skipping structural validation. "
                "Install qpdf for PDF repair support."
            )
            _QPDF_MISSING_LOGGED = True
        return True
    proc = subprocess.run(
        [qpdf, "--check", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode == 0


def preprocess(pdf_path: Path, config: "Config") -> PreprocessResult:
    """Validate and optionally repair a PDF before parsing."""
    if not pdf_path.is_file():
        raise NotAPDFError(str(pdf_path))

    if not _magic_header_ok(pdf_path):
        raise NotAPDFError(str(pdf_path))

    size_mb = pdf_path.stat().st_size / (1024 * 1024)
    if size_mb > config.max_file_size_mb:
        raise FileTooLargeError(str(pdf_path), size_mb=size_mb, limit_mb=float(config.max_file_size_mb))

    if _is_encrypted(pdf_path):
        raise PDFEncryptedError(str(pdf_path))

    if _qpdf_check(pdf_path):
        return PreprocessResult(path=pdf_path, original_path=pdf_path)

    if config.no_repair:
        raise PDFMalformedError(str(pdf_path))

    return _repair_with_qpdf(pdf_path)
