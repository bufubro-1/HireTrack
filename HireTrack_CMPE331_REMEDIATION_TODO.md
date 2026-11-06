# HireTrack — CMPE331 Remediation Roadmap & TO-DO

**Status:** Draft for team review — no repository or GitHub changes authorized by this file<br/>
**Prepared:** 2026-10-28<br/>
**Evidence baseline:** Codex read-only audit of local `main` at `9aa5c14` (2026-10-28). Cached `origin/main` matched at audit time; live remote state was **not** fetched.<br/>
**Source:** `CMPE331 Software Engineering Project Audit` (provided by the team).<br/>
**Purpose:** A durable task list to guide phased improvements, preserve existing work, and collect course evidence.

> **Critical distinction:** An audit finding is not proof that a live GitHub or cloud setting is absent. Mark uncertain items **UNVERIFIED** until someone with access checks them. Keep historical course evidence and existing branch work; no automated deletion, reset, force-push, merge, or deployment.

## How to use this checklist

- Use `- [ ]` pending, `- [x]` complete; keep a dated evidence link or commit/PR with each completed task. Do **not** mark a task complete just because an agent generated code or a config file exists.
- Each task has an ID, priority, source finding(s), prerequisites, acceptance evidence, and a suggested role. Assign a **named owner** in GitHub Projects before executing it; the roles below are suggestions, not new assignments.
- Open one GitHub Issue per independently deliverable task (or small cluster). Link **Issue → task branch → PR → checks/review → acceptance evidence**.
- Perform small changes through short-lived PR branches. Require a human reviewer independent of the implementer. Do not let an agent autonomously push, merge, or change repository settings.
- Do not replace course-specific reports or alter prior historical facts; add dated status updates and cross-links.
- Refresh this plan after each phase. Record `Owner`, `Status`, `Evidence`, and `Blocked by` in the GitHub Project rather than duplicating changing statuses everywhere.

## Priority and sequencing

| Priority | Meaning | Order |
|---|---|---|
| P0 | Immediate safety or authorization control; investigate/contain before connecting real data or shipping | Immediately |
| P1 | Required for trustworthy collaboration, functioning vertical slice, or course acceptance | As soon as dependencies permit |
| P2 | Workflow simplification and engineering hardening | After baseline controls |
| P3 | Optional; only if time allows and justified | Last |

**Safety gate:** Before enabling production-like candidate data, live AI integrations, or automatic deployment, close or explicitly mitigate P0 risks and obtain responsible human approval.

---

## Phase 0 — Establish a verified baseline (do this first)

**2026-10-31 scope decision:** The user will handle GCP and staging deployment verification later. Keep those tasks unchecked and **DEFERRED / UNVERIFIED**; continue the GitHub-only Phase 0 work separately. Deferral does not constitute acceptance of the original Phase 0 criteria or authorize deployment.

### HT-001 · Verify live GitHub state [P1] — Audit F03/F05/F06/F07
- [x] Obtain authorized repository read access. Evidence: [Phase 0 baseline](docs/reports/efe/PHASE_0_BASELINE_2026-10-28.md); rechecked 2026-10-31.
- [x] Obtain Project #2 read access. On 2026-10-31 the user installed and authenticated `gh` with `read:project`; [baseline evidence](docs/reports/efe/PHASE_0_BASELINE_2026-10-28.md).
- [x] Record current default branch SHA, upstream state, open PRs, reviews and accessible Actions checks. Evidence: [Phase 0 baseline](docs/reports/efe/PHASE_0_BASELINE_2026-10-28.md); main push CI verified 2026-10-31.
- [ ] Verify effective branch protection/rulesets and bypasses: main branch API reports protection disabled, while detailed protection and ruleset queries returned 403; see [baseline](docs/reports/efe/PHASE_0_BASELINE_2026-10-28.md).
- [x] Check Project #2 accessibility, issue/PR status and permissions. The project is readable and writable; Week 4 issues #26–#31 were linked on 2026-10-31. [Baseline and update](docs/reports/efe/PHASE_0_BASELINE_2026-10-28.md).
- [ ] **DEFERRED — user to handle later:** Check staging environment approvals, deployment history and GCP identity/OIDC trust conditions with the authorized admin.
- **Suggested owner:** PM + GitHub/DevOps responsible teammate.
- **Acceptance:** Dated, linkable baseline inventory, including explicit `UNVERIFIED` entries for unavailable settings. Do not expose credentials.

