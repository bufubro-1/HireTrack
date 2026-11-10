# API acceptance tests

Run these commands from `backend` with the locked test dependencies installed.

- `python -m pytest -q` runs the full suite, including pending acceptance tests.
- `python -m pytest -q -m pending_endpoint` isolates acceptance tests for
  missing routes. These tests still execute their original assertions.
- `python -m pytest -q -m "not pending_endpoint"` runs the implemented
  regression suite. A passing result here gives no acceptance evidence for
  the excluded requirements.

The eight pending cases reproduced as HTTP 404 at base commit `28fa3d1`.
Their expected responses remain part of the API acceptance contract.

| Requirement | Pending route or behavior | Cases |
|---|---|---:|
| UC-02 | Create application and initiate upload; reject missing upload secret | 2 |
| UC-03 | Show an advisory assessment to an authorized recruiter | 1 |
| UC-04 | Deny an AI identity's attempt to reject an application | 1 |
| UC-05 | Submit a scorecard as the assigned interviewer | 1 |
| UC-06 | Reject unauthenticated application filtering | 1 |
| UC-08 | Expose candidate-safe notification events | 1 |
| NFR-06 | Preserve an application and report a failed resume-processing attempt | 1 |

When implementing a route, update the relevant cases to use synthetic seeded
records and real test authentication where needed. Remove the marker from
those cases once the original contract assertions pass, and add them to the
CI acceptance selection in the same implementation PR.
