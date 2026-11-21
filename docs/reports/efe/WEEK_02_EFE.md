# Efe — Week 2 Work and Decision Record

**Period:** 12–18 October 2026

**Owner:** Efe Emin Uzundemir (PM + Backend/Data)

**Sources:** [Personnel plan](../../PERSONEL_PLAN.md), [Week 1 closure](../closure/WEEK_01_CLOSURE_REPORT.md), [requirements](../../REQUIREMENTS.md)

**Status (16 October):** Efe accepted the risk register, data/index design, and permission matrix; his prior approval of the requirements baseline is recorded. Efe's decisions for W2-D01–D03 have been written. Kaan's W2-D04/D05 decisions are recorded in PR #7; Efe prepared the API/data integration on this branch, while Emirhan's security and retention review and implementation/test evidence remain open.

This record tracks Efe's weekly deliverables. It does not assume ownership of the
course analysis report or other team members' weekly deliverables. It makes no
claim of runtime code or Atlas changes.

## Weekly tasks and acceptance evidence

| Task | Acceptance criteria | Evidence on this branch | Status |
|---|---|---|---|
| W2-E01 — Risk register | Impact, probability, owner, mitigation, target, and evidence are visible for R-01–R-06 and carry-over observations; decisions and risks are separated. | Risk table and decision record in this file; [Efe acceptance](#efe-weekly-acceptance) | Accepted by Efe; co-owner feedback open |
| W2-E02 — MongoDB collection and index design | Entity storage boundaries and minimum fields are clear; the four existing indexes are distinguished from proposed-only indexes. | [ANALYSIS.md §3.1–3.3](../../ANALYSIS.md); [Efe acceptance](#efe-weekly-acceptance) | Accepted by Efe; no runtime/Atlas changes made |
| W2-E03 — Permission matrix | Role, API operation, record scope, and 401/403/404/422 distinctions are visible; source conflicts are not hidden. | [ANALYSIS.md §4–4.1](../../ANALYSIS.md), [OpenAPI](../../../api/openapi.yaml); [Efe acceptance](#efe-weekly-acceptance) | Accepted by Efe; Oğuzhan resource scope and Emirhan candidate access reviews open |
| W2-E04 — Requirements baseline approval (from Week 1) | Reviewed version, date, authorized Efe decision, and evidence link are recorded. | [Baseline review record](#requirements-baseline-review), [dated repository record](https://github.com/bufubro-1/HireTrack/commit/4cf17a79b5b52062e5cdf71678e48f503f506417) | Approved by Efe; repository record available |

## Efe weekly acceptance

**14 October 2026:** Efe Emin Uzundemir explicitly accepted the W2-E01 risk
register, W2-E02 MongoDB collection/index design, and W2-E03 permission matrix
in this task conversation, noting that they were prepared together. The reviewed
branch revision was `efe_feat` commit `72c48e3`. This statement constitutes Efe's
acceptance of his own weekly deliverables; it does not count as approval for
Oğuzhan's workflow/scope, Emirhan's access/GCS security, or Kaan's AI/PDF
decisions. A separate chat permalink has not yet been provided; this record keeps
the statement and reviewed revision traceable.

GitHub Project administration and `BLK-01` are now Emirhan's responsibility
per the [personnel plan](../../PERSONEL_PLAN.md). That item is not transferred
back to Efe; if the access blocker persists, Efe's weekly evidence is kept on
this branch without claiming that the Project item was updated. Emirhan will
attach the links once access is available.

## Risk register

Impact and probability reflect this week's preliminary assessment: **High**
denotes critical security, personal data, or human-decision boundary rules;
**Medium** denotes delivery or integration disruption; **Low** denotes a limited
documentation defect. Probability is not an empirically measured metric. `Open`
means the decision or evidence has not yet been verified.

| ID | Risk and impact / probability | Owner; target | Mitigation and closure evidence | Status / source |
|---|---|---|---|---|
| R-01 | PDF boundaries were decided; if actual GCS bytes are not verified, invalid/oversized files could be processed. **Medium / Medium** | Kaan; prior to upload implementation, Efe API integration review | Kaan W2-D04b: 5 MB, 10 pages, ~30,000 characters. Efe defined real MIME/signature/size/SHA-256 verification and idempotent retry safety in the upload completion contract; synthetic application tests required. | Decision/contract written; implementation/tests and Emirhan token review open — [Kaan PR #7](https://github.com/bufubro-1/HireTrack/pull/7) |
| R-02 | Resume/audit retention and deletion period undefined; unnecessary personal data may be retained. **High / Medium** | Efe + Emirhan; deployment design | Record data owner, retention period, GCS/Mongo deletion or anonymization flow, and verification evidence. | Open — [ANALYSIS.md §2](../../ANALYSIS.md) |
| R-03 | Gemini API free tier selected only for synthetic MVP data; risk of accidentally sending real candidate data. **High / Medium** | Kaan + Efe; AI design, Emirhan security review | Kaan W2-D08: `allows_real_data=false`; no submission before real-data transition gates are satisfied. Model name, masking sufficiency, retention/deletion, and fail-closed implementation/test evidence open. | Provider/data scope decided; real-data gate open — [Kaan PR #7](https://github.com/bufubro-1/HireTrack/pull/7) |
| R-04 | Notification provider and retry policy undefined; lost/duplicate or sensitive-content emails. **Medium / Medium** | Oğuzhan + Emirhan; workflow design | Define contract and failure scenarios for event persistence, delivery status, and candidate-safe templates. | Open — [ANALYSIS.md §7](../../ANALYSIS.md) |
| R-05 | k6 threshold and environment undefined; performance gate cannot be measured. **Medium / Medium** | Umut + Emirhan; prior to quality gate | Document critical flow, load profile, threshold, and measurement environment, and attach result link. | Open — [ANALYSIS.md §7](../../ANALYSIS.md) |
| R-06 | Object storage region, access, and signed URL boundaries undefined; unauthorized PDF access. **High / Medium** | Emirhan; architecture design | Verify least privilege, short URL TTL, TLS, and access audit design; tie to W2-D03 provider decision. | Open — [ANALYSIS.md §7](../../ANALYSIS.md) |
| W2-R07 | If proof of ownership is not enforced at runtime, a candidate could initiate an upload for another application. **High / High** | Efe; prior to upload implementation | Enforce the application-bound secret from the W2-D02 contract; add missing/invalid/expired secret tests. | Contract mitigation recorded; implementation/tests and Emirhan review open — [OpenAPI upload](../../../api/openapi.yaml) |
| W2-R08 | If an administrator or unrelated hiring manager initiates a transition, an unauthorized human decision could occur. **High / Medium** | Efe + Oğuzhan; prior to pipeline implementation | Requirements, analysis, and OpenAPI aligned per W2-D01; verify resource scope and rejection tests with Oğuzhan. | Contract mitigation recorded; Oğuzhan review and implementation/tests open — [REQUIREMENTS.md §6–7](../../REQUIREMENTS.md) |
| W2-R09 | If GCS region/access configuration remains ambiguous, misconfigured or public storage could be provisioned. **Medium / High** | Efe + Emirhan; architecture design | Charter, analysis, and OpenAPI aligned on GCS; Emirhan verifies region, access, and signed URL policy. | Provider conflict resolved; Emirhan infrastructure review open — [Charter §4](../../CMPE331/CHARTER.md) |
| W2-R10 | Two planning documents differ in dates/critical path; dependency and delivery tracking may drift. **Medium / High** | Efe + Oğuzhan; weekly plan check | Select canonical schedule with owners and align both plans; attach PR/decision link. | Open — [QA OBS-02](../umut/WeekOneReport.md), [PERT/Gantt](../../CMPE331/pert_chart.plantuml), [Project Plan](../../PROJECT_PLAN.md) |
| W2-R11 | Development health is `degraded`; no Atlas integration evidence. **Medium / Medium** | Efe + Emirhan; integration check | Re-verify Atlas connectivity and `/v1/health` status without logging secret URIs; if unconfigured, record reason and owner. | Open — [QA OBS-03](../umut/WeekOneReport.md), [backend health test](../../../backend/tests/test_health.py) |

## Decision and approval record

In these items, different sources state conflicting rules or the contract is
incomplete. Approval of the requirements baseline does not automatically approve
these separate design choices. Until an owner decision arrives, only the current
draft is preserved; unapproved options are not presented as implemented behavior
in OpenAPI.

| ID | Topic requiring decision and sources | Decision owner / required record | Status |
|---|---|---|---|
| W2-D01 | Pipeline transition authority and relevant application scope | **Efe decision, 14.10.2026:** A recruiter and a hiring manager authorized for the relevant application may initiate all human transitions; administrators and AI/services may not. Requirements, analysis, and OpenAPI aligned. **Oğuzhan's workflow/scope review required**; record not yet available. | Efe decision written; joint review open |
| W2-D02 | Candidate proof of ownership, upload, and reading own application | **Efe decision, 14.10.2026:** An application-bound secret returned only once in the application creation response initiates uploads. Subsequent own-read requires a one-time code sent to the registered email and a short-lived token scoped to that application. The application ID alone is not proof. **Emirhan's review of secret TTL, retries, email delivery, and abuse protection is required**. Under Kaan's subsequent W2-D04a decision, candidates do not see AI assessments. | Efe decision/contract written; security review open |
| W2-D03 | Object storage provider | **Efe decision, 14.10.2026:** GCS. Charter, analysis, and OpenAPI aligned. **Emirhan's infrastructure review of region, access, and signed URLs is required**; record not yet available. | Provider selected; infrastructure review open |
| W2-D04 | PDF numerical limits, AI data minimization, anomaly and audit events, embedding, and candidate assessment visibility in the [AI/PDF draft](../../ai/AI_PDF_BOUNDARIES.md) | **Kaan decision, PR #7:** Candidates do not see AI results; 5 MB / 10 pages / ~30,000 characters, embedding generated from the structured profile, 12 anomaly codes, outcome-only audit events. Efe prepared the API/data integration on this branch; Emirhan's security review is separate. | Kaan decision written; integration review and tests open |
| W2-D05 | AI audit record has `actor_type: service`, but lacks which service ran (G-10). | **Kaan decision, PR #7:** `service_name=ai-pipeline`, separate model/prompt/schema/embedding versions, `masked_counts` containing only category counts and references. Efe incorporated this into the `AuditRecord` draft; raw content and secrets are never stored. | Kaan decision written; implementation/tests open |

### 16 October — Efe API/data integration decisions

Kaan's [PR #7](https://github.com/bufubro-1/HireTrack/pull/7) decision record
and profile/assessment schema were reviewed. In this task conversation, Efe chose
for the MVP to store `CandidateProfile` embedded within the `ai_assessments`
document sharing the same `run_id`, and to have the client call a completion
endpoint after direct GCS upload. No separate `candidate_profiles` collection is
created.

Upload initiation returns only the GCS target and a short-lived completion token
bound to the application/object. Completion verifies the actual GCS object's MIME
type, byte limit, `%PDF-` signature, and SHA-256 digest; on failure, the PDF is
not linked to the application and AI extraction does not start. Repeated calls
for the same verified object do not create a second run. In Efe's OpenAPI draft,
5 MB is specified as **5,000,000 bytes**; Kaan's prototype verification and
Emirhan's review of token TTL, create-only upload via
[GCS generation-match=0](https://docs.cloud.google.com/storage/docs/request-preconditions),
and abuse protection are still required.

These two choices are design/contract decisions only. No working upload or AI
pipeline, Atlas index, real-data permission, human approval for Kaan's PR #7, or
GitHub Project update is claimed. Implementation tests must be mapped to Umut's
FR-04–FR-08, FR-18, and NFR-06 scenarios.

**Three contract details open for Kaan's review:** (1) Efe's specification of
5 MB as decimal 5,000,000 bytes; (2) the distinction between §1.1 of Kaan's
decision record—where exceeding 10 pages / ~30,000 characters results in
`PDF_TEXT_TRUNCATED` + `uncertain`—and the general "limit exceeded 422" test note
in §3 (in Efe's draft, `422` applies only to upload file type/byte size); and
(3) requiring `service_name` only on service audit events while omitting it from
the human `ai.assessment.viewed` event. Legacy recommendation, embedding, and
`.started` event lines in Kaan's Week 1 [AI/PDF document](../../ai/AI_PDF_BOUNDARIES.md)
should also be aligned with the PR #7 decisions. These items are not assumed to
be approved or notified.

**16 October verification:** `git diff --check` passed. `python3 -c 'import yaml;
d=yaml.safe_load(open("api/openapi.yaml")); print(d["openapi"],
len(d["paths"]), len(d["components"]["schemas"]["AiAnomalyCode"]["enum"]))'`
output `3.1.0 22 12`. An additional read-only PyYAML check verified 160 local
`$ref` targets, 25 unique `operationId` values, the absence of AI fields in
candidate responses, the upload validation boundary, and 49 local Markdown links
across modified documents. `openapi_spec_validator` is not installed in this
environment, so full OpenAPI linting could not be run. Backend/GCS/Atlas
application tests were not run for this documentation change; there is no
working-feature evidence.

A read-only GitHub Project V2 query returned `INSUFFICIENT_SCOPES` (`read:project`
missing). No evidence was linked to the Project item; per the personnel plan,
Emirhan owns this access blocker and link update. No message was sent to Emirhan
in this session.

The API/data contract changes were opened for human review on 16 October via
[draft PR #8](https://github.com/bufubro-1/HireTrack/pull/8). It depends on
Kaan's decisions in PR #7; neither PR is claimed to be approved or merged into
`main`.

## Requirements baseline review

**17 October subsequent source alignment:** Kaan's [Week 2 decision record](../kaan/WEEK_02_DECISIONS.md)
established candidate AI visibility, the 5 MB PDF limit, Gemini/synthetic data
scope, masking, stage/attempt state, anomaly codes, and audit fields for
W2-D04/D05. The 14 October risk/decision rows above are historical status
records; their `Open` labels no longer mean Kaan has not made a decision. Efe's
API/data integration, Emirhan's security/retention review, and implementation
tests remain separately open. The exact byte interpretation of the 5 MB limit in
R-01 must be confirmed in the API contract; real candidate data is never sent to
the free provider in the MVP.

The approved baseline is `REQUIREMENTS.md` v1.0, 1 October 2026 (commit `3ca0ed0`);
the current [v1.0.2 clarification](../../REQUIREMENTS.md) records the API/data
integration of Efe's 14 October and Kaan's 16 October decisions;
[requirements specification v1.1](../../planning/REQUIREMENTS_SPECIFICATION.md)
tracks acceptance scenarios and intentionally failing tests. Charter scope and
the non-decision-making AI rule are visible in the baseline. Identifiers
FR-01–FR-18 and NFR-01–NFR-09 are present; the 14 October decisions and open
reviews for W2-D01/D02/D03 are recorded separately above. No separate owner
approval for v1.1 is claimed in this record.

| Field | Record |
|---|---|
| Reviewed version | `REQUIREMENTS.md` v1.0 (`3ca0ed0`, 01.10.2026), `REQUIREMENTS_SPECIFICATION.md` v1.1 (10.10.2026); v1.0.1 is the 14 October design clarification |
| Review date | 13.10.2026 — source and conflict check |
| Authorized decision | **Approved:** In the 13.10.2026 task conversation, Efe Emin Uzundemir explicitly confirmed his identity as Efe and his approval of the requirements baseline. Approval applies to `REQUIREMENTS.md` v1.0 (`3ca0ed0`); the 14 October W2-D01/D02/D03 design decisions were recorded separately in v1.0.1 and their joint reviews remain open. |
| Approval evidence | Efe's statement in this task conversation and the [13 October repository commit](https://github.com/bufubro-1/HireTrack/commit/4cf17a79b5b52062e5cdf71678e48f503f506417). The repository commit serves as written tracking of the statement; no direct chat permalink is available. |
| Follow-up record | Open design decisions to be finalized with their owners; Emirhan remains the owner of the W1-02 Project task. |

## Verification log

**13 October 2026:** `git diff --check` passed; relative Markdown links added in
this change were verified against local files with no missing targets.
`frontend/node_modules/.bin/vitest run` passed 24 tests across 5 files;
`frontend/node_modules/.bin/eslint .` passed. From `backend`,
`timeout 15s .venv/bin/python -m pytest tests/test_health.py -vv -s` collected
two tests but hit the timeout on the first test without producing a response
(`124`); the health test is not considered verified in this environment. No API
behavior or Atlas data was modified in this work. Planned failures of requirement
tests do not constitute evidence of working features.

**14 October 2026:** Fetched `origin`; `efe_feat` started cleanly two
documentation commits ahead of `origin/main`. Efe's W2-D01–D03 decisions were
incorporated into the requirements, use cases, analysis, Charter, and OpenAPI
draft. Kaan's decisions were kept as proposed/open. `git diff --check` passed;
relative link targets across all eight modified Markdown files resolved. OpenAPI
YAML parsed cleanly; 24 operation IDs are unique, 143 local references are valid,
and new security schemes are defined. These checks do not prove that the runtime
API, Atlas, or GCS are operational. Oğuzhan's and Emirhan's review links and Efe's
W2-E01–E03 acceptance record were not yet present at that step; therefore the
`main` merge gate was not open. GitHub Project access/item linkage could not be
verified in this session and must be tied to Emirhan's W1-02/`BLK-01` follow-up.

**14 October 2026, subsequent user statement:** Efe explicitly confirmed his
acceptance of the W2-E01–E03 deliverables; the scope of acceptance and reviewed
commit were recorded in the [weekly acceptance section](#efe-weekly-acceptance)
above. Oğuzhan/Emirhan review evidence is still not available; consequently, the
standard `main` merge gate is not open.

**14 October 2026, merge instruction:** Efe explicitly requested that the
`efe_feat` branch be merged directly into `main` without waiting for review
records so that Oğuzhan and Emirhan could pull the updated baseline from `main`
and continue their tasks. This instruction does not treat open reviews as
completed or design decisions as jointly approved. Oğuzhan must review the
workflow and resource scope of W2-D01, and Emirhan must review the candidate
access, GCS region, and access boundaries of W2-D02/D03 in their own work and
attach decision/evidence links. Kaan's W2-D04/D05 decisions also remain open. No
PR will be opened for this step; instructor course submission and review steps
are tracked separately.
