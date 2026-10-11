# HireTrack Contribution Guide

## Project Context

HireTrack is an AI-assisted applicant tracking system. AI-generated candidate
assessments support recruiters; they must never make autonomous hiring,
rejection, or offer decisions.

## Technology

- Backend: Python, FastAPI, Pydantic, MongoDB, JWT, and bcrypt.
- Frontend: React, TypeScript, Vite, Tailwind CSS, Zustand, and Axios.
- Quality and delivery: Pytest, Behave, SonarCloud, k6, and GitHub Actions.

## Working Agreements

- Keep changes focused and make them on a feature branch; open a pull request
  into `main` when the work is ready for review.
- Protect candidate data and secrets: do not commit resumes, credentials,
  tokens, `.env` files, or production data.
- Validate API input and enforce role-based access control for protected
  operations.
- Make AI results auditable: retain relevant inputs, outputs, and detected
  anomalies, while minimizing stored personal data.
- Add or update automated tests for behavior changes. Run the relevant tests
  and linters before requesting review.
- Preserve human control over recruitment decisions and surface uncertainty or
  parsing failures clearly to users.

## Before Merging

- Confirm the change matches the scope in `docs/CMPE331/CHARTER.md`.
- Ensure documentation and tests reflect the change.
- Use a clear commit message and summarize behavior, validation, and any
  migration or deployment impact in the pull request.
