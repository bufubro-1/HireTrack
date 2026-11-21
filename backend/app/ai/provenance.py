"""Input provenance of a published assessment (#100 phase A, docs/architecture/AI_REANALYSIS_CONTRACT.md 2.2).

``input = {object_version, job_criteria_version}`` names the exact verified resume object version the
worker read and the version of the job criteria it asked about. The worker stores it on the assessment
document and, in the same fenced update that publishes the pointer, on ``resume.assessment_input``, so a
reader can compare the pointed result against an application-owned record of the expected input.
Identifiers and a hash only: no criteria text, resume content or provider data.
"""

from __future__ import annotations

import hashlib
import json
import re

ASSESSMENT_INPUT_FIELDS = ("object_version", "job_criteria_version")
MAX_OBJECT_VERSION_LENGTH = 1024  # S3 version IDs are at most 1024 bytes
CRITERIA_VERSION = re.compile(r"jc1-[0-9a-f]{16}")


def _texts(value) -> list[str]:
    if type(value) is not list or not all(isinstance(item, str) for item in value):
        raise ValueError("criteria must be a list of text")
    return value


def job_criteria_version(required, preferred) -> str:
    """``jc1-`` plus the first 16 hex characters of the SHA-256 of the compact JSON criteria.

    The JSON is ``{"required":[...],"preferred":[...]}`` in that key order, list order preserved,
    UTF-8 without ASCII escaping. Criteria edited later change the *current* version, never a stored one.
    """

    compact = json.dumps(
        {"required": _texts(required), "preferred": _texts(preferred)},
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return "jc1-" + hashlib.sha256(compact.encode("utf-8")).hexdigest()[:16]


def _object_version_ok(value) -> bool:
    return isinstance(value, str) and 0 < len(value) <= MAX_OBJECT_VERSION_LENGTH


def assessment_input(object_version, required, preferred) -> dict[str, str]:
    if not _object_version_ok(object_version):
        raise ValueError("object_version is missing or malformed")
    return {"object_version": object_version, "job_criteria_version": job_criteria_version(required, preferred)}


def validate_assessment_input(value) -> dict[str, str]:
    """Return ``value`` if it is exactly a valid input record, otherwise raise ValueError."""

    if (
        type(value) is not dict
        or set(value) != set(ASSESSMENT_INPUT_FIELDS)
        or not _object_version_ok(value["object_version"])
        or not isinstance(value["job_criteria_version"], str)
        or CRITERIA_VERSION.fullmatch(value["job_criteria_version"]) is None
    ):
        raise ValueError("assessment input is malformed")
    return value
