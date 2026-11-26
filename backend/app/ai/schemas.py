"""Pydantic models mirroring CandidateProfile and CriterionResult in api/openapi.yaml.

The profile never carries a name, contact details, employer, school,
graduation year or protected attributes (docs/ai/PROFILE_ASSESSMENT_SCHEMA.md).
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Skill = Annotated[str, StringConstraints(min_length=1, max_length=80)]


class DegreeLevel(StrEnum):
    HIGH_SCHOOL = "high_school"
    ASSOCIATE = "associate"
    BACHELOR = "bachelor"
    MASTER = "master"
    DOCTORATE = "doctorate"
    OTHER = "other"


class CriterionType(StrEnum):
    REQUIRED = "required"
    PREFERRED = "preferred"


class CriterionOutcome(StrEnum):
    MET = "met"
    PARTIALLY_MET = "partially_met"
    NOT_MET = "not_met"
    UNKNOWN = "unknown"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CandidateExperience(_Strict):
    title: str = Field(min_length=1, max_length=120)
    # None: the resume does not state a start year. The model must not guess one.
    start_year: int | None = Field(default=None, ge=1970)
    end_year: int | None = Field(default=None, ge=1970)
    skills_used: list[Skill] = Field(max_length=15)
    summary: str | None = Field(default=None, max_length=300)

    @model_validator(mode="after")
    def _check_years(self) -> "CandidateExperience":
        current_year = date.today().year
        if self.start_year is not None and self.start_year > current_year:
            raise ValueError("start_year cannot be in the future")
        if self.start_year is not None and self.end_year is not None and self.end_year < self.start_year:
            raise ValueError("end_year must be at least start_year")
        return self


class CandidateEducation(_Strict):
    degree_level: DegreeLevel
    field_of_study: str | None = Field(default=None, max_length=120)


class CandidateProfile(_Strict):
    skills: list[Skill] = Field(max_length=50)
    experience: list[CandidateExperience] = Field(max_length=20)
    education: list[CandidateEducation] = Field(max_length=10)
    # Finite only: `1e400` overflows to infinity while parsing and would later break JSON responses.
    total_experience_years: float = Field(ge=0, allow_inf_nan=False)


class CriterionResult(_Strict):
    criterion: str = Field(min_length=1, max_length=200)
    type: CriterionType
    result: CriterionOutcome
    evidence_refs: list[
        Annotated[str, StringConstraints(pattern=r"^(skills|experience|education)\[\d+\]$")]
    ] = Field(max_length=5)
    note: str | None = Field(default=None, max_length=300)
