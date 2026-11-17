# HireTrack — Week 7 recovery backlog

**PM / preparer:** Efe Emin Uzundemir (`@bufubro-1`)<br/>
**Period:** 16–22 November 2026; recovery prepared 17 November, Europe/Istanbul<br/>
**Status:** PM-approved local planning baseline; owner capacity/ETAs and independent peer review outstanding<br/>
**Baseline:** verified GitHub/local main `f60af5c3faa2b173cdba450d7bf9956ddae34fc6`<br/>
**Branch:** `docs/78-week7-recovery-plan`; commit/push/PR publication authorized 17 November; no main integration authorized<br/>
**Plan:** [Week 7 recovery plan](../weekly_plan/WEEK_07_PLAN.md)<br/>
**Tracking / source:** [DEL-00 #78](https://github.com/bufubro-1/HireTrack/issues/78), [remaining delivery checklist](../../../HireTrack_DELIVERY_TODO_2026-11-16.md), [backlog template](../WEEKLY_BACKLOG_TEMPLATE.md)<br/>
**GitHub Project:** UNVERIFIED; Project #2 read failed because the token lacks `read:project`

## Status and acceptance rules

Reuse existing DEL/EFE/EMI/BAR/KAA/UMU/OGU identifiers; table rows are delivery views, not new Issues or accepted reassignments. Local statuses below do not change remote Issue/Project fields. `Ready` permits only the named proposal/document scope. Merged component code is not full integrated acceptance. Nothing is marked `Done` here. Efe explicitly approved the prepared documents in the 17 November task conversation; this supplies PM planning approval, not independent peer review, other owners' commitments or #89/#90 approval. No conversation permalink is available.

Requirements remain [UC-01–UC-08](../../requirements/USE_CASES.md), [FR/NFR requirements](../../REQUIREMENTS.md), [OpenAPI](../../../api/openapi.yaml), [accepted decisions](../../decisions.md) and the [syllabus](../../CMPE331/syllabus.md). Existing PERT mappings/schedules are unchanged; EFE-01 is delivery governance, not a new runtime work package. Use synthetic data; preserve server-side authorization, candidate-safe projections and human-only hiring decisions. Do not publish credentials, codes/tokens, signed URLs, candidate content or provider payloads.

## Task register

Effort for Efe's document/handoff tasks is the proposed allocation, not measured time. Other estimates and delivery commitments remain UNCONFIRMED.

| Existing task / Issue | Requirement / purpose | Accountable owner; contributor distinction | Priority | Proposed Efe hours | Target / checkpoint | Local status / first dependency |
|---|---|---|---|---:|---|---|
| EFE-01 / #78 | Delivery ownership, capacity and evidence | Efe; domain responses from active owners | P0 | 1.5 | 17 Nov checkpoint | In Progress; documents PM-approved locally; publication/independent review and owner confirmations pending |
| EFE-02 / #146, #149, #152 | UC-03; FR-18; NFR-04–06; cleanup/AI/audit decisions | Efe coordinates; Kaan/Emirhan/Umut domain input | P0 | 1.0 | 17 Nov proposal checkpoint | Ready for proposal; decisions/reviews remain pending |
| EFE-03 / #89 | FR-18; UC-04/05/07/08; NFR-05/06 | Efe | P0 | Not allocated | Original 16 Nov; 18 Nov gate at risk | Blocked; PM-required Emirhan implementation/runtime approval |
| EFE-04 / #90 | UC-08; FR-15/18; NFR-04–06 | Efe; Emirhan runtime, Barkin UI, Umut QA | P0 | Not allocated | 18 Nov target at risk | Blocked; PM-required Emirhan approval and capacity decision |
| EFE-05 / #75/#102/#126/#127 | UC-02/03; FR-16/18; runtime/acceptance handoff | Efe supplies API/data inputs; Emirhan owns runtime | P0 | 1.0 | Inputs 17–18 Nov | Ready for inventory; live readiness UNVERIFIED |
| EFE-06 / #76 | Course testing report and human submission coordination | Efe coordinates; Umut owns report | P0 | 1.0 | Inputs 20 Nov; submission 22 Nov 23:59 | Ready for checklist; report/acceptance evidence pending |
| EMI-01/02/03 / #75/#81/#101/#102/#142/#144 | AWS-02/03; runtime, exact-version storage and safe worker setup | Emirhan; Kaan worker review and Efe inputs | P0 | — | D2 17 Nov; integrated target 18 Nov | In Review for host/release packages; #161 requested changes, #142 pending |
| #85/#86 / EFE-05, EMI-02/04 | UC-02/06; FR-03–05/11/16 | Efe remains recorded assignee; Emirhan implemented #137/#138 | P0 | Included in EFE-05 | 18 Nov integration target | In Review; ownership confirmation, #138 final frontend review and live acceptance |
| KAA-01–05 / #98/#99/#100/#146 | UC-03/06; FR-06–08/18; NFR-04–07 | Kaan; Emirhan runtime, Efe decisions, Umut QA | P0 | — | 17 Nov handoff; 18 Nov target at risk | In Progress with enablement blocked by runtime/cleanup evidence |
| BAR-01–04 / #91–#94, #74 | UC-02–06; truthful UI and failure recovery | Barkin; Efe/Kaan contracts, Umut acceptance | P0 | — | 18 Nov features; 19–20 Nov acceptance | In Review; #63/#111 changes requested, #138 dependency |
| UMU-01/02 / #105 | UC-01–UC-08 executable acceptance | Umut; component-owner corrections | P0 | — | 18 Nov coverage checkpoint | In Review; #123 changes requested; full-BDD gaps remain visible |
| EMI-05 / #103 | NFR quality; security, SonarQube, metadata performance | Emirhan; Umut independent evidence consumption | P0 | — | Inputs 20 Nov | Backlog in this recovery view; live environment/tool prerequisites unverified |
| UMU-03 / #106 | Independent same-release cloud/privacy/failure acceptance | Umut; all component owners support | P0 | — | 19–20 Nov target | Blocked at environment identification |
| UMU-04 / #76 | Reviewed English testing report/PDF and evidence | Umut; Efe submission coordination | P0 | — | Review 21–22 Nov; submission 22 Nov 23:59 | In Progress preparation; complete inputs and review pending |
| OGU-01 / #71/#105 | Bounded human workflow/scorecard review | Oguzhan, subject to confirmation | P2 | — | Proposed 18–19 Nov | Backlog; reduced availability unconfirmed; no critical dependency |

## Efe task cards

### EFE-01 — Capacity and current delivery control (#78)

**Entry:** PM authorized these three documentation changes and an isolated task branch/worktree. Efe confirmed six total hours for 17–22 November. Other owners have not supplied fresh capacity commitments in this task.

**Steps:** Publish a reviewable local plan/backlog; identify each missing effort/availability/ETA/reviewer confirmation; reconcile #85/#86 accountability with Emirhan; record overdue gates and impact without backdating.

**Exit:** Plan/backlog cross-link; six-hour total and 25% reserve reconcile; no invented teammate commitments; each critical dependency has a named owner and next checkpoint. Local document preparation has PM approval. PR publication was separately authorized on 17 November; independent peer review, owner responses and separately authorized Issue/Project synchronization remain pending. Planning reviewers: Emirhan and Umut; verify actual assignments and source/check results on the published PR.

**Verification:** Local document/link, capacity, scope and historical-preservation checks; actual results in [Efe's report](../efe/WEEK_07_REPORT.md#17-november-2026--del-00-recovery-plan-and-capacity). No product test or course acceptance is supplied by this card.

### EFE-02 — Decision proposal and scoped domain responses (#146/#149/#152)

**Entry:** Proposal drafting can proceed from the existing checklist and decision records; it does not require starting the blocked #89/#90 implementations.

**Steps:** Inventory failed publication, crash-after-insert, stale/late inserts, application-deletion races and retained S3 versions; compare cleanup triggers/ownership/late-write recovery options. Request Kaan/Emirhan/Umut input through an authorized communication route. Obtain remaining #149/#152 responses and record approval scope, disagreement and feasible delivery estimates.

**Exit:** A dated proposal names implementation/operating owners, authorization boundaries, least privilege, safe-reference/retry evidence and unresolved choices. Keep the accepted synthetic-data policy of 30 days after the final course demo separate from unresolved orphan/late-write bounds. No deletion period, cleanup execution or worker enablement is selected implicitly. One allocated hour buys a proposal/input inventory, not guaranteed multi-owner agreement.

**Verification:** Cross-check #146 criteria and #98 enablement gates; Kaan/Umut define synthetic late-write/repeated-cleanup evidence. Runtime listing/deletion privileges and automatic object/version expiry remain outside the approved boundary.

### EFE-03 — Canonical audit materialization (#89)

**Entry:** **Blocked.** In the 17 November task conversation, the PM explicitly stated that work cannot start without Emirhan's approval. #152's overall review decision is APPROVED, but documentary review is not treated as release of this implementation/runtime hold. Confirm its exact scope with Emirhan; Kaan's requested review remains pending. No conversation permalink is available.

**Planned exit after unblock:** Stable event IDs, append-only canonical `audit_records`, preserved embedded history, safe legacy import, explicit management-command actors and visible per-event failures. Independently verify replay/concurrency/crash recovery, differing existing records, invalid legacy input, immutability and privacy. Separately verify controlled collection/index setup, insert-only runtime access and operational scheduling with Emirhan.

**Forecast:** Original 16 November target missed; 18 November gate at risk. No implementation effort or replacement ETA is committed. After approval, obtain an estimate and PM capacity/reassignment decision before starting; this documentation task does not authorize the implementation.

### EFE-04 — Safe status notification dispatch (#90)

**Entry:** **Blocked by the same PM-confirmed Emirhan approval requirement.** Merged decision PR #151 does not establish implemented dispatch, live SES acceptance or permission to start this work. Efe, Emirhan and Barkin must reconcile runtime and public status/API boundaries.

**Planned exit after unblock:** Stable transition-event identity, purpose-specific sender and independent process; persist attempt start before SES, at most two retries after the first attempt only for known non-acceptance, and human reconciliation for unknown/unfinished outcomes. Test replay, rejection, timeout, crash boundaries, exhaustion and privacy; distinguish provider acceptance from mailbox receipt. Notification failure must not reverse a human transition.

**Forecast:** 18 November target at risk; no implementation hours allocated. Candidate-code composition #127/#154 is already merged and retains its separate no-automatic-resend rule; do not rebuild it or apply status-notification retries to codes.

### EFE-05 — Runtime and integration prerequisites (#75/#102/#126/#127)

**Entry:** Inventory/non-secret handoff preparation only. #158/#159 and #154 are merged into the pinned baseline; the pointer-only assessment reader is already present. Reuse completed code.

**Steps:** Identify controlled setup/index/bootstrap order, API/worker identity boundaries and non-secret reference/version inputs needed by Emirhan. List actual grant/denial evidence still missing. Reconcile Efe's recorded #85/#86 ownership with Emirhan's implementation contribution without changing assignments. Coordinate final #138 frontend review and dependent #63/#111 reconciliation.

**Exit:** Emirhan receives a source-pinned input/missing-evidence register; Umut's eventual #106 handoff requires the trusted origin, matching frontend/API/worker identities, safe synthetic access, readiness and permitted interruption scope. A one-hour inventory does not supply live AWS/Atlas provisioning, privileged tests, deployment or full acceptance.

**Verification:** Controlled setup and own-status guidance: [runtime indexes](../../operations/RUNTIME_INDEX_SETUP.md), [administrator bootstrap](../../operations/ADMIN_BOOTSTRAP.md), [candidate SES runtime](../../operations/CANDIDATE_ACCESS_RUNTIME.md). Actual allowed/denied operations, secret delivery/proxy/logging, cloud/mailbox and worker enablement remain separate owner gates.

### EFE-06 — Testing-report coordination (#76; later release #77)

**Entry:** Coordinate the existing report and its missing evidence; do not create a fictional complete acceptance result.

**Steps:** Give Umut an input/review/submission checklist: UC/FR/NFR mapping, exact source/environment/results, full versus selected BDD, coverage limitations, Emirhan's security/penetration/SonarQube/performance evidence and unresolved behavior. Identify a human report reviewer and submission owner; their acceptance/availability remains pending until recorded.

**Exit:** Inputs requested for 20 November; independent review/PDF consolidation reserved for 21–22 November; actual human submission receipt required by 22 November 23:59. SonarCloud substitution requires recorded course acceptance. Performance target remains metadata API p95 <= 1 second, 10 concurrent users, five minutes, with AI timing separate. One allocated hour covers coordination only, not writing/testing/submitting the entire report.

**Later gates:** #104 recovery target 26 November, #77 freeze 27 November, #107 independent acceptance 28–29 November and source-only code submission 30 November 23:59. Collect archive SHA-256/inventory/exclusions and matching source/image identities; later capacity is unconfirmed. Keep the final-demo date and retention execution authorization separate.

## Carryover and current evidence

Read-only GitHub/working-tree inspection on 17 November supplied the following status, not new runtime results:

| Scope | Current evidence | Remaining work / owner |
|---|---|---|
| S3 runtime #85 | #137 merged; Kaan acknowledged exact-version reference | Emirhan storage/runtime configuration; Barkin/Umut independent live upload acceptance |
| Pagination #86 | #138 OPEN, APPROVED overall; Barkin review request pending | Final frontend review, integration/reconciliation and independent acceptance; do not repeat corrected isolation/CI work merely because old comments describe it |
| Workflow/scorecards #71 | Implementation children #87/#88 CLOSED | Barkin #93/#94 UI and Umut #105/#106 integration acceptance |
| Committed-result reader #126 | Pointer-only reads present in pinned main; #126 still OPEN | Reconcile independent acceptance evidence rather than reimplementing the reader |
| Candidate codes #127 | #154 merged; no live acceptance claimed | Emirhan reviewed runtime inputs; Barkin/Umut mailbox/own-status journey |
| Index readiness / locked image #75 | #158/#159 merged into pinned main | Actual Atlas privilege denials, cutover and same-release cloud acceptance |
| AI/worker | #149 APPROVED overall, Kaan request pending; #147 CHANGES_REQUESTED | Kaan domain response, enforcement/provider/history work and corrected evidence; Emirhan entrypoint #142 |
| Release composition #102 | #161 draft, CHANGES_REQUESTED on `edf59c6de60709718efd877713c962b802255c3c` | Emirhan publishes corrected reviewed source and resolves integration; live readiness remains unverified |
| QA/freeze preparation | #123 and #160 CHANGES_REQUESTED; #160 corrected head `d8c573d064f3f5630cf9f4b6d91d70f4d2c551b7` awaits re-review | Umut corrected QA evidence; Emirhan/Umut #160 re-review; no final acceptance supplied |
| Design/bootstrap | #68/#84 CLOSED | Any missing external design submission receipt and actual runtime bootstrap acceptance remain separate |

## Blocker and ownership register

| Existing tracking | Decision / missing input | Resolution owner(s) | Next checkpoint / impact |
|---|---|---|---|
| #78 | Availability, effort range, reviewer and realistic ETA for each critical delivery | Efe collects; each owner confirms their own data | 17 November checkpoint; no other-member capacity inferred |
| #89/#90 | Scope of Emirhan approval required by the PM; documentary versus runtime approval | Emirhan clarifies; Efe retains hold | 17 November checkpoint; 18 November features and downstream QA at risk |
| #146/#98 | Orphan/late-write implementation and operating ownership, safe recovery and acceptance | Efe coordinates Kaan/Emirhan/Umut | Proposal checkpoint 17 November; worker stays disabled pending separate evidence/decision |
| #85/#86 | Recorded Efe assignee versus Emirhan implementation takeover | Efe and Emirhan | Confirm remaining accountability; remote reassignment only with authorization |
| #75/#102/#106 | Identifiable reviewed cloud environment and safe independent test handoff | Emirhan runtime; Efe inputs; Umut acceptance | D2 17 November; D4 19–20 November blocked until actual readiness |
| #103/#76 | Security/tool/performance evidence and course-tool substitution, if proposed | Emirhan supplies; Efe coordinates course decision; Umut reports | Inputs 20 November; report deadline 22 November 23:59 retained |
| #78 / Project #2 | `read:project` scope missing; board read failed | Emirhan Project owner; account owner controls authorization | UNVERIFIED; no present-state inventory or synchronization claimed |

The six-hour capacity table is maintained once in the [plan](../weekly_plan/WEEK_07_PLAN.md#confirmed-capacity-and-proposed-allocation). Its 4.5 hours of planned work plus 1.5 hours reserve do not include either blocked implementation. Apply one primary task at a time and same-day escalation after one working day of blockage. If a gate cannot be met, record missing behavior, owner, feasible forecast and downstream consequence; do not silently reduce scope or assume an extension.

## Validation, publication and acceptance boundaries

Document-only checks cover local links/anchors, shared IDs, capacity arithmetic, expected statuses, three-file scope, whitespace and append-only preservation of Efe's prior report. Fresh commands/results are in [the report addendum](../efe/WEEK_07_REPORT.md#17-november-2026--del-00-recovery-plan-and-capacity). Planned product/runtime tests above have **NOT RUN** in this task.

The original local preparation task sent no external message/reviewer request and changed no Issue/Project field, acceptance checkbox, CI/security/dependency, resource/data, worker enablement, deployment or course submission. The PM separately authorized commit, normal push and PR creation on 17 November, including independent planning review requests; verify actual source/check/assignment results on that PR. Independent peer review, owner capacity/ETA responses and all task-specific implementation/acceptance approvals remain outstanding. Store future review/acceptance evidence under #78 and the existing component Issues/current-week reports when authorized; this planning approval/publication does not close #78 or authorize a merge.
