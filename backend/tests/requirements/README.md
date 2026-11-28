# API acceptance tests

Run these commands from `backend` with the existing locked test dependencies.

- `python -m pytest -q` runs the full suite (zero tests currently carry the `pending_endpoint` marker; all eight historical pending cases below are implemented).
- `python -m pytest -q -m pending_endpoint` isolates acceptance tests for
  missing routes if any are added in the future.
- `python -m pytest -q -m "not pending_endpoint"` runs the implemented
  regression suite. A passing result here gives no acceptance evidence for
  any excluded requirements.

The eight pending cases reproduced as HTTP 404 at base commit `28fa3d1`.
The following table is historical; it does not describe current route availability.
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

## Current verification (28 November 2026)

At code freeze on `main`, `backend/tests/requirements` collects **479** requirement-mapped tests with **0** `pending_endpoint` markers, and `backend/tests/bdd/features` contains **10 features / 58 `@automated` scenarios / 216 steps** with **0** undefined steps. Consolidated requirement traceability, coverage, and test execution evidence live in [SOFTWARE_TESTING_REPORT.md](../../../docs/CMPE331/SOFTWARE_TESTING_REPORT.md) and [TRACEABILITY_MATRIX.md](../../../docs/tests/coverage/TRACEABILITY_MATRIX.md).

## DEL-09-02 historical checkpoint (`a6dc0c6` / `#123`)

At baseline `a6dc0c6365a09fb2736b0ecafc69196f4d704331`, the historical cases above
have executable HTTP tests. The obsolete UC-06 authentication marker was removed
after fresh verification. That passing case does not establish filtering or
pagination support. `pending_endpoint` remains a registered marker for future
unimplemented acceptance cases; it must not be used to hide failures.

- `python -m pytest -q -rs`: full pytest suite with environment skip reasons.
- `python -m behave tests/bdd/features --tags "@automated" --format progress --no-snippets`: actual CI BDD selection, including UC07 after PR #64.
- `python -m behave tests/bdd/features --format progress --no-snippets`: full committed BDD behavior, including failures and undefined steps.

Passing implemented scenarios carry `@automated`. After #138, the two positive
job/state filters and the three UC-06 pagination cases are part of that selection.
The pagination cases retain `@pagination_contract`. The #90 outbound-content
privacy and notification retry scenarios are selected by `@automated` and
exercise the dispatcher with a fake SES client.

The #123 PM review follow-up recorded 52 passed and two skipped with
`--tags @automated`. Full Behave recorded 52 passed, two errors, and eight undefined
steps. Both errors were the then-pending #90 scenarios.

See [DEL-09-02 coverage and verification](../../../docs/reports/umut/DEL0902_ACCEPTANCE_COVERAGE.md)
for UC/FR/NFR mapping, exact results, unresolved behavior and accountable owners.
Local mocks and selected CI do not establish live MongoDB/browser/AWS/SES acceptance.
