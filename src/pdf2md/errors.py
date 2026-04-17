"""Custom exception hierarchy for pdf2md."""


class PDF2MDError(Exception):
    """Base exception for all pdf2md errors."""


class FatalError(PDF2MDError):
    """Unrecoverable error — the process should exit immediately."""


class ConfigError(FatalError):
    """Configuration file could not be loaded or parsed."""


class OutputNotWritableError(FatalError):
    """Output directory is not writable."""


class ModelsNotFoundError(FatalError):
    """Required parser models have not been downloaded.

    Run `pdf2md setup` to download them.
    """


class FileSkippedError(PDF2MDError):
    """A single file was skipped during batch processing.

    This is a per-file error that does not stop the batch.
    """

    def __init__(self, path: str, reason: str) -> None:
        self.path = path
        self.reason = reason
        super().__init__(f"{path}: {reason}")


class PDFEncryptedError(FileSkippedError):
    """PDF is encrypted and cannot be processed without a password."""

    def __init__(self, path: str) -> None:
        super().__init__(path, "encrypted PDF — password required")


class PDFMalformedError(FileSkippedError):
    """PDF is structurally broken and could not be repaired."""

    def __init__(self, path: str) -> None:
        super().__init__(path, "malformed PDF — repair failed")


class PDFNotFoundError(FileSkippedError):
    """Input file does not exist."""

    def __init__(self, path: str) -> None:
        super().__init__(path, "file not found")


class NotAPDFError(FileSkippedError):
    """File does not appear to be a PDF (bad magic bytes)."""

    def __init__(self, path: str) -> None:
        super().__init__(path, "not a PDF file")


class FileTooLargeError(FileSkippedError):
    """File exceeds the configured size limit."""

    def __init__(self, path: str, size_mb: float, limit_mb: float) -> None:
        super().__init__(
            path, f"file too large ({size_mb:.1f}MB > {limit_mb:.0f}MB limit)"
        )


class ParseError(FileSkippedError):
    """Parser failed to extract content from the PDF."""

    def __init__(self, path: str, detail: str) -> None:
        super().__init__(path, f"parser error — {detail}")


class TimeoutError(FileSkippedError):
    """Processing exceeded the per-file timeout."""

    def __init__(self, path: str, timeout_sec: int) -> None:
        super().__init__(path, f"processing timed out after {timeout_sec}s")
