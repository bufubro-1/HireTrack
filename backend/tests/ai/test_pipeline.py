from pathlib import Path

import re

import pytest
import yaml
from jsonschema import Draft202012Validator

from app.ai.anomalies import AnomalyCode, StageName, StageStatus
from app.ai.pdf_extraction import PdfRejected
from app.ai.pipeline import run_assessment_pipeline
from app.ai.provider import MockProvider, RealDataNotAllowed
from app.ai.runner import ProviderError, ProviderTimeout
from app.ai.schemas import CandidateProfile
from tests.ai.synthetic_pdf import LONG_EN, make_blank_pdf, make_pdf

SPEC = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "api" / "openapi.yaml").read_text(encoding="utf-8")
)
REQUIRED = ["Python experience", "Kubernetes experience"]
PREFERRED = ["FastAPI knowledge"]


def profile(skills):
    return CandidateProfile(skills=skills, experience=[], education=[], total_experience_years=3)


APPLICATION_ID = "6720a0e2c9e77b0012ab3411"  # 24 hex digits, as the contract requires


def run(pdf=None, provider=None, **kwargs):
    sleeps = []
    result = run_assessment_pipeline(
        application_id=APPLICATION_ID,
        run_id="run-1",
        pdf_bytes=pdf if pdf is not None else make_pdf([LONG_EN]),
        required=kwargs.pop("required", REQUIRED),
        preferred=kwargs.pop("preferred", PREFERRED),
        provider=provider or MockProvider(profile(["python", "fastapi"])),
        sleep=sleeps.append,
        **kwargs,
    )
    return result, sleeps


class FlakyProvider(MockProvider):
    """Fails the profile call with the given errors, then behaves like the mock."""

    def __init__(self, errors, **kwargs):
        super().__init__(**kwargs)
        self.errors = list(errors)
        self.calls = 0

    def extract_profile(self, masked_text):
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        return super().extract_profile(masked_text)


def test_happy_path_scores_and_summarises_stages():
    result, sleeps = run()
    assert result.processing_status == "completed" and sleeps == []
    assert [c.result.value for c in result.criteria] == ["met", "not_met", "met"]
    # required avg 0.5, preferred avg 1.0 -> 100 * (0.7*0.5 + 0.3*1.0) = 65
    assert result.fit_rating == 65
    assert result.qualification_gaps == ["Kubernetes experience"]
    assert [s["stage"] for s in result.stages()] == [
        "text_extraction",
        "profile_extraction",
        "assessment",
    ]
    assert [e["action"] for e in result.audit_events] == [
        "ai.text_extraction.completed",
        "ai.profile.generated",
        "ai.assessment.generated",
    ]
    assert result.audit_events[1]["model_version"] == "mock-1"


def _schema_errors(document):
    schema = {"$ref": "#/components/schemas/Assessment", "components": SPEC["components"]}
    return list(Draft202012Validator(schema).iter_errors(document))


def test_assessment_document_matches_openapi_schema():
    result, _ = run()
    assert _schema_errors(result.to_assessment()) == []


def test_openapi_patterns_accept_valid_values():
    patterns = {
        "evidence_ref": (SPEC["components"]["schemas"]["CriterionResult"]["properties"]
                         ["evidence_refs"]["items"]["pattern"], "skills[0]"),
        "filename": (SPEC["components"]["schemas"]["ResumeUploadInitiation"]["properties"]
                     ["filename"]["pattern"], "cv.pdf"),
    }
    for pattern, value in patterns.values():
        assert re.search(pattern, value)


def test_provider_receives_masked_text_and_audit_has_only_counts():
    text = LONG_EN + " Contact: ayse@example.com +90 532 000 00 00"
    provider = MockProvider(profile(["python"]))
    result, _ = run(pdf=make_pdf([text]), provider=provider)
    sent = provider.received_texts[0]
    assert "@" not in sent and "532" not in sent
    assert result.masked_counts == {"email": 1, "phone": 1}
    assert result.audit_events[1]["masked_counts"] == {"email": 1, "phone": 1}
    dump = repr(result) + repr(result.to_assessment())
    assert "ayse@example.com" not in dump and "FastAPI, MongoDB" not in dump


def test_scanned_pdf_fails_without_calling_the_provider():
    provider = MockProvider()
    result, sleeps = run(pdf=make_blank_pdf(), provider=provider)
    assert result.processing_status == "failed"
    assert result.anomaly_code is AnomalyCode.PDF_NO_TEXT
    assert provider.received_texts == [] and sleeps == []
    assert len(result.attempts) == 1  # deterministic failure: no retry


