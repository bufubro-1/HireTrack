# HireTrack — Week 4 Backlog

**Period / owner:** October 26–November 1, 2026; Efe Emin Uzundemir (PM)<br/>
**Baseline:** [Week 4 team plan](../weekly_plan/WEEK_04_PLAN.md), [Week 3 closure](../closure/WEEK_03_CLOSURE_2026-10-25.md), [personnel plan](../../PERSONEL_PLAN.md), [decision queue](../../decisions.md).<br/>
**Status:** Planned on the integration branch; **awaiting promotion to main**. Issues were opened; Project #2 fields were not accessed or updated from this environment.

> **November 6, 2026 — dated AWS-DOC-01 addendum:** The original GCP targets,
> efforts, and statuses in this backlog are a historical record. The new target
> is AWS; specific services remain open. W4-06 / Issue #26, DEP-01, and
> upload/security dependencies are not closed; current options and acceptance
> gates are in the [AWS transition record](../../architecture/AWS_TRANSITION.md).
> No GitHub Issue/Project update or AWS deployment evidence is claimed.

## 1. Weekly Task List

| Task ID / Title | Requirement / UC | PERT | Owner | Contribution / Review | Priority | Estimated Effort | Target | Dependency / Decision | Status | Issue / Project |
|---|---|---|---|---|---|---:|---|---|---|---|
| W4-01 Auth/RBAC and requisition API | FR-01–03, NFR-03 / UC-01 | D | Efe | Oğuzhan, Umut, Emirhan | P0 | 18 h | Nov 1 | W2-D01/R08; W4-05 | Backlog | [#31](https://github.com/bufubro-1/HireTrack/issues/31); awaiting Project access |
| W4-02 Workflow–auth/requisition alignment | FR-09–16/18 / UC-04/05/08 | D/F | Oğuzhan | Efe, Umut, Barkın, Emirhan | P0 | 15 h | Oct 29 | W2-D01/R08, W2-O02, R-04 | Backlog | [#29](https://github.com/bufubro-1/HireTrack/issues/29); awaiting Project access |
| W4-03 Login/role/requisition UI | FR-01–03 / UC-01 | D | Barkın | Efe, Umut | P1 | 17 h | Nov 1 | W4-01 API | Backlog | [#30](https://github.com/bufubro-1/HireTrack/issues/30); awaiting Project access |
| W4-04 AI job record/error | FR-05–08/18, NFR-06 | E prep | Kaan | Efe, Emirhan, Umut | P1 | 15 h | Nov 1 | PR #23 integration; W3-K01 audit risk | Backlog | [#27](https://github.com/bufubro-1/HireTrack/issues/27); awaiting Project access |
| W4-05 Auth/RBAC/requisition tests | FR-01–03, NFR-03 / UC-01 | D | Umut | Efe, Oğuzhan | P1 | 17 h | Nov 1 | W4-01; QA-W2-001 | Backlog | [#28](https://github.com/bufubro-1/HireTrack/issues/28); awaiting Project access |
| W4-06 Staging and Project evidence | DEP-01, W1-02 | D | Emirhan | Efe, Barkın, Umut | P0 | 17 h | Nov 1 | Atlas secret/network; W4-01/03 | Backlog | [#26](https://github.com/bufubro-1/HireTrack/issues/26); awaiting Project access |

Efforts are estimates and include testing, review, and coordination. New tasks were opened with `Backlog`. `Ready` is used when prerequisites and decisions are evidenced, `In Progress` when work starts, `In Review` while awaiting review/main, `Blocked` when blocked, and `Done` when all acceptance evidence is complete. A merge or fixture PASS alone is not `Done`.

## 2. Task Cards

### W4-01 — Auth/RBAC and Requisition API

**Output:** JWT verification, password hashing, role and requisition/application resource access control, user and requisition creation/publishing APIs; relevant OpenAPI alignment. **Owner:** Efe; Oğuzhan/Umut/Emirhan review. **Entry condition:** W2-D01/R08 manager scope product/API decision; secret values never enter the repository.

**Acceptance:** Missing/invalid token returns `401`, unauthorized role/scope returns `403` (or `404` if an approved concealment policy applies), malformed input returns `422`; authorized requisition creation/publishing works and complies with audit rules. The human-only `Offer`/`Rejected` boundary is preserved. Requires a reviewed PR, OpenAPI, and synthetic API tests.

| Check | Environment | Expected Outcome | Actual Outcome / Boundary |
|---|---|---|---|
| Python 3.12 `pytest tests/requirements/test_nfr03_authentication.py tests/requirements/test_uc01_requisitions.py tests/requirements/test_nfr02_input_validation.py -q` | Running W4-01 API, synthetic identities | 401/201/422 and authorization rejections PASS | Planned; on the Oct 25 baseline these endpoints return `404`, not PASS |
| `pytest tests/test_health.py tests/test_schema_validation.py tests/test_fixtures.py -q` and PR CI | Same head | No regression | Planned; Oct 25 baseline 63 PASS |

**PR/main/Project:** Awaiting PR and review link; awaiting main delivery; [issue #31](https://github.com/bufubro-1/HireTrack/issues/31), Project access tracked with Emirhan. **Acceptance:** pending.

### W4-02 — Workflow–Auth/Requisition Contract

**Output:** Six human transitions, 19 rejection pairs, and manager–requisition resource scope aligned with the auth API; interviewer assignment/scorecard and R-04 notification options presented for shared decision. **Owner:** Oğuzhan; Efe/QA/Barkın/Emirhan review affected areas. **Entry condition:** Shared product/API decision for W2-D01/R08.

**Acceptance:** Authorized human and unrelated manager/AI rejection examples are explicit in the contract and synthetic acceptance; notification content contains no AI score or internal reason. The decision queue contains the proposal/approval distinction, date, and relevant owner evidence. A working transition endpoint is not claimed as an output of this document task.

| Check | Environment | Expected Outcome | Actual Outcome / Boundary |
|---|---|---|---|
| 25-pair / 8-actor fixture and requirement–UC–OpenAPI comparison | Python 3.12, synthetic data | Matrix and authorization boundary aligned | Planned; fixture is not API RBAC evidence |
| PR review by Efe/QA and relevant decision owners | Current head | Dated decision and no open reviews | Pending |

**PR/main/Project:** Awaiting PR and review; awaiting main delivery; [issue #29](https://github.com/bufubro-1/HireTrack/issues/29), Project access tracked. **Acceptance:** pending.

### W4-03 — Login, Role Screens, and Requisition Publishing

**Output:** Login, session expiry, role-based navigation, and requisition creation/publishing UI on the existing React/Vite foundation. **Owner:** Barkın; Efe API review, Umut test review. **Entry condition:** Reviewed auth/requisition response contract from W4-01.

**Acceptance:** Loading, empty, error, authorization denial, and published states are visible; candidates never see AI results. UI role hiding does not count as server RBAC evidence. Live API connectivity is verified against the same commit and real endpoints.

| Check | Environment | Expected Outcome | Actual Outcome / Boundary |
|---|---|---|---|
| `pnpm test`, `pnpm lint`, `pnpm build` | Same Node 22/pnpm as CI | Persona regression and new auth/requisition scenarios PASS | Planned; Oct 25 baseline 44 tests/lint/build PASS |
| Role/session/403 and requisition publishing flow | Synthetic API, then staging | UI and API states aligned | Pending; mock is not live evidence |

**PR/main/Project:** Awaiting PR and review; awaiting main delivery; [issue #30](https://github.com/bufubro-1/HireTrack/issues/30), Project access tracked. **Acceptance:** pending.

### W4-04 — AI Job Record and Error States

**Output:** PDF/AI stage, status, attempt, anomaly, and safe reference records; provider error/timeout and retry examples. **Owner:** Kaan; Efe API review, Emirhan security review, Umut test review. **Entry condition:** [PR #23](https://github.com/bufubro-1/HireTrack/pull/23) merged into integration via `751b456` and AI CI passed; because the free-text audit risk W3-K01 remains open, the safe field boundary is an acceptance condition of this task. Human review was waived by PM decision for PR #23 only; W4-04's own review remains open.

**Acceptance:** Raw CV/prompt/provider response and secrets never enter audit/logs; anomalies and uncertainty are visible to the user. Synthetic error/retry does not duplicate the same job; real candidate data is never sent to a free provider. OpenAPI and tests are aligned.

| Check | Environment | Expected Outcome | Actual Outcome / Boundary |
|---|---|---|---|
| Python 3.12 `pytest tests/ai -q` and relevant new job status tests | Synthetic PDF/mock provider | Safe audit and error scenarios PASS | Planned; PR #23's 67 total tests are at prototype level |
| CI AI step and Docker dependency | Current PR/head | Test/build result on the same commit | Pending |

**PR/main/Project:** [PR #23](https://github.com/bufubro-1/HireTrack/pull/23) merged into integration only; awaiting new PR/human review and main delivery for W4-04; [issue #27](https://github.com/bufubro-1/HireTrack/issues/27), Project access tracked. **Acceptance:** pending.

### W4-05 — Auth/RBAC and Requisition Acceptance Tests

**Output:** Success and 401/403/422 API tests for W4-01; QA-W2-001 requisition check; actual pytest/Behave result report. **Owner:** Umut; Efe and Oğuzhan contract review. **Entry condition:** Working W4-01 endpoints and W2-D01/R08 resource decision.

**Acceptance:** Unauthorized actors or wrong resources are rejected without side effects; actual successes/rejections for the requisition flow are measured. Known failing scenarios are separated from new regressions; missing steps/PENDING are not hidden.

| Check | Environment | Expected Outcome | Actual Outcome / Boundary |
|---|---|---|---|
| `pytest tests/ -q`; `behave tests/bdd/features --format progress` | Python 3.12, API/BDD steps | Relevant auth/requisition acceptance PASS; remaining items counted | Planned; Oct 25 baseline pytest 63 PASS/12 FAIL, Behave 1 PASS/1 FAIL/40 ERROR |
| QA-W2-001 | Real requisition endpoint | 401 when token is missing | Pending; baseline response is 404 |

**PR/main/Project:** Awaiting PR and review; awaiting main delivery; [issue #28](https://github.com/bufubro-1/HireTrack/issues/28), Project access tracked. **Acceptance:** pending.

### W4-06 — Staging and Project Evidence

**Output:** SHA-tagged Cloud Run API/Firebase Hosting staging, Secret Manager/Atlas connection, and Project #2 evidence. **Owner:** Emirhan; Efe backend/secret review, Barkın frontend review, Umut QA review. **Entry condition:** New identity and network/secret delivery for DEP-01 verified in an authorized environment; requires deployable output from W4-01/03.

**Acceptance:** Deployment with least-privilege IAM and same-commit artifacts; connected `/v1/health` returning `ok/connected`, frontend route/API response, deploy run URL, and access evidence. Secrets or full URIs never enter reports/issues. If the Project cannot be updated, the access blocker and items to be migrated are recorded.

| Check | Environment | Expected Outcome | Actual Outcome / Boundary |
|---|---|---|---|
| CI/deploy run, authenticated staging health, Firebase route | GCP/Atlas/Firebase, synthetic data | Successful deploy matching SHA and `ok/connected` | Planned; no live connected health evidence as of Oct 25 |
| Project #2 items #26–#31 and carry-over tasks | Emirhan admin access | Task and evidence links up to date | No Project management tool in this environment; no update is claimed |

**PR/main/Project:** Awaiting PR/review and main delivery; [issue #26](https://github.com/bufubro-1/HireTrack/issues/26), Project import with Emirhan. **Acceptance:** pending.

## 3. Carry-Over and Deferred Work

| Original Task / Source | Origin Week | Carry-Over Reason | Owner | Remaining Output / Target |
|---|---|---|---|---|
| [PR #23](https://github.com/bufubro-1/HireTrack/pull/23), Kaan prototype | 3 | Merged into integration via `751b456`; audit safety and `main` delivery remain open | Kaan | Safe field boundary in W4-04; Oct 27 review |
| W2-D01/R08, W2-O02, R-04 | 2–3 | No shared product/API/QA decision | Efe and relevant decision owners | W4-01/02; Oct 27 decision record |
| QA-W2-001 | 2–3 | Requisition endpoint returns `404` | Umut | Real 401 test in W4-05; Nov 1 |
| DEP-01, R-02, W2-D02/D03 | 2–3 | Atlas/secret, retention, and upload security remain open | Efe/Emirhan | Connection in W4-06; relevant decision queue, Oct 29 |
| W1-02 Project evidence link | 1–3 | Project access and item mapping not verified | Emirhan | #26–#31 and prior tasks; Nov 1 |

PR #21 is closed and unmerged; its product preferences are not applied as shared approvals. Live application/upload, Gemini/embedding, real scorecard, and notification provider integration belong to later weeks in the personnel plan or open decisions; they are not pre-counted as Week 4 achievements.

## 4. Blockers and Shared Decisions

| ID | Question / Proposal | Affected Task | Resolution and Required Approval | Target / Status |
|---|---|---|---|---|
| W2-D01/R08 | Relevant manager and resource authorization | W4-01/02/05 | Efe + Oğuzhan; Umut test | Oct 27, open |
| W2-O02 | Assignment, score, and revision lifecycle | W4-02/03 | Efe + Oğuzhan; Barkın/Umut | Oct 27, open |
| R-04 | Notification retry/outbox and safe content | W4-02 | Oğuzhan + Emirhan; Efe/Umut | Oct 29, open |
| W2-D04/D05, PR #23 | PDF/API and audit free-text safety | W4-04 | Kaan decision; Efe/Emirhan/Umut review | Oct 27, open |
| W2-D02/D03, R-02, DEP-01 | Upload secret, retention, and Atlas/staging | W4-01/06 | Efe + Emirhan; Kaan/Umut impact review | Oct 29, open |

The primary record is the [shared decision queue](../../decisions.md). Proposals are not approvals; no API or security rule is finalized without approval evidence.

## 5. Per-Person Capacity

| Member | Limit | Task | Estimated Total | Decision |
|---|---:|---|---:|---|
| Efe | 15–20 h | W4-01 | 18 h | Includes PM/review; portion above 15 h carries confirmation risk |
| Oğuzhan | 15–20 h | W4-02 | 15 h | Includes decision and review |
| Barkın | 15–20 h | W4-03 | 17 h | API wait risk; portion above 15 h carries confirmation risk |
| Kaan | 15–20 h | W4-04 | 15 h | Includes resolving open audit risk and W4-04 review |
| Umut | 15–20 h | W4-05 | 17 h | Includes testing and review; portion above 15 h carries confirmation risk |
| Emirhan | 15–20 h | W4-06 | 17 h | Includes staging/Project and review; portion above 15 h carries confirmation risk |

## 6. October 25 GitHub Tracking Log

| Task / PR | Action and Verified Outcome | Reviewer / Project | Next Step |
|---|---|---|---|
| W4-01–06 | Existing issue search had no W4 matches; [#31](https://github.com/bufubro-1/HireTrack/issues/31), [#29](https://github.com/bufubro-1/HireTrack/issues/29), [#30](https://github.com/bufubro-1/HireTrack/issues/30), [#27](https://github.com/bufubro-1/HireTrack/issues/27), [#28](https://github.com/bufubro-1/HireTrack/issues/28), [#26](https://github.com/bufubro-1/HireTrack/issues/26) created with open `Backlog` initial state | No review/approval written on behalf of others; Project not updated | Emirhan maps items to Project #2 or records the access blocker |
| [PR #23](https://github.com/bufubro-1/HireTrack/pull/23) | Original `main` target and diff recorded, and the same PR retargeted to the integration branch; source `80c040f`, target `fe7a612` | Efe, Emirhan, and Umut requests were already present; no completed review | Per-PR PM decision after audit safety, AI CI, and current head review |
| [Integration PR #32](https://github.com/bufubro-1/HireTrack/pull/32) | Document/CI commit `ee79a1a` pushed to the remote integration branch; [CI run 40212602477](https://github.com/bufubro-1/HireTrack/actions/runs/40212602477) PASS, AI step SKIPPED on baseline source | Reviews requested from Kaan, Oğuzhan, Barkın, Umut, and Emirhan; awaiting results; Project not updated | Current PR head CI and final PM approval; awaiting promotion to main |
| [PR #23](https://github.com/bufubro-1/HireTrack/pull/23) merge addendum | Acceptance for `80c040f` and human review waiver for this PR only in PM chat; GitHub merge `751b456`; [CI run 40213163912](https://github.com/bufubro-1/HireTrack/actions/runs/40213163912) PASS including AI | No GitHub human review created; Project not updated | Audit W3-K01 and W4-04 remain open; PR #32 final `main` review/approval is separate |
| [PR #32](https://github.com/bufubro-1/HireTrack/pull/32) final gate | [CI run 40213447741](https://github.com/bufubro-1/HireTrack/actions/runs/40213447741) PASS including AI for `0ec779d`; PM instructed **wait for review, do not merge to main** in this conversation | Five reviewer requests open; no human review; Project not updated | Re-verify current head/target after review and obtain separate final PM approval; issues remain open |

As actual PR/merge, CI, Project, and acceptance evidence arrives, dated rows are appended to this file without deleting prior records. Issues requiring main delivery are not closed before the final integration PR is merged.
