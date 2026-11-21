"""Assessment pipeline: PDF bytes -> advisory assessment (W2-D06, W2-D07, W2-D09).

Pure orchestration of the existing building blocks. It stores nothing and calls no
hosted model unless the supplied provider does. Resume text exists only in memory
inside run_assessment_pipeline and never appears in the result or audit events.
"""

from __future__ import annotations

import re
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId

from app.ai.anomalies import AnomalyCode, StageName, StageStatus
from app.ai.audit import SERVICE_NAME
from app.ai.masking import mask_identifiers
from app.ai.pdf_extraction import extract_text, validate_pdf_bytes
from app.ai.processing import ProcessingAttempt, aggregate_status, last_attempts
from app.ai.provenance import validate_assessment_input
from app.ai.provider import AiProvider, ensure_provider_allowed
from app.ai.runner import SchemaMismatch, StageResult, run_stage
from app.ai.schemas import CandidateProfile, CriterionResult
from app.ai.scoring import RATING_BASIS, ScoreResult, score_criteria

Embedder = Callable[[CandidateProfile], list[float]]


class LeaseLost(Exception):
    """The caller's claim on this run ended; stop before any further stage."""

_TERMINAL_STATUSES = {
    StageStatus.COMPLETED.value,
    StageStatus.UNCERTAIN.value,
    StageStatus.FAILED.value,
}
_VERSION_FIELDS = ("model_version", "prompt_version", "schema_version")
# Same grammar as StoredAssessment's version fields in application_workflow.py.
_VERSION = re.compile(r"[A-Za-z0-9_.:-]{1,200}")


def _embedding_version(embedder: Embedder | None, explicit: str | None) -> str | None:
    """The model version of the embedding that will be produced, if it is known.

    An explicit argument wins; otherwise the embedder (or the object a bound method belongs
    to, such as GeminiProvider) may expose ``embedding_model_version``. Malformed values are
    refused up front so no stage runs under an unrecordable version.
    """

    version = explicit
    if version is None:
        version = getattr(embedder, "embedding_model_version", None)
    if version is None:
        version = getattr(getattr(embedder, "__self__", None), "embedding_model_version", None)
    if version is not None and (not isinstance(version, str) or _VERSION.fullmatch(version) is None):
        raise ValueError("embedding_model_version is malformed")
    return version if embedder is not None else None


@dataclass
class PipelineResult:
    application_id: str
    run_id: str
    processing_status: str
    profile: CandidateProfile | None = None
    criteria: list[CriterionResult] = field(default_factory=list)
    qualification_gaps: list[str] = field(default_factory=list)
    fit_rating: int | None = None
    anomaly_code: AnomalyCode | None = None
    uncertainty: str | None = None
    attempts: list[ProcessingAttempt] = field(default_factory=list)
    audit_events: list[dict[str, Any]] = field(default_factory=list)
    masked_counts: dict[str, int] = field(default_factory=dict)
    embedding: list[float] | None = None
    versions: dict[str, str] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def stages(self) -> list[dict[str, Any]]:
        """Last attempt per stage, shaped like AiStageSummary in the OpenAPI contract."""

        summary = []
        for stage in StageName:
            item = last_attempts(self.attempts).get(stage)
            if item is None:
                continue
            entry: dict[str, Any] = {
                "stage": stage.value,
                "status": item.status.value,
                "attempt": item.attempt,
            }
            if item.anomaly_code is not None:
                entry["anomaly_code"] = item.anomaly_code.value
            summary.append(entry)
        return summary

    def to_assessment(self) -> dict[str, Any]:
        """Assessment document matching components.schemas.Assessment."""

        doc: dict[str, Any] = {
            "application_id": self.application_id,
            "run_id": self.run_id,
            "processing_status": self.processing_status,
            "advisory_only": True,
            "stages": self.stages(),
            "service_name": SERVICE_NAME,
            "created_at": self.created_at.isoformat(),
        }
        if self.profile is not None:
            doc["profile"] = self.profile.model_dump(mode="json", exclude_none=True)
        if self.criteria:
            doc["criteria"] = [c.model_dump(mode="json", exclude_none=True) for c in self.criteria]
            doc["qualification_gaps"] = self.qualification_gaps
            doc["rating_basis"] = RATING_BASIS
        if self.fit_rating is not None:
            doc["fit_rating"] = self.fit_rating
        if self.uncertainty:
            doc["uncertainty"] = self.uncertainty
        if self.anomaly_code is not None:
            doc["anomaly_code"] = self.anomaly_code.value
        doc.update({key: value for key, value in self.versions.items() if value})
        return doc

    def to_persistence(
        self,
        *,
        assessment_id: ObjectId | None = None,
        attempt: int | None = None,
        input: dict[str, str] | None = None,  # noqa: A002 - the field's contract name
    ) -> dict[str, Any]:
        """Immutable ai_assessments document for one finished attempt.

        Option C of DEL-03-02-D01: every attempt stores its own document, and only the
        fenced application update publishes its `_id`; this method does not decide
        visibility. The shape is what `StoredAssessment` (application_workflow.py)
        reads. Only minimized structured fields are kept: no resume text, prompt,
        provider response, audit events, masked counts or embedding.

        ``input`` (``{object_version, job_criteria_version}``, see ``app.ai.provenance``) records what the
        result was produced from; it is stored as given once validated, and omitted when not supplied.

        Raises ValueError for an unfinished status, a malformed application id, an
        invalid attempt number, a malformed input, or a missing or malformed model/prompt/schema
        version (the reader would reject such a document).
        """

        if self.processing_status not in _TERMINAL_STATUSES:
            raise ValueError("Only a finished assessment can be persisted")
        if attempt is not None and (type(attempt) is not int or attempt < 1):
            raise ValueError("attempt must be a positive integer")
        try:
            application_id = ObjectId(self.application_id)
        except (InvalidId, TypeError):
            raise ValueError("application_id must be an ObjectId") from None
        for name in _VERSION_FIELDS:
            value = self.versions.get(name)
            if not isinstance(value, str) or _VERSION.fullmatch(value) is None:
                raise ValueError(f"{name} is missing or malformed")
        doc = self.to_assessment()
        doc["_id"] = assessment_id if assessment_id is not None else ObjectId()
        doc["application_id"] = application_id
        doc["created_at"] = self.created_at
        if attempt is not None:
            doc["attempt"] = attempt
        if input is not None:
            doc["input"] = dict(validate_assessment_input(input))
        return doc