def test_truncated_pdf_is_uncertain_but_still_assessed():
    result, _ = run(pdf=make_pdf([LONG_EN] * 12))
    assert result.processing_status == "uncertain"
    assert result.anomaly_code is AnomalyCode.PDF_TEXT_TRUNCATED
    assert result.fit_rating is not None


def test_transient_provider_errors_retry_then_succeed():
    provider = FlakyProvider([ProviderTimeout(), ProviderError()], profile=profile(["python"]))
    result, sleeps = run(provider=provider)
    assert provider.calls == 3 and sleeps == [2, 8]
    assert result.processing_status == "completed"
    last = [s for s in result.stages() if s["stage"] == "profile_extraction"][0]
    assert last["attempt"] == 3 and last["status"] == "completed"


def test_persistent_provider_failure_stops_the_run_safely():
    secret = "candidate@example.test resume text"
    provider = FlakyProvider([ProviderError(secret)] * 5)
    result, sleeps = run(provider=provider)
    assert provider.calls == 3 and sleeps == [2, 8]
    assert result.processing_status == "failed"
    assert result.anomaly_code is AnomalyCode.PROVIDER_ERROR
    assert result.profile is None and result.criteria == []
    assert "candidate@example.test" not in repr(result)
    assert [s["stage"] for s in result.stages()] == ["text_extraction", "profile_extraction"]


def test_invalid_profile_from_provider_is_schema_mismatch_with_one_retry():
    class BadProvider(MockProvider):
        calls = 0

        def extract_profile(self, masked_text):
            BadProvider.calls += 1
            return {"skills": "not-a-list"}

    result, sleeps = run(provider=BadProvider())
    assert BadProvider.calls == 2 and sleeps == []
    assert result.anomaly_code is AnomalyCode.SCHEMA_MISMATCH
    assert result.processing_status == "failed"


def test_resume_with_no_matching_evidence_is_uncertain_with_low_confidence():
    result, _ = run(provider=MockProvider(profile([])))
    assert result.processing_status == "uncertain"
    assert result.anomaly_code is AnomalyCode.LOW_CONFIDENCE
    assert result.fit_rating is None
    assert "could not be assessed" in result.uncertainty


def test_embedding_failure_does_not_fail_the_assessment():
    calls = []

    def broken_embedder(_profile):
        calls.append(1)
        raise RuntimeError("synthetic embedding failure")

    result, sleeps = run(embedder=broken_embedder)
    assert result.processing_status == "completed"
    assert result.embedding is None and len(calls) == 3
    assert sleeps == [2, 8]
    embedding = [s for s in result.stages() if s["stage"] == "embedding"][0]
    assert embedding["status"] == "failed"
    assert embedding["anomaly_code"] == "EMBEDDING_FAILED"
    assert result.audit_events[-1]["action"] == "ai.embedding.failed"


def test_embedding_success_returns_vector():
    result, _ = run(embedder=lambda p: [0.1, 0.2, 0.3])
    assert result.embedding == [0.1, 0.2, 0.3]
    assert result.audit_events[-1]["action"] == "ai.embedding.generated"


def test_real_data_is_refused_before_any_work():
    provider = MockProvider()
    with pytest.raises(RealDataNotAllowed):
        run(provider=provider, real_data=True)
    assert provider.received_texts == []


def test_file_that_must_be_refused_raises_instead_of_becoming_an_anomaly():
    with pytest.raises(PdfRejected):
        run(pdf=b"not a pdf at all")


def test_stage_statuses_use_known_vocabulary():
    result, _ = run()
    for item in result.attempts:
        assert item.stage in set(StageName)
        assert item.status in set(StageStatus)


# --- provider output must answer exactly the requested criteria (PR #66 review) ---

from app.ai.schemas import CriterionOutcome, CriterionResult, CriterionType  # noqa: E402


def criterion(text, kind="required", result="met", refs=()):
    return CriterionResult(
        criterion=text,
        type=CriterionType(kind),
        result=CriterionOutcome(result),
        evidence_refs=list(refs),
    )


