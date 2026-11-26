"""Provider adapter interface and a deterministic mock (W2-D08).

The real Gemini adapter is a later step; this module fixes the contract and the
real-data guard so tests and CI never call a hosted model.
"""

from __future__ import annotations

from typing import Protocol

from app.ai.schemas import (
    CandidateProfile,
    CriterionOutcome,
    CriterionResult,
    CriterionType,
)


class RealDataNotAllowed(RuntimeError):
    """Raised when real candidate data would reach a provider not approved for it."""


class AiProvider(Protocol):
    name: str
    model_version: str
    prompt_version: str
    schema_version: str
    # False for the free Gemini quota: candidate data may be used by the provider.
    allows_real_data: bool

    def extract_profile(self, masked_text: str) -> CandidateProfile: ...

    def assess(
        self,
        profile: CandidateProfile,
        required: list[str],
        preferred: list[str],
    ) -> list[CriterionResult]: ...


def ensure_provider_allowed(provider: AiProvider, *, real_data: bool) -> None:
    """Fail closed: real data only goes to a provider flagged as approved for it."""

    if real_data and not provider.allows_real_data:
        raise RealDataNotAllowed(
            f"Provider {provider.name!r} is not approved for real candidate data"
        )


class MockProvider:
    """Deterministic provider for tests: matches criteria against profile skills."""

    name = "mock"
    model_version = "mock-1"
    prompt_version = "prompt-mock-1"
    schema_version = "schema-2"
    allows_real_data = False

    def __init__(self, profile: CandidateProfile | None = None) -> None:
        self._profile = profile or CandidateProfile(
            skills=["python", "fastapi"],
            experience=[],
            education=[],
            total_experience_years=0,
        )
        self.received_texts: list[str] = []

    def extract_profile(self, masked_text: str) -> CandidateProfile:
        self.received_texts.append(masked_text)
        return self._profile

    def assess(
        self,
        profile: CandidateProfile,
        required: list[str],
        preferred: list[str],
    ) -> list[CriterionResult]:
        skills = {skill.lower() for skill in profile.skills}
        results: list[CriterionResult] = []
        for kind, texts in (
            (CriterionType.REQUIRED, required),
            (CriterionType.PREFERRED, preferred),
        ):
            for text in texts:
                hits = [
                    f"skills[{i}]"
                    for i, skill in enumerate(profile.skills)
                    if skill.lower() in text.lower()
                ]
                if hits:
                    outcome = CriterionOutcome.MET
                elif skills:
                    outcome = CriterionOutcome.NOT_MET
                else:
                    outcome = CriterionOutcome.UNKNOWN
                results.append(
                    CriterionResult(
                        criterion=text[:200],
                        type=kind,
                        result=outcome,
                        evidence_refs=hits[:5],
                    )
                )
        return results
