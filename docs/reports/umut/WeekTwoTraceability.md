# Week 2 — BDD Traceability Matrix

**Project:** HireTrack  
**Role:** QA / Test Automation  
**Date:** 14 October 2026

## 1. Test Coverage

| Use Case | Requirement Mapping | Feature File | Scenarios | Status |
|---|---|---|---:|---|
| UC-01 | FR-01, FR-02, FR-16, FR-18 | requisitions.feature | 6 | 1 FAIL, 5 pending |
| UC-02 | FR-03, FR-04, FR-05, FR-18 | applications.feature | 5 | Pending |
| UC-03 | FR-06, FR-07, FR-08, FR-10, FR-18, NFR-06 | assessments.feature | 5 | Pending |
| UC-04 | FR-09, FR-10, FR-15, FR-16, FR-18 | pipeline.feature | 5 | Pending |
| UC-05 | FR-12, FR-13, FR-14, FR-16, FR-18 | scorecards.feature | 5 | Pending |
| UC-06 | FR-11, FR-16, NFR-02, NFR-04 | application_filters.feature | 5 | Pending |
| UC-07 | FR-16, FR-17, FR-18 | role_management.feature | 5 | Pending |
| UC-08 | FR-09, FR-10, FR-15, FR-16, FR-18 | notifications.feature | 5 | Pending |

## 2. Execution Results

| Test | Expected | Actual | Result |
|---|---|---|---|
| API health check | HTTP 200 | HTTP 200 | PASS |
| Health response confidentiality | No database connection credentials | No MongoDB URI detected | PASS |
| Unauthenticated requisition creation | HTTP 401 | HTTP 404 | FAIL |
| Remaining UC scenarios | Defined behavior | Not executed | PENDING |

**Execution summary:** 1 BDD scenario passed, 1 failed, 40 pending. The health scenario contains two successful assertions.

## 3. Observed Blocker

**ID:** QA-W2-001  
**Area:** UC-01 / Requisition API  
**Endpoint tested:** POST /v1/requisitions

- Expected: HTTP 401 for unauthenticated request.
- Actual: HTTP 404 Not Found.
- Observation: The endpoint was not registered in the inspected backend version.
- Classification: Feature implementation dependency; not yet confirmed as a defect.
- Owner: Backend team.
- QA action: Retest after endpoint implementation.

## 4. Pending Automation

The 40 scenarios tagged `@pending_implementation` have not been connected to executable Behave step definitions.

Automation will require implemented API routes, agreed authentication fixtures, test data setup, and verification mechanisms for audit records and notifications.

No pending scenario is reported as PASS.

## 5. Open Test Parameters

- Maximum permitted PDF size.
- Exact pipeline transition rules.
- AI scoring and uncertainty format.
- Data retention configuration.
- Numeric performance thresholds.

These values must be confirmed before their corresponding assertions are finalized.

## 6. Next Actions

1. Add reusable API response status step definitions.
2. Connect scenarios to real endpoints as they become available.
3. Create deterministic test fixtures for authorized and unauthorized users.
4. Record execution evidence and retest results.
5. Maintain traceability between requirements, use cases, and automated tests.


## 7. QA Update — 16 October 2026

### Executable Test Fixtures

Reusable test fixtures have been implemented:

- FastAPI test application and TestClient
- Job requisition payload
- Candidate contact payload
- Application submission payload
- Shared fixture data module for Pytest and Behave
- Basic fixture isolation checks

Files:
- backend/tests/conftest.py
- backend/tests/fixture_data.py
- backend/tests/test_fixtures.py
- backend/tests/bdd/features/steps/requisition_steps.py

### Test Execution

Command:
python -m pytest tests/test_fixtures.py -v

Result:
6 passed, 0 failed, 1 deprecation warning.

BDD execution:
1 scenario passed, 1 failed, 40 skipped.

### Open Blocker — QA-W2-001

POST /v1/requisitions still returns HTTP 404
instead of the expected HTTP 401 for an
unauthenticated request.

Status: OPEN
Owner: Backend team
Next action: Retest when the endpoint is implemented.

### QA Next Steps

1. Develop reusable authentication test fixtures.
2. Extend executable fixtures to additional use cases.
3. Connect pending BDD scenarios to implemented endpoints.
4. Maintain regression testing and traceability.
