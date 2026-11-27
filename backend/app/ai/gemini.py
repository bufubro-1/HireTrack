"""Gemini adapter skeleton behind the AiProvider boundary (DEL-03-03, #99).

What this is: the request building, the answer validation and the failure mapping, written
against a small Transport interface. What it is not: a verified integration. No network
code is here; the concrete transport (API-key header, base host, error bodies) is added
with the live verification, which also has to confirm the model IDs, the free-quota access
and Turkish/English adequacy on synthetic resumes (W6-D01). Both model IDs are required
arguments on purpose: no unverified ID is baked in.

The REST paths and the request and response field names used below follow the public
Gemini API reference pages read on 13 November 2026. Candidate data may reach the provider
only on the free quota for synthetic data (W2-D08), so ``allows_real_data`` is False and the
pipeline refuses real data before any call.

The adapter never stores or logs a prompt or an answer, and every failure is raised as a
bare exception without the provider's message, so nothing from the provider reaches the
stage record, the audit events or a log. Answers are not trusted: JSON is parsed and
validated against the project's own schemas.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Protocol

from pydantic import ValidationError

from app.ai.embeddings import MATCHING_DIMENSIONS, MATCHING_MODEL, normalized_embedding
from app.ai.gemini_prompts import (
    ASSESSMENT_SYSTEM_INSTRUCTION,
    PROFILE_SYSTEM_INSTRUCTION,
    PROMPT_VERSION,
    assessment_user_text,
    embedding_text,
    job_embedding_text,
    profile_user_text,
)
from app.ai.runner import ProviderError, ProviderTimeout, SchemaMismatch
from app.ai.schemas import CandidateProfile, CriterionResult

if TYPE_CHECKING:
    from app.recruitment import QualificationSet

_TOKEN = re.compile(r"[A-Za-z0-9_.:-]{1,200}")
MAX_TIMEOUT_SECONDS = 120.0
MAX_CRITERIA = 60
MAX_EMBEDDING_DIMENSIONS = 4096


class ProviderRateLimited(ProviderError):
    """The provider answered 429; retried under the transient-error policy."""


@dataclass(frozen=True)
class TransportResponse:
    status: int
    body: Any = None  # parsed JSON, or None when the body was not JSON


class Transport(Protocol):
    """Sends one JSON POST to the provider and returns the parsed answer.

    The transport owns the API key and the base host. It raises ProviderTimeout or
    ProviderError (or any other exception, which the adapter maps) when no answer arrives.
    """

    def post_json(self, path: str, body: dict[str, Any], *, timeout: float) -> TransportResponse: ...


def _check_token(value: str, field: str) -> str:
    if not isinstance(value, str) or _TOKEN.fullmatch(value) is None:
        raise ValueError(f"{field} must be a token-like identifier")
    return value


class GeminiProvider:
    name = "gemini"
    allows_real_data = False  # free quota, synthetic data only (W2-D08)
    prompt_version = PROMPT_VERSION
    schema_version = "schema-2"

    def __init__(
        self,
        *,
        model_id: str,
        embedding_model_id: str,
        transport: Transport,
        timeout_seconds: float = 30.0,
    ) -> None:
        self.model_version = _check_token(model_id, "model_id")
        self.embedding_model_version = _check_token(embedding_model_id, "embedding_model_id")
        if not 0 < timeout_seconds <= MAX_TIMEOUT_SECONDS:
            raise ValueError("timeout_seconds must be between 0 and 120")
        self._transport = transport
        self._timeout = float(timeout_seconds)

    @property
    def timeout_seconds(self) -> float:
        """The bound for one call; a worker policy compares it with its own limit."""

        return self._timeout

    # --- AiProvider ---------------------------------------------------------------

    def extract_profile(self, masked_text: str) -> CandidateProfile:
        data = self._generate_json(PROFILE_SYSTEM_INSTRUCTION, profile_user_text(masked_text))
        try:
            return CandidateProfile.model_validate(data)
        except ValidationError:
            raise SchemaMismatch("profile does not match the schema") from None

    def assess(
        self, profile: CandidateProfile, required: list[str], preferred: list[str]
    ) -> list[CriterionResult]:
        data = self._generate_json(
            ASSESSMENT_SYSTEM_INSTRUCTION, assessment_user_text(profile, required, preferred)
        )
        criteria = data.get("criteria") if isinstance(data, dict) else None
        if not isinstance(criteria, list) or len(criteria) > MAX_CRITERIA:
            raise SchemaMismatch("criteria answer does not match the schema")
        try:
            return [CriterionResult.model_validate(item) for item in criteria]
        except ValidationError:
            raise SchemaMismatch("criteria answer does not match the schema") from None

    def embed(self, profile: CandidateProfile) -> list[float]:
        """Embedding of the profile (not of the raw resume), usable as the pipeline's embedder."""

        return self._embed_text(embedding_text(profile))

    def embed_job(self, qualifications: QualificationSet) -> list[float]:
        """Embedding of a requisition's structured qualifications for semantic matching."""

        text = job_embedding_text(qualifications)
        return self._embed_text(text)

    # --- internals ----------------------------------------------------------------

    def _embed_text(self, text: str) -> list[float]:
        request: dict[str, Any] = {"content": {"parts": [{"text": text}]}}
        uses_matching_model = self.embedding_model_version == MATCHING_MODEL
        if uses_matching_model:
            request["outputDimensionality"] = MATCHING_DIMENSIONS
        response = self._post(f"/v1beta/models/{self.embedding_model_version}:embedContent", request)
        body = response.body
        embedding = body.get("embedding") if isinstance(body, dict) else None
        values = embedding.get("values") if isinstance(embedding, dict) else None
        if uses_matching_model:
            try:
                return list(normalized_embedding(values))
            except ValueError:
                raise SchemaMismatch("embedding does not match the schema") from None
        if (
            not isinstance(values, list)
            or not 0 < len(values) <= MAX_EMBEDDING_DIMENSIONS
            or any(isinstance(v, bool) or not isinstance(v, int | float) or not math.isfinite(v) for v in values)
        ):
            raise SchemaMismatch("embedding does not match the schema")
        return [float(v) for v in values]

    def _post(self, path: str, body: dict[str, Any]) -> TransportResponse:
        try:
            response = self._transport.post_json(path, body, timeout=self._timeout)
        except (ProviderTimeout, TimeoutError):
            raise ProviderTimeout() from None
        except ProviderRateLimited:
            raise ProviderRateLimited() from None
        except Exception:  # noqa: BLE001 - never carry a transport message onward
            raise ProviderError() from None
        status = response.status
        if 200 <= status < 300:
            return response
        if status == 429:
            raise ProviderRateLimited()
        if status in (408, 504):
            raise ProviderTimeout()
        raise ProviderError()

    def _generate_json(self, system_instruction: str, user_text: str) -> Any:
        response = self._post(
            f"/v1beta/models/{self.model_version}:generateContent",
            {
                "systemInstruction": {"parts": [{"text": system_instruction}]},
                "contents": [{"role": "user", "parts": [{"text": user_text}]}],
                "generationConfig": {"responseMimeType": "application/json"},
            },
        )
        try:
            return json.loads(_answer_text(response.body), parse_constant=_reject_constant)
        except (ValueError, RecursionError):  # not JSON, or nested deeper than the parser allows
            raise SchemaMismatch("answer is not JSON") from None


def _reject_constant(name: str) -> Any:
    """json.loads accepts NaN and Infinity by default; an answer must be strict JSON."""

    raise ValueError(name)


def _answer_text(body: Any) -> str:
    if not isinstance(body, dict):
        raise ProviderError()
    feedback = body.get("promptFeedback")
    if isinstance(feedback, dict) and feedback.get("blockReason"):
        raise ProviderError()
    candidates = body.get("candidates")
    candidate = candidates[0] if isinstance(candidates, list) and candidates else None
    if not isinstance(candidate, dict):
        raise ProviderError()
    finish = candidate.get("finishReason")
    if finish == "MAX_TOKENS":
        raise SchemaMismatch("generation was cut off")
    if finish != "STOP":
        raise ProviderError()
    content = candidate.get("content")
    parts = content.get("parts") if isinstance(content, dict) else None
    texts = [p["text"] for p in parts if isinstance(p, dict) and isinstance(p.get("text"), str)] if isinstance(parts, list) else []
    if not texts:
        raise SchemaMismatch("answer has no text")
    return "".join(texts)
