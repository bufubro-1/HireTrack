# HireTrack — Week 3 QA Report

**Owner:** Umut — QA / Test Automation  
**Period:** 19–25 October 2026  
**Status:** Partial completion — API and BDD implementation dependencies remain open

## 1. Objective

Extend the existing Pytest and Behave test foundation with synthetic pipeline transition and role/resource authorization examples. Separate executable checks from scenarios blocked by missing backend functionality.

## 2. Completed QA Work

### QA-W3-001 — Pipeline Transition Matrix

Added `make_pipeline_transition_cases()` to `backend/tests/fixture_data.py`.

- Total transition combinations: 25
- Allowed transitions: 6
- Rejected transitions: 19
- States: Applied, Screened, Technical Interview, Offer, Rejected

Added 25 parametrized fixture checks to `backend/tests/test_fixtures.py`.

These checks validate the synthetic test matrix against the documented workflow rules. They do not verify a running pipeline API.

### QA-W3-002 — Role and Resource-Scope Fixtures

Added `make_pipeline_actor_cases()` to `backend/tests/fixture_data.py`.

Eight synthetic authorization examples cover:

- Recruiter with and without application access
- Hiring manager with and without application access
- Administrator
- Interviewer
- Candidate
- AI service

Added eight parametrized fixture checks to `backend/tests/test_fixtures.py`.

Expected authorization follows the documented human-decision boundary: an authorized recruiter or relevant hiring manager may initiate a valid transition; other actors may not.

These are test-data checks, not proof of backend RBAC enforcement.

## 3. Test Execution Evidence

**Environment:** Windows, Python 3.14.0, pytest 8.4.2.

| Test run | Result |
|---|---|
| `python -m pytest tests/test_fixtures.py -q` | 49 passed, 1 warning |
| `python -m pytest tests/ -q` | 63 passed, 12 failed, 1 warning |
| `python -m behave tests/bdd/features --format progress` | 1 scenario passed, 1 failed, 40 errors |

The 12 Pytest failures returned HTTP 404 where the tests expected 200, 201, 401, 403 or 422. The current FastAPI application exposes health and root endpoints but does not yet register the corresponding feature endpoints.

The BDD failure includes the unauthenticated requisition scenario expecting 401 but receiving 404. Most BDD errors involve undefined step definitions; 128 undefined steps were reported.

The Starlette deprecation warning is non-blocking.

**Python 3.12 CI execution:** Not verified by this local test run.

## 4. Requirements and Use Case Traceability

| Requirement / UC | QA coverage | Status |
|---|---|---|
| FR-09 / UC-04 | 25 pipeline transition fixture cases | Fixture checks PASS; API pending |
| FR-10, FR-16 / UC-04 | 8 role/resource authorization fixture cases | Fixture checks PASS; API pending |
| FR-18 / UC-04 | Human decision and audit BDD scenarios | Pending implementation |
| FR-12–14 / UC-05 | Assignment and scorecard acceptance scenarios | Pending implementation |
| FR-15 / UC-08 | Candidate-safe notification scenarios | Pending implementation |
| QA-W2-001 / NFR-03 | Unauthenticated requisition must return 401 | Still blocked: actual 404 |
| NFR-06 / UC-03 | Processing resilience and advisory assessment | API tests blocked by missing endpoints |

## 5. Open Dependencies and Risks

1. **Backend API:** Requisition, application, assessment, transition, scorecard, administration and notification endpoints are not yet available in the tested application.
2. **Authorization enforcement:** Actual JWT, role and application-resource checks must be verified after backend implementation.
3. **BDD automation:** Missing step definitions must be implemented and connected to real API behavior.
4. **Workflow contract:** Efe's product/API alignment, manager resource-scope implementation and unresolved scorecard/notification decisions require team review.
5. **CI evidence:** Python 3.12 execution must be confirmed separately.
6. **Audit and notification safety:** No successful API-level evidence yet for atomic transitions, audit records, notification deduplication or protection of confidential AI details.

## 6. Next Steps

- Keep the synthetic fixture tests as preparation and reference data.
- Extend API-level parametrized tests once the transition endpoint and authorization contract exist.
- Re-run QA-W2-001 after the requisition endpoint is registered.
- Implement and execute BDD steps as their supporting API functionality becomes available.
- Record Python 3.12 CI results and rerun the complete test suite.
- Review workflow acceptance criteria with Efe and Oğuzhan before declaring the feature accepted.

## 7. QA Conclusion

Week 3 added 33 parametrized synthetic fixture checks, covering 25 state-transition combinations and eight actor/resource-scope cases.

The full local Pytest suite currently reports **63 passed and 12 failed**. The 12 failures remain open implementation dependencies and must not be presented as passing tests.

The fixture coverage is ready for future API integration, but **workflow and RBAC functionality have not yet received API-level QA acceptance**.