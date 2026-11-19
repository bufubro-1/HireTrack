# HireTrack — Week 7 recovery backlog

**PM / preparer:** Efe Emin Uzundemir (`@bufubro-1`)<br/>
**Period:** 16–22 November 2026; recovery prepared 17 November, refreshed 18 November, testing-report deadline updated 19 November, Europe/Istanbul<br/>
**Status:** PM-approved 17 November baseline. 18 November revision pending independent re-review<br/>
**Baseline:** verified GitHub main `d125bacad6570cafbafc219710c8ddecf20312db` on 18 November<br/>
**Branch:** `docs/78-week7-recovery-plan`; commit/push/PR publication authorized 17 November; no main integration authorized<br/>
**Plan:** [Week 7 recovery plan](../weekly_plan/WEEK_07_PLAN.md)<br/>
**Tracking / source:** [DEL-00 #78](https://github.com/bufubro-1/HireTrack/issues/78), [remaining delivery checklist](../../../HireTrack_DELIVERY_TODO_2026-11-16.md), [backlog template](../WEEKLY_BACKLOG_TEMPLATE.md)<br/>
**GitHub Project:** UNVERIFIED; Project #2 read failed because the token lacks `read:project`

## Status and acceptance rules

Reuse existing DEL/EFE/EMI/BAR/KAA/UMU/OGU identifiers; table rows are delivery views, not new Issues or accepted reassignments. Local statuses below do not change remote Issue/Project fields. `Ready` permits only the named proposal/document scope. Merged component code is not full integrated acceptance. Nothing is marked `Done` here. Efe approved the original planning baseline in the 17 November task conversation. Emirhan supplied separate scoped implementation positions for #89/#90 on 18 November. Independent review and other owners’ capacity commitments remain open.

Requirements remain [UC-01–UC-08](../../requirements/USE_CASES.md), [FR/NFR requirements](../../REQUIREMENTS.md), [OpenAPI](../../../api/openapi.yaml), [accepted decisions](../../decisions.md) and the [syllabus](../../CMPE331/syllabus.md). Existing PERT mappings/schedules are unchanged; EFE-01 is delivery governance, not a new runtime work package. Use synthetic data; preserve server-side authorization, candidate-safe projections and human-only hiring decisions. Do not publish credentials, codes/tokens, signed URLs, candidate content or provider payloads.

## Task register — 18 November checkpoint

Efe’s hours in this register are the proposed Week 7 allocation. The audit and SES effort estimates in the task cards require capacity confirmation for 23–26 November.

| Existing task / Issue | Requirement / purpose | Accountable owner; contributor distinction | Priority | Proposed Efe hours | Target / checkpoint | Local status / first dependency |
|---|---|---|---|---:|---|---|
| EFE-01 / #78 | Delivery ownership, capacity and evidence | Efe; domain responses from active owners | P0 | 1.5 | 18 Nov revision | #164 under independent re-review after conflict resolution and handoff refresh |
| EFE-02 / #146, #149, #152 | UC-03; FR-18; NFR-04–06; cleanup/AI/audit decisions | Efe coordinates; Kaan/Emirhan/Umut domain input | P0 | 1.0 | 24 Nov operator handoff target | #170 and #149 merged. #152 open, approved at design scope |
| EFE-03 / #89 | FR-18; UC-04/05/07/08; NFR-05/06 | Efe | P0 | Not allocated | First, 24 Nov review-ready estimate | Development may start under scoped conditions. Confirm hours/reviewer on 20 Nov. Deployment gates open |
| EFE-04 / #90 | UC-08; FR-15/18; NFR-04–06 | Efe; Emirhan runtime, Barkin UI, Umut QA | P0 | Not allocated | Second, 26 Nov review-ready estimate | Development may start against reviewed SES v1 client. Live sending waits for #172, #144 and #161 |
| EFE-05 / #75/#102/#126/#127 | UC-02/03; FR-16/18; runtime/acceptance handoff | Efe supplies API/data inputs; Emirhan owns runtime | P0 | 1.0 | #144 package 19 Nov 17:00, decision 20 Nov 17:00 | Runtime inputs and live readiness UNVERIFIED |
| EFE-06 / #76 | Course testing report and human submission coordination | Efe coordinates; Umut owns report | P0 | 1.0 | Submission 29 Nov 23:59 *(updated 19 Nov from 22 Nov)* | Ready for checklist; report/acceptance evidence pending |
| EMI-01/02/03 / #75/#81/#101/#102/#142/#144 | AWS-02/03; runtime, exact-version storage and safe worker setup | Emirhan; Kaan worker review and Efe inputs | P0 | — | #144 reconciliation 19–20 Nov | #161 draft `c731085` has changes requested. #177 draft under #142. Staging QA held |
| #85/#86 / EFE-05, EMI-02/04 | UC-02/06; FR-03–05/11/16 | Efe remains recorded assignee; Emirhan implemented #137/#138 | P0 | Included in EFE-05 | Merged pagination baseline 18 Nov | #137 and #138 merged. Ownership confirmation and live acceptance remain open |
| KAA-01–05 / #98/#99/#100/#146 | UC-03/06; FR-06–08/18; NFR-04–07 | Kaan; Emirhan runtime, Efe decisions, Umut QA | P0 | — | 17 Nov handoff; 18 Nov target at risk | In Progress with enablement blocked by runtime/cleanup evidence |
| BAR-01–04 / #91–#94, #74 | UC-02–06; truthful UI and failure recovery | Barkin; Efe/Kaan contracts, Umut acceptance | P0 | — | Pinned browser verification by UMU-02 on 20 Nov | #63 merged. #111 and #178 changes requested. Align the #173 assigned-list contract before final verification |
| UMU-01 / #105 | UC-01–UC-08 executable acceptance | Umut; component-owner corrections | P0 | — | 18 Nov coverage checkpoint | #123 changes requested. Map full BDD gaps, CI selection and measured coverage to #76 |
| UMU-02 / #105 → #76 | Independent isolated MongoDB and browser verification | Umut; Barkin investigates default frontend failures, Emirhan supplies locked setup | P0 | — | 20 Nov independent evidence checkpoint | Recheck pinned #138/#147 and integrated #123/#154. Record commands, revisions, PASS/FAIL/SKIP counts, isolation and SDK/environment limits. Carry unresolved results separately into #76 |
| EMI-05 / #103 | NFR quality; security, SonarQube, metadata performance | Emirhan; Umut independent evidence consumption | P0 | — | Inputs 20 Nov | Backlog in this recovery view; live environment/tool prerequisites unverified |
| UMU-03 / #106 | Independent same-release cloud/privacy/failure acceptance | Umut; all component owners support | P0 | — | Conditional handoff 23 Nov 17:00, independent run 24–25 Nov | Blocked at environment identification and #144 scoped execution decision. Zero cloud cases reported run |
| UMU-04 / #76 | Reviewed English testing report/PDF and evidence | Umut; Efe submission coordination | P0 | — | Submission 29 Nov 23:59 *(updated 19 Nov from 22 Nov)* | In Progress preparation; complete inputs and review pending |
| OGU-01 / #71/#105 | Bounded human workflow/scorecard review | Oguzhan, with Barkin on the assigned-list contract | P2 | — | Align #111/#178 and hand off integrated evidence to #105 | #169 changes requested. Additional capacity unconfirmed |

## Efe task cards

### EFE-01 — Capacity and current delivery control (#78)

**Entry:** PM authorized these three documentation changes and an isolated task branch/worktree. Efe confirmed six total hours for 17–22 November. Other owners have not supplied fresh capacity commitments in this task.

**Steps:** Publish a reviewable local plan/backlog; identify each missing effort/availability/ETA/reviewer confirmation; reconcile #85/#86 accountability with Emirhan; record overdue gates and impact without backdating.

**Exit:** Plan/backlog cross-link; six-hour total and 25% reserve reconcile; no invented teammate commitments; each critical dependency has a named owner and next checkpoint. Local document preparation has PM approval. PR publication was separately authorized on 17 November; independent peer review, owner responses and separately authorized Issue/Project synchronization remain pending. Planning reviewers: Emirhan and Umut; verify actual assignments and source/check results on the published PR.

**Verification:** Local document/link, capacity, scope and historical-preservation checks; actual results in [Efe's report](../efe/WEEK_07_REPORT.md#17-november-2026--del-00-recovery-plan-and-capacity). No product test or course acceptance is supplied by this card.

### EFE-02 — Decision proposal and scoped domain responses (#146/#149/#152)

**Entry:** The merged #170 cleanup decision and the existing checklist guide the operator handoff. Emirhan reported a 24 November target for the procedure and operator IAM PR.

**Steps:** Inventory failed publication, crash-after-insert, stale/late inserts, application-deletion races and retained S3 versions; compare cleanup triggers/ownership/late-write recovery options. Request Kaan/Emirhan/Umut input through an authorized communication route. Obtain remaining #149/#152 responses and record approval scope, disagreement and feasible delivery estimates.

**Exit:** A dated proposal names implementation/operating owners, authorization boundaries, least privilege, safe-reference/retry evidence and unresolved choices. Keep the accepted synthetic-data policy of 30 days after the final course demo separate from unresolved orphan/late-write bounds. No deletion period, cleanup execution or worker enablement is selected implicitly. One allocated hour buys a proposal/input inventory, not guaranteed multi-owner agreement.

**Verification:** Cross-check #146 criteria and #98 enablement gates; Kaan/Umut define synthetic late-write/repeated-cleanup evidence. Runtime listing/deletion privileges and automatic object/version expiry remain outside the approved boundary.

### EFE-03 — Canonical audit materialization (#89)

**Entry:** [Emirhan’s 18 November position](https://github.com/bufubro-1/HireTrack/issues/89#issuecomment-6977112855) permits development. Use the #152 design and #174 source-intent evidence. Deployment requires the reviewed compound index manifest/check/prepare, separate setup identity, insert-only runtime role, bounded sanitized command and #144/#161/Atlas/SSM readiness.

**Planned exit:** Stable event IDs, append-only canonical `audit_records`, preserved embedded history, safe legacy import, explicit management-command actors and visible per-event failures. Independently verify replay/concurrency/crash recovery, differing existing records, invalid legacy input, immutability and privacy. Separately verify controlled collection/index setup, insert-only runtime access and operational scheduling with Emirhan.

**Forecast:** First in Efe’s queue. Estimate 4–6 hours for implementation and local checks, with a conditional review-ready target of 24 November. Confirm 23–26 November capacity and reviewer availability on 20 November. The original 16 November target and 18 November feature gate were missed.

### EFE-04 — Safe status notification dispatch (#90)

**Entry:** [Emirhan’s 18 November position](https://github.com/bufubro-1/HireTrack/issues/90#issuecomment-6977113401) permits development against the reviewed SES v1 client. Live sending requires scoped #172 policy approval and authorized execution, the #144 host disposition, #161 configuration and verified synthetic sandbox identities. Confirm the #174 source contract if dispatch needs a direct decision reference.

**Planned exit:** Stable transition-event identity, purpose-specific sender and independent process; persist attempt start before SES, at most two retries after the first attempt only for known non-acceptance, and human reconciliation for unknown/unfinished outcomes. Test replay, rejection, timeout, crash boundaries, exhaustion and privacy; distinguish provider acceptance from mailbox receipt. Notification failure must not reverse a human transition.

**Forecast:** Second in Efe’s queue. Estimate 5–7 hours for implementation and local checks, with a conditional review-ready target of 26 November. Reforecast after #89 if capacity or review slips. The 18 November target was missed. The merged #127/#154 candidate-code flow retains its separate no-automatic-resend rule.

### EFE-05 — Runtime and integration prerequisites (#75/#102/#126/#127)

**Entry:** Inventory/non-secret handoff preparation only. #158/#159 and #154 are merged into the pinned baseline; the pointer-only assessment reader is already present. Reuse completed code.

**Steps:** Identify controlled setup/index/bootstrap order, API/worker identity boundaries and non-secret reference/version inputs needed by Emirhan. List actual grant/denial evidence still missing. Reconcile Efe's recorded #85/#86 ownership with Emirhan's implementation contribution without changing assignments. Use merged #138/#63 as the baseline and coordinate #111/#178 reconciliation with Barkin and Oguzhan.

**Exit:** Emirhan receives a source-pinned input/missing-evidence register; Umut's eventual #106 handoff requires the trusted origin, matching frontend/API/worker identities, safe synthetic access, readiness and permitted interruption scope. A one-hour inventory does not supply live AWS/Atlas provisioning, privileged tests, deployment or full acceptance.

**Verification:** Controlled setup and own-status guidance: [runtime indexes](../../operations/RUNTIME_INDEX_SETUP.md), [administrator bootstrap](../../operations/ADMIN_BOOTSTRAP.md), [candidate SES runtime](../../operations/CANDIDATE_ACCESS_RUNTIME.md). Actual allowed/denied operations, secret delivery/proxy/logging, cloud/mailbox and worker enablement remain separate owner gates.

### EFE-06 — Testing-report coordination (#76; later release #77)

**Entry:** Coordinate the existing report and its missing evidence; do not create a fictional complete acceptance result.

**Steps:** Give Umut an input/review/submission checklist: UC/FR/NFR mapping, exact source/environment/results, full versus selected BDD, coverage limitations, Emirhan's security/penetration/SonarQube/performance evidence and unresolved behavior. Identify a human report reviewer and submission owner; their acceptance/availability remains pending until recorded.

**Exit:** Testing-report deadline postponed on 19 November from 22 November 23:59 to **29 November 23:59**; actual human submission receipt required by 29 November 23:59 after independent review/PDF consolidation. SonarCloud substitution requires recorded course acceptance. Performance target remains metadata API p95 <= 1 second, 10 concurrent users, five minutes, with AI timing separate. One allocated hour covers coordination only, not writing/testing/submitting the entire report.

**Later gates:** #104 recovery target 26 November, #77 freeze 27 November, #107 independent acceptance 28–29 November and source-only code submission 30 November 23:59. Collect archive SHA-256/inventory/exclusions and matching source/image identities; later capacity is unconfirmed. Keep the final-demo date and retention execution authorization separate.

## Carryover and current evidence

GitHub status was refreshed on 18 November. Runtime and acceptance evidence retain their recorded revisions and environments.

| Scope | Current evidence | Remaining work / owner |
|---|---|---|
| S3 runtime #85 | #137 merged; Kaan acknowledged exact-version reference | Emirhan storage/runtime configuration; Barkin/Umut independent live upload acceptance |
| Pagination #86 | #138 MERGED, approved before merge | Use the merged pagination baseline for #111/#178 contract alignment and UMU-02 independent verification |
| Workflow/scorecards #71 | #87/#88 closed. #63 merged. #111 and #178 open with changes requested | Resolve #173 contract alignment and verify pinned scope/scorecard behavior for #105/#106 |
| Committed-result reader #126 | Pointer-only reads present in pinned main; #126 still OPEN | Reconcile independent acceptance evidence rather than reimplementing the reader |
| Candidate codes #127 | #154 merged; no live acceptance claimed | Emirhan reviewed runtime inputs; Barkin/Umut mailbox/own-status journey |
| Index readiness / locked image #75 | #158/#159 merged into pinned main | Actual Atlas privilege denials, cutover and same-release cloud acceptance |
| AI/worker | #149 merged. #147/#165/#167/#168 have changes requested. #177 draft under #142 | Kaan enforcement/provider/history and corrected evidence. Emirhan entrypoint/release handoff |
| Release composition #102 | #161 draft at `c7310854416b2827b7a6e457c7807c7f1e1a4a78`. Both CI checks passed on that head and the review decision remains CHANGES_REQUESTED | Re-review current head and reconcile #144/#171 evidence before an authorized handoff |
| QA/freeze preparation | #123 open with changes requested. #160 merged as freeze/acceptance procedure | Umut records corrected coverage and independent results. #107 freeze run remains NOT RUN pending frozen candidate and operator evidence |
| Design/bootstrap | #68/#84 CLOSED | Any missing external design submission receipt and actual runtime bootstrap acceptance remain separate |

## Blocker and ownership register

| Existing tracking | Decision / missing input | Resolution owner(s) | Next checkpoint / impact |
|---|---|---|---|
| #78 | Availability, effort range, reviewer and realistic ETA for each critical delivery | Efe collects; each owner confirms their own data | 20 November capacity and reviewer checkpoint. Other owners’ capacity remains unconfirmed |
| #89/#90 | Development may start. Implementation capacity and reviewer availability unconfirmed. Runtime and live verification gates remain open | Efe estimates and reforecasts, Emirhan owns the runtime handoff, Umut verifies independently | Check 20 November. Forecast #89 for 24 November, #90 for 26 November, with the 27 November freeze at risk |
| #146/#98 | Orphan/late-write implementation and operating ownership, safe recovery and acceptance | Efe coordinates Kaan/Emirhan/Umut | Proposal checkpoint 17 November; worker stays disabled pending separate evidence/decision |
| #85/#86 | Recorded Efe assignee versus Emirhan implementation takeover | Efe and Emirhan | Confirm remaining accountability; remote reassignment only with authorization |
| #75/#102/#106 | Identifiable reviewed cloud environment and safe independent test handoff after #144 reconciliation | Emirhan runtime; Efe execution disposition and inputs; Umut acceptance | 19–20 November window blocked. Conditional handoff 23 November 17:00 and verification 24–25 November |
| #103/#76 | Security/tool/performance evidence and course-tool substitution, if proposed | Emirhan supplies; Efe coordinates course decision; Umut reports | Report deadline postponed 19 November to 29 November 23:59 (from 22 November 23:59) |
| #78 / Project #2 | `read:project` scope missing; board read failed | Emirhan Project owner; account owner controls authorization | UNVERIFIED; no present-state inventory or synchronization claimed |

The six-hour capacity table is maintained once in the [plan](../weekly_plan/WEEK_07_PLAN.md#confirmed-capacity-and-proposed-allocation). Its 4.5 hours of planned work and 1.5 hours of reserve leave no Week 7 implementation allocation. Apply one primary task at a time and same-day escalation after one working day of blockage. If a gate cannot be met, record missing behavior, owner, feasible forecast and downstream consequence; do not silently reduce scope or assume an extension.

## Validation, publication and acceptance boundaries

Document-only checks cover local links/anchors, shared IDs, capacity arithmetic, expected statuses, three-file scope, whitespace and append-only preservation of Efe's prior report. Fresh commands/results are in [the report addendum](../efe/WEEK_07_REPORT.md#17-november-2026--del-00-recovery-plan-and-capacity). Planned product/runtime tests above have **NOT RUN** in this task.

The original local preparation task sent no external message/reviewer request and changed no Issue/Project field, acceptance checkbox, CI/security/dependency, resource/data, worker enablement, deployment or course submission. The PM separately authorized commit, normal push and PR creation on 17 November, including independent planning review requests; verify actual source/check/assignment results on that PR. Independent re-review, capacity confirmations and runtime/acceptance evidence remain outstanding. Store future review/acceptance evidence under #78 and the existing component Issues/current-week reports when authorized; this planning approval/publication does not close #78 or authorize a merge.