def _as_profile(value: Any) -> CandidateProfile:
    return value if isinstance(value, CandidateProfile) else CandidateProfile.model_validate(value)


def _as_criteria(values: Any) -> list[CriterionResult]:
    return [v if isinstance(v, CriterionResult) else CriterionResult.model_validate(v) for v in values]


def reconcile_criteria(
    criteria: list[CriterionResult],
    required: list[str],
    preferred: list[str],
    profile: CandidateProfile,
) -> None:
    """Reject provider output that does not answer exactly the requested criteria.

    The returned (criterion text, type) multiset must equal the requested one, so a
    missing, duplicated, invented or retyped criterion cannot reach scoring. Every
    evidence reference must also point at an item that exists in the profile.
    Failures raise SchemaMismatch (bounded retry, then SCHEMA_MISMATCH); the
    message never carries provider content.
    """

    expected = Counter((text, "required") for text in required)
    expected.update(Counter((text, "preferred") for text in preferred))
    returned = Counter((c.criterion, c.type.value) for c in criteria)
    if returned != expected:
        raise SchemaMismatch("criteria do not match the requested set")
    for criterion in criteria:
        for reference in criterion.evidence_refs:
            group, index = reference[:-1].split("[")
            if int(index) >= len(getattr(profile, group)):
                raise SchemaMismatch("evidence reference outside the profile")


def _embedding_failure(_: Exception) -> AnomalyCode:
    return AnomalyCode.EMBEDDING_FAILED


