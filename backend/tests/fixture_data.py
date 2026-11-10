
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


def make_pipeline_transition_cases():
    """Return all 25 pipeline transitions with expected permissions."""

    states = [
        "Applied",
        "Screened",
        "Technical Interview",
        "Offer",
        "Rejected",
    ]

    allowed_transitions = {
        ("Applied", "Screened"),
        ("Applied", "Rejected"),
        ("Screened", "Technical Interview"),
        ("Screened", "Rejected"),
        ("Technical Interview", "Offer"),
        ("Technical Interview", "Rejected"),
    }

    return [
        {
            "current_state": current,
            "target_state": target,
            "allowed": (current, target) in allowed_transitions,
        }
        for current in states
        for target in states
    ]

def make_pipeline_actor_cases():
    """Synthetic actor and resource-scope authorization cases."""

    return [
        {
            "role": "recruiter",
            "has_application_access": True,
            "allowed": True,
        },
        {
            "role": "recruiter",
            "has_application_access": False,
            "allowed": False,
        },
        {
            "role": "hiring_manager",
            "has_application_access": True,
            "allowed": True,
        },
        {
            "role": "hiring_manager",
            "has_application_access": False,
            "allowed": False,
        },
        {
            "role": "administrator",
            "has_application_access": True,
            "allowed": False,
        },
        {
            "role": "interviewer",
            "has_application_access": True,
            "allowed": False,
        },
        {
            "role": "candidate",
            "has_application_access": True,
            "allowed": False,
        },
        {
            "role": "ai_service",
            "has_application_access": True,
            "allowed": False,
        },
    ]