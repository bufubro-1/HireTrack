
from copy import deepcopy


def make_job_payload():
    """Create valid synthetic job requisition data."""
    return {
        "title": "Backend Developer",
        "description": "Develop and maintain backend APIs for HireTrack.",
        "location": "Istanbul",
        "employment_type": "Full-time",
        "qualifications": {
            "required": ["Python", "FastAPI"],
            "preferred": ["MongoDB"],
        },
    }


def make_candidate_payload():
    """Create synthetic candidate contact data."""
    return {
        "full_name": "Test Candidate",
        "email": "candidate@example.com",
        "phone": "+905551112233",
    }


def make_application_payload():
    """Create a valid application request payload."""
    return {
        "job_id": "507f1f77bcf86cd799439011",
        "candidate": deepcopy(make_candidate_payload()),
    }



def make_internal_user(role="recruiter"):
    """Create synthetic internal user data for role-based tests."""

    allowed_roles = {
        "recruiter",
        "hiring_manager",
        "interviewer",
        "administrator",
    }

    if role not in allowed_roles:
        raise ValueError(f"Unsupported role: {role}")

    return {
        "id": "507f1f77bcf86cd799439012",
        "email": f"{role}@example.com",
        "display_name": f"Test {role.replace('_', ' ').title()}",
        "roles": [role],
        "active": True,
    }