def run_assessment_pipeline(
    *,
    application_id: str,
    run_id: str,
    pdf_bytes: bytes,
    required: list[str],
    preferred: list[str],
    provider: AiProvider,
    embedder: Embedder | None = None,
    embedding_model_version: str | None = None,
    real_data: bool = False,
    input_reference: str | None = None,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    heartbeat: Callable[[], bool] | None = None,
) -> PipelineResult:
    """Run extraction, profile, assessment and (optionally) embedding.

    Raises RealDataNotAllowed before any work when real data would reach a provider
    that is not approved for it, and PdfRejected for a file the upload must refuse.
    Every other problem becomes a stage attempt with an anomaly code.

    `heartbeat` is called before every stage; a worker uses it to renew its lease. When
    it returns False the run stops with LeaseLost and nothing further is attempted.
    """

    def beat() -> None:
        if heartbeat is not None and not heartbeat():
            raise LeaseLost()

    ensure_provider_allowed(provider, real_data=real_data)
    embedding_version = _embedding_version(embedder, embedding_model_version)
    validate_pdf_bytes(pdf_bytes)

    versions = {
        "model_version": provider.model_version,
        "prompt_version": provider.prompt_version,
        "schema_version": provider.schema_version,
    }
    result = PipelineResult(
        application_id=application_id,
        run_id=run_id,
        processing_status=StageStatus.PENDING.value,
        versions=dict(versions),
        created_at=clock(),
    )
    common = {
        "application_id": application_id,
        "run_id": run_id,
        "input_reference": input_reference,
        "sleep": sleep,
        "clock": clock,
    }

    def finish() -> PipelineResult:
        result.processing_status = aggregate_status(result.attempts)
        return result

    # 1. Text extraction. The text stays in this local variable only.
    def extract() -> StageResult:
        extraction = extract_text(pdf_bytes)
        return StageResult(extraction.status, extraction.text, extraction.anomaly_code)

    beat()
    outcome = run_stage(
        stage=StageName.TEXT_EXTRACTION,
        call=extract,
        ok_action="ai.text_extraction.completed",
        fail_action="ai.text_extraction.failed",
        **common,
    )
    result.attempts += outcome.attempts
    result.audit_events += outcome.audit_events
    if outcome.final.status is StageStatus.FAILED:
        result.anomaly_code = outcome.final.anomaly_code
        return finish()
    extraction_anomaly = outcome.final.anomaly_code
    masking = mask_identifiers(outcome.value)
    result.masked_counts = masking.counts
    del outcome  # drop the only reference to the unmasked resume text

    # 2. Structured profile from masked text.
    beat()
    outcome = run_stage(
        stage=StageName.PROFILE_EXTRACTION,
        call=lambda: StageResult(
            StageStatus.COMPLETED, _as_profile(provider.extract_profile(masking.text))
        ),
        ok_action="ai.profile.generated",
        fail_action="ai.profile.failed",
        versions=versions,
        masked_counts=masking.counts,
        **common,
    )
    result.attempts += outcome.attempts
    result.audit_events += outcome.audit_events
    if outcome.final.status is StageStatus.FAILED:
        result.anomaly_code = outcome.final.anomaly_code
        return finish()
    result.profile = outcome.value

    # 3. Criterion-by-criterion assessment and code-computed rating.
    def assess() -> StageResult:
        if not required and not preferred:
            # Nothing to assess: say so instead of reporting a clean, empty result.
            return StageResult(
                StageStatus.UNCERTAIN,
                ([], ScoreResult(None, [], True, AnomalyCode.LOW_CONFIDENCE)),
                AnomalyCode.LOW_CONFIDENCE,
            )
        criteria = _as_criteria(provider.assess(result.profile, required, preferred))
        reconcile_criteria(criteria, required, preferred, result.profile)
        score = score_criteria(criteria)
        status = StageStatus.UNCERTAIN if score.uncertain else StageStatus.COMPLETED
        return StageResult(status, (criteria, score), score.anomaly_code)

    beat()
    outcome = run_stage(
        stage=StageName.ASSESSMENT,
        call=assess,
        ok_action="ai.assessment.generated",
        fail_action="ai.assessment.failed",
        versions=versions,
        **common,
    )
    result.attempts += outcome.attempts
    result.audit_events += outcome.audit_events
    if outcome.final.status is StageStatus.FAILED:
        result.anomaly_code = outcome.final.anomaly_code
        return finish()
    criteria, score = outcome.value
    result.criteria = criteria
    result.qualification_gaps = score.qualification_gaps
    result.fit_rating = score.fit_rating
    result.anomaly_code = score.anomaly_code or extraction_anomaly
    if score.uncertain and not criteria:
        result.uncertainty = "The requisition has no qualification criteria to assess."
    elif score.uncertain:
        scope = [c for c in criteria if c.type.value == "required"] or criteria
        unknown = sum(1 for c in scope if c.result.value == "unknown")
        result.uncertainty = (
            f"{unknown} of {len(scope)} evaluated criteria could not be assessed from the resume."
        )

    # 4. Embedding is optional and never fails the assessment.
    if embedder is not None:
        beat()
        outcome = run_stage(
            stage=StageName.EMBEDDING,
            call=lambda: StageResult(StageStatus.COMPLETED, embedder(result.profile)),
            ok_action="ai.embedding.generated",
            fail_action="ai.embedding.failed",
            versions={**versions, "embedding_model_version": embedding_version}
            if embedding_version
            else versions,
            classify=_embedding_failure,
            **common,
        )
        result.attempts += outcome.attempts
        result.audit_events += outcome.audit_events
        if outcome.final.status is not StageStatus.FAILED:
            result.embedding = outcome.value
            if embedding_version:
                # Recorded only when an embedding was actually produced with this model.
                result.versions["embedding_model_version"] = embedding_version
    return finish()
