"""The profile prompt states the size limits that the schema enforces (#99).

An answer over any limit is rejected as a whole, so the model has to be told. The numbers are read from the
schema here: changing a limit without changing the prompt fails.
"""

import pytest

from app.ai.gemini_prompts import PROFILE_SYSTEM_INSTRUCTION, PROMPT_VERSION
from app.ai.schemas import CandidateEducation, CandidateExperience, CandidateProfile, Skill


def _limit(model, field):
    return next(m.max_length for m in model.model_fields[field].metadata if hasattr(m, "max_length"))


SKILL_LENGTH = Skill.__metadata__[0].max_length


@pytest.mark.parametrize(
    "sentence",
    [
        f"at most {_limit(CandidateProfile, 'skills')} skills",
        f"at most {_limit(CandidateProfile, 'experience')} experience entries",
        f"at most {_limit(CandidateProfile, 'education')} education entries",
        f"at most {_limit(CandidateExperience, 'skills_used')} skills_used",
        f"each skill name at most {SKILL_LENGTH} characters",
        f"each title at most {_limit(CandidateExperience, 'title')} characters",
        f"each field_of_study at most {_limit(CandidateEducation, 'field_of_study')} characters",
        f"each summary under {_limit(CandidateExperience, 'summary')} characters",
    ],
)
def test_the_prompt_states_the_schema_limit(sentence):
    assert sentence in PROFILE_SYSTEM_INSTRUCTION.lower()


def test_the_changed_prompt_has_a_new_version():
    assert PROMPT_VERSION == "gemini-prompt-3"
