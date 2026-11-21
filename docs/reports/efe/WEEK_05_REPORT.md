# Efe — Week 5 Application and Upload Completion Report

**Owner:** Efe Emin Uzundemir — PM / Backend/Data<br/>
**Period:** 2–8 November 2026<br/>
**Initial plan / last updated:** 8 November 2026<br/>
**Status:** Local implementation ready for review; live AWS acceptance open.

**Current scope expansion — WF-API-01:** At the user's request to resolve the
four remaining failing tests, the assessment, human transition, scorecard, and
safe notification-event APIs were added. Latest local full suite: **283 PASS,
0 FAIL, 2 SKIP**; BDD: **14 PASS, 31 SKIP**. The earlier 231 PASS / 4 FAIL
tables below remain as dated evidence of that prior stage.
For AWS topics, [PR #58](https://github.com/bufubro-1/HireTrack/pull/58) was
opened; reviewer `Emoli22`, two CI jobs SUCCEEDED, awaiting technical feedback.

In WF-API-01, four tests that used hardcoded dummy tokens/IDs were updated to
run with real signed JWTs and synthetic DB records. Success and rejection
assertions were not relaxed, and no tests were skipped or marked xfail.
Additional tests verify all 25 state pairs against the legacy independent QA
fixture, manager write scoping, service/admin rejection, immutable scores,
concurrent transitions, atomicity under DB failure, and rating/privacy boundaries.

Implementation boundaries: assessment reads only persisted data from the active
run; missing evidence appears as `pending/uncertain` and scores are never
fabricated. A human transition atomically writes an audit reference and a
`pending` notification event. Human rationale remains in the private decision
record. Assignment management and live notification delivery were not
implemented in this scope; there is no AI automation. The user's preferences for
two 1–5 ratings/feedback/single submission and explicit manager write authority
were added to the [decision queue](../../decisions.md).

Latest commands (`backend/`, clean Python 3.12.16/lockfile environment):

- `/tmp/hiretrack-w5-review-venv/bin/python -m pytest tests -q --tb=short`:
  **283 PASS, 2 SKIP**, one Starlette/httpx deprecation warning.
- `/tmp/hiretrack-w5-review-venv/bin/python -m behave tests/bdd/features --tags @automated --format progress --no-snippets`:
  **14 scenarios PASS, 31 SKIP**.
- `/tmp/hiretrack-w5-review-venv/bin/python -m ruff check --select E9,F63,F7,F82 app tests`:
  **PASS**; additional lint on new workflow files also **PASS**.

The two SKIPs are the existing opt-in real MongoDB and browser tests.
No real AWS, email provider, or live model invocation was tested.
Remote CI and independent human review for this expanded scope are tracked on PR #57.

**Starting baseline and branch:** `docs/aws-shared-decisions`, HEAD `d2c9705`;
previously fetched `main`/`origin/main` base `37462ec`. During the initial local
phase, no fetch, branch switch/creation, commit, push, PR, or deployment was
performed, and remote currency was not verified. The pre-existing modification
to `HireTrack_CMPE331_REMEDIATION_TODO.md` was preserved.
The legacy `.projects/hiretrack` Week 2–3 record was not modified.

**8 November — authorized PR preparation:** The user separately authorized
verifying/fetching `main`, creating a task branch, committing/pushing, and
opening a draft PR for the W5 changes. Remote `main` was verified via fetch at
`37462eca5b7ab635210ee8a681a473c7ff4fbcd6`. Delivery branch:
`feature/w5-application-intake`, worktree `/tmp/hiretrack-w5-delivery`.
The original working tree and the user's TO-DO edit were preserved. The W5
changes were carried exclusively onto this task branch; the text of the separate
[AWS proposal PR #55](https://github.com/bufubro-1/HireTrack/pull/55) was
excluded from this PR. Source commit
[`19d3ee7`](https://github.com/bufubro-1/HireTrack/commit/19d3ee73bbcb73e121e59c906a37c22976de216c)
was pushed to the task branch and [draft PR #57](https://github.com/bufubro-1/HireTrack/pull/57)
was opened targeting `main`. The source commit's
[CI run `42512296202`](https://github.com/bufubro-1/HireTrack/actions/runs/42512296202)
returned **SUCCESS** for both backend and frontend jobs. This applies only to the
CI scope of that source commit and does not constitute full product/live
acceptance or human review.

Sources: [personnel plan](../../PERSONEL_PLAN.md),
[AWS-02 schedule](../../PROJECT_PLAN.md),
[OpenAPI](../../../api/openapi.yaml), [UC-02](../../requirements/USE_CASES.md),
[decision gates](../../decisions.md).

## Before starting work: plan

In chat, the user selected local delivery + 13 November AWS acceptance, covering
application creation + staff list/detail + upload scope, leaving shared
decisions as separate gates, and requested execution of the plan.

| Task / requirement | Output and acceptance criteria | Dependency / check |
|---|---|---|
| W5-E01 / FR-03–04 | `Applied` application to a published job posting and an upload secret returned only in the creation response | Synthetic HTTP, input validation, secret minimization |
| W5-E02 / FR-16, NFR-03/04 | Server-side role/resource-scoped list/detail; audited admin reads | Single-organization decision; interviewer assignment representation review |
| W5-E03 / FR-04/05/18, NFR-05/06 | Real PDF verification, atomic metadata/job persistence, idempotent retry and interruption safety | Local storage adapter; worker and security parameters are decision gates for live deployment |
| W5-E04 / AWS-02 | S3 contract/adapter and client alignment | AWS-SHARED-04/05/06; real SDK/bucket/runtime review |
| W5-E05 / AWS-01/02 | Same-SHA API/frontend and real upload/Atlas acceptance | Emirhan infrastructure; Barkın UI, Kaan PDF/AI, Umut live testing |
| W5-E06 | Exact commands, results, reviews, and open decision evidence | This report; GitHub/Project updates require separate authorization |

## Dated progress and completed work

| Date | Task | Actual output | Status |
|---|---|---|---|
| 8 November | W5-E01/02 | Added five application/upload routes; only published job postings are accepted. Recruiter/manager read applications within the single organization, interviewer reads only assigned applications; admin reads are audited. | Local test evidence; Oğuzhan/Umut review open |
| 8 November | W5-E03 | 5,000,000-byte/MIME/PDF signature/SHA-256 verification; single-document metadata and pending job persistence; token digests and TTL checks; concurrent completion and retry after DB failure. | Local synthetic evidence; real MongoDB/object storage acceptance open |
| 8 November | W5-E03 | Worker reads the exact verified version; time-bounded claim, stale worker write prevention, immutable terminal attempts, and bounded retries. Application is preserved; staff view safe status/anomaly codes. | Callable worker function; runtime/scheduler activation open |
| 8 November | W5-E04 | S3 adapter with injected SDK client: conditional PUT/checksum, versioned and size-bounded reads, deletion of the exact rejected version. | Mock contract tests; live AWS and real SDK unverified |
| 8 November | W5-E04 | Reused `applications.ts` from Barkın's previously merged `d238d28` client. Adapted terminal completion states, fresh intent on checksum rejection, and target renewal on file change. | Client tests; merge with separate W5 candidate form and browser acceptance open |
| 8 November | W5-E06 | Automated five UC-02 BDD scenarios; added application/worker/storage tests to existing CI; updated contract and integration documentation. | Local evidence; remote CI/review not yet run at that step |

## Test and review evidence

Commands were executed from `backend/` unless otherwise noted.
`TestClient` hung inside the sandbox; the same tests ran outside the sandbox.
Ruff was missing in the local environment; `ruff==0.17.3` from the existing
lockfile was installed into the local virtual environment. Manifest and lockfile
were not modified. Existing frontend lockfile dependencies were installed via
`pnpm test`.

| Command / check | Actual result | Limitation |
|---|---|---|
| `.venv/bin/python -m pytest tests/requirements/test_uc02_applications.py tests/requirements/test_nfr06_processing_resilience.py tests/requirements/test_uc06_application_filters.py tests/test_resume_storage.py -q --tb=short` | **42 PASS**; final test group added to CI | Synthetic MongoDB/storage and injected SDK mock; UC-06 covers only the existing unauthenticated access rejection test |
| `.venv/bin/python -m pytest tests -q --tb=short` | **231 PASS, 4 FAIL, 2 SKIP** | Four out-of-scope endpoints below unimplemented at that stage; real MongoDB and browser tests are opt-in |
| `.venv/bin/python -m behave tests/bdd/features --tags @automated --format progress --no-snippets` | 11 scenarios PASS, 31 SKIP | Skipped scenarios are not counted as implemented or accepted |
| `.venv/bin/python -m ruff check --select E9,F63,F7,F82 app tests` | PASS | Existing CI static check scope |
| `.venv/bin/python -m ruff check app/applications.py app/resume_processing.py app/resume_storage.py tests/application_support.py tests/requirements/test_uc02_applications.py tests/requirements/test_nfr06_processing_resilience.py tests/test_resume_storage.py tests/bdd/features/steps/application_steps.py` | PASS | Additional lint on new/modified intake files |
| `pnpm test` (`frontend/`) | **64 PASS** | Axios contract tests; not a real browser/backend/S3 flow |
| `pnpm lint && pnpm build` (`frontend/`) | PASS | ESLint, TypeScript, and Vite production build |
| `git diff --check -- .github/workflows/ci.yml api backend docs frontend` (repo root) | PASS | Pre-existing remediation TO-DO modification excluded from scope |
| Local Markdown link / YAML `$ref` scan (inline Python in chat) | 151 links, 160 OpenAPI references; no new whitespace issues | Pre-existing missing target `docs/decisions.md → reports/efe/PHASE_0_BASELINE_2026-10-28.md`; historical link left unmodified in this task |

Remaining failures in the full backend run at that stage: four tests across
`test_uc03_assessments.py`, `test_uc04_pipeline.py`,
`test_uc05_scorecards.py`, and `test_uc08_notifications.py` received `404` from
unimplemented endpoints. Assertions and CI gates were not relaxed; those
subsequent-week features were initially out of scope before WF-API-01. The
Starlette/httpx deprecation warning persists.

### PR preparation — clean Python 3.12 verification

Following the user's instruction to proceed, CPython 3.12.16 was installed under
`/tmp/hiretrack-w5-review-python` with a separate `/tmp/hiretrack-w5-review-venv`
environment without modifying `backend/.venv`.
`uv pip install --python /tmp/hiretrack-w5-review-venv/bin/python --require-hashes -r backend/requirements.lock --cache-dir /tmp/hiretrack-w5-review-cache`
was executed from the repository root, installing all 60 packages with lockfile
hashes. This is a local verification and does not imply GitHub Actions execution.

Inside `backend/` using `/tmp/hiretrack-w5-review-venv/bin/python`:

- Foundation files in CI, four previously implemented requirement files, four
  intake files, and `tests/ai` were executed in a single pytest invocation:
  **231 PASS, 1 deprecation warning**. The exact command is recorded in the
  [review package](W5_REVIEW_HANDOFF.md).
- `-m pytest tests -q --tb=short`: **231 PASS, 4 FAIL, 2 SKIP**.
  The four failures at that snapshot were the later-week endpoints listed above.
- `-m behave tests/bdd/features --tags @automated --format progress --no-snippets`:
  **11 scenarios PASS, 31 SKIP**, including the five UC-02 scenarios.
- `-m ruff check --select E9,F63,F7,F82 app tests` and additional lint on intake
  files: **PASS**.

During local agent code review, two client retry issues were fixed:
when a PUT succeeds but its response is lost and the subsequent conditional PUT
receives `412`, the client proceeds to backend completion verification; if the
backend rejects it, success is never reported. If the upload URL returns `403`,
a fresh target is requested while preserving the same application. Three
regression tests were added.
Final `frontend/` checks at that step: `pnpm test` **67 PASS**,
`pnpm lint && pnpm build` **PASS**.

This review was performed by the authoring agent and does not replace
independent human review. The note that the user had not separately shared BDD
output is preserved; local BDD execution evidence is now available in the clean
3.12 environment. Current PR text, file scope, and reviewer questions are in
[W5_REVIEW_HANDOFF.md](W5_REVIEW_HANDOFF.md).

### User terminal verification — 8 November 2026 chat share

The user ran the four recommended test files with `-v` in their own fish
terminal and shared the full output in this conversation:

`.venv/bin/python -m pytest tests/requirements/test_uc02_applications.py tests/requirements/test_nfr06_processing_resilience.py tests/requirements/test_uc06_application_filters.py tests/test_resume_storage.py -v`

**Reported result:** 42 PASS, 0 FAIL, 1 warning; 1.18 seconds.
**Environment in output:** Linux, Python 3.14.9, pytest 8.4.2, pluggy 1.6.0,
anyio 4.15.1. The warning is the Starlette TestClient/httpx deprecation notice,
not a test failure. No new dependencies were added.

This evidence is terminal output shared by the user; the tests were not re-run
when recording this entry. The output does not include the commit/working-tree
hash or execution timestamp; the date reflects when it was shared. CI uses
Python 3.12 and the current lockfile pins pytest 9.2.0; this user terminal run
does not prove execution in that clean 3.12 environment or in remote CI.
The user's BDD output and independent technical review had not yet been recorded.
Product behavior acceptances for W5-E01/02/03 are documented in separate chat
records below. The user's BDD result, independent technical review, and live
acceptance were not assumed from those statements.

### W5-E01 product behavior acceptance — 8 November 2026 chat record

The following behaviors for W5-E01 were presented to the user: `201/Applied` on
a valid application to a published job posting; `404` with no record created for
draft, closed, or non-existent postings; `422` on invalid contact input without
echoing personal input in the error message; `503` on DB access failure while
hiding connection details; and returning the upload secret only in the creation
response while storing only its digest in the database.

The user approved these behaviors, stating **"hepsi uygun duruyor"** ("all look
appropriate"). This is **product behavior acceptance** for W5-E01 obtained via
chat; it is not an independent code/security review or a GitHub PR approval
record. No direct chat permalink is available. The user's BDD result was not
assumed from this statement. Implementation, the shared 42 PASS local pytest
evidence, and product behavior acceptance are present for W5-E01; independent
technical review and review/delivery links remain open. Subsequent W5-E02/03
product acceptances are recorded separately below.

### W5-E02 access behavior acceptance — 8 November 2026 chat record

The user was presented with the following access rules: recruiters can read all
applications, hiring managers can read all applications within the single
organization, and interviewers can read only applications assigned to them;
interviewer access to an unassigned application returns `404`, unauthenticated
access returns `401`, and administrator reads are written to the audit log. It
was also noted that upload tokens, object keys, and internal processing records
are omitted from responses.

The user approved these access behaviors, stating **"Uygun"** ("Appropriate").
This record constitutes **product behavior acceptance** for W5-E02. No direct
chat permalink is available. Oğuzhan/Umut review of the technical alignment
between the `interviewer_ids` ObjectId list and the workflow assignment API,
independent code review, and PR/delivery evidence remain open. This statement
was not interpreted as approval by other team members or as live AWS acceptance.

### W5-E03 upload behavior acceptance — 8 November 2026 chat record

The following implemented behaviors were presented to the user:

- Non-PDF, empty, or > 5,000,000-byte files are rejected with `422`.
- On actual MIME, PDF signature, or SHA-256 mismatch, the file is not linked to
  the application and extraction does not start.
- An invalid/expired upload or completion token is rejected with `401`; a valid
  token belonging to another application is rejected with `404`.
- Repeated completion returns the current processing status without creating a
  second logical job.
- On processing error or interruption, the application is preserved and a safe
  status/anomaly code is visible to staff.
- Only one accepted resume is linked to an application; subsequent upload
  initiation returns `409`. Accepted resumes are not replaced in this release.
- Initiating a new upload prior to acceptance invalidates the previous
  completion token.
- Tokens, signed URLs, and raw PDF text are never written to persistent
  processing or audit records.

The user approved these behaviors—explicitly including the single accepted
resume constraint—stating **"Hepsi uygun"** ("All appropriate"). This is
**W5-E03 product behavior acceptance**; no direct chat permalink is available.
Production token/URL TTLs, retry limits, retention, and worker runtime selection
were not decided by this statement. Kaan/Emirhan/Umut domain reviews,
independent technical review, the user's BDD result, and live AWS acceptance
remain open.

## Data model and runtime boundary

`create_app(settings, resume_store=reviewed_store)` is the storage injection
boundary. By default, `app.main:app` does not configure a storage adapter. When
any of the four policy settings is unset or no store is injected,
application/upload endpoints remain closed (`503`):
`APPLICATION_UPLOAD_SECRET_TTL_SECONDS`,
`RESUME_UPLOAD_URL_TTL_SECONDS`, `RESUME_COMPLETION_TTL_SECONDS`,
`RESUME_UPLOAD_MAX_ATTEMPTS`. Values used in tests are synthetic fixtures, not
production decisions. Generated URL and completion TTLs never exceed the
remaining lifetime of the application upload secret.

`process_one_resume(db, store, lease_seconds=..., max_attempts=...)` must be
invoked from a separately reviewed worker runtime. The web process does not
spawn a worker. When a lease expires, computation can be retried under the same
logical run, and only the active lease holder can write results. A job
interrupted on its final attempt transitions to a visible
`failed/PROCESSING_INTERRUPTED` state.

Verified metadata, processing state, and terminal attempt history are embedded
in the same application document, preventing any split-write window where
metadata is linked but the processing job record is lost. No separate
metadata/processing collections were created; the [analysis divergence](../../ANALYSIS.md)
is recorded. Unique/sparse indexes for grant digests are enforced; no TTL index
is placed on application documents. Runtime index permissions will be reviewed
prior to staging. Interviewer assignment is stored as an `interviewer_ids` list
of ObjectIds; there is no assignment-write API in this task.

Raw PDFs, extracted text, tokens, signed URLs, and exception payloads are never
written to MongoDB or audit logs. Candidate contact details appear only in the
required application fields. Superseded intent object references are kept with a
bounded attempt count for cleanup tracking; no retention policy was fabricated.
AI never initiates any pipeline status transition.

## Carry-over items, blockers, and decisions

| Topic | Owner | Concrete next output / gate |
|---|---|---|
| AWS-SHARED-04: TTLs, renewal, abuse protection, and private/versioned S3 | Efe + Emirhan; Kaan/Barkın/Umut review | Justified values for the three TTLs and attempt limits; signer SDK selection/lockfile approval, bucket/IAM/CORS, and real overwrite/checksum tests |
| AWS-SHARED-05: retention/deletion | Efe + Emirhan + Kaan + data owner; Umut verification | Retention duration, deletion authority, and synthetic verification for PDFs/versions, metadata/attempts/audits, and access logs prior to any real-data use |
| AWS-SHARED-06: worker execution | Kaan + Efe + Emirhan; Umut verification | Runtime/scheduling, lease/retry values, and live interruption/recovery evidence for the same logical job |
| AWS-SHARED-01/02/08: staging | Efe/Umut test gate; Emirhan infrastructure | Disposition of the four out-of-scope tests; Atlas network/secret, OIDC, and budget decisions; same-SHA TLS/SPA/CORS and `ok/connected` health |
| W5-E02 assignment representation | Oğuzhan + Efe; Umut review | Decision aligning the `interviewer_ids` read contract with the assignment API; access stays fail-closed when unmatched |
| W5-E04 candidate form | Barkın + Efe; Umut acceptance | Reconcile client changes with Barkın's W5 form branch; live browser → API → storage → completion test |
| W5-E05 milestone | Efe + Emirhan | Preserve the 13 November AWS-02 milestone; record dated owner/impact if delayed; assess impact on 15 November design and 16 November live test start |

## End-of-week PR and main merge

**PR:** [#57 — draft, open](https://github.com/bufubro-1/HireTrack/pull/57);
`main ← feature/w5-application-intake`. No Project modification was made.<br/>
**Source commit:** [`19d3ee7`](https://github.com/bufubro-1/HireTrack/commit/19d3ee73bbcb73e121e59c906a37c22976de216c).<br/>
**Source CI:** [`42512296202`](https://github.com/bufubro-1/HireTrack/actions/runs/42512296202):
backend foundation and frontend test/lint/build **SUCCESS**. Head checks for
subsequent documentation commits are tracked separately on the PR.<br/>
**Human review:** W5-E01–03 product behaviors approved by the user; awaiting independent technical review.<br/>
**Commit merged into main:** Not yet merged; source commit is on the task branch only.<br/>
**Acceptance:** W5-E01–03 local test evidence and product behavior acceptance are present; independent technical reviews remain open. W5-E04 is partial,
W5-E05 live acceptance is `UNVERIFIED`, and W5-E06 local reporting is present.

Proposed PR title: **Implement scoped application APIs and verified resume intake**.
The PR description covers the five endpoints, atomic metadata/job persistence,
safe authorization/grant boundaries, actual test results, the four open
subsequent-week tests at the initial snapshot, and live AWS gates. Review
evidence will be linked to the PR, this report, and the relevant Issue/Project
records when authorized.
