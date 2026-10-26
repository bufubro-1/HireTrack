import pytest
from app.ai.anomalies import AnomalyCode, StageStatus

from app.ai.pdf_extraction import (
    MAX_PDF_BYTES,
    PdfRejected,
    validate_pdf_bytes,
)


def test_empty_file_is_rejected():
    """Boş dosya PDF olarak kabul edilmemeli."""
    with pytest.raises(PdfRejected):
        validate_pdf_bytes(b"")


def test_incomplete_pdf_signature_is_rejected():
    """Eksik PDF imzası reddedilmeli."""
    with pytest.raises(PdfRejected):
        validate_pdf_bytes(b"%PDF")


def test_exact_pdf_size_limit_is_accepted():
    """Tam 5 MB boyutundaki PDF imzalı veri kabul edilmeli."""
    data = b"%PDF-" + b"0" * (MAX_PDF_BYTES - 5)

    validate_pdf_bytes(data)


def test_one_byte_over_pdf_limit_is_rejected():
    """5 MB sınırını 1 byte aşan dosya reddedilmeli."""
    data = b"%PDF-" + b"0" * (MAX_PDF_BYTES - 4)

    with pytest.raises(PdfRejected):
        validate_pdf_bytes(data)



        from app.ai.anomalies import AnomalyCode, StageStatus
from app.ai.pdf_extraction import extract_text, NO_TEXT_BELOW, LOW_TEXT_BELOW
from tests.ai.synthetic_pdf import make_pdf


@pytest.mark.parametrize(
    "length, expected_status, expected_anomaly",
    [
        (49, StageStatus.FAILED, AnomalyCode.PDF_NO_TEXT),
        (50, StageStatus.UNCERTAIN, AnomalyCode.PDF_LOW_TEXT_QUALITY),
        (199, StageStatus.UNCERTAIN, AnomalyCode.PDF_LOW_TEXT_QUALITY),
        (200, StageStatus.COMPLETED, None),
    ],
)
def test_pdf_text_length_boundaries(length, expected_status, expected_anomaly):
    """PDF metin uzunluğunun kritik sınırlarını doğrular."""
    text = "A" * length
    result = extract_text(make_pdf([text]))

    assert result.status is expected_status
    assert result.anomaly_code is expected_anomaly