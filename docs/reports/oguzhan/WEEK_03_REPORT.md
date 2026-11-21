# Oğuzhan Yıldırtan — Week 3 Work Report

**Owner:** Oğuzhan Yıldırtan — Workflow Engineer
**Period:** 19–25 October 2026
**Initial plan date:** 25 October 2026 (late-start record)
**Last updated:** 25 October 2026
**Status:** Transition contract and acceptance criteria merged into `main` via [PR #25](https://github.com/bufubro-1/HireTrack/pull/25); shared product/API/QA acceptance and working endpoint remain open.

**Start-of-week branch sync:** In the 25 October GitHub comparison, `oguzhan_feat` (`02ce3fd`) was 66 commits behind and 0 commits ahead of current `main` (`89c3175`). Because `main` was a direct descendant of that branch, `oguzhan_feat` was fast-forwarded without conflict to commit `89c3175`. Subsequently, the `main...oguzhan_feat` comparison returned `identical` / 0 ahead / 0 behind. There is no `.git` directory in the ZIP folder; no local `git fetch` or merge is claimed. The sync was performed on GitHub before preparing this document.

## Before starting work: plan

| Task / requirement | Detailed work steps and expected output | Acceptance criteria | Dependency / shared decision | Planned check |
|---|---|---|---|---|
| W3-O01 / FR-09–11, FR-16, FR-18; UC-04 | Expand the existing `POST /applications/{application_id}/transitions` draft into five states, six allowed transitions, role/resource rules, and an error contract | All 25 state pairs (6 allowed / 19 rejected); human and resource scope; audit and side-effect rules; undecided items explicitly marked open | Efe W2-D01 and proof of manager–job relationship; Efe product/API review | Row-by-row comparison across requirements–UC–analysis–OpenAPI; Umut fixtures and API acceptance examples |
| W3-O02 / FR-12–15; UC-05/08 | Record the status of prior-week assignment/scorecard/notification preferences and carry-over decisions | Clear distinction between Oğuzhan's recorded preference and shared team approval; Efe/Emirhan/Barkın/Umut dependencies | [PR #21](https://github.com/bufubro-1/HireTrack/pull/21) closed unmerged; R-04 and assignment authority discrepancy open | Consistency with [shared decision queue](../../decisions.md) and source documents |
| W3-O03 / course and delivery | Submit personal weekly evidence for PR review | Actual check results, PR, and Project status recorded; no claim of a working feature | Human review and Project access | PR diff, links, and CI outcome |

This plan was written on 25 October; it is not a retroactive claim of completion for 19–24 October.

## Transition contract — review proposal

**Source baseline:** [FR-09–11/16/18](../../REQUIREMENTS.md), [UC-04](../../requirements/USE_CASES.md), [ANALYSIS §4–5](../../ANALYSIS.md), [OpenAPI draft](../../../api/openapi.yaml), and [Week 2 workflow record](WEEK_02_WORKFLOW.md). Oğuzhan accepted the six forward transitions on 16 October as his workflow preference; [PR #21](https://github.com/bufubro-1/HireTrack/pull/21) recorded this along with his assignment/notification/rating preferences, but **closed without merging**. Efe's shared product/API decision and Umut's QA review are not assumed from these records. The boundaries below are an implementation proposal; the current backend exposes only health and root endpoints.

**Request/response:** `POST /applications/{application_id}/transitions` requires an internal human JWT. The request body consists of the OpenAPI fields `target_state` (required, `PipelineState`) and `reason` (optional, 1–2000 characters when provided). `actor_id`, role, or resource authorization is never taken from the client. A successful response returns `200` with the `Application` schema in current OpenAPI. Post-transition state is read from the server; the initial state is `Applied`. This document adds no new fields or endpoints.

| Current state → target | Applied | Screened | Technical Interview | Offer | Rejected |
|---|---|---|---|---|---|
| Applied | 422 | **200** | 422 | 422 | **200** |
| Screened | 422 | 422 | **200** | 422 | **200** |
| Technical Interview | 422 | 422 | 422 | **200** | **200** |
| Offer | 422 | 422 | 422 | 422 | 422 |
| Rejected | 422 | 422 | 422 | 422 | 422 |

This table shows the business-rule outcome strictly for **an actor whose identity and resource authorization have already been verified**: six allowed and 19 disallowed pairs. Same-state requests, backward moves, stage skips, or reopenings from a terminal state are not permitted. Neither `Offer` nor `Rejected` can be initiated automatically by an AI score, PDF result, service account, or scorecard. Because no minimum scorecard count or rating threshold is approved in existing sources for `Technical Interview → Offer`, none is invented here.

**Authorization order:** (1) If the internal JWT is missing or invalid, return `401`. (2) If the server-verified role in the JWT is neither recruiter nor the hiring manager of the relevant application, return `403` (or `404` for out-of-scope records if a resource-existence hiding policy is applied). Administrator, interviewer, candidate token, and AI/service identities are rejected. (3) The server verifies the application's job posting and the manager–job/application authorization relationship. Knowing the application ID or claiming a role in the request is not proof of access. (4) Only for an authorized actor is the 25-pair transition matrix evaluated; an invalid pair returns `422`. Authorization denials must not leak the state matrix. A shared decision with Efe is required on storing the `Relevant` relationship and choosing between `403` and `404` hiding.

**Observable outcome of a successful transition:** The application state changes once; an audit record is associated with the actor reference, previous/new state, timestamp, and internal `reason` if provided. Oğuzhan's preference in [PR #21](https://github.com/bufubro-1/HireTrack/pull/21) is **one** candidate status notification event for each of the six transitions. Internal reasons, AI scores/rationale, raw prompts, and scorecards never enter candidate messages. Preserving the persistent audit/notification event together with the state write, ensuring duplicate requests do not multiply the same event, and guaranteeing that at most one of concurrent same-prior-state requests succeeds must be verified during implementation acceptance. Transaction/outbox design, idempotency keys, and any new HTTP response code for race conditions are not finalized here without an Efe/Emirhan decision. A provider delivery failure does not roll back a successful human transition; the event's delivery status must remain separately visible.

**Observable outcome of a failed request:** `401`, `403`/`404`, and `422` do not change the application state and do not create a successful transition audit entry or candidate status notification event. A separate security audit policy for rejected requests is Efe's decision. A missing or malformed body falls under the existing OpenAPI `422` validation response. This document does not invent an error body or an unapproved `409` contract.

## Acceptance examples with Umut

| ID | Synthetic trigger | Expected evidence | Status |
|---|---|---|---|
| WF-W3-01 | Request from every state to every target by an authorized recruiter | 25 pairs: 6 successes, 19 `422`; on disallowed pairs, state/audit success event/notification remain unchanged | QA fixture exists; awaiting API test |
| WF-W3-02 | Relevant manager initiates one of the six allowed pairs; unrelated manager makes the same request | First succeeds; second returns `403` or agreed `404`; state does not leak to unrelated manager | Awaiting resource relationship/API |
| WF-W3-03 | Administrator, interviewer, candidate token, or AI/service requests `Offer`/`Rejected` | Role/identity rejection; no state change, audit success event, or notification | Awaiting API/RBAC |
| WF-W3-04 | Unauthenticated request, missing `target_state`, unknown state, or invalid `reason` | `401` or schema `422` respectively; no side effects | Awaiting API |
| WF-W3-05 | Two concurrent valid requests from the same source state | At most one successful transition, single audit success record, and single candidate notification event; race error code to be decided with Efe | Awaiting transaction/idempotency decision |
| WF-W3-06 | Provider timeout and client retry after a successful transition | Pipeline does not roll back; event is unique/traceable; `accepted` is not conflated with `delivered` | Awaiting Emirhan/Efe R-04 decision |
| WF-W3-07 | Low AI score, parse/PDF error, or scorecard submission | No automatic `Offer`, `Rejected`, or candidate status notification | Awaiting API event boundary |

[Umut's Week 3 report](../umut/WeekThreeQAReport.md) records that 49 fixture tests pass with 25 matrix cases and eight actor/resource **synthetic fixture** cases, while the full pytest suite has 63 PASS / 12 FAIL and Behave has 1 PASS / 1 FAIL / 40 ERROR. Those numbers are reported evidence from Umut's environment, not results re-executed by this work. There is no working transition API or live RBAC enforcement yet; passing fixtures do not constitute feature acceptance.

## Dated progress and completed work

| Date | Task | Actual output | PR / Project / decision link | Status |
|---|---|---|---|---|
| 25 October | Branch sync | `oguzhan_feat` fast-forwarded to `89c3175`; comparison identical | [main commit](https://github.com/bufubro-1/HireTrack/commit/89c3175b6745dd0d0e741d78a720d4f8bcffb3c9) | Completed |
| 25 October | W3-O01 | Contract above and seven acceptance examples merged to `main` | [PR #25](https://github.com/bufubro-1/HireTrack/pull/25), [merge `8e478a2`](https://github.com/bufubro-1/HireTrack/commit/8e478a2d43f377ad241eed0657dd4b18e18ac335) | Documentation delivery completed; product/API/QA acceptance open |

## Test and review evidence

| Date | Command or check | Actual result | Limitation / open risk |
|---|---|---|---|
| 25 October | GitHub `main...oguzhan_feat` comparison | `identical`, 0 ahead / 0 behind after sync | Local ZIP is not a Git repository |
| 25 October | Row-by-row comparison of current OpenAPI/FR/UC/ANALYSIS and Umut fixtures | Five states and six allowed pairs match; OpenAPI states only the role boundary and generic `422` | Matrix and single notification event are not yet explicit contracts in OpenAPI |
| 25 October | Python standard-library check of `make_pipeline_transition_cases()` / `make_pipeline_actor_cases()` and report table/link/fence validation | PASS: 25 pairs (6 allowed / 19 rejected), 8 actor cases (2 allowed), report tables, and relative links | Synthetic data and document consistency only; not a working API test |
| 25 October | GitHub PR #25 CI, head `2a20623` | [Backend foundation](https://github.com/bufubro-1/HireTrack/actions/runs/40191950803/job/121164619079) and [frontend test/lint/build](https://github.com/bufubro-1/HireTrack/actions/runs/40191950803/job/121164619228): 2/2 passed | Not a workflow API acceptance test |

## Carry-over items, blockers, and decisions

| Topic | Owner | Next step / target | Source or evidence |
|---|---|---|---|
| W2-D01 / W2-R08 | Efe + Oğuzhan; Umut review | Jointly approve DB/authorization verification of the `Relevant` manager relationship, scope hiding, and transition rules | [Decision queue](../../decisions.md), [Efe's report](../efe/WEEK_03_REPORT.md) |
| Assignment and scorecard | Efe + Oğuzhan; Barkın/Umut | Reconcile Oğuzhan's recruiter-only assignment and per-criterion 1–5 + written rationale preferences with the current ANALYSIS R/M/A assignment table; decide criteria list and revision behavior | [Closed, unmerged PR #21](https://github.com/bufubro-1/HireTrack/pull/21), [UC-05](../../requirements/USE_CASES.md) |
| R-04 notification | Oğuzhan + Emirhan; Efe/Umut | Decide provider, retry/backoff, dedup/outbox, and retention policy | [Decision queue](../../decisions.md) |
| PR/Project evidence | Oğuzhan + Emirhan | Link PR and CI/review evidence to the Project item; in the 25 October Safari check, `users/bufubro-1/projects/2` returned 404 and the repository Projects list showed 0 open / 0 closed. Project item was not updated; Emirhan must verify access/linking. | [PR #25](https://github.com/bufubro-1/HireTrack/pull/25), [Week 3 plan](../weekly_plan/WEEK_03_PLAN.md) |

## End-of-week PR and main merge

**PR:** [#25 — Week 3 transition contract](https://github.com/bufubro-1/HireTrack/pull/25), merged on 25 October per user instruction; two Markdown files changed.
**Human review and checks:** No human review record on the PR; Efe's product/API review and Umut's acceptance example review remain open. Backend and frontend CI passed 2/2 for head `2a20623`.
**Commit merged to main:** [8e478a2](https://github.com/bufubro-1/HireTrack/commit/8e478a2d43f377ad241eed0657dd4b18e18ac335). This merge does not constitute a working workflow or shared product/API/QA acceptance.
