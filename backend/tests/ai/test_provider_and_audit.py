import pytest

from app.ai.anomalies import AnomalyCode
from app.ai.audit import build_ai_audit_event
from app.ai.masking import mask_identifiers
from app.ai.pdf_extraction import extract_text
from app.ai.provider import MockProvider, RealDataNotAllowed, ensure_provider_allowed
from tests.ai.synthetic_pdf import LONG_EN, make_pdf


def test_mock_provider_is_blocked_for_real_data_but_allowed_for_synthetic():
    ensure_provider_allowed(MockProvider(), real_data=False)
    with pytest.raises(RealDataNotAllowed):
        ensure_provider_allowed(MockProvider(), real_data=True)


def test_masked_text_reaches_provider_without_identifiers():
    text = LONG_EN + " Contact: ayse@example.com +90 532 000 00 00"
    extracted = extract_text(make_pdf([text]))
    masked = mask_identifiers(extracted.text)
    provider = MockProvider()
    provider.extract_profile(masked.text)
    sent = provider.received_texts[0]
    assert "@" not in sent
    assert "532" not in sent
    assert masked.counts == {"email": 1, "phone": 1}


def test_audit_event_has_service_name_versions_counts_and_no_content():
    event = build_ai_audit_event(
        action="ai.text_extraction.failed",
        entity_id="app-1",
        model_version="mock-1",
        input_reference="resume_metadata/abc",
        anomaly_code=AnomalyCode.PDF_NO_TEXT,
        masked_counts={"email": 1},
    )
    assert event["service_name"] == "ai-pipeline"
    assert event["actor_type"] == "service"
    assert event["anomaly_code"] == "PDF_NO_TEXT"
    assert event["masked_counts"] == {"email": 1}
    assert "text" not in event and "prompt" not in event and "response" not in event


def test_audit_builder_rejects_human_view_event_and_bad_mask_keys():
    with pytest.raises(ValueError):
        build_ai_audit_event(action="ai.assessment.viewed", entity_id="a")
    with pytest.raises(ValueError):
        build_ai_audit_event(
            action="ai.profile.generated", entity_id="a", masked_counts={"name": 1}
        )


@pytest.mark.parametrize(
    "sensitive_text",
    ["candidate@example.test", "Synthetic resume: private experience", "provider response: secret"],
)
def test_audit_builder_rejects_free_text_without_echoing_it(sensitive_text):
    with pytest.raises(ValueError) as exc:
        build_ai_audit_event(
            action="ai.profile.failed",
            entity_id="synthetic-application",
            anomaly_code=AnomalyCode.PROVIDER_ERROR,
            anomaly=sensitive_text,
        )
    assert sensitive_text not in str(exc.value)


def test_audit_builder_rejects_untrusted_action_and_count_key_without_echoing():
    marker = "sensitive@example.test"
    for values in ({"action": f"ai.{marker}"}, {"action": "ai.profile.failed", "masked_counts": {marker: 1}}):
        with pytest.raises(ValueError) as exc:
            build_ai_audit_event(entity_id="synthetic-application", **values)
        assert marker not in str(exc.value)


@pytest.mark.parametrize("bad_count", [-1, True, 1.5, "1"])
def test_audit_builder_rejects_invalid_mask_counts(bad_count):
    with pytest.raises(ValueError):
        build_ai_audit_event(action="ai.profile.failed", entity_id="synthetic-application", masked_counts={"email": bad_count})


@pytest.mark.parametrize(
    "field",
    ["entity_id", "input_reference", "output_reference", "model_version",
     "prompt_version", "schema_version", "embedding_model_version"],
)
@pytest.mark.parametrize(
    "bad_value",
    ["candidate@example.test", "free text with spaces", "Ayşe Yılmaz resume text", "a" * 600],
)
def test_audit_builder_rejects_free_text_in_remaining_string_fields(field, bad_value):
    values = {"action": "ai.profile.failed", "entity_id": "synthetic-application"}
    values[field] = bad_value
    with pytest.raises(ValueError) as exc:
        build_ai_audit_event(**values)
    assert bad_value not in str(exc.value)


def test_audit_builder_accepts_token_like_references_and_versions():
    event = build_ai_audit_event(
        action="ai.assessment.generated",
        entity_id="6720a0e2c9e77b0012ab3411",
        input_reference="ai_processing/6720a1b8c9e77b0012ab3420#profile",
        output_reference="ai_assessments/6720a1f2c9e77b0012ab3433",
        model_version="gemini-2.5-flash-lite",
        prompt_version="prompt-v1",
        schema_version="schema-1",
    )
    assert event["model_version"] == "gemini-2.5-flash-lite"