### HT-002 · Inventory old branches and preserve unique work [P1] — F07
- [x] Compare local, remote and open-PR branches against freshly verified `main` using read-only commands. [Inventory](docs/reports/efe/PHASE_0_BASELINE_2026-10-28.md), rechecked 2026-10-31.
- [x] Record available owners, latest commits, divergent commits, open PR and preservation assessment for personal and PM integration branches. [Inventory and disposition](docs/reports/efe/PHASE_0_BASELINE_2026-10-28.md); unidentified owner explicitly recorded.
- [ ] Owner confirmations and signatures remain unavailable. At the user's direction the preservation assessment proceeded without waiting; this is not evidence of owner approval.
- [x] Preserve all branches during this inventory: no branch deletion, shared-history rebase, force-push, or merge. [Evidence](docs/reports/efe/PHASE_0_BASELINE_2026-10-28.md).
- **Suggested owner:** PM + all branch owners.
- **Dependencies:** HT-001.
- **Acceptance:** Branch preservation/migration table signed off by affected owners.

### HT-003 · Align scope and approve working agreement [P1] — F03/F08
- [ ] Hold a brief team decision meeting: target Git flow, approvals, PR requirements, exception handling, and who may administer GitHub.
- [ ] Record decision, trade-offs, and date in the existing decision log; preserve older entries.
- [ ] Confirm assignment of at least one technical and one management duty to each teammate, as required by the course.
- **Suggested owner:** PM / full team.
- **Dependencies:** HT-001.
- **Acceptance:** Approved written decision and owner table. No unapproved policy switch.

---

## Phase 1 — Safety, change control and reliable visibility

