# HireTrack — Remaining Delivery To-Do

**Prepared:** 16 November 2026 · **Period:** 16–30 November 2026 · **Timezone:** Europe/Istanbul

**Plan owner:** Efe Emin Uzundemir (`@bufubro-1`).

**Status:** Working delivery checklist prepared at Efe's request. The user requested a reduced contribution from Oğuzhan. Dates below are planning targets, not verified capacity, implementation completion or acceptance. Component owners must confirm availability and delivery estimates. Existing Issue ownership is recorded separately from proposed checklist responsibility where they differ.

## 1. Evidence baseline and operating boundaries

- The preceding read-only assessment verified GitHub and local `main` at `0b75b4b0b82faaeefbdc0d0b2d104e3de29099c7`. Open Issues, PR reviews, Project #2 and existing reports were inspected on 16 November. This document does not imply a new runtime test or live AWS inspection.
- [DEL-00 / #78](https://github.com/bufubro-1/HireTrack/issues/78) provides the current delivery task structure and gates. The older [project plan](docs/PROJECT_PLAN.md), [personnel plan](docs/PERSONEL_PLAN.md) and PERT/Gantt remain historical planning inputs where superseded by dated decisions. This checklist does not silently rewrite their canonical status or earlier evidence.
- Requirements remain [UC01–UC08](docs/requirements/USE_CASES.md), [functional/non-functional requirements](docs/REQUIREMENTS.md), the [OpenAPI contract](api/openapi.yaml) and accepted design decisions. No feature is silently removed to meet a date.
- Preserve the accepted Stockholm region (`eu-north-1`), same-host course-demo deployment and synthetic-only data boundary. AI remains advisory and must never initiate `Offer` or `Rejected` transitions.
- PR #62 has TA approval and is merged; #68 is closed. Do not recreate the design report. Record any outstanding external submission receipt separately; merge alone does not prove Learn submission.
- Completed workflow/scorecard backend, candidate-access APIs, candidate-status/admin screens, SDK/client factories and pointer-only assessment reads must be reused. Their integrated/live acceptance can remain open without reopening implementation unnecessarily.
- Checklist identifiers below are local planning references, not new GitHub Issues. Reuse existing delivery Issues and preserve historical/remediation checkboxes. Completion requires linked evidence, not merely a checked box here.
- This file authorizes no remote changes, branches, commits, merges, dependency/CI/security changes, cloud execution, worker enablement, cleanup/deletion or external submission. Each retains its applicable authorization and human review requirements. The requested local document is the only change made by this task.

## 2. Delivery gates and recovery rules

| Gate | Target | Accountable owner | Required exit evidence / response if unmet |
|---|---|---|---|
| D1 — Confirm capacity and recover the plan | 16 Nov | Efe; estimates from all active owners | Named current implementer, reviewer, remaining effort range, available hours, first blocker and ETA for every critical task. Record variance from missed 13–15 Nov targets without backdating. |
| D2 — Runtime readiness checkpoint | 17 Nov | Emirhan; Efe/Kaan/Barkın inputs | Reviewable host/release/worker package, exact origin, source/image identities, configuration/permission gaps and scoped execution decision. If live readiness is unavailable, publish the missing inputs and impact on D3/D4 that day. |
| D3 — Feature and integration gate | 18 Nov | Efe; each component owner | All committed behavior and matching UI integrated, reviewed and checked; explicit disposition and revised forecast for every unmet item. Partial features and documentation decisions do not count as completion. |
| D4 — Cloud and non-functional acceptance | 19–20 Nov | Umut for acceptance; Emirhan for environment/quality evidence | Same-release synthetic journeys, negative/failure cases, security/penetration, Sonar and performance results. If environment is blocked, retain NOT RUN/UNVERIFIED and escalate report impact immediately. |
| D5 — Testing report | Submission 29 Nov 23:59 *(updated 19 Nov from 22 Nov 23:59)* | Umut for report; Efe for submission coordination | Reviewed English report/PDF with requirement mapping, coverage interpretation, actual results/limits and human submission receipt. Reserve consolidation and independent review ahead of 29 Nov 23:59. |
| D6 — Peer assessment | 24 Nov | Each member | Complete through the private course route; do not collect private scores in the repository. |
| D7 — Recovery rehearsal | 26 Nov | Emirhan; Umut observes | Actual recovery of a documented known-good integrated release, image/source identities and compatible-data verification. A process restart or old smoke image is insufficient. |
| D8 — Code freeze | 27 Nov | Efe; Umut verifies | Full source SHA, timestamp, blocker disposition, regression results and reviewed release identities. Any later fix invalidates affected evidence and needs a new candidate/check. |
| D9 — Final independent acceptance | 28–29 Nov | Umut; all component owners support | Deployed journeys, archive/source/image reconciliation, rollback evidence and independent human acceptance. |
| D10 — Code submission | 30 Nov 23:59 | Efe | Source-only ZIP, SHA-256, inventory/exclusions, release references and actual human Learn submission receipt. |

**Scheduling rule:** Keep one primary implementation task per person and reserve approximately 25% of confirmed capacity for review, tests and rework. Task counts are not effort estimates. The older 15–20 hours/person/week assumption is not fresh availability evidence. Efe sequences audit, notification and coordination work rather than treating them as simultaneous. Emirhan sequences host/release, worker and quality work explicitly.

**Escalation rule:** At the daily 15-minute check, report delivered behavior, PR/SHA, actual result, blocker age and next handoff. A blocker lasting one working day triggers same-day PM action. At any threatened gate, name the missing behavior, prerequisite owner, realistic revised ETA and downstream effect. Reassignment needs the affected person's agreement; scope changes need the accountable human decision. If an external deadline cannot be met, Efe verifies the permitted course response instead of assuming an extension or reporting incomplete work as passed.

## 3. Efe — Backend, decisions and delivery coordination

- [ ] **EFE-01 — Confirm the recovery schedule and visible ownership. Due: 16 Nov.** Under [#78](https://github.com/bufubro-1/HireTrack/issues/78), collect owner capacity/effort ranges and sequence the critical tasks. Identify a human reviewer for each implementation; non-PM PRs require the PM, while PM-authored PRs require another independent human. Reconcile #85/#86's Efe assignee with Emirhan's recorded implementation takeover before any authorized tracking update. Confirm Oğuzhan's reduced availability directly.
  **Done when:** One current owner/dependency/ETA table identifies every threatened gate, review slot and agreed handoff. No teammate consent or available capacity is inferred.

- [ ] **EFE-02 — Close the remaining decision-to-implementation handoffs. Due: 16–17 Nov.** Obtain domain responses on [#149 AI delivery](https://github.com/bufubro-1/HireTrack/pull/149), [#151 SES dispatch](https://github.com/bufubro-1/HireTrack/pull/151) and [#152 canonical audit](https://github.com/bufubro-1/HireTrack/pull/152). PM selections already recorded in those PRs must not be presented as absent decisions or as domain approval. Settle the focused orphan/late-write ownership and safe recovery proposal under [#146](https://github.com/bufubro-1/HireTrack/issues/146), with Kaan/Emirhan/Umut.
  **Done when:** Each response links a scoped implementation, owner, reviewer, realistic ETA and unresolved disagreement. Worker enablement remains held until its evidence and separate explicit decision exist; no deletion permission or retention period is invented.

- [ ] **EFE-03 — Implement canonical audit materialization. Original target: 16 Nov; recovery checkpoint: 17 Nov; feature gate: 18 Nov.** Deliver [#89](https://github.com/bufubro-1/HireTrack/issues/89) after the required handoff/review. Preserve embedded history, reproducible stable event identity, append-only canonical records, explicit management-command actors, safe legacy import and visible incomplete-event accounting.
  **Done when:** Independent tests/review cover replay, concurrent materialization, crash recovery, differing existing records, invalid legacy entries, immutability and privacy. Actual Atlas permissions and operational scheduling are separately verified with Emirhan. If this cannot meet 18 Nov, record the revised forecast and #105/#76 impact immediately.

- [ ] **EFE-04 — Complete status-notification delivery and candidate-code composition. Due: 18 Nov.** Implement [#90](https://github.com/bufubro-1/HireTrack/issues/90) with a purpose-specific sender, stable transition-event identity and independent notification process; coordinate public status/API compatibility with Barkın/Umut. Persist attempt start before SES; retry at most twice after the first attempt only for known non-acceptance; hold unknown/unfinished outcomes for audited operator reconciliation. Separately obtain review and integration evidence for [#154 / #127](https://github.com/bufubro-1/HireTrack/pull/154), the candidate-code runtime composition; its no-automatic-resend boundary remains distinct.
  **Done when:** Crash/replay/rejection/unknown-outcome/retry-exhaustion tests pass on the reviewed source, private content is excluded, provider acceptance is distinct from mailbox delivery and failure never reverses a human transition. Real SES/mailbox evidence requires Emirhan's prerequisites and applicable authorization.

- [ ] **EFE-05 — Supply runtime prerequisites and unblock joint acceptance. Due: 17–20 Nov.** Give Emirhan controlled Atlas/index/bootstrap, network, trusted-proxy and secret-reference handoffs under #75/#101/#102, without publishing secret values. Coordinate final #138 review and dependent #63/#111 integration. Reconcile [#126](https://github.com/bufubro-1/HireTrack/issues/126) against merged pointer-only reader evidence rather than rebuilding it; retain independent acceptance requirements.
  **Done when:** Umut receives a pinned, reviewed application release and secure synthetic access; setup/runtime privileges and any unavailable evidence are explicit. Code integration and live acceptance remain distinct.

- [ ] **EFE-06 — Review the report, control freeze and submit the release. Due: 21–30 Nov.** Arrange independent report review and human PDF/Learn submission by 29 Nov *(updated 19 Nov from 22 Nov)*. Publish the 27 Nov frozen SHA/timestamp and release/archive handoff; coordinate 28–29 Nov acceptance, rehearse the presentation and record the 30 Nov submission. Confirm the final-demo date and capture any missing design submission receipt without reopening the completed design implementation.
  **Done when:** #76/#77 link the report/review/receipt, frozen source, archive SHA-256/inventory/exclusions, deployed image identities, acceptance and actual submission evidence. Presentation scheduling remains TBA until verified; retention scheduling requires its own approved demo-date-dependent procedure.

## 4. Emirhan — Cloud, runtime, CI and non-functional evidence

- [ ] **EMI-01 — Deliver the host/release package and a realistic execution ETA. Due: 16–17 Nov.** Under [#144](https://github.com/bufubro-1/HireTrack/issues/144), #101/#102/#75, deliver reviewable host-stack and release PRs: Stockholm, exact browser-trusted HTTPS origin, host-owned runtime role/profile, storage policy attachment, secret references, Atlas access, controlled index/bootstrap startup and log/clock readiness. Inventory existing resources before proposing replacement. Build the release image from the reviewed hash-checked lock, resolve runtime/development dependency classification and identify source/architecture/image digests.
  **Done when:** The inspectable package lists resources, effective permissions, deployment/recovery commands, missing Efe inputs, actual checks and scoped AWS execution decision. Configuration readiness is not deployment success. Preserve the accepted shared-role limitation and absence of runtime S3 list/delete/admin access.

- [ ] **EMI-02 — Finish storage configuration and prove the real upload contract. Due: reviewed handoff 17 Nov; integrated target 18 Nov.** Complete [#81/#141](https://github.com/bufubro-1/HireTrack/issues/81) with the exact origin and host-policy attachment. Reuse merged #85 S3 API composition; no duplicate factory is needed. After applicable review/execution approval, jointly run synthetic signed PUT → completion → verified bytes/MIME/PDF signature/SHA-256 → exact persisted VersionId and pending work intent.
  **Done when:** Barkın/Umut have real CORS/header, anonymous-denial, overwrite/checksum/expiry/replay, lost-response and outage evidence on a pinned release. Preserve 1800/600/900-second grants, three issuances and retained rejected versions; do not enable automatic object/noncurrent-version expiration.

- [ ] **EMI-03 — Deliver separate worker and notification process operation. Due: 17–18 Nov.** Implement [#142](https://github.com/bufubro-1/HireTrack/issues/142) with Kaan's reviewed enforcement/provider design: only `process_one_assessment`, default-off enablement, explicit provider, fail-closed configuration, exact-version store reuse, bounded polling and shutdown. No real-runtime fallback to `MockProvider`. Separately provide #90 supervision, SES identity/IAM/rate/log and audited operator-access handoffs.
  **Done when:** Disabled/unconfigured startup makes no claims; missing/mismatched versions and outages are tested; an opt-in real-MongoDB run exercises fenced publication; source/image identities and Kaan's review are linked. Efe separately decides worker enablement after #98/#146 gates. No enabled claim loop is used to bypass missing evidence.

- [ ] **EMI-04 — Correct pagination isolation and make CI coverage explicit. Due: 16–18 Nov.** Fix [#138](https://github.com/bufubro-1/HireTrack/pull/138)'s multi-host MongoDB URI guard before client construction; add connection-free regressions and preserve valid local execution/absent-opt-in skipping. Update its obsolete contract-only description and evidence. Propose scoped CI changes covering the pagination suite, worker/lease suites and new runtime behavior; apply only with the required CI approval.
  **Done when:** Corrected-SHA checks, actual CI selections/results and final Barkın compatibility review are recorded under #86. Real-MongoDB opt-in evidence is separate from offline CI. Coordinate #63/#111 against this single backend/OpenAPI implementation.

- [ ] **EMI-05 — Deliver course-required quality evidence. Due: 19–20 Nov.** Under [#103](https://github.com/bufubro-1/HireTrack/issues/103), run authorized security/penetration checks, secret/dependency scans, IAM/storage/TLS/log checks and SonarQube analysis. Escalate any proposed SonarCloud substitution to Efe for recorded course acceptance. Measure metadata API p95 ≤1 second with 10 concurrent users for 5 minutes; report AI latency separately.
  **Done when:** Umut receives source/environment/tool versions, workload, sanitized metrics, findings, remediation/retest links and limitations by 20 Nov. Start static/tool preparation before cloud readiness; deployed performance/security acceptance still requires the identified environment and permitted test scope.

- [ ] **EMI-06 — Rehearse recovery and support final release checks. Due: 26–30 Nov.** Under #104/#75, restore a documented known-good integrated release and verify compatible persisted data. Supply frozen web/API/worker digests and final HTTPS/Atlas/storage/secret readiness for #107.
  **Done when:** Actual recovery evidence exists by 26 Nov, Umut can reconcile the deployed release with frozen source/archive and final health/access evidence is recorded on 30 Nov. Deployment/rollback actions retain their own authorization.

## 5. Barkın — Frontend and browser integration

- [ ] **BAR-01 — Finish the shared list integration. Due: 16–18 Nov; dependent on corrected/reviewed #138 integration.** Review #138's final implementation compatibility, then reconcile [#63](https://github.com/bufubro-1/HireTrack/pull/63) and [#111](https://github.com/bufubro-1/HireTrack/pull/111) against that backend. Preserve already corrected upload/replacement guards and merged candidate/admin routes. Do not reintroduce superseded backend/OpenAPI patches.
  **Done when:** A pinned frontend/API candidate reaches more than 20 synthetic records without omission/duplication, follows opaque cursors, preserves/clears combined filters, handles empty results and verifies assigned-only interviewer scope plus relevant error responses. Record actual test/lint/build and browser/API results.

- [ ] **BAR-02 — Fix uncertain scorecard mutation recovery. Due: 18 Nov.** Under #94/#111, preserve the original pending operation ID and complete payload until its outcome is reconciled, or prevent conflicting edits/mutations while retaining later edits separately.
  **Done when:** Committed regressions cover lost create/update responses followed by editing/saving and the equivalent submit replay. Unsaved work is preserved, identical replay stays identical and no stale-revision retry silently discards edits. Obtain corrected-head review; older reopen/replacement findings already fixed are not new work.

- [ ] **BAR-03 — Complete truthful AI and merged-screen integration. Due: contract 17 Nov; feature target 18 Nov.** Agree #92/#100's response contract with Kaan/Efe: current run status, dated last-successful published result and provenance; no stale/unpublished score presented as current. Verify existing candidate own-status and administrator screens against #127/runtime prerequisites instead of rebuilding them. Confirm #90 notification status compatibility when the target API changes.
  **Done when:** Loading/failed/pending/uncertain/advisory states and expiry/denial flows are checked against the pinned API. Candidate views expose no AI scores or private staff content, tokens remain memory-only and frontend role guards are not treated as server authorization.

- [ ] **BAR-04 — Resolve default frontend failures and complete real browser journeys. Due: 19–22 Nov.** Diagnose the default `pnpm test` failures with Umut, distinguishing resource/scheduling symptoms from product defects. Test real application/upload recovery, recruiter results, human transitions, interviewer scorecards, candidate status and admin operations on the identified release.
  **Done when:** The cause and proportionate correction are reviewed; default test results and any remaining failures are retained. A serial diagnostic pass alone is not resolution. Browser evidence names source/environment and real versus doubled services.

- [ ] **BAR-05 — Stabilize and rehearse the frozen UI. Due: 23–29 Nov.** Fix acceptance defects, prepare synthetic demo screens with Oğuzhan's script and repeat role/route/recovery smoke checks on the frozen/deployed source.
  **Done when:** Umut has reproducible browser evidence and Efe has a rehearsed frontend demo without hidden mocks on claimed live journeys.

## 6. Kaan — AI, runtime enforcement and assessment provenance

- [ ] **KAA-01 — Turn the selected AI direction into an executable handoff. Due: 16–17 Nov.** Review [#149](https://github.com/bufubro-1/HireTrack/pull/149); supply scoped implementation/ETA for #99 transport and #100 matching/reanalysis. Confirm total-deadline feasibility and runtime dependency placement with Emirhan; agree active/published references and exact API response with Efe/Barkın.
  **Done when:** Owner responses identify interfaces, allowed synthetic scope, required model/key/index inputs, remaining disagreement and a realistic 18 Nov forecast. Model identifiers and a selected embedding dimension are not service availability or quality evidence.

- [ ] **KAA-02 — Complete enforcement and worker competition evidence. Due: 16–18 Nov; original #98 target 15 Nov was not accepted.** Implement the reviewed actual enforcement of the 180-second lease, 600-second attempt ceiling, three claims and 45-second provider-call bound with #142. Correct [#147](https://github.com/bufubro-1/HireTrack/pull/147)'s multi-host URI isolation defect before clients/writes; preserve local and absent-opt-in behavior.
  **Done when:** Independent corrected-SHA evidence covers competition, renew/reclaim, long stages/cancellation, stale insert/publication and restart without duplicate logical runs or changes to human hiring state. Policy configuration alone is insufficient; local single-node tests do not prove EC2/Atlas timing or operational privileges.

- [ ] **KAA-03 — Implement and verify the real provider transport. Due: offline delivery target 18 Nov; authorized live evidence 19–20 Nov.** Under [#99](https://github.com/bufubro-1/HireTrack/issues/99), implement the selected HTTPX transport with reviewed runtime placement, total timeout/body bounds and sanitized rate/schema/service failure mapping. Coordinate secure key delivery and verified endpoints/models with Emirhan.
  **Done when:** Offline negative tests and an authorized bounded synthetic TR/EN check pass with model/prompt/schema versions and timings only. No raw prompts/responses, real candidate data or runtime mock fallback. Missing access/quota/quality remains an explicit blocker; substitutions need an accountable decision.

- [ ] **KAA-04 — Deliver semantic matching and reanalysis/version history. Due: design/API handoff 17 Nov; feature target 18 Nov is at risk.** Under [#100](https://github.com/bufubro-1/HireTrack/issues/100), implement the selected run/version model, prior-result provenance and separate latest-run/last-successful result behavior. Coordinate reviewed embedding/index versions and setup/runtime privileges with Emirhan.
  **Done when:** Synthetic success/failure/reanalysis, version isolation, missing evidence, uncertainty and negative resource/privacy tests are independently checked; actual embedding/Atlas quality evidence is distinguished from doubles. Do not restore newest-document fallback. Publish a revised ETA immediately if prerequisites or implementation cannot meet the feature gate.

- [ ] **KAA-05 — Supply cleanup decision input and frozen AI evidence. Due: inventory 16–17 Nov; acceptance 19–20 Nov; regression 23–29 Nov.** Give #146 the orphan/late-insert/failed-publication inventory and safe-reference requirements. Support Umut's exact-version/provider/recovery acceptance, fix defects and prepare synthetic demo records plus an AI-error correction example.
  **Done when:** The reviewed decision/implementation owners are linked back to #98; enabled operation satisfies its explicit gates. Frozen-release evidence preserves advisory-only behavior, provenance and failure visibility. No cleanup/deletion is executed through this task without its separate approval.

## 7. Umut — Independent acceptance and testing report

- [ ] **UMU-01 — Complete requirement coverage and review follow-up. Due: 16–18 Nov.** Under [#105/#123](https://github.com/bufubro-1/HireTrack/issues/105), retain the corrected recruiter scope tests and MongoDB isolation evidence; obtain the current PM re-review. Preserve positive pagination/scope/admin-audit checks and implement notification content/retry cases against Efe's reviewed interfaces. Reuse existing coverage rather than duplicating it.
  **Done when:** Each UC/FR/NFR maps to meaningful executable evidence or a named unresolved gap. Full Behave, actual CI tag selection and UC07 execution are reported separately; undefined/failed committed behavior remains visible. Collect quantitative line/branch coverage where supported and explain measurement limits without inventing percentages.

- [ ] **UMU-02 — Independently verify persistence, frontend failures and corrected PRs. Due: 16–20 Nov.** Recheck corrected #138/#147 and integrated #123/#154 on pinned sources with permitted isolated MongoDB/browser environments. Work with Barkın on default frontend failures; distinguish SDK/environment skips from tested behavior and request reproducible locked setup from Emirhan.
  **Done when:** Exact commands, source identities, PASS/FAIL/SKIP counts, dependency differences and test isolation are recorded. Separate runs are not combined into a fictional single full-suite pass. Agent-assisted reviews supplement, rather than replace, independent human review.

- [ ] **UMU-03 — Execute independent same-release cloud acceptance. Due: 19–20 Nov.** Under [#106](https://github.com/bufubro-1/HireTrack/issues/106), require trusted HTTPS origin, source/image identities, readiness, secure synthetic access and permitted interruption-test scope before execution. Verify complete journeys plus role/resource denials, candidate privacy, exact-version upload, real advisory AI, notifications and recovery.
  **Done when:** Every case records the actual result and service boundary on one identified release. Preserve NOT RUN/UNVERIFIED when prerequisites are missing; local memory/mock success and October smoke deployments are not substitutes. Escalate any delay to Efe before the report consolidation window.

- [ ] **UMU-04 — Finalize the course testing report. Due: submission 29 Nov 23:59 *(updated 19 Nov from 22 Nov 23:59)*.** Under #76, consolidate requirement mapping, unit/integration/BDD/frontend results, quantitative coverage/limits, real cloud evidence and Emirhan's security/penetration/Sonar/performance results. Explain findings, corrections, retests and unresolved risks.
  **Done when:** An independent reviewer accepts the English report/PDF, Efe receives the submission package before 29 Nov 23:59 and the actual receipt is linked. If evidence is missing, identify the owner and course impact; do not relabel the draft as fully accepted.

- [ ] **UMU-05 — Verify frozen regression and final release acceptance. Due: regression 27 Nov; deployed acceptance 28–29 Nov.** Under [#107](https://github.com/bufubro-1/HireTrack/issues/107), obtain Efe's frozen SHA/timestamp/archive references and Emirhan's immutable image/recovery evidence. Review the current #153 handoff preparation independently from actual execution.
  **Done when:** Full relevant regression, deployed journeys, source/archive/image identity, intentional exclusions, rollback compatibility and independent human acceptance are linked under #107/#77. Preparation merged earlier is historical evidence, not final acceptance.

## 8. Oğuzhan — Reduced, bounded contribution

**Proposed total effort: approximately 3–4 hours for the remaining period, subject to his confirmation.** Efe requested less work than a normal contributor. Oğuzhan is not assigned a critical implementation, release gate or substitute QA lead role; Efe retains #71 delivery ownership and Umut retains independent acceptance.

- [ ] **OGU-01 — Review one workflow/scorecard checklist. Due: 18–19 Nov; approximately 2 hours.** With Efe/Umut, inspect six permitted versus nineteen denied transition pairs, human-only decisions, assignment rules, immutable submitted scorecards and unchanged pipeline state after scorecard submission. Use supplied synthetic evidence and the pinned implementation rather than requiring a new environment build.
  **Done when:** A short English findings table lists the checked source, expected/observed result, unresolved questions and accountable fix owner, linked to #71/#105 and his current weekly report. It does not certify runtime or full-product acceptance.

- [ ] **OGU-02 — Prepare one short workflow/scorecard demo script. Due: 23–25 Nov; approximately 1–2 hours.** Write the synthetic steps, role/account labels, expected screens/results and one safe denial/failure case; walk it through with Efe/Barkın.
  **Done when:** Efe/Barkın receive a usable English script linked to #77, with preparation needs and any unresolved mismatch. If Oğuzhan is unavailable, Efe handles the minimal script as part of existing demo preparation; feature delivery does not wait for it.

## 9. Explicit plan-gap closure controls

| Observed gap | Closure owner / task | Required evidence and deadline |
|---|---|---|
| No verified current cloud environment handed to QA; 14–15 Nov first-live target lacks acceptance | Emirhan EMI-01–03; Efe EFE-05; Umut UMU-03 | Inspectable package by 17 Nov, integrated target 18 Nov, actual same-release acceptance 19–20 Nov or explicit blocked forecast. |
| AI enforcement, transport and matching/history remain substantive work | Kaan KAA-01–04; Emirhan EMI-03; Efe EFE-02 | Decisions, implementation, runtime enforcement and service/quality evidence tracked separately; revised ETAs at D1/D2. |
| Frontend depends on unmerged #138 and uncertain scorecard recovery | Emirhan EMI-04; Barkın BAR-01/02; Umut UMU-02 | Correct isolation, final review, one backend contract, reconciled sources and meaningful regression/browser evidence by D3/D4. |
| Canonical audit and status dispatch are not closed by decision PRs | Efe EFE-03/04; Emirhan EMI-03; Umut UMU-01/03 | Reviewed implementation plus crash/replay/privacy/unknown-send acceptance, with scope/API changes coordinated before 18 Nov. |
| Current shared plan/backlog and Project do not reflect delivery work | Efe EFE-01; Emirhan tracking support | By 17 Nov, through an authorized documentation/tracking task, publish current Week 7 plan/backlog in established locations and link this checklist/#78. Do not fabricate Week 5/6 advance plans. Reconcile the existing 26-item Project, which had no DEL/INT items at inspection; retain history. |
| Recorded assignee differs from implementation takeover for #85/#86 | Efe EFE-01; Emirhan confirms | Confirm accountability, remaining acceptance and actual implementer, then correct tracking only when authorized. Do not duplicate completed API composition. |
| Efe/Emirhan overload and unquantified availability | Efe EFE-01; every owner confirms | Capacity/effort/review table on 16 Nov, one primary task each, approximately 25% review/rework reserve and daily blocker/date escalation. |
| Selected green CI excludes meaningful pending/new tests | Emirhan EMI-04; Umut UMU-01/02; component owners | Reviewed CI proposal, actual selected-file/tag inventory, corrected-head runs and honest full-suite/opt-in results before acceptance. CI/security changes require approval. |
| Test report lacks complete coverage/security/Sonar/performance inputs | Emirhan EMI-05; Umut UMU-04; Efe EFE-06 | Report deadline postponed 19 Nov to 29 Nov 23:59 (from 22 Nov 23:59); consolidate inputs, independent review/PDF and actual submission before 29 Nov 23:59. Resolve the course-tool substitution question explicitly. |
| Release preparation can be mistaken for final acceptance | Efe EFE-06; Emirhan EMI-06; Umut UMU-05 | Actual 26 Nov rollback, 27 Nov frozen SHA, 28–29 Nov deployed acceptance and 30 Nov archive/receipt identities. |
| Presentation/AI-process and course administration can be left to the last day | Efe EFE-06; each member; Oğuzhan OGU-02 | Confirm presentation date, collect sanitized human-corrected AI examples/current-week evidence and complete peer assessment on 24 Nov; rehearse by 29 Nov. |

## 10. Evidence, acceptance and final handoff

For each checklist task, record **Issue → implementation/contract PR → reviewed source SHA → actual commands/environment/results → independent human review → acceptance → release/submission reference**. Evidence belongs in the existing child/parent Issues and the owner's current English weekly report; shared decisions belong in [docs/decisions.md](docs/decisions.md). Authorized current plans/backlogs belong in `docs/reports/weekly_plan/` and `docs/reports/backlog/`; this root file is the user-requested consolidated checklist.

Use synthetic fixtures only. Never include credentials, codes/tokens, signed URLs, real resumes, raw prompts/provider responses or private peer assessments. Preserve server-side RBAC, candidate-safe projections, minimal metadata and human hiring authority. Failures, skipped/unavailable checks, remaining risks and human approvals must stay visible.

The final archive includes relevant source, Markdown documentation and deployment definitions, while excluding bundled libraries, `node_modules`, virtualenvs, credentials/secret `.env` files, candidate/provider content and unnecessary large generated assets. Umut checks its source against the frozen Git tree; Emirhan supplies matching deployed identities; Efe records the authorized human submission. Retention cleanup and branch retirement are separate tasks requiring their own approval.

### Source references

- [Course deadlines and required testing/presentation artifacts](docs/CMPE331/syllabus.md).
- [Current delivery coordination, gates and original task breakdown — #78](https://github.com/bufubro-1/HireTrack/issues/78).
- [Cloud acceptance checkpoint — #106](https://github.com/bufubro-1/HireTrack/issues/106#issuecomment-6902018345).
- [EC2 host/execution handoff — #144](https://github.com/bufubro-1/HireTrack/issues/144) and [worker entrypoint — #142](https://github.com/bufubro-1/HireTrack/issues/142).
- [AI worker gates — #98](https://github.com/bufubro-1/HireTrack/issues/98), [provider — #99](https://github.com/bufubro-1/HireTrack/issues/99), [matching/history — #100](https://github.com/bufubro-1/HireTrack/issues/100) and [cleanup decision — #146](https://github.com/bufubro-1/HireTrack/issues/146).
- [Independent QA and testing report — #76](https://github.com/bufubro-1/HireTrack/issues/76), [coverage — #105](https://github.com/bufubro-1/HireTrack/issues/105), [security/quality/performance — #103](https://github.com/bufubro-1/HireTrack/issues/103).
- [Final release — #77](https://github.com/bufubro-1/HireTrack/issues/77), [freeze acceptance — #107](https://github.com/bufubro-1/HireTrack/issues/107) and [existing freeze procedure](docs/reports/umut/DEL10_FREEZE_ACCEPTANCE.md).

### Document verification boundary

This task adds one English planning document at the user-requested repository root. No application behavior, dependencies, security controls, GitHub records, deployment, historical reports or acceptance checkboxes are changed. The pre-existing `.github/pull_request_template.md` modification is preserved. Document checks validate structure/local links and whitespace only; they do not establish runtime, cloud or course acceptance.
