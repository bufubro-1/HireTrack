# UC-06 — Recruiter read-scope guidance

**Date:** 16 November 2026<br/>
**Tracking:** #105 / DEL-09-02, PR #123; backend #86 / PR #138.<br/>
**Requirements:** UC-06, FR-11/16 and NFR-04.<br/>
**Direction:** Retain the existing single-organization recruiter read policy.
QA alignment and independent review remain pending; this is not implemented
test coverage or product acceptance.

## Authority and source comparison

Efe Emin Uzundemir (`@bufubro-1`) requested a focused PR making the required
QA changes explicit on 16 November. This guidance applies the existing SDD-D01
product decision; it introduces no new recruiter assignment model or runtime
permission. Umut owns the test implementation and independent QA review.

Verified source: `0b75b4b0b82faaeefbdc0d0b2d104e3de29099c7`.

| Source | Existing policy / observation |
|---|---|
| [SDD-D01 Roles](../decisions.md#sdd-d01--accepted-behavior-and-data-design--10-november-2026) | Recruiter manages organization jobs/applications. Hiring manager reads the organization's applications but transitions only assigned jobs. Interviewer reads are assignment-scoped. |
| [OpenAPI application reads](../../api/openapi.yaml) | Both list and detail explicitly allow recruiter/hiring_manager reads across the single organization's applications. Interviewer is assigned-only; administrative reads are audited. |
| [Server-side staff scope](../../backend/app/applications.py) | `staff_scope` returns the full single-organization scope for recruiter/hiring_manager/administrator and assignment scope for interviewers. This is static evidence, not a new runtime result. |
| [Design report role table](../CMPE331/SOFTWARE_DESIGN_REPORT.md) | Separates organization-wide reads from assigned-job transition authority. |
| [Older BDD scenario](../../backend/tests/bdd/features/application_filters.feature) | Requires a recruiter limited to selected jobs, although no corresponding recruiter job-allowlist contract/persistence exists on this source. |

The three undefined steps in this older scenario are an alignment gate, not
proof of a production authorization bypass. PR #123's unmerged 13 November
OPEN scope proposal identifies this same mismatch. Reconcile that proposal
explicitly with the reviewed guidance; do not leave conflicting current statuses
or infer its resolution from this document merely being published.

## Requested changes — Umut, #105 / PR #123

1. **Explicitly revise the obsolete recruiter precondition.** Replace the
   job-limited-recruiter scenario with a clearly named scenario for the accepted
   single-organization recruiter read behavior. Describe the deliberate policy
   alignment in the PR and coverage report; do not silently rename an interviewer
   fixture to recruiter or hide the scenario with a skip/pending tag.
2. **Prove recruiter reads across jobs.** Seed at least two existing applications
   belonging to different jobs in the same single-organization release. An
   authenticated recruiter must read both through the list and detail routes.
   Use a small fixture for this authorization case so pagination does not mask
   the result. No recruiter-to-job assignment fixture is required by this policy.
3. **Keep resource-denial coverage explicit.** Preserve or add an independently
   named interviewer scenario with an actual assigned and an actual unassigned
   application. The list excludes the unassigned record and direct read of that
   existing record is denied according to the contract. Preserve anonymous and
   authenticated wrong-role denials and the separately tested candidate
   own-resource/privacy boundary. An empty database is not resource-isolation
   evidence; interviewer coverage must not be described as recruiter job scope.
4. **Keep filtering separate from authorization.** Retain the positive job/state
   filter assertions and the independent page-completeness, interviewer-scope
   and returned-page-admin-audit checks. They remain subject to #86/#138's
   reviewed integration. Organization-wide recruiter visibility does not permit
   a job filter to return other jobs or pagination to omit authorized results.
5. **Preserve authority boundaries.** Hiring-manager organization-wide reads
   do not grant transitions on unrelated jobs. Existing assigned-manager,
   interviewer, administrator and advisory-only AI restrictions remain in force.
   Do not introduce recruiter job assignments, multi-tenant enforcement claims,
   production RBAC changes or new capabilities in this QA-only correction.
6. **Reconcile evidence and the OPEN proposal.** Update the coverage mapping and
   current dated owner report, recording which original precondition was
   replaced, why, and which new assertions exercise the accepted policy. After
   the relevant human review, update the open scope-proposal disposition with
   dated links. Preserve historical counts and prior review evidence.
7. **Retest and disclose actual results.** Identify the corrected source SHA,
   environment and changed tests. Run targeted authorization cases, full Behave
   and the actual CI selection separately. Report real PASS/FAIL/SKIP/error and
   undefined-step counts; do not claim the three undefined scope steps have been
   resolved until those assertions execute. Disclose any missing dependencies
   and mocked/database/browser/service boundaries.

## Verification and exit evidence

Use the project's reviewed dependency environment and synthetic fixtures only.
The owner must record exact targeted commands plus these relevant full checks
from `backend/` when delivering the QA correction:

```sh
python -m pytest tests -q -rs -p no:cacheprovider
python -m behave tests/bdd/features --format progress --no-snippets
python -m behave tests/bdd/features --tags '@automated' --format progress --no-snippets
python -m ruff check --select E9,F63,F7,F82 app tests
```

These are requested future checks, not commands executed by this documentation
PR. Changes to CI selection require their separately applicable approval.
Full Behave must still disclose independent failures/undefined behavior; a green
selected run is not full acceptance. Retain #90's actual-message-content and
retry gates, canonical audit #89 and independent cloud acceptance #106.

## Review and ownership

- **Efe:** Existing product/API read direction and coordination; any proposal to
  add recruiter job restrictions needs a separate product/data decision.
- **Umut:** Review this guidance, implement the explicit BDD/coverage correction
  in #123, and supply actual corrected-SHA checks under #105.
- **Emirhan:** #86/#138 backend pagination/filter delivery remains separate.
- **Barkin:** Existing frontend filtering and role journeys remain subject to
  the reviewed integrated API; this document grants no frontend-only authority.

The MongoDB isolation change requests on #123/#138 remain outstanding. This
guidance neither approves those PRs nor waives their independent review and
integration gates. It closes no Issue, changes no acceptance checkbox and
authorizes no merge, deployment, live test or autonomous hiring decision.

Source handoffs: [#105 checkpoint](https://github.com/bufubro-1/HireTrack/issues/105#issuecomment-6902017813),
[PR #123](https://github.com/bufubro-1/HireTrack/pull/123),
[#86 acceptance gates](https://github.com/bufubro-1/HireTrack/issues/86#issuecomment-6893934877).

**This documentation change:** Source/contract comparison only. No runtime test
was executed and no test count is promoted from historical evidence. Human QA
review and implementation acceptance remain pending.
