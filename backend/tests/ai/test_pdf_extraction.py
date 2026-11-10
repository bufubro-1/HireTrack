import pytest

from app.ai.anomalies import AnomalyCode, StageStatus
from app.ai.pdf_extraction import (
    MAX_PAGES,
    MAX_PDF_BYTES,
    PdfRejected,
    extract_text,
    validate_pdf_bytes,
)
from tests.ai.synthetic_pdf import LONG_EN, LONG_TR, make_blank_pdf, make_pdf


def test_valid_english_pdf_completes():
    result = extract_text(make_pdf([LONG_EN]))
    assert result.status is StageStatus.COMPLETED
    assert result.anomaly_code is None
    assert "FastAPI" in result.text


def test_valid_turkish_pdf_keeps_turkish_characters():
    result = extract_text(make_pdf([LONG_TR]))
    assert result.status is StageStatus.COMPLETED
    assert "Mühendisliği" in result.text


def test_non_pdf_bytes_are_rejected_with_422_semantics():
    with pytest.raises(PdfRejected):
        validate_pdf_bytes(b"MZ not a pdf at all")


def test_oversized_file_is_rejected_even_with_pdf_signature():
    with pytest.raises(PdfRejected):
        validate_pdf_bytes(b"%PDF-" + b"0" * MAX_PDF_BYTES)


def test_exactly_five_million_bytes_is_accepted():
    validate_pdf_bytes(b"%PDF-" + b"0" * (MAX_PDF_BYTES - 5))


def test_pdf_signature_passes_validation():
    validate_pdf_bytes(make_pdf([LONG_EN]))


def test_corrupt_pdf_fails_with_pdf_corrupt():
    result = extract_text(b"%PDF-1.7\nthis is not a real pdf body")
    assert result.status is StageStatus.FAILED
    assert result.anomaly_code is AnomalyCode.PDF_CORRUPT


def test_encrypted_pdf_fails_with_pdf_encrypted():
    result = extract_text(make_pdf([LONG_EN], password="synthetic-secret"))
    assert result.status is StageStatus.FAILED
    assert result.anomaly_code is AnomalyCode.PDF_ENCRYPTED


def test_scanned_style_pdf_without_text_fails_with_no_text():
    result = extract_text(make_blank_pdf())
    assert result.status is StageStatus.FAILED
    assert result.anomaly_code is AnomalyCode.PDF_NO_TEXT


def test_short_text_is_uncertain_low_quality():
    result = extract_text(make_pdf(["Python developer. " * 6]))  # ~108 chars
    assert result.status is StageStatus.UNCERTAIN
    assert result.anomaly_code is AnomalyCode.PDF_LOW_TEXT_QUALITY


def test_more_than_ten_pages_is_truncated_not_rejected():
    result = extract_text(make_pdf([LONG_EN] * (MAX_PAGES + 2)))
    assert result.status is StageStatus.UNCERTAIN
    assert result.anomaly_code is AnomalyCode.PDF_TEXT_TRUNCATED
    assert result.page_count == MAX_PAGES + 2


def test_text_over_limit_is_cut_to_30000_characters():
    pages = [LONG_EN * 6] * MAX_PAGES  # exceeds 30,000 characters in total
    result = extract_text(make_pdf(pages))
    assert result.anomaly_code is AnomalyCode.PDF_TEXT_TRUNCATED
    assert len(result.text) <= 30_000
