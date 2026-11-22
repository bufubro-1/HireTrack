> **Update — 16 October 2026:** Oğuzhan accepted the §3 transition rules; scope and open team reviews are in §11. The 14 October records below should be read together with this update.

# Oğuzhan — Week 2 Workflow Analysis and Review Record

**Owner:** Oğuzhan Yıldırtan — workflow and critical-path risk tracking
**Period:** 12–18 October 2026; record date: 14 October 2026
**Status:** Draft ready for team review; no claim of completed implementation or weekly acceptance.
**Preparation support:** Codex; user decisions are recorded below with their exact scope.

## 1. Task, sources, and delivery boundary

According to the Week 2 row of the [personnel plan](../../PERSONEL_PLAN.md), this deliverable defines pipeline transitions, scorecard assignment, and notification events. The scope carried over from Week 1, the five states, and the eight events are in [WEEK_01_SCOPE.md](WEEK_01_SCOPE.md). The [historical closure report](../closure/WEEK_01_CLOSURE_REPORT.md) is not modified.

Reviewed source revision: GitHub `main`, [526ab09](https://github.com/bufubro-1/HireTrack/commit/526ab09cce57e0356d5ff224c9b6bc49fddd5fa9). The working directory is a ZIP copy with no Git history. In the GitHub comparison, `oguzhan_feat` was seen at `15d8cdc`, 38 commits behind `main`. This record does not claim a `git fetch` or local test execution.

- Product boundary: [Charter](../../CMPE331/CHARTER.md); behavior: [requirements v1.0.1](../../REQUIREMENTS.md), [UC-04/05/08](../../requirements/USE_CASES.md).
- Authorization and data: [ANALYSIS.md §3–5](../../ANALYSIS.md), [OpenAPI](../../../api/openapi.yaml), [Efe W2-D01–D05](../efe/WEEK_02_EFE.md).
- Course: [syllabus](../../CMPE331/syllabus.md), analysis report due **18 October 23:59**. The behavioral model below is the workflow contribution; it does not constitute the team's complete domain model, E-R diagram, or integrated analysis report. PDF conversion and Learn submission are human responsibilities.
- Shared plan: [PERT/Gantt](../../CMPE331/pert_chart.plantuml) activity B includes Efe/Oğuzhan/QA analysis, and Oğuzhan's critical-path risk tracking takes place on Sundays.

| Item | Review evidence in this deliverable | Remaining for acceptance |
|---|---|---|
| W2-O01 — State/transition rules | §3: 25 state pairs; §4: authorization and transaction flow | Oğuzhan/Efe rule acceptance, Umut scenario review |
| W2-O02 — Scorecard assignment | §5: roles, scope, repeat/reassignment | Administrator permission discrepancy and schema decisions |
| W2-O03 — Notification events | §6: trigger, recipient, content, and failure flow | Oğuzhan/Emirhan provider and retry decision; Efe data review |
| W2-O04 — W1 carry-over and joint review | W1 document; §4 W2-D01 source review | Human content review and PR evidence |
| W2-O05 — Risk/schedule and analysis contribution | §7–9: behavioral models, QA links, risk owners | Project link, integration into team report, and Sunday check |

## 2. Scope of decisions

**Current baseline:** Per Efe W2-D01, a recruiter and a hiring manager authorized for the relevant application can initiate human transitions. An administrator, interviewer, candidate, and AI/service cannot. AI results and PDF errors never change the pipeline state.

**Oğuzhan's statement, 14 October 2026:** In this working session, Oğuzhan approved preparing the forward-only transition table below **as a proposal to be submitted for team review**. This statement is not a final product rule or Efe/QA approval. Oğuzhan also confirmed the role division: "Efe is PM; I handle workflow and risk tracking." The older PM row in Charter §2 requires document alignment with Efe.

Items labeled **proposal** in this document do not represent current API behavior. Before implementation, accepted rules must be propagated jointly across requirements/use cases, analysis, OpenAPI, and tests. No new HTTP fields or endpoints are activated by this document.

## 3. Pipeline transition table — proposal

The initial state is `Applied`; `Offer` and `Rejected` are terminal in this proposal. Reopening and stage skipping are out of scope. `Offer` does not mean a contract has been signed or onboarding has been completed.

| Current state → target | Applied | Screened | Technical Interview | Offer | Rejected |
|---|---|---|---|---|---|
| Applied | Deny | Allow | Deny | Deny | Allow |
| Screened | Deny | Deny | Allow | Deny | Allow |
| Technical Interview | Deny | Deny | Deny | Allow | Allow |
| Offer | Deny | Deny | Deny | Deny | Deny |
| Rejected | Deny | Deny | Deny | Deny | Deny |

**Allow:** Requires an authenticated authorized human, resource-scope verification, and a valid current state. **Deny:** Rule error `422` for an authorized user; no state change, audit success record, or notification is created. Because an unauthorized user fails the authorization check first, they receive `403` (or `404` under a scope-hiding policy that conceals record existence); the transition matrix is not used to leak state information.

- `Applied → Screened`: Human preliminary review; completion of AI assessment or a minimum score is not required.
- `Screened → Technical Interview`: Human initiates the interview stage; interviewer assignment occurs after entering this stage. Pre-assignment must not create a circular dependency.
- `Technical Interview → Offer`: Human decision; scorecard review is supporting evidence. A minimum scorecard count or rating threshold does not exist in current sources, so no such requirement is invented here.
- First three stages → `Rejected`: Human decision; a low AI score or parse failure is never an automatic trigger.
- A transition request to the same state returns `422`; an idempotency contract recognizing client retries as the same operation is a separate decision. It must not be treated as a new transition or generate duplicate notifications.
- `reason` is optional in the current contract. No mandatory rejection reason or candidate-visible free-text rule is added; internal reasons are not copied into emails.

```mermaid
stateDiagram-v2
    [*] --> Applied
    Applied --> Screened: authorized human
    Applied --> Rejected: authorized human
    Screened --> TechnicalInterview: authorized human
    Screened --> Rejected: authorized human
    state "Technical Interview" as TechnicalInterview
    TechnicalInterview --> Offer: authorized human
    TechnicalInterview --> Rejected: authorized human
    Offer --> [*]
    Rejected --> [*]
```

## 4. W2-D01 review and resource scope

**Source review finding:** Current requirements, UC-04, ANALYSIS §4–5, and the OpenAPI transition description are aligned on the recruiter / relevant hiring manager rule. The administrator transition contradiction in the Week 1 copy has been resolved. This technical document review does not replace Oğuzhan's final human acceptance of the full deliverable or a working RBAC test.

| Actor | Transition | Evidence/scope |
|---|---|---|
| Recruiter | Yes, on allowed state pairs | Valid human session; application access authority verified by backend |
| Hiring manager | Only on relevant applications | Server-side verification of the relationship between job/application and authorized user |
| Administrator | No | Operational read or role management grants no transition permission |
| Interviewer / candidate | No | Assignment or candidate own-read token grants no transition permission |
| AI/PDF/notification service | No | Service operations never initiate any pipeline transition |

**Resource scope proposal:** The application's `job_id` is read on the server, and the relationship proving that the manager is an authorized user assigned to that job is verified server-side. A role in the request body, `actor_id`, or a client claim of being "assigned" is not proof. The storage schema for this relationship must be clarified with Efe, and assignment management with Emirhan. Filtering or hiding buttons in the frontend does not replace backend authorization.

**Transactional consistency proposal:** Once authorization and current state are verified, persistent recording of the transition, audit entry, and notification event must not diverge from one another. Concurrent requests must not succeed twice from the same prior state; Efe should define the conditional write/versioning and outbox strategy. Because HTTP responses for race conflicts and idempotency are not finalized in current OpenAPI, a new response code such as `409` is not treated as approved here.

```mermaid
flowchart TD
    A[Human transition request] --> B{Credentials valid?}
    B -->|No| C[401; no change]
    B -->|Yes| D{Role and resource authorized?}
    D -->|No| E[403 or scope-hiding 404; no change]
    D -->|Yes| F{Allowed from current state to target?}
    F -->|No| G[422; no change]
    F -->|Yes| H[Persist transition, audit, and notification event consistently]
    H --> I[Return updated state to human]
    H --> J[Notification processor]
    J --> K{Provider outcome}
    K -->|Success| L[Record delivery status]
    K -->|Transient error| M[Schedule retry; preserve pipeline state]
    K -->|Permanent error| N[Make failure visible; preserve pipeline state]
```

Acceptance tests for failed writes, partial audit/outbox failures, and race scenarios are planned in §8; the diagram does not claim a database transaction implementation.

## 5. Interviewer assignment and scorecard

**Baseline:** Per FR-12–14 and UC-05, one or more interviewers are assigned when an application is in the `Technical Interview` state. Only an assigned interviewer submits ratings and written feedback; an authorized recruiter and manager review submissions. Missing ratings/feedback return `422`, an unassigned interviewer receives `403`, and unauthenticated access receives `401`.

**Unresolved source discrepancy — W2-O-D02:** The general table in ANALYSIS §4 says yes for administrator on "Assign interviewer; review scorecard"; §4.1 lists R/M for assignment-review and I for submission; UC-05 specifies the recruiter as the assigning actor. Until Efe and Oğuzhan finalize the relevant rows, administrator or manager assignment authority is not accepted as an implementation rule. Recruiter assignment is the shared baseline scenario; manager review authority is explicit in FR-14.

The details below are **proposals**:

| Operation | Preconditions and outcome | Error/special case |
|---|---|---|
| Assignment | Application in Technical Interview; active interviewer account; authorized assigner; assignment ref, application ref, interviewer ref, assigner, and timestamp | Wrong stage `422`; unauthorized actor `403`; duplicate active assignment is not created |
| Scorecard submission | Active assignment + still in Technical Interview; structured ratings and non-empty feedback; server submission timestamp | Removed assignment `403`; invalid field/stage `422`; submission never triggers a state transition |
| Review | Authorized recruiter or relevant manager; submission timestamp, interviewer, ratings, and feedback | Candidate and AI service have no review permission; an interviewer cannot view another interviewer's form |
| Reassignment | Authorized assigner deactivates old assignment and creates a new one; who/when metadata is audited | Former interviewer's subsequent write access closes; prior submission is not silently deleted |
| Resubmission/correction | One submission per active assignment is proposed; if correction is needed, a versioned revision decision is required | No silent overwrite; final duplicate/conflict HTTP response to be determined in API design |

Names, numeric scales, and bounds of rating criteria have not yet been decided. No arbitrary 1–5 range or "offer if average score ≥ x" rule is added. Scorecard/assignment endpoints and JSON schemas are not yet in OpenAPI; Oğuzhan and Efe will carry them into the Week 3 contract, while Barkın binds the UI form and Umut binds tests to the same schema. Retention/deletion periods belong to Efe and Emirhan's R-02 decision.

## 6. Notification events and delivery policy

**Baseline:** FR-15/18 and UC-08; after an authorized human transition, the recipient, transition reference, delivery status, and timestamp are recorded. A notification failure never rolls back a completed human decision. An AI recommendation alone never generates a candidate decision notification.

**Proposal:** All six allowed transitions in §3 count as relevant changes. This preserves the existing `Applied → Screened` notification in BDD tests.

| Event | Recipient / candidate-visible content | Boundary |
|---|---|---|
| Applied → Screened | Candidate via the application's verified contact channel; preliminary screening stage notice | No score, prompt, or internal reason |
| Screened → Technical Interview | Same candidate; transition to interview stage | No fabricated meeting date/link if none exists |
| Technical Interview → Offer | Same candidate; offer stage recorded by authorized human | No salary, contract, or binding offer text generated |
| First three stages → Rejected | Same candidate; process outcome recorded by human | No AI rationale or scorecard content |
| Unauthorized/invalid transition | No notification | No success event either |
| PDF/AI outcome, assignment, or scorecard | No candidate status notification in this scope | Separate operational notification needs decided separately |

**Minimum event record proposal:** `event_id`, application and successful transition reference, recipient reference, template version, delivery status, created/updated timestamps, attempt count; plus a safe error category and provider message reference when needed. Recipient email addresses or full message copies are not added to audit records. These are design fields, not a working DB schema.

**Retry and failure proposal:** A persistent outbox event is processed after commit. A single event key is used per transition/recipient/template combination. Controlled retries apply on transient timeouts, rate limits, or service errors; permanent address/template errors result in a failed status with authorized operational visibility. Maximum attempts, backoff duration, provider webhook verification, and retention period are not assigned numeric values before deciding them with Emirhan. Provider acceptance does not mean the candidate received or read the email; `accepted` must be distinguished from verified `delivered`. Provider idempotency support should be evaluated for lost-response retries; no "exactly-once email" guarantee is claimed.

**W2-O-D03 source discrepancy:** The personnel plan specifies SendGrid; ANALYSIS R-04 and Efe R-04 leave the provider and delivery policy open. SendGrid is the planned candidate, with shared decision and infrastructure verification still pending. Oğuzhan and Emirhan must record the provider and retry decision, and Efe the event storage approach.

## 7. Scorecard behavioral model

```mermaid
flowchart TD
    A[Authorized recruiter requests assignment] --> B{Technical Interview and eligible interviewer?}
    B -->|No| C[Reject request; do not create assignment]
    B -->|Yes| D[Record assignment and audit trail]
    D --> E[Interviewer submits form]
    E --> F{Active assignment and valid stage?}
    F -->|No| G[Authorization or stage error]
    F -->|Yes| H{Ratings and feedback valid?}
    F -->|No| I[422; form correction required]
    F -->|Yes| J[Record scorecard and audit trail]
    J --> K[Authorized recruiter or relevant manager reviews]
    K --> L[Pipeline state unchanged; separate human request required for transition]
```

Expanding assignment authority depends on decision W2-O-D02. Schema validation will likewise be concretized once rating fields are decided.

## 8. Acceptance scenarios and QA links

In Umut's [WeekTwoTraceability.md](../umut/WeekTwoTraceability.md) record, **15 scenarios are pending** for UC-04, UC-05, and UC-08; they are not passing runtime tests. The existing [pipeline](../../../backend/tests/bdd/features/pipeline.feature), [scorecards](../../../backend/tests/bdd/features/scorecards.feature), and [notifications](../../../backend/tests/bdd/features/notifications.feature) files are preserved. The additions below are acceptance examples to be converted into an implementation/test contract with Umut; they are not claimed to have been executed or passed.

| ID / requirement | Synthetic scenario and observable expectation | Existing evidence / required addition |
|---|---|---|
| WF-A01 / FR-09,10,18 | Authorized recruiter Applied → Screened: state changes; actor, timestamp, previous/next state are audited | First scenario in pipeline; pending |
| WF-A02 / FR-09 | Of the 25 pairs in §3, six are allowed and 19 return `422`; on rejection, state/audit success event/notification remain unchanged | Matrix-based examples needed; current "invalid" is abstract |
| WF-A03 / FR-10,16 | Relevant manager performs allowed transition; manager assigned to another job receives `403` or agreed scope-hiding `404` | Resource-scope fixtures and tests needed |
| WF-A04 / FR-10,16 | Administrator, interviewer, candidate, and AI are blocked on all allowed pairs; Offer and Rejected specifically covered | AI rejection and unauthorized offer exist; role×transition matrix missing |
| WF-A05 / FR-12,18 | Recruiter assigns two distinct interviewers for Technical Interview; duplicate active assignment does not multiply | Add multiple/duplicate cases to first scorecards scenario |
| WF-A06 / FR-13,16 | Unassigned/unassigned-removed interviewer cannot write; missing feedback/rating returns `422`; valid submission is audited | Basic scenarios exist; removal and boundary values missing |
| WF-A07 / FR-14,16 | Relevant reviewer views submissions; unrelated manager and candidate cannot view; another interviewer's form does not leak | Role/scope read tests needed |
| WF-A08 / FR-15,18 | Each allowed transition produces a single candidate notification event; excludes internal reason, raw prompt, AI rationale, and scorecard | Basic notifications scenarios; expand to all six transitions |
| WF-A09 / FR-15 | Provider timeout/redelivery: pipeline remains unchanged, event is traceable; provider acceptance is not presented as delivered | Existing retry scenario; add uncertain outcome and deduplication |
| WF-A10 / FR-09,18 | Two competing requests from the same prior state produce at most one successful transition; partial audit/outbox loss is detected | Efe consistency contract + Umut fault injection required |
| WF-A11 / NFR-06 | PDF/AI failure preserves existing application and human scorecard; no automatic Offer/Rejected | Shared fixture with AI tests; Kaan/QA review |

All fixtures must be synthetic. Real resumes, candidate emails, tokens, and raw provider responses are never used. No performance threshold is fabricated in this document; it depends on Umut and Emirhan's R-05 decision.

## 9. Risk, dependency, and decision tracking

| ID | Impact and source | Owner / target | Closure evidence |
|---|---|---|---|
| W2-O-D01 | Transition matrix not yet adopted into product baseline; "invalid" in tests is ambiguous | Oğuzhan + Efe, Umut review; before 18 October analysis submission | Requirements/UC/analysis/API/test links for the accepted matrix |
| W2-O-D02 | Administrator/manager assignment authority differs across sources | Efe + Oğuzhan; before API implementation | ANALYSIS §4/4.1, UC-05, and OpenAPI state the same rule |
| W2-O-D03 / R-04 | Provider and retry policy open; lost/duplicate notification risk | Oğuzhan + Emirhan, Efe data review; workflow design | Provider, retry, outbox/dedup, and failure acceptance record |
| W2-O-D04 / W2-R08 | Storage/verification mechanism of the Relevant relationship is open | Efe + Oğuzhan; before transition implementation | Authorized/unrelated manager tests and resource relationship schema |
| W2-O-D05 / W2-R10 | Date/critical-path mismatch between PROJECT_PLAN and PERT/Gantt | Efe + Oğuzhan; 18 October Sunday check | Canonical schedule decision and plans showing identical dates |
| W2-O-D06 | Charter PM row does not reflect current role division | Efe; comparison with Oğuzhan's 14 October statement | Charter/personnel plan alignment; user statement in §2 |
| W2-O-D07 | Rating schema, revision rules, and assignment lifecycle ambiguous | Oğuzhan + Efe; Barkın/Umut review; Week 3 contract | Schema, boundary tests, and UI mapping |
| W2-O-D08 | BDD definitions exist, no evidence of working workflow | Efe implementation, Umut automation; development/testing weeks in personnel plan | Live endpoints/fixtures and test results |
| W2-O-D09 | This contribution alone does not complete the team analysis deliverable | Efe coordination; 18 October | Domain + E-R + meaningful behavioral models + MD report + PR/human review and human PDF submission |

**Sunday check — planned for 18 October:** Oğuzhan evaluates activity B workflow decisions, Efe's API/scope dependencies, and Umut's test ambiguities, and escalates delay risks to the Project managed by Emirhan with acceptance/evidence links. As of 14 October, this check is not claimed to have occurred. For W2-R10, neither schedule is silently chosen without an accountable decision.

## 10. Verification and review handoff

This change is an analysis document only; application/API code and existing BDD files are not modified. The presence of tests, a commit, or a merge is not considered evidence of acceptance.

- Source comparison: On 14 October, inspected current `main` sources, W2-D01–D05, and Umut's three relevant BDD files.
- Local check: `python3 output/oguzhan-week2/validate_docs.py`; verifies link targets against the current `main` copy plus these two new files, 25 transition cells (6 allowed / 19 denied), eight W1 event IDs, Markdown code blocks, and conflict markers. 14 October result: PASS, exit code 0; verified 27 relative links, 25 cells, eight events, and three diagram source blocks across the two documents. The validation script belongs to the local preparation package; it is not an application test suite.
- Application tests: Not run; no claim of functional success. Source verification of diagrams is not visual rendering verification.
- GitHub Project: Item links/access not yet verified; risk/evidence items to be handed off to Emirhan are in §9. No claim is made that the Project was updated or that messages were sent to teammates.
- Human acceptance: Oğuzhan confirmed proceeding with the transition proposal and confirmed the role division; final review of the full document, shared decisions, and PR review remain open.

For closure, Oğuzhan's content review, Efe's authorization/scope review, Emirhan's notification policy, Umut's acceptance examples, and the Project evidence link must be tracked together. The `oguzhan_feat → main` PR is submitted for human review; automatic merging is not part of this deliverable.

## 11. Oğuzhan's acceptance of transition rules — 16 October 2026

**Decision owner:** Oğuzhan Yıldırtan. **Related item:** W2-O01 / W2-O-D01; FR-09–10 and UC-04.

In the 16 October 2026 work session, Oğuzhan explicitly accepted the §3 transition proposal:

- Forward flow: `Applied → Screened → Technical Interview → Offer`.
- Transitions from each of `Applied`, `Screened`, and `Technical Interview` to `Rejected` are allowed.
- There are no backward transitions, stage skips, or reopenings after `Offer` / `Rejected`. The initial state is `Applied`; `Offer` and `Rejected` are terminal.
- The existing authorized human decision boundary is preserved; AI cannot initiate any pipeline transition.

**Acceptance boundary:** This record represents solely Oğuzhan's acceptance of his preferred state transition rules. It does not grant approval for Efe's shared product/API acceptance, Umut's QA review, the resource-scope model, HTTP/idempotency details, scorecard assignment authority/schema, or notification provider/retry policy. It is not a claim of implementation or test success.

**Current follow-up:** Oğuzhan's transition preference is recorded for W2-O01; Efe's rule/scope review, Umut's acceptance scenarios, and alignment across requirements–UC–analysis–OpenAPI–tests remain open. W2-O-D01 and weekly acceptance are not closed in full. The 14 October pending-acceptance notes in §1, §2, and §10 are updated by this section with respect to this narrowly scoped decision; all other open items remain in effect.

**Source and delivery check — 16 October:** In the GitHub comparison, a difference of 17 commits / 13 files was observed between `oguzhan_feat` (`02ce3fd`) and `main`; commit `6e78f51` had already brought the workflow contribution into `main`. The latest content commit for this file was verified as `02ce3fd`. The new record should be submitted for review via a separate feature branch/PR off current `main`; a merge alone does not constitute human acceptance.

On [analysis report PR #5](https://github.com/bufubro-1/HireTrack/pull/5), a change request is visible concerning behavioral models, report diagrams, UI mockups, and MongoDB/E-R alignment. Fix commit `9022603` was subsequently added; re-approval has not been verified. The supporting flowcharts in this document alone do not mean the course BPD/DFD deliverable requirement has been satisfied. Report integration and human review must be tracked with Efe.

**Verification scope:** The transition matrix was not changed. Using the Python standard library on the local source, 25 state pairs, 6 allowed transitions, and 19 denied transitions were verified (PASS). This change is a decision/review record; runtime tests were not executed. The Project acceptance/evidence link has not yet been updated.
