# HireTrack - Software Testing Report

**Later 16 November local checkpoint:** See the
[exact-source integration and frontend stability record](DEL09_INTEGRATION_CHECKPOINT_2026-11-16.md).
It distinguishes a pending-PR integration candidate, actual commands/counts,
the reproduced default frontend timeout and its locally verified worker-bound
mitigation. Earlier dated results below remain historical. Full notification,
SDK/coverage/quality and cloud evidence plus human review remain incomplete;
this draft is still not ready for course submission.

**Publication-source clarification:** The final section of that checkpoint
records fresh checks on merged source `6e06962`: **894 pytest passed / six
skipped; full BDD 47 passed / five failed / two error, eight undefined; selected
BDD 47 passed / seven skipped; separate local browser one passed; frontend
95/95, lint/build and Ruff passed.** The pending #138 trial's 948-pass count is
separate. Full BDD, quality/coverage/cloud evidence and independent acceptance
remain incomplete; this draft is not a submission-ready report.

**Final 16 November publication checkpoint:** Published source `03db9f0` includes
concurrent isolation commit `c068a20`. Fresh complete pytest: **848 passed / 14
skipped**, exit 0; backend and frontend GitHub CI run 43879139492 both SUCCESS.
Earlier 830-pass subset and the working-tree failure below are historical;
the concurrent isolation test/report were included in publication. See the
[complete corrected evidence](UC06_QA_ALIGNMENT_2026-11-16.md). Human review,
full BDD and independent acceptance gates remain open.


**16 November 2026 current correction:** See [UC-06 QA alignment and fresh checks](UC06_QA_ALIGNMENT_2026-11-16.md). The obsolete recruiter job-limit scenario is explicitly replaced by executed organization-wide reads and separate interviewer denials. The initial working-tree pytest had one failure; corrected-commit pytest now has 830 passed / 14 skipped; full BDD retains five failures and eight notification undefined steps. Earlier dated counts and OPEN proposals below are historical, not current passing evidence. No acceptance is implied.


**DRAFT - NOT READY FOR COURSE SUBMISSION OR FULL-PRODUCT ACCEPTANCE**

