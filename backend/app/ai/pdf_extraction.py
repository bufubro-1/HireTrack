"""Resume PDF validation and text extraction (W2-D04b, W2-D04d, W2-D10)."""

from __future__ import annotations

from dataclasses import dataclass

from app.ai.anomalies import AnomalyCode, StageStatus

MAX_PDF_BYTES = 5_000_000  # 5 MB, decimal (W2-D10a)
MAX_PAGES = 10
MAX_TEXT_CHARS = 30_000
NO_TEXT_BELOW = 50  # fewer characters: PDF_NO_TEXT, failed
LOW_TEXT_BELOW = 200  # 50-199 characters: PDF_LOW_TEXT_QUALITY, uncertain
PDF_SIGNATURE = b"%PDF-"


class PdfRejected(ValueError):
    """The upload must be refused with HTTP 422; it is not a pipeline anomaly."""


@dataclass(frozen=True)
class ExtractionResult:
    """Outcome of one text-extraction attempt. Never persisted with its text."""

    status: StageStatus
    text: str
    page_count: int
    anomaly_code: AnomalyCode | None = None


def validate_pdf_bytes(data: bytes) -> None:
    """Reject by type/signature/size only. Page and text limits are not 422s."""

    if len(data) > MAX_PDF_BYTES:
        raise PdfRejected("PDF exceeds the 5,000,000 byte limit")
    if not data.startswith(PDF_SIGNATURE):
        raise PdfRejected("File is not a PDF")


def _failed(code: AnomalyCode, pages: int = 0) -> ExtractionResult:
    return ExtractionResult(StageStatus.FAILED, "", pages, code)


def extract_text(data: bytes) -> ExtractionResult:
    """Extract text from an accepted PDF; failures preserve the application."""

    import pymupdf  # imported lazily so the app starts without it

    try:
        document = pymupdf.open(stream=data, filetype="pdf")
    except Exception:  # noqa: BLE001 - any parser error means an unreadable file
        return _failed(AnomalyCode.PDF_CORRUPT)

    with document:
        if document.needs_pass or document.is_encrypted:
            return _failed(AnomalyCode.PDF_ENCRYPTED)

        total_pages = document.page_count
        truncated = total_pages > MAX_PAGES
        parts: list[str] = []
        try:
            for index in range(min(total_pages, MAX_PAGES)):
                parts.append(document[index].get_text("text"))
        except Exception:  # noqa: BLE001
            return _failed(AnomalyCode.PDF_CORRUPT, total_pages)

    text = "\n".join(part.strip() for part in parts if part.strip())
    text = "\n".join(line.rstrip() for line in text.splitlines())

    if len(text) < NO_TEXT_BELOW:
        return _failed(AnomalyCode.PDF_NO_TEXT, total_pages)

    if len(text) > MAX_TEXT_CHARS:
        text = text[:MAX_TEXT_CHARS]
        truncated = True

    if truncated:
        return ExtractionResult(
            StageStatus.UNCERTAIN, text, total_pages, AnomalyCode.PDF_TEXT_TRUNCATED
        )
    if len(text) < LOW_TEXT_BELOW:
        return ExtractionResult(
            StageStatus.UNCERTAIN, text, total_pages, AnomalyCode.PDF_LOW_TEXT_QUALITY
        )
    return ExtractionResult(StageStatus.COMPLETED, text, total_pages)