class ScriptedProvider(MockProvider):
    """assess() returns the scripted answers in order; the last one repeats."""

    def __init__(self, answers, **kwargs):
        super().__init__(**kwargs)
        self.answers = list(answers)
        self.assess_calls = 0

    def assess(self, profile, required, preferred):
        self.assess_calls += 1
        index = min(self.assess_calls - 1, len(self.answers) - 1)
        return self.answers[index]


GOOD = [
    criterion("Python experience", "required", "met", ["skills[0]"]),
    criterion("Kubernetes experience", "required", "not_met"),
    criterion("FastAPI knowledge", "preferred", "met", ["skills[0]"]),
]


def run_scripted(answers, **kwargs):
    provider = ScriptedProvider(answers, profile=profile(["python"]))
    result, sleeps = run(provider=provider, **kwargs)
    return result, provider, sleeps


def assert_rejected_after_one_retry(result, provider):
    assert provider.assess_calls == 2  # one SCHEMA_MISMATCH retry, then terminal
    assert result.processing_status == "failed"
    assert result.anomaly_code is AnomalyCode.SCHEMA_MISMATCH
    assert result.fit_rating is None and result.criteria == []
    assert result.qualification_gaps == []
    last = [s for s in result.stages() if s["stage"] == "assessment"][0]
    assert last["status"] == "failed" and last["attempt"] == 2
    assert result.audit_events[-1]["action"] == "ai.assessment.failed"
    assert result.audit_events[-1]["anomaly_code"] == "SCHEMA_MISMATCH"


def test_complete_valid_answer_is_accepted():
    result, provider, _ = run_scripted([GOOD])
    assert provider.assess_calls == 1
    assert result.processing_status == "completed"


def test_omitted_criterion_is_rejected_instead_of_scoring_100():
    # Only the met Python criterion: previously completed / 100 / no gaps.
    result, provider, _ = run_scripted([[GOOD[0]]])
    assert_rejected_after_one_retry(result, provider)


def test_empty_criteria_list_is_rejected():
    result, provider, _ = run_scripted([[]])
    assert_rejected_after_one_retry(result, provider)


def test_duplicate_criterion_is_rejected():
    result, provider, _ = run_scripted([GOOD + [GOOD[0]]])
    assert_rejected_after_one_retry(result, provider)


def test_invented_extra_criterion_is_rejected():
    extra = criterion("Quantum computing", "required", "met")
    result, provider, _ = run_scripted([GOOD + [extra]])
    assert_rejected_after_one_retry(result, provider)


def test_replaced_criterion_text_is_rejected():
    altered = [criterion("Python experience (rewritten)", "required", "met", ["skills[0]"])] + GOOD[1:]
    result, provider, _ = run_scripted([altered])
    assert_rejected_after_one_retry(result, provider)


def test_retyped_criterion_is_rejected():
    retyped = [criterion("Kubernetes experience", "preferred", "not_met")]
    result, provider, _ = run_scripted([[GOOD[0], retyped[0], GOOD[2]]])
    assert_rejected_after_one_retry(result, provider)


@pytest.mark.parametrize("reference", ["skills[999]", "skills[1]", "experience[0]", "education[0]"])
def test_out_of_bounds_evidence_reference_is_rejected(reference):
    bad = [criterion("Python experience", "required", "met", [reference])] + GOOD[1:]
    result, provider, _ = run_scripted([bad])
    assert_rejected_after_one_retry(result, provider)


def test_invalid_answer_then_valid_answer_succeeds_on_the_retry():
    result, provider, sleeps = run_scripted([[GOOD[0]], GOOD])
    assert provider.assess_calls == 2 and sleeps == []
    assert result.processing_status == "completed"
    last = [s for s in result.stages() if s["stage"] == "assessment"][0]
    assert last["attempt"] == 2 and last["status"] == "completed"
    assert [e["action"] for e in result.audit_events][-2:] == [
        "ai.assessment.failed",
        "ai.assessment.generated",
    ]


def test_rejection_message_does_not_leak_provider_content():
    invented = criterion("secret@example.test private resume text", "required", "met")
    result, _, _ = run_scripted([GOOD + [invented]])
    dump = repr(result) + repr(result.to_assessment())
    assert "secret@example.test" not in dump and "private resume text" not in dump


def test_requisition_without_criteria_is_uncertain_not_a_clean_result():
    provider = ScriptedProvider([[]], profile=profile(["python"]))
    result, _ = run(provider=provider, required=[], preferred=[])
    assert provider.assess_calls == 0  # nothing to ask the provider
    assert result.processing_status == "uncertain"
    assert result.anomaly_code is AnomalyCode.LOW_CONFIDENCE
    assert result.fit_rating is None and result.criteria == []
    assert result.uncertainty == "The requisition has no qualification criteria to assess."