Date: 15 November 2026. Owner: Umut (`@umuterginkaya`).
Tracking: [#76](https://github.com/bufubro-1/HireTrack/issues/76),
[#105](https://github.com/bufubro-1/HireTrack/issues/105),
[#106](https://github.com/bufubro-1/HireTrack/issues/106), PR #123.
Testing-report target: 22 November 2026, 23:59 Europe/Istanbul.

## 1. Acceptance decision

Local automated evidence is available, including fresh real-MongoDB and browser
checks. Full Behave still fails, default local frontend tests fail, four SDK cases
remain skipped, and cloud/performance/penetration/Sonar evidence is absent.
**#105 remains PARTIAL; #106 remains BLOCKED/UNVERIFIED; #76 remains OPEN.**
No merge, Issue closure, acceptance-checkbox change or external submission follows
from this report. Earlier dated evidence remains historical.

## 2. Source, configuration and reproducibility

- PR #123 source before integration: `5fdc96309f340b654f77053f21871a91a3c99c1e`.
- Verified current main: `0b75b4b0b82faaeefbdc0d0b2d104e3de29099c7`.
- Initial runs used a disposable candidate: that exact main archive plus only
  PR #123's test delta from merge base `c5cb9ea`, plus the two new independent
  MongoDB tests. This was not represented as a committed release.
- After explicit user authorization, `git fetch origin main` and
  `git merge --no-commit --no-ff origin/main` brought main into the existing
  `feature/105-acceptance-coverage` worktree. The sole conflict was the weekly
  report's independent dated appendices; both histories were retained.
  **The merge remains uncommitted.** No push or remote update was performed.
- A normalized-byte comparison of all 152 backend app/test, API and frontend
  files in the tested candidate found zero mismatches against the integrated
  worktree. This links the candidate results to the local merged test inputs;
  it is not a new execution or a claim about a future commit.
- New test: `backend/tests/test_del0902_candidate_mongodb.py`, Git blob
  `8b0fc68922feebd3b87fe517d91d64de42fe0d05`.
- Existing QA image:
  `sha256:58e8d873f0f0cbf548a79351533fabc55d92edd508f4448ac083007f301e1779`.
  Python 3.12.16, Node 22.13.0, pnpm 11.28.5. Frontend package and lockfile
  equivalence was checked before reusing installed dependencies. No image was
  built/pulled and no dependency was installed; this is not a fresh backend
  lockfile installation. Existing boto3 is absent.
- Host BDD/Ruff interpreter:
  `C:/Users/Msi/Desktop/HireTrack/backend/.venv/Scripts/python.exe`, Python 3.14.0.
- MongoDB image: `sha256:9896df581dfd0718b7abe112f4c37598d0986c54060e4ec1384997e6503c8c71`.
  Local MongoDB is bound to loopback in the existing integration container.
  Databases have randomly generated `hiretrack_synthetic_*` names and are retained.

Only synthetic fixtures/demo identities were used. Offline containers used
`--network none`; local service runs shared the MongoDB container network namespace
and used only localhost MongoDB, FastAPI, Vite and Chromium. Storage/provider
doubles remain explicit. No cloud credentials or candidate records were loaded.

## 3. Fresh execution results

Working directory for Python commands is `backend`; frontend commands run in
`frontend`. The two new MongoDB cases are collected by full pytest and intentionally
require an explicit localhost-only MongoDB URI.

| Check / exact command | Actual outcome | Scope and limitation |
|---|---|---|
| `python -m pytest tests -q -rs --tb=short -p no:cacheprovider` | Exit 0: **818 passed / 14 skipped**, 37.74s | Offline runner; 9 MongoDB, 1 browser and 4 absent-boto3 SDK cases skipped |
| `python -B -m pytest tests/test_local_mongodb_integration.py tests/test_local_resume_mongodb_integration.py tests/test_del0902_candidate_mongodb.py tests/test_s3_runtime_wiring.py::test_local_mongo_s3_composition_persists_exact_version tests/e2e/test_recruitment_browser.py -q -rs --tb=short -p no:cacheprovider` | Exit 0: **10 passed / 0 skipped**, 21.80s | Opt-in real local MongoDB plus Chromium/API job-publication journey; storage remains a double |
| `python -B -m behave tests/bdd/features --format progress --no-snippets --logging-level ERROR` | Exit 1: **44 passed / 5 failed / 3 error**, 11 undefined steps | Full committed behavior; 168 steps passed, 5 failed, 4 skipped, 11 undefined; no scenario skips |
| `python -B -m behave tests/bdd/features --tags '@automated' --format progress --no-snippets` | Exit 0: **44 passed / 8 skipped** | Actual CI selection/options; excluded scenarios remain unaccepted |
| `python -B -m behave tests/bdd/features --tags '@automated and @uc07' --format progress --no-snippets` | Exit 0: **5 passed / 47 skipped** | All five UC07 scenarios selected and passed |
| `python -B -m ruff check --select E9,F63,F7,F82 app tests` | Exit 0 | Syntax/undefined-name rules only |
| `pnpm test` | Exit 1: **90 passed / 5 failed**, 12 files | Four 5s timeouts and one save-button lookup failure; details below |
| `pnpm exec vitest run --maxWorkers=1 --no-file-parallelism` | Exit 0: **95 passed**, 12 files | Diagnostic scheduling change only; does not replace default-suite failure |
| `pnpm lint` / `pnpm build` | Both exit 0 | Same pinned main frontend; no frontend fix made |
| `python -m pytest tests/test_del0902_candidate_mongodb.py -q -rs --tb=short -p no:cacheprovider` | Exit 0: **2 passed**, 1.09s | Initial task-source real-MongoDB run; both also passed in the 10-case candidate run |

The full offline command and the 10-case service command are distinct runs.
The service run exercises the ten cases skipped for environment configuration;
four SDK cases remain UNVERIFIED. Do not label these as one full live-service run.
The existing Starlette/httpx deprecation warning remains.

Default frontend failures: `JobManagement.test.tsx` create/publish/close,
edit-published save-button lookup, and bilingual/oversized validation;
`LiveUsers.test.tsx` create/persist and invalid/duplicate/server-error handling.
Serial execution passed without source/config changes. Scheduling sensitivity is
an observation, not an established root cause. Barkin owns investigation; Umut
reproduces and verifies. No timeout, assertion or CI option was weakened.

Early host orchestration accidentally resolved a global Python without Behave;
the corrected commands use the explicit existing virtualenv interpreter. This
setup failure is excluded from product test counts. Raw logs may contain synthetic
credentials from failed assertions and must not be published wholesale.

## 4. Requirement coverage and metrics

The [detailed coverage mapping](DEL0902_ACCEPTANCE_COVERAGE.md) retains the
UC/FR/NFR-to-module mapping and dated corrections. Fresh evidence below qualifies
that mapping; a green unit module is not full acceptance of every clause.

| Requirement group | Executable evidence under `backend/tests/` | Remaining acceptance boundary |
|---|---|---|
| UC01 - job requisitions | `requirements/test_uc01_requisitions.py`, `bdd/features/requisitions.feature`, local browser journey | Canonical audit #89 and cloud #106 |
| UC02 - application/upload/own status | `requirements/test_uc02_applications.py`, resume/storage tests, new `test_del0902_candidate_mongodb.py` | Real S3, candidate UI/SES mailbox/runtime #106/#127 |
| UC03 - advisory AI assessment | `requirements/test_uc03_assessments.py`, `ai/`, worker/resilience tests | Real provider/separate-worker integration #98/#99/#106 |
| UC04 - human pipeline | `requirements/test_uc04_pipeline.py`, `test_application_workflow.py`, pipeline BDD | Same-release browser role journeys; canonical audit; AI remains advisory |
| UC05 - immutable scorecards | `requirements/test_uc05_scorecards.py`, workflow/BDD and local MongoDB version/restart tests | PR #111 uncertain-write recovery; actual integrated browser flow |
| UC06 - filtering and scoped lists | `requirements/test_uc06_application_filters.py`, pagination BDD | Five BDD failures on missing #86/#138 implementation; recruiter-scope decision |
| UC07 - administration | `requirements/test_uc07_administration.py`, role BDD, real-MongoDB bootstrap/login tests | Live administrator/role acceptance; all 5 selected BDD cases passed locally |
| UC08 - candidate-safe notifications | `requirements/test_uc08_notifications.py`, notification metadata BDD | Original content-generation/retry steps remain undefined under #90 |
| NFR-02/03/04/07 - validation, RBAC, privacy/audit | Negative HTTP tests, exact response allowlists, metadata privacy, persisted-state equality | Canonical immutable audit, penetration/Sonar and live boundaries remain separate |
| NFR-05/06 - concurrency/recovery | Real-MongoDB replay/restart/atomic exchange, worker/lease/storage failure tests | Separate worker/provider/cloud interruption evidence pending |
| NFR-08 - performance | Planned #103 metadata workload: 10 concurrent users, 5 minutes, p95 <= 1s | NOT RUN; test runtime is not API performance evidence |

Metrics reported: raw passed/failed/error/skipped/undefined counts, CI-selection
coverage (all five UC07 scenarios executed), requirement-to-test mapping, and
mutation sensitivity. All eight UCs have mapped test modules; this is not 100%
behavior or line coverage. Statement/branch percentages were **not measured**;
coverage tooling is absent from the reused environments and no dependency was
installed. Add reviewed quantitative coverage evidence before final submission.

The two new independent real-MongoDB tests verify shared reservations across two
API instances, cooldown/three-in-900s limits, superseded codes, replay denial,
existing-resource scope denial, privacy allowlists, unchanged applications,
restart-persistent five-attempt exhaustion and fixed independent 900s sessions.
Synthetic sender capture is not SES receipt proof.

Two isolated implementation mutations were detected at their intended assertions:
extending session lifetime by one second made the 900s rejection fail; allowing
one extra wrong-code attempt made the exhausted-code rejection fail. Each mutation
run had one failing and one passing test. Production source was never mutated;
the unmodified candidate subsequently passed both cases in the service run.

## 5. Blocking defects and owners

| Gate | Fresh disposition | Accountable next step |
|---|---|---|
| #86 / PR #138 | OPEN PR, approved review decision; unmerged when checked | Efe/Emirhan land the authorized reviewed backend; Umut reruns all five failing filter/page assertions |
| Recruiter read scope | Three original steps undefined; [recorded proposal](../../decisions.md#del-09-02--uc06-recruiter-read-scope-13-november-2026) still open | Efe + Umut align product/API/BDD; do not silently substitute interviewer scope |
| #90 notification content/retry | Eight original steps undefined; metadata projection is narrower evidence | Efe with Emirhan supplies composition/dispatch/reconciliation interfaces; Umut verifies failure boundaries |
| PR #111 | Two P2 findings corroborated; 114 committed tests/lint/build pass under serial command | Barkin fixes uncertain operations and reconciles list dependency; [review evidence](PR111_INDEPENDENT_REVIEW.md) |
| Default frontend tests | Five local failures; serial diagnostic 95 passed | Barkin investigates without weakening assertions; Umut verifies default command |
| #106 cloud | Zero cloud cases; six October deployment records identify no current origin | Emirhan/Efe/Kaan/Barkin provide same-release handoff; [checkpoint](DEL0903_CLOUD_ACCEPTANCE.md) |
| #103 security/performance/Sonar | No fresh acceptance evidence obtained | Emirhan supplies pinned results; PM confirms syllabus SonarQube versus SonarCloud acceptance |
| Four SDK skips / quantitative coverage | Absent tooling/dependency in existing runner | Responsible owner approves a reviewed environment; record actual counts/metrics afterward |
| Human acceptance / final submission | PENDING | Independent reviewer and PM assess evidence; Efe coordinates human PDF/Learn submission and receipt |

## 6. Security, review and publication

New changes are synthetic acceptance tests and English evidence only. Imported
main changes are existing upstream work, not newly authored QA production changes.
Server RBAC, API behavior, human hiring authority, dependencies, CI/security
controls and deployment are not changed by the new QA work. No raw resumes, real
candidate data, provider content, secrets or signed URLs are retained in reports.
The unrelated PR-template edit retains blob
`393201429f31a60ee3b8d86ad5cabe0e77020799` and is excluded from QA publication.

Proposed PR #123 update: add two independent local-MongoDB candidate-access tests,
retain the complete failing Behave assertions and disclose fresh results above.
The PM's prior follow-up says the two old BDD corrections were addressed; the
current `CHANGES_REQUESTED` decision still requires the human reviewer's disposition.
Do not self-approve, auto-resolve threads or close #105.

Evidence belongs in PR #123, #105/#106/#76 and the owner's current weekly report.
The separate PR #111 review belongs on that PR. Commit, push, PR/Issue edits and
review submission require their applicable explicit authorization; none has been
performed in this follow-up. Preserve the PM reviewer on any authorized PR update.
No provisioning/deployment, main merge, cleanup/deletion or course submission is
authorized by this report. The PDF export is a draft of this source, not a final
accepted deliverable.

AI assistance: Codex added tests, executed the checks and prepared this report.
Independent human review and acceptance remain pending.