### HT-010 · Contain unrestricted AI audit text [P0] — F02
- [ ] Inspect `backend/app/ai/audit.py` and decision `W3-K01` with the named responsible teammates.
- [x] Confirm that free-form anomaly text can contain synthetic sensitive-looking data: the unmodified builder copied the input into its event. [Dated evidence](docs/reports/efe/WEEK_04_REPORT.md).
- [ ] Identify where audit events are logged, retained, or transmitted; no production path has been verified. Do not use real candidate data for testing.
- [ ] Define allowlisted structured event fields or redaction/validation appropriate to the existing data-minimization boundary.
- [ ] Implement as a small reviewed PR only after responsible owners approve the design. Draft boundary implemented in [PR #34](https://github.com/bufubro-1/HireTrack/pull/34); Kaan (`kaant7`) requested as reviewer, review and approval pending.
- [x] Test rejection of **synthetic** email-, CV- and provider-response-like anomaly text, including that errors do not echo it. [Test results](docs/reports/efe/REMEDIATION_REPORT_2026-10-31.md); other fields and actual logs/storage remain unverified.
- [ ] Verify that logs and stored audit records exclude prohibited data end to end.
- **Suggested owner:** Backend/AI owner + security reviewer.
- **Dependencies:** HT-003 for implementation authorization; investigation can begin immediately.
- **Acceptance:** Documented threat scenario, approved boundary, passing negative tests, reviewed PR, and closed/updated W3-K01.

### HT-011 · Enforce human-reviewed PR change control [P1] — F03
- [ ] Confirm live branch protection/rulesets before making changes.
- [ ] Agree on minimum reviewer expectation, required checks, and how exceptional/emergency changes are authorized and documented.
- [ ] Disable direct normal-path changes to `main` where GitHub plan/permissions allow; record limitations if not possible.
- [x] Inspect PR #22/#23 review records and document the historical exceptions without rewriting history. [Decision record](docs/decisions.md); checked 2026-10-31.
- [ ] Close remaining change-control and audit gaps; independent review and enforced protection remain outstanding.
- **Suggested owner:** PM + repository admin.
- **Dependencies:** HT-001, HT-003; HT-014 for final check names.
- **Acceptance:** Screenshot/settings record or API evidence of current protection and an example PR demonstrating review + checks; exceptions documented.

### HT-012 · Rewrite root `AGENTS.md` safely [P1] — F08
- [ ] Preserve useful existing privacy, RBAC, testing, requirement traceability, human review, and AI-error-evidence guidance.
- [ ] Add explicit **no autonomous push/merge/force-push/reset/branch deletion**, no direct `main` changes, and no destructive commands without specific human authorization.
- [ ] Specify task scope: no unrelated edits, no new dependencies or material architecture changes without proposal/approval.
- [ ] Specify testing/validation expectations, failure reporting, review handoff and prohibition on falsely claiming acceptance.
- [ ] Replace personal-branch/weekly-merge instructions only after HT-003 agreement; fix misleading weekly-plan example path.
- [ ] Add nested `AGENTS.md` only when backend/frontend/docs need distinct, nonduplicative instructions.
- **Suggested owner:** PM + one backend and one frontend reviewer.
- **Dependencies:** HT-003, HT-011 policy decisions.
- **Acceptance:** Peer-reviewed PR; no contradictory permissions; one worked example of an agent handoff that requests approval rather than merging.

### HT-013 · Restore GitHub Project issue-to-PR traceability [P1] — F06
- [x] Resolve Project #2 access blocker. The user authorized `project` scope; read and write were verified on 2026-10-31. [Project evidence](docs/reports/efe/PHASE_0_BASELINE_2026-10-28.md).
- [x] Add or validate owner, priority, state, requirement ID, issue, linked PR, evidence and blocker fields. `Requirement ID` was created and populated for #26–#31; other fields were already present. [Project update](docs/reports/efe/PHASE_0_BASELINE_2026-10-28.md).
- [x] Verify Week 4 tasks have existing issues #26–#31; avoid duplicate tickets. All six were linked to [Project #2](https://github.com/users/bufubro-1/projects/2) on 2026-10-31; no new issues were created.
- [x] Record completion criteria requiring accepted deliverable, review, relevant tests and linked evidence. [Personnel plan](docs/PERSONEL_PLAN.md), weekly completion criteria; 2026-10-31 review. Applying and verifying them on the board remains open.
- **Suggested owner:** GitHub Project/DevOps owner + PM.
- **Dependencies:** HT-001, HT-003.
- **Acceptance:** Project board visibly tracks at least one task from issue through accepted PR with test evidence.

### HT-014 · Make PR checks meaningful [P1] — F04/F10
- **Review:** Selected checks and local PR template are included in [draft PR #35](https://github.com/bufubro-1/HireTrack/pull/35); CI enforcement and acceptance remain open.
- [x] Record which existing CI steps run (`frontend` test/lint/build; selected `backend` tests). Evidence: [Week 4 report](docs/reports/efe/WEEK_04_REPORT.md) and [main CI](https://github.com/bufubro-1/HireTrack/actions/runs/40308043322).
- [x] Record supported checks separately from planned/failing tests. On 2026-10-31 the local full backend suite reported 116 passed and 12 missing-endpoint failures; BDD reported 1 pass, 1 failure and 40 errors. [Test evidence](docs/reports/efe/REMEDIATION_REPORT_2026-10-31.md). Required-check configuration and review remain open.
- [ ] Define required checks that reliably run for **implemented behavior**, and document known gaps.
- [x] Add a minimal PR template with issue/requirement, test results, risks, screenshots or API evidence as relevant, and AI-use disclosure: [.github/pull_request_template.md](.github/pull_request_template.md) is prepared locally; review and acceptance remain pending.
- **Suggested owner:** QA + DevOps owners.
- **Dependencies:** HT-001, HT-003; coordinate HT-011 required-check names.
- **Acceptance:** Example PR with successful relevant checks, explicit incomplete coverage, reviewer approval, and traceable acceptance criteria.

### HT-015 · Validate staging deployment trust and CI gating [P1] — F05
**Status: DEFERRED — user will handle GCP/staging work later.** All items remain unchecked; existing deployment safety gates and dependencies remain in effect.
- [ ] Inspect `deploy-staging.yml`, live environment approvals, cloud OIDC trust and least-privilege IAM with authorized owners.
- [ ] Require that the **same commit SHA being deployed** has passed agreed checks, either by workflow dependency or equivalent verified gate.
- [ ] Restrict manual dispatch and deployments as appropriate; keep secrets out of logs.
- [ ] Record staging URL/revision (if accessible), health/smoke results, deployment approval and rollback procedure.
- **Suggested owner:** DevOps owner + repository/cloud admin.
- **Dependencies:** HT-001, HT-011, HT-014; working cloud access.
- **Acceptance:** One evidenced staging deployment of a verified SHA; if impossible, a blocker and reproducible verification procedure.

---

## Phase 2 — Simplify branching and deliver a working product slice

### HT-020 · Adopt short-lived task branches (GitHub Flow) [P2] — F07
- [ ] Confirm the team's chosen model: `main` as stable baseline, `feat/<issue>-...`, `fix/<issue>-...`, `docs/<issue>-...` (illustrative names, adjust to team convention).
- [ ] Create new task branches from the **verified current `main`**, not old personal branches.
- [ ] Use small PRs with review and checks; update branch as needed without rebasing colleagues' shared commits.
- [ ] Retain old personal/integration branches until HT-002 confirms unique work has been merged or safely preserved and owners explicitly approve any cleanup.
- [ ] Update team docs and `AGENTS.md` to match the adopted process.
- **Suggested owner:** PM + all contributors.
- **Dependencies:** HT-002, HT-003, HT-011, HT-012.
- **Acceptance:** Two representative task-based PRs integrated with human review; no work lost; explicit old-branch disposition register.

### HT-021 · Implement one authenticated end-to-end vertical slice [P1] — F01
- **Review:** [Draft PR #35](https://github.com/bufubro-1/HireTrack/pull/35) requests frontend, QA and DevOps review; production security gaps and integration evidence remain open.
**Local partial progress:** Login, active-user JWT verification, recruiter/admin draft creation and publication, public published-job listing, and live UI have been implemented. Real local MongoDB and Chromium tests passed with synthetic records. Rate limiting, audit API integration, contract reconciliation and reviewed acceptance remain pending. See the [remediation report](docs/reports/efe/REMEDIATION_REPORT_2026-10-31.md).
- [x] Choose a **small** genuine applicant-tracking scenario and document its requirements and acceptance criteria: FR-01/02 recruiter draft creation and publication, authorization, public visibility and persistence. [Report](docs/reports/efe/REMEDIATION_REPORT_2026-10-31.md), 2026-10-31; human acceptance remains open.
- [ ] Implement corresponding FastAPI business endpoint(s) matching the versioned contract or document a reviewed contract adjustment.
- [x] Implement **server-side** authentication and authorization for the scenario, including deny cases; frontend UI restrictions alone do not count. Synthetic 401/403/expiry tests passed on 2026-10-31; [evidence](docs/reports/efe/REMEDIATION_REPORT_2026-10-31.md). Security review and rate limiting remain open.
- [x] Insert and retrieve **synthetic** records with a real local MongoDB; API reads survived an application restart. [Test evidence](docs/reports/efe/REMEDIATION_REPORT_2026-10-31.md), 2026-10-31. Insertion was performed by the test, not through an API; the end-to-end acceptance criterion remains open.
- [ ] Connect React frontend to the real API and turn off mock mode only for the tested path. Local Chromium with `VITE_USE_MOCKS=false` passed the selected path; mock-mode isolation for all other paths and review remain open.
- [x] Add end-to-end/integration evidence for happy path, unauthorized/forbidden actions, validation errors and persistence. Chromium plus API integration tests passed with synthetic data on 2026-10-31; [report](docs/reports/efe/REMEDIATION_REPORT_2026-10-31.md). Human acceptance remains open.
- **Suggested owner:** Backend + frontend + QA owners.
- **Dependencies:** Approved role/resource-scope decisions, HT-010 risk mitigated before real data, HT-014 basic checks.
- **Acceptance:** Demo of real frontend → API → database flow with passing synthetic acceptance tests and review; no assertion that the rest of the product is complete.

### HT-022 · Expand behavior-level testing and course QA evidence [P1] — F04/F10
- **Review:** [PR #36](https://github.com/bufubro-1/HireTrack/pull/36) records the current test evidence and pending cases for QA review; remaining matrix and nonfunctional evidence are not complete.
- [ ] Catalogue failing full-suite cases and undefined Behave steps from the historical Week 3 report; rerun only in an authorized working environment and retain new dated results. Re-run results are recorded in the [remediation report](docs/reports/efe/REMEDIATION_REPORT_2026-10-31.md); QA review and detailed case traceability remain pending.
- [x] Add unit, integration and BDD tests for currently implemented health and requisition behavior. Six `@automated` BDD scenarios passed on 2026-10-31; [report](docs/reports/efe/REMEDIATION_REPORT_2026-10-31.md). Remaining feature scenarios and QA acceptance remain open.
- [ ] Keep pending feature scenarios visibly marked as pending, not passing.
- [ ] Record functional tests mapped to requirements, negative/security tests, non-functional/performance evidence, coverage interpretation and SonarQube findings as required by course deliverables.
- **Suggested owner:** QA lead with feature owners.
- **Dependencies:** HT-014, HT-021 for vertical-slice acceptance.
- **Acceptance:** Dated test matrix with explicit pass/fail/pending states and links to reproducible CI runs or test logs.

### HT-023 · Reproducible backend dependencies and basic checks [P2] — F09
- **Review:** The local Python 3.12 lock and selected CI checks are proposed in [draft PR #35](https://github.com/bufubro-1/HireTrack/pull/35); container alignment and dependency review remain open.
- [ ] Select an appropriate lock/constraint mechanism for the backend rather than relying only on broad dependency ranges. A Python 3.12 hash-locked file is prepared locally; dependency review remains pending.
- [ ] Ensure clean-environment reproducibility (document Python version and install command). Local Python 3.12 clean install and focused tests passed; CI evidence and container alignment remain pending.
- [x] Run dependency vulnerability inspection: `pip-audit` identified PYSEC-2026-1845 in pytest 8.4.2; local lock now uses 9.2.0 and re-scan reports no known vulnerabilities. [Evidence](docs/reports/efe/REMEDIATION_REPORT_2026-10-31.md); automated CI inspection and review remain pending.
- [ ] Add proportionate backend lint/static checks and automated dependency inspection; balance false positives and effort.
- [ ] Agree on dependency-change approval rules and update developer setup docs.
- **Suggested owner:** Backend + DevOps owners.
- **Dependencies:** HT-012; coordinate HT-014.
- **Acceptance:** Reproducible CI install, documented check output and reviewed dependency baseline.

### HT-024 · Keep current-status and AI-process evidence [P2] — F11 / course
- [ ] Create one dated, current status reference that links to live GitHub Project/issues and known blockers; preserve weekly historical reports as historical.
- [ ] For substantive AI-assisted PRs, document model/tool, task, reviewed output, important corrections, tests, and human acceptance without sharing sensitive prompts/data.
- [ ] Separate **AI used to develop software** from the application's AI/PDF features; prepare evidence for the course AI-pipeline presentation.
- [ ] Update cross-references in the charter, decision records, acceptance notes and final submission checklist.
- **Suggested owner:** PM + all members.
- **Dependencies:** HT-013.
- **Acceptance:** Current dated status and at least two concrete, reviewed AI-development examples linked to PRs.

---

## Phase 3 — Optional (only after core work)

### HT-030 · Evaluate additional automation [P3]
- [ ] Consider dependency update bots, preview environments, extra observability, or richer security scanning **only if** actual project bottlenecks justify them.
- [ ] Record time/cost/maintenance trade-offs and reject unnecessary tools.
- **Dependencies:** Phases 1–2 stable.
- **Acceptance:** Documented go/no-go decision, not tool-count growth.

---

## Coursework checkpoints (confirm against official deadlines)

The audit **reports** the following dates; confirm them against current instructor/learn.bilgi announcements before treating them as definitive:

- [ ] **2026-11-15 — Design deliverable:** align architecture/API/role decisions, versioned design artifacts and PR evidence.
- [ ] **2026-11-22 — Testing deliverable:** prioritize HT-022, functional/nonfunctional evidence, security/performance/coverage/SonarQube documentation.
- [ ] **2026-11-30 — Codebase deliverable:** prioritize HT-021 integrated product behavior, CI, documented deployment and PR review trail.
- [ ] Final AI pipeline presentation: confirm date; retain Codex/agent workflow examples, human corrections and risk decisions.

## Decision log needed before implementation

- [ ] **D-01:** Approve or revise GitHub Flow and naming; specify release/deployment expectations.
- [ ] **D-02:** Approve branch protection, PR reviewer count, required checks, emergency exceptions and admin owner.
- [ ] **D-03:** Approve agent Git permissions, dependency and architecture approval boundaries.
- [ ] **D-04:** Approve safe AI audit event schema, logging/retention limits and W3-K01 disposition.
- [ ] **D-05:** Approve scope of the first vertical slice, role/resource authorization model and owners.

## Dependencies at a glance

```text
HT-001 ─┬── HT-002 ────────────────┐
        ├── HT-003 ─┬─ HT-011 ────┬─┴─ HT-020
        │           ├─ HT-012 ────┘
        │           ├─ HT-013 ─────── HT-024
        │           └─ HT-010 (P0 risk resolution)
        └── HT-014 ─┬─ HT-015 (with HT-011)
                    ├─ HT-021 (with role decisions, HT-010)
                    └─ HT-022 (with HT-021)
HT-012 ─── HT-023
```

## Completion criteria for the overall remediation

- [ ] Team-approved workflow and `AGENTS.md`, with no autonomous destructive Git operations.
- [ ] Verified PR review, CI checks, branch rules and documented exceptions.
- [ ] Existing branch work preserved; task-based branches used for new work.
- [ ] Active GitHub Project and complete issue-to-PR-to-evidence traceability.
- [ ] At least one authenticated, authorized, persistent real API/UI path demonstrated with synthetic data.
- [ ] AI audit data-minimization risk mitigated, tested and signed off by owners.
- [ ] Reproducible quality checks and accurate functional/nonfunctional course testing evidence.
- [ ] Staging deployment verified or honestly reported blocked with exact reasons.
- [ ] AI-assisted development process and human corrections documented for the course presentation.

## Update log

| Date | Updated by | Change | Related PR/Issue |
|---|---|---|---|
| 2026-10-28 | Initial draft | Converted read-only Codex audit findings F01–F11 into a phased, dependency-aware checklist | Not yet assigned |
| 2026-10-31 | User direction | Deferred GCP/staging verification and HT-015 for later; tasks remain unchecked and unverified | Not yet assigned |
| 2026-10-31 | Phase 0 verification | Rechecked repository, PR #33 and branch inventory; marked evidenced substeps complete and retained access and approval gaps | [Baseline](docs/reports/efe/PHASE_0_BASELINE_2026-10-28.md) |
| 2026-10-31 | Evidence reconciliation | Marked individually verified audit, PR-history, issue, test-reporting and local MongoDB substeps; review and full task acceptance remain open | [Remediation report](docs/reports/efe/REMEDIATION_REPORT_2026-10-31.md) |
| 2026-10-31 | Project access | Linked existing W4 issues #26–#31, populated owner/week/priority/requirement/blocker, kept all Todo; GCP work remains deferred | [Project #2](https://github.com/users/bufubro-1/projects/2) |

---

**Guardrail for Codex:** This document is a planning artifact, **not authorization to execute** its unchecked items. Before any action, propose the single selected task, expected files/commands, validation plan, risk and required human approvals. Then wait for explicit approval for implementation and any GitHub/cloud changes.


## Governance follow-up (proposed)

- [ ] Team: record the GitHub Flow agreement and its participants in the shared decision record; agree remaining naming and release details, and preserve existing branches until their disposition is approved.
- [ ] Team and administrator: verify owner identities and permissions, decide CODEOWNERS and review rules, and establish a private security reporting contact.
- [ ] Team: review dependency update proposals and ADR and skill guidance; verify live GitHub behavior separately.

These tasks do not resolve F01–F11 or imply acceptance.

**Current clarification:** The user reports that the team approved GitHub Flow. D-01 remains open for recording decision evidence and any remaining naming and release details; HT-020 acceptance and existing branch disposition still require verification.
