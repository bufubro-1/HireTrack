# DEL-10-01 — Freeze regression and final release acceptance

Latest update: [17 November PM disposition correction](#pm-disposition-correction--17-november-2026).
Previous clarification: [16 November owner review and schedule clarification](#owner-review-and-schedule-clarification--16-november-2026).
Previous checkpoint: [16 November readiness and owner handoff](#readiness-and-owner-handoff--16-november-2026).
Final acceptance remains **NOT RUN / BLOCKED on release identity**.

Owner: @umuterginkaya. Tracking: [#107](https://github.com/bufubro-1/HireTrack/issues/107).
Release coordinator: @bufubro-1, [#77](https://github.com/bufubro-1/HireTrack/issues/77).
Requirements: UC-01–UC-08, AWS-04/05 and NFR-07; see
[requirements](../../REQUIREMENTS.md), [use cases](../../requirements/USE_CASES.md)
and the [course syllabus](../../CMPE331/syllabus.md).

**15 November 2026: preparation and early local regression only; final acceptance
is NOT RUN.** The target remains 27 November freeze regression and 28–29 November
independent acceptance, Europe/Istanbul. This checkpoint does not identify a frozen
release, establish live AWS acceptance, or close #107.

## Entry gates and accountable handoffs

| Gate | Required evidence | Owner / present disposition |
|---|---|---|
| Frozen candidate | Full source SHA, freeze date, reviewed PRs and explicit residual-defect disposition | Efe / PENDING under #77 |
| Testing report | Reviewed UC/FR/NFR traceability, full suite counts and security/performance/quality evidence | Umut / PENDING under [#76](https://github.com/bufubro-1/HireTrack/issues/76); retain [#105](https://github.com/bufubro-1/HireTrack/issues/105) coverage gaps |
| Integrated deployment | Browser-trusted HTTPS origin, readiness, same-source web/API/worker identities and safe synthetic access | Emirhan with component owners / UNVERIFIED; [#106's entry check](https://github.com/bufubro-1/HireTrack/issues/106#issuecomment-6856729590) is a dated blocked observation, not a new cloud run |
| Recovery and rollback | Reviewed known-good source/images, actual interruption/restart/rollback results, downtime and compatibility limits | Emirhan / PENDING under [#104](https://github.com/bufubro-1/HireTrack/issues/104); its 13 November checkpoint says rehearsal was not performed |
| Independent review | Named independent human, dated result and acceptance/review links on the tested release | Umut / PENDING; Codex checks do not replace human acceptance |

The Issue states and bodies above were read on 15 November. No new cloud
inspection, deployment or interruption test was performed. Missing evidence means
UNVERIFIED, not proof that an external service is absent. Escalate blockers to Efe
with owner, first broken boundary and downstream deadline impact.

## Release identity and evidence record

Complete this record for the actual candidate before final execution. All fields
below are PENDING; the local checkpoint SHA later in this document is not a release.

| Record | Required value / comparison |
|---|---|
| Source | Full frozen SHA, branch/tag reference, freeze timestamp and reviewed PR links; record working-tree status and any tested patch |
| Environment | Approved synthetic environment identifier, trusted HTTPS origin, region, runtime versions and execution window |
| Deployment | Deployment record and immutable web/API/worker image digests, each tied to the same frozen source SHA; record configuration/schema versions without values of secrets |
| Rollback | Known-good source SHA and web/API/worker digests, rehearsal link, compatible persisted-data/schema boundary and limitations |
| Source archive | Filename, SHA-256, extracted file inventory and content comparison with the frozen tree; document intended exclusions |
| Test evidence | Per-command time, directory, tool versions, exit code, PASS/FAIL/SKIP/PENDING/undefined counts and sanitized evidence link |
| Human decision | Independent reviewer, date, scope, remaining risks and explicit acceptance or blocking decision |
| Handoff | #107 → #77 links to release/deployment/archive, #76 report, #104 rollback, review and acceptance; human submission receipt remains separate |

Compare deployed identities before and after the journeys. A moving tag, selected
green CI, local build, merge or archive name cannot establish same-revision
deployment. A changed candidate invalidates the previous final-release claim:
record the new SHA, rerun affected checks and complete the final regression on it.

## Final regression procedure

Use the frozen candidate with its reviewed lockfiles and a prepared compatible
environment. Record `git rev-parse HEAD`, `git status --short`, runtime versions,
runner identity and dependency consistency before execution. Provisioning,
installation and deployment retain their separate authorization requirements.

From `backend`, using the intended Python 3.12 environment:

```powershell
python -m pip check
python -m ruff check --select E9,F63,F7,F82 app tests
python -m pytest tests -q -rs --tb=short
python -m behave tests/bdd/features --format progress --no-snippets
python -m behave tests/bdd/features --tags '@automated' --format progress --no-snippets
```

From `frontend`, using the prepared locked Node/pnpm environment:

```powershell
pnpm test
pnpm lint
pnpm build
```

Run full Behave and the exact CI tag selection separately. Verify UC-07 is
actually selected; its feature-level `@automated` tag alone is not runtime proof.
Retain failing or undefined committed behavior as a release blocker. For every
retained skip, record test/behavior, reason, owner and required rerun or explicit
accountable disposition. A zero exit code with skips is not complete acceptance.
Do not weaken assertions, increase timeouts or remove tags merely to obtain green.

Use the [INT-01 runbook](INT01_DOCKER_RUNBOOK.md) for local synthetic MongoDB/browser
checks, identifying the actual source and image each time. Real MongoDB with a
memory/SDK storage double is not real S3 evidence. Local browser publication is
not full cloud/PDF/AI acceptance. Preserve synthetic volumes after stopping tests;
do not prune or delete data as part of verification.

## Independent deployed journeys — 28–29 November

Every row is currently NOT RUN. Execute against the identified release with new
synthetic fixtures and approved test accounts; capture actual outcomes and the
first broken boundary. Inspect protected API responses as well as UI behavior.

| Coverage | Required observations and negative paths | Component handoff |
|---|---|---|
| UC-01 / FR-01–03 | Authorized creation/publication, public visibility, validation and wrong-role/unauthenticated denials | Efe / Barkın |
| UC-02 / FR-03–05 | New application and PDF; byte/SHA-256/VersionId linkage; invalid/oversized/replaced upload, expiry, retries and persistence after failure | Efe / Emirhan / Barkın |
| UC-03 / FR-06–08,18 | Real worker/provider consumes that verified version; grounded advisory assessment, model/prompt/schema versions, uncertainty and parsing/provider failure; no fabricated success or exposed raw content | Kaan / Efe / Barkın |
| UC-04 / FR-09–10,18 | A human operator verifies all six permitted transitions; wrong actor/resource, stale revision, invalid pair and authorized replay checks; AI credentials cannot hire/reject | Efe / Barkın |
| UC-05 / FR-12–14 | Recruiter assignment/revocation, own interviewer draft/submit, immutable submitted history and linked reopened draft; role/resource/revision denials | Efe / Barkın |
| UC-06 / FR-11,16 | Job/state filters, pagination with no unauthorized records or lost/duplicate results; invalid filters and wrong-scope access | Efe / Barkın |
| UC-07 / FR-16–18 | Administrator-only user/role changes with audit; unauthenticated and non-admin denial, invalid/nonexistent target; protected access after revocation | Efe / Barkın |
| UC-08 / FR-15,18 | Candidate-safe notification/audit from human action; actual SES outcome and mailbox receipt distinguished; unknown acceptance/retry/reconciliation without duplicate effects | Efe / Emirhan |
| Candidate privacy / NFR-03–05 | Verified own-status only; code/session expiry, attempt/rate limits and enumeration/cross-candidate denial; candidate responses exclude AI/internal data | Efe / Barkın / Emirhan |
| Recovery / NFR-06,09 | Coordinate authorized separate-worker/database/storage interruption and #104 rollback; trusted TLS/Atlas health, application persistence, exact-version linkage and no stale publication/duplicate processing/notifications | Emirhan / Kaan / Efe |

Agents must not initiate Offer/Rejected transitions through AI automation. Live
human recruitment actions remain with the authorized human operator. Fault tests
require the operator's isolated scope/window; missing authorization is recorded
as NOT RUN, without disrupting shared infrastructure.

Cross-reference #76/#103's actual security and course-quality evidence, plus
metadata API p95 ≤ 1 second at 10 concurrent users for 5 minutes, measuring AI
timing separately. Keep the SonarQube/SonarCloud course-acceptance question visible
until the accountable course decision is recorded. Historical results need an
explicit applicability check against the delivered revision.

## Archive, release and rollback cross-check

Efe supplies the source-only archive and release references; Emirhan supplies
deployment and rollback evidence. Record the archive SHA-256 and inventory,
compare included source bytes with the frozen Git tree, and account for every
intentional exclusion. Include relevant source, English Markdown documentation
and deployment definitions. Check for and exclude bundled libraries,
`node_modules`, virtualenvs, credentials/secret `.env` files, raw resumes/provider
content and unnecessary large generated assets. Review examples separately for
synthetic-only data; do not print suspected secret contents into evidence.

Reconcile archive source, release source, deployed web/API/worker and tested SHA;
record any mismatch as blocking. Check that #104 restored its documented known-good
images together and verified preserved compatible data. An older smoke image or
successful process stop does not establish an integrated rollback release.
Preparing evidence does not authorize tagging, publishing, deployment, rollback,
data deletion or Learn submission. Efe records the actual 30 November submission
receipt separately under #77.

## Early checkpoint — 15 November 2026

Source: `a6cba4ab7dc675ad6ac47e299ec8a4fc4a70aea5`, verified GitHub `main` and
authorized fetch result; branch `docs/107-freeze-acceptance`. Product/test source
was unchanged. The pre-existing PR-template edit was preserved and excluded from
test inputs. This document and the dated weekly-report addendum are preparation.

Windows environment: CPython 3.14.0, pytest 9.2.0, Behave 1.3.3 and Ruff 0.17.4,
using the existing `backend/.venv/Scripts/python.exe`. No dependencies installed.
`pip check` passed, but **boto3 is missing despite being in the current lockfile**;
dependency consistency does not establish lockfile completeness.

Docker Desktop was started; server 29.9.3. Reused existing images without build,
pull or installation:

- Runner: `sha256:58e8d873f0f0cbf548a79351533fabc55d92edd508f4448ac083007f301e1779`.
- MongoDB: `sha256:9896df581dfd0718b7abe112f4c37598d0986c54060e4ec1384997e6503c8c71`.

Runner: Python 3.12.16, Node 22.13.0, pnpm 11.28.5, pytest 9.2.0,
Playwright 1.64.1, Chromium 156.0.8078.4. Real MongoDB 7.0.48 ping returned 1.0.
Runner `pip check` passed; boto3 is also missing there. Its old Python dependency
environment is not a freshly reproduced current backend lockfile.

The runner's 43 frontend build/test input files were compared byte for byte with
the current checkout using SHA-256: `package.json`, both pnpm manifests,
`index.html`, TypeScript/Vite/ESLint configuration and all files under
`src`, `public`, `scripts`. All matched before execution. Frontend tests/build
therefore used current frontend inputs and its already-installed locked packages.
Backend app/tests were bind-mounted read-only from this checkout; the old image's
backend source was not used for the integration results.

### Commands and actual results

For host commands below, directory is `backend` and `$taskPython` is the existing
absolute `backend/.venv/Scripts/python.exe` path. For Docker commands, directory
is the repository root. Define these PowerShell variables:

```powershell
$taskPython = 'C:/Users/Msi/Desktop/HireTrack/backend/.venv/Scripts/python.exe'
$runner = 'sha256:58e8d873f0f0cbf548a79351533fabc55d92edd508f4448ac083007f301e1779'
$compose = 'infra/integration/compose.yaml'
$appMount = 'C:/Users/Msi/Desktop/HireTrack/backend/app:/workspace/backend/app:ro'
$testMount = 'C:/Users/Msi/Desktop/HireTrack/backend/tests:/workspace/backend/tests:ro'
```

| Actual command | Result / limitation |
|---|---|
| `& $taskPython -m pip check` | Exit 0, no broken requirements; boto3 absent |
| `& $taskPython -m ruff check --select E9,F63,F7,F82 app tests` | Exit 0, all checks passed |
| `& $taskPython -m pytest tests -q -rs --tb=short` | Exit 0; **772 passed, 10 skipped**, 1 warning, 22.71s; Windows Python 3.14, not full Python 3.12 CI |
| `& $taskPython -m behave tests/bdd/features --format progress --no-snippets` | Exit 1; features 4 passed / 6 error; scenarios **21 passed / 26 error**; steps 77 passed / 12 skipped / **80 undefined**; 5.509s |
| `& $taskPython -m behave tests/bdd/features --tags '@automated' --format progress --no-snippets` | Exit 0; features 5 passed / 5 skipped; scenarios **21 passed / 26 skipped**; steps 73 passed / 96 skipped; 3.860s. All five UC-07 scenarios ran and passed |
| `docker compose -f $compose up -d --wait mongo` | Exit 0; previously stopped synthetic MongoDB became healthy; no published ports |
| `docker compose -f $compose run --rm --pull never --no-deps --volume $appMount --volume $testMount runner python -m pytest tests/test_local_mongodb_integration.py tests/test_local_resume_mongodb_integration.py tests/test_s3_runtime_wiring.py::test_local_mongo_s3_composition_persists_exact_version -q -rs --tb=short -p no:cacheprovider` | Exit 0; **5 passed**, 0 skipped, 1 warning, 7.00s; real MongoDB, explicit memory/stub storage, no real S3 |
| `docker compose -f $compose run --rm --pull never --no-deps --volume $appMount --volume $testMount runner python -m pytest tests/e2e/test_recruitment_browser.py -q -rs --tb=short -p no:cacheprovider` | Exit 0; **1 passed**, 0 skipped, 1 warning, 18.58s; real local Chromium/API/MongoDB requisition journey only |
| `docker run --rm --network none --workdir /workspace/frontend $runner pnpm test` — first run | Exit 1; **74 passed, 3 failed** in `JobManagement.test.tsx`; two 5s timeouts and an unexpected title after typing; other checks were running concurrently |
| `docker run --rm --network none --workdir /workspace/frontend $runner pnpm exec vitest run src/JobManagement.test.tsx` | Exit 0; **5 passed**, 4.95s total; unchanged assertions/timeouts, no competing test/build job |
| `docker run --rm --network none --workdir /workspace/frontend $runner pnpm test` — full retry after other jobs ended | Exit 1; **76 passed, 1 failed**, 14.92s; the create/publish/close scenario still exceeded its unchanged 5s timeout |
| `docker run --rm --network none --workdir /workspace/frontend $runner pnpm exec vitest run --maxWorkers=1 --no-file-parallelism` — scheduling diagnostic | Exit 0; **77 passed**, 10 files, 27.15s; same assertions and timeouts, file concurrency disabled |
| `docker run --rm --network none --workdir /workspace/frontend $runner pnpm lint` | Exit 0 |
| `docker run --rm --network none --workdir /workspace/frontend $runner pnpm build` | Exit 0; TypeScript and Vite build passed; artifacts stayed in the disposable container |

Preserve both default frontend failures when interpreting the passing diagnostic.
Default `pnpm test` remains failing locally; serialization is not a committed CI
change or resolution. The observations support a scheduling-sensitive test symptom,
not a proved product root cause. Owner handoff: Barkın for frontend investigation,
Umut for reproduction/verification before freeze. No assertions or timeouts changed.

Retained pytest skips: browser (1), real-MongoDB tests (5), offline real-SDK tests
requiring missing boto3 (4). The six opt-in local cases subsequently passed in
Docker as listed above; that does not rewrite the original suite's skip count.
The four SDK skips remain unverified: SDK/dependency setup owners Efe/Emirhan,
QA rerun owner Umut. Reproduce the reviewed lockfile with separate installation
authorization before claiming complete backend regression.

Full Behave gaps: five scenarios each in UC-03/04/05/06/08 plus the requisition
audit scenario. Reuse #105/#123 for coverage work; do not relabel these undefined
steps as application endpoint failures. The selected green suite excludes them.
Existing Starlette/httpx deprecation warnings were retained.

Operational corrections: the first unquoted PowerShell `@automated` invocation
failed argument parsing and ran no scenarios; quoting it produced the recorded
result. Compose rejected an initial `--no-build` flag before running tests; the
recorded commands use supported `--pull never --no-deps`, with existing images.

Teardown: `docker compose -f $compose stop` exited 0; `ps -a` showed MongoDB
exited 0 and `docker volume ls --filter name=hiretrack-int-baseline` confirmed
the retained synthetic volume. No database or volume was deleted. Docker Desktop
remains running; no cloud service was changed.

### Documentation verification

From the repository root, run `git diff --check` and this stdlib-only check. It
also checks the untracked acceptance document, which `git diff --check` omits:

```powershell
@'
from pathlib import Path
import re
paths = [Path('docs/reports/umut/DEL10_FREEZE_ACCEPTANCE.md'),
         Path('docs/reports/umut/WEEK_06_REPORT.md')]
count = 0
for path in paths:
    text = path.read_text(encoding='utf-8')
    assert all(line == line.rstrip() for line in text.splitlines()), path
    assert sum(line.startswith('```') for line in text.splitlines()) % 2 == 0, path
    for target in re.findall(r'\]\(([^)]+)\)', text):
        if '://' in target or target.startswith('#'):
            continue
        assert (path.parent / target.split('#')[0]).is_file(), (path, target)
        count += 1
print(f'PASS: {len(paths)} documents; {count} local links; whitespace and fences')
'@ | & backend/.venv/Scripts/python.exe -
```

Final results and preservation checks are recorded in the weekly-report addendum.

## Review and final disposition

Only documentation and local verification are delivered here. Product behavior,
API contracts, server authorization, human hiring authority, dependencies and CI
are unchanged. No credentials, signed URLs, real candidate records, resume text
or provider payloads are retained in this evidence. No commit, push, remote
Issue/PR update, release or external submission is included.

Preparation may be reviewed independently; #107 remains open until the actual
frozen regression, deployed journeys, identity/archive/rollback checks and human
acceptance are linked under #107/#77 and the owner's execution-week report.
For an authorized non-PM PR, include @bufubro-1 as reviewer; reviewer assignment
does not establish acceptance.

Suggested PR title: **Document freeze acceptance procedure and early regression (#107)**.
Describe this as preparation, link #107 rather than closing it, and disclose the
full Behave failure, SDK skips, default frontend failures and missing live/frozen
release evidence. Codex prepared the document and ran the recorded checks;
independent human review is pending.

## Readiness and owner handoff — 16 November 2026

Tracking: [#107](https://github.com/bufubro-1/HireTrack/issues/107), parent
[#77](https://github.com/bufubro-1/HireTrack/issues/77). Requirements remain
UC-01–UC-08, AWS-04/05 and NFR-07. This dated update supplements the historical
15 November checkpoint; its results are not transferred to a future release.

Umut confirmed that the frozen candidate and deployment identities are not ready.
The [PM's tracking correction](https://github.com/bufubro-1/HireTrack/issues/107#issuecomment-6917218484)
also establishes that merged preparation PR #148 did not complete release
acceptance. Keep #107 OPEN and its final acceptance criteria pending.

### Accountable release handoff

| Owner / tracking | Required handoff | Current disposition |
|---|---|---|
| Efe, @bufubro-1 / #77 | Designate the full frozen source SHA, freeze timestamp, reviewed release/PR references, source archive with SHA-256 and exclusions, and explicit blocker disposition | PENDING; no frozen SHA was supplied |
| Emirhan, @Emoli22 / #75 and #102 | Supply the browser-trusted HTTPS environment, immutable frontend/API/worker image digests and source linkage, configuration/schema versions, readiness evidence and synthetic access through the approved secure channel | PENDING / live deployment UNVERIFIED; no release identities were supplied |
| Emirhan, @Emoli22 / #104 | Supply known-good source/images and actual authorized recovery/rollback results, persistence/VersionId and duplicate-effect checks, downtime and compatibility limits | PENDING; the current Issue still records rehearsal as not performed |
| Umut, @umuterginkaya / #76, #105, #106 and #107 | Reconcile those identities, obtain the reviewed testing report, execute frozen regression and independent deployed journeys, retain all failures/skips, and link human review and acceptance under #107/#77 | BLOCKED for final acceptance; local readiness evidence below only |

The account @Emoli22 was verified through GitHub's user record as Emirhan Sandal
and through repository collaborator access. No credentials or private access
details belong in this document or PR.

Efe and Emirhan are requested reviewers for this handoff. A reviewer request or
document approval does not supply the missing release evidence or final acceptance.
Targets remain 26 November rollback rehearsal, 27 November freeze regression,
28–29 November independent deployed acceptance and 30 November human code
submission, Europe/Istanbul. Recheck identities immediately before final execution;
any changed candidate requires evidence for that actual candidate.

### Fresh local readiness evidence

Tested source: **`0b75b4b0b82faaeefbdc0d0b2d104e3de29099c7`**, verified as GitHub
`main` through its read-only ref API on 16 November. This is a development snapshot,
not a designated frozen release. A local Git archive was extracted into a temporary
directory; no fetch, checkout, branch switch or worktree was used. The existing
task branch remains `docs/107-freeze-acceptance` at baseline `089d4583704b5e4cfeee82234d5ec3742fd1b431`.
That baseline is an ancestor of the verified main; only the two documentation
changes in this follow-up are intended for review. Tests used the archived main
source, not the older checkout or unmerged PR #123.
Backend app/tests, API and frontend inputs were compared with that Git tree;
the only byte differences in those inputs were Windows LF/CRLF export conversion.
The temporary export is not the final submission archive.

Backend environment: Windows, CPython 3.14.0, pytest 9.2.0, Behave 1.3.3 and
Ruff 0.17.4, reusing the existing virtual environment. Host application settings,
`HIRETRACK_*`, `VITE_*`, `AWS_*` and `BOTO_*` environment variables were excluded
from child processes; EC2 metadata was disabled. The archive contains no local
`.env`. Bytecode and pytest/Ruff repository caches were disabled. No dependencies
were installed. Python 3.12 CI equivalence is not established; boto3 remains absent.

The following commands ran from the extracted `backend` directory. `python`
denotes `C:/Users/Msi/Desktop/HireTrack/backend/.venv/Scripts/python.exe`.
Elapsed values are wall-clock seconds including process startup.

| Actual command | Exit | Actual result | Elapsed |
|---|---|---|---|
| `python -m pip check` | 0 | No broken requirements; does not establish lockfile completeness | 1.69s |
| `python -m ruff check --select E9,F63,F7,F82 --no-cache app tests` | 0 | All selected checks passed | 0.46s |
| `python -m pytest tests -q -rs --tb=short -p no:cacheprovider` | 0 | **817 passed, 12 skipped**, 1 Starlette/httpx deprecation warning; pytest time 51.48s | 56.58s |
| `python -m behave tests/bdd/features --format progress --no-snippets` | 1 | Features 4 passed / 6 error; scenarios **21 passed / 26 error**; steps 77 passed / 12 skipped / **80 undefined** | 14.43s |
| `python -m behave tests/bdd/features --tags '@automated' --format progress --no-snippets` | 0 | Features 5 passed / 5 skipped; scenarios **21 passed / 26 skipped**; steps 73 passed / 96 skipped; all five UC-07 scenarios executed | 7.42s |

Retained pytest skips: **7** opt-in real-MongoDB cases, **1** browser case and
**4** offline real-SDK cases requiring boto3. No local MongoDB/browser rerun was
performed in this checkpoint. Owners: Umut for isolated integration/browser
verification; Efe/Emirhan for a reviewed complete dependency environment, then
Umut for SDK reruns. Existing 15 November integration results remain historical.

Frontend source came from the same extracted SHA, mounted read-only into the
existing runner **`sha256:58e8d873f0f0cbf548a79351533fabc55d92edd508f4448ac083007f301e1779`**.
Node 22.13.0 / pnpm 11.28.5 were reused. Before execution, `package.json`,
`pnpm-lock.yaml` and `pnpm-workspace.yaml` matched the image byte for byte by
SHA-256. Each disposable, network-disabled container copied the current frontend
source to `/tmp/checkpoint/frontend` and linked the image's installed
`node_modules`; the image's old frontend source was not tested. Commands ran
sequentially after backend tests, without competing task test/build jobs.
No image build/pull or dependency installation was requested.

With `$sourceFrontend` pointing to the extracted `source/frontend` directory and
`$runner` set to the digest above, the exact container wrapper was:

```powershell
docker run --rm --pull never --network none --mount "type=bind,source=$sourceFrontend,target=/checkpoint-input,readonly" $runner sh -c 'mkdir -p /tmp/checkpoint/frontend && cp -a /checkpoint-input/. /tmp/checkpoint/frontend/ && ln -s /workspace/frontend/node_modules /tmp/checkpoint/frontend/node_modules && cd /tmp/checkpoint/frontend && pnpm test'
```

For lint and build, the final `pnpm test` command was replaced with `pnpm lint`
and `pnpm build`, respectively, in separate containers using the same wrapper.

| Actual frontend command | Exit | Actual result | Elapsed |
|---|---|---|---|
| `pnpm test` | 1 | **90 passed, 5 failed**, 12 files (9 passed / 3 failed); Vitest time 29.51s | 37.61s |
| `pnpm lint` | 0 | ESLint passed | 8.03s |
| `pnpm build` | 0 | TypeScript and Vite production build passed; output remained in the disposable container | 19.59s |

The five frontend failures were two `JobManagement` scenarios, one
`LiveApplication` scenario and two `LiveUsers` scenarios. Four exceeded the
unchanged 5-second timeout; the job-edit case could not find its expected heading.
These are failing local observations; no product root cause or correction is
claimed. Barkın and Umut retain investigation/reproduction. Assertions, timeouts,
CI selection and worker concurrency were unchanged; no serial retry was run here.

Full BDD still has undefined UC-03/04/05/06/08 and requisition-audit coverage.
Track this through #105/#123. PR #123 is unmerged and its latest PM review requests
a connection-free mixed-MongoDB-seed rejection regression in the new candidate
test helper; it is not release coverage. The positive-filter, notification/audit
and independent cloud/security/performance/course-quality gates remain separate.
See the [testing-report checkpoint](https://github.com/bufubro-1/HireTrack/issues/76#issuecomment-6902018869)
and [cloud entry checkpoint](https://github.com/bufubro-1/HireTrack/issues/106#issuecomment-6902018345).
Those linked outcomes are historical, not fresh service runs here.

### Scope and review evidence

Only this acceptance document and [Week 7 report](WEEK_07_REPORT.md) are changed.
`git diff --check` and a stdlib-only documentation check passed: two documents,
seven local file links, balanced fenced blocks and no trailing whitespace.
The historical acceptance checkpoint, Week 6 file and PR-template edit were
also verified as preserved.
The Week 6 record and pre-existing PR-template edit are preserved. No product,
test, API, RBAC, human hiring authority, dependency, CI or deployment behavior is
changed. Synthetic fixtures only; no real candidate records, credentials, signed
URLs or provider payloads are included. Local checks do not establish live AWS,
same-release journeys, archive parity, rollback or independent human acceptance.

Umut explicitly requested a PR to Efe and Emirhan for this handoff. Commit/push
and PR creation are the publication scope; merge, deployment, tagging, Issue or
Project status changes and external submission remain outside it. Record review
and owner handoffs in the PR, then link actual final acceptance under #107/#77
and the execution-week report when its prerequisites and human review exist.

## Owner review and schedule clarification — 16 November 2026

This dated PM clarification, requested by Efe, supplements the earlier checkpoints
without rewriting Umut's historical evidence. Tracking remains #107/#77.
[#153](https://github.com/bufubro-1/HireTrack/pull/153) was merged as
`e24caf05dcfb659d98984d3863ad858e4041bb91`; its documentation remains in place.
The earlier publication-status statements describe their original checkpoints.

[Emirhan's 16 November approval](https://github.com/bufubro-1/HireTrack/pull/155#pullrequestreview-5923590788)
is `APPROVED` and supersedes his
[earlier `COMMENTED` review](https://github.com/bufubro-1/HireTrack/pull/155#pullrequestreview-5922893713).
It covers only the mechanical correctness of #155's revert: the exact inverse
of `e24caf0` against parent 1. It confirms no delivery dates and does not decide
whether #153's documentation is kept or reverted; that remains the PM's decision.
His runtime and recovery responsibilities are confirmed and still **PENDING**:
#75/#102 release identities and the #104 rehearsal. No completed integrated
recovery/rollback rehearsal is established by that approval.

The 26 November recovery rehearsal, 27 November freeze and 28–29 November
independent acceptance remain team planning targets, Europe/Istanbul. Emirhan's
feasible delivery dates and dependency assessment remain pending confirmation
under [#102](https://github.com/bufubro-1/HireTrack/issues/102) and
[#104](https://github.com/bufubro-1/HireTrack/issues/104). No revised ETA or personal
date commitment is inferred. The 30 November 2026, 23:59 course code-submission
deadline is unchanged.

Emirhan is requested to review this clarification and record his feasible dates,
blocking inputs and downstream impact under #102/#104. Umut is requested to
review preservation of the acceptance procedure and historical evidence.
[#155](https://github.com/bufubro-1/HireTrack/pull/155) remains open while this
replacement clarification is reviewed. After independent review and a separately
authorized merge of this clarification, close #155 without merging its revert
and link the replacement PR. This note does not authorize either action.

Final acceptance remains **NOT RUN / BLOCKED on release identity**; #107 remains
OPEN. Document review or merge supplies no deployment, rollback, archive-parity
or final acceptance evidence. The preceding test results remain historical;
this clarification records no new product tests or live execution.

## PM disposition correction — 17 November 2026

This dated correction supersedes the pending keep/revert decision and future
closure workflow in the preceding 16 November clarification. All earlier
checkpoints, commands, counts and publication statements remain historical.

The [PM disposition of #155](https://github.com/bufubro-1/HireTrack/pull/155#pm-disposition--16-november-2026)
records Efe's decision to retain #153's merged readiness/handoff documentation
and retire the rollback proposal. GitHub records #155 as **CLOSED without a
merge** at `2026-11-16T19:14:39Z`. No further closure or revert action is needed;
review of [#160](https://github.com/bufubro-1/HireTrack/pull/160) remains separate.

Emirhan's #155 approval covers mechanical revert correctness only. His #75/#102
release-identity and #104 recovery/rehearsal responsibilities remain **PENDING**;
delivery dates remain unconfirmed under #102/#104. The 26 November rehearsal,
27 November freeze and 28–29 November independent acceptance remain team planning
targets, Europe/Istanbul. The 30 November 2026, 23:59 course code-submission
deadline is unchanged.

#107 remains OPEN and final acceptance **NOT RUN / BLOCKED on release identity**.
This correction records no product tests, live deployment/recovery, archive
parity or final acceptance. Review evidence belongs in #160; actual release and
acceptance evidence remains under #107/#77 and the execution-week report.