# --- evidence reference format boundary (DEL-03-01 / #97; mirrors the OpenAPI regression in PR #83) ---
# Syntax and existence are separate checks: the schema pattern decides whether a reference is
# well formed, reconcile_criteria decides whether the item exists in the profile.

VALID_REFERENCES = ["skills[0]", "skills[10]", "experience[0]", "education[0]", "skills[00]"]
INVALID_REFERENCES = [
    "skills[0]\n",
    "skills[0]\r\n",
    "skills[0]\r",
    "\nskills[0]",
    " skills[0]",
    "skills[0] ",
    "skills[-1]",
    "skills[]",
    "skills[a]",
    "skills[0",
    "skills 0",
    "SKILLS[0]",
    "projects[0]",
    "skills[0][1]",
    "skills[0];",
    "",
]


def _criterion_document(reference):
    return {
        "criterion": "Python experience",
        "type": "required",
        "result": "met",
        "evidence_refs": [reference],
    }


@pytest.mark.parametrize("reference", VALID_REFERENCES)
def test_schema_accepts_well_formed_evidence_references(reference):
    assert CriterionResult.model_validate(_criterion_document(reference)).evidence_refs == [reference]


@pytest.mark.parametrize("reference", INVALID_REFERENCES)
def test_schema_rejects_malformed_evidence_references(reference):
    with pytest.raises(ValueError):
        CriterionResult.model_validate(_criterion_document(reference))


@pytest.mark.parametrize("reference", INVALID_REFERENCES)
def test_pipeline_rejects_malformed_reference_from_provider_even_when_the_item_exists(reference):
    # skills[0] exists in the profile; a variant that is not exactly that reference must not
    # be accepted as evidence just because it resembles an existing item.
    bad = [_criterion_document(reference), *GOOD[1:]]
    result, provider, _ = run_scripted([bad])
    assert_rejected_after_one_retry(result, provider)


def test_well_formed_reference_to_an_existing_item_is_accepted():
    result, provider, _ = run_scripted([GOOD])
    assert provider.assess_calls == 1
    assert result.criteria[0].evidence_refs == ["skills[0]"]


# --- embedding model version (PR #125 review) ---------------------------------


class Embedding:
    """An embedder owner that carries its model version, like GeminiProvider."""

    embedding_model_version = "owner-embedding-1"

    def embed(self, profile_):
        return [0.5]


def test_an_explicit_embedding_model_version_is_recorded_everywhere():
    result, _ = run(embedder=lambda p: [0.1], embedding_model_version="explicit-1")
    assert result.versions["embedding_model_version"] == "explicit-1"
    assert result.to_assessment()["embedding_model_version"] == "explicit-1"
    event = [e for e in result.audit_events if e["action"] == "ai.embedding.generated"][0]
    assert event["embedding_model_version"] == "explicit-1"
    assert _schema_errors(result.to_assessment()) == []  # the contract allows the field


def test_the_version_is_taken_from_the_owner_of_a_bound_embedder():
    result, _ = run(embedder=Embedding().embed)
    assert result.versions["embedding_model_version"] == "owner-embedding-1"


def test_the_version_is_taken_from_an_attribute_of_the_embedder():
    def embedder(p):
        return [0.1]

    embedder.embedding_model_version = "attribute-1"
    assert run(embedder=embedder)[0].versions["embedding_model_version"] == "attribute-1"


def test_an_explicit_version_wins_over_the_owner():
    result, _ = run(embedder=Embedding().embed, embedding_model_version="explicit-1")
    assert result.versions["embedding_model_version"] == "explicit-1"


def test_an_embedder_without_a_version_keeps_the_previous_behaviour():
    result, _ = run(embedder=lambda p: [0.1])
    assert "embedding_model_version" not in result.versions
    assert "embedding_model_version" not in result.to_assessment()


@pytest.mark.parametrize("version", ["has space", "x" * 201, "", "semi;colon", "id\n"])
def test_a_malformed_embedding_version_is_refused_before_any_work(version):
    provider = FlakyProvider([], profile=profile(["python"]))
    with pytest.raises(ValueError):
        run(provider=provider, embedder=lambda p: [0.1], embedding_model_version=version)
    assert provider.calls == 0
