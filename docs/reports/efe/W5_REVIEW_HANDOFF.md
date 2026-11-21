# W5-E01–03 — Review and PR Package

**WF-API-01 update:** The user requested that the four missing acceptance APIs/tests
also be resolved. This expansion builds on top of the initial W5 delivery below:
existing assessment/run read, authorized human transitions, immutable scorecard,
and safe notification-event read.
Latest full backend suite: **283 PASS, 2 SKIP**; BDD: **14 PASS, 31 SKIP**.
The previous four FAIL records belong to that earlier verification snapshot.
Two ratings (1–5), required feedback/single submission, and application-scoped manager
write authorization were recorded as user preferences; assignment/delivery
management and technical acceptance by the other owners remain open.
AWS topics are addressed separately in [Emirhan review PR #58](https://github.com/bufubro-1/HireTrack/pull/58).

**Preparation date:** 8 November 2026<br/>
**Owner:** Efe Emin Uzundemir<br/>
**Status:** [Draft PR #57](https://github.com/bufubro-1/HireTrack/pull/57) open;
source commit CI succeeded, independent human review open.<br/>
**Local review base:** `docs/aws-shared-decisions` / `d2c9705`.<br/>
**Delivery base:** Fetch-verified `origin/main` `37462eca5b7ab635210ee8a681a473c7ff4fbcd6`;
delivery branch `feature/w5-application-intake`.
The original working tree is preserved; the text of [separate AWS proposal PR #55](https://github.com/bufubro-1/HireTrack/pull/55)
is kept out of this delivery.

**Source commit:** [`19d3ee7`](https://github.com/bufubro-1/HireTrack/commit/19d3ee73bbcb73e121e59c906a37c22976de216c).<br/>
**Remote source CI:** [run `42512296202`](https://github.com/bufubro-1/HireTrack/actions/runs/42512296202)
backend and frontend jobs SUCCEEDED. The head check following documentation
updates is verified separately on the PR.

The [weekly report](WEEK_05_REPORT.md) preserves product acceptance statements
and earlier environment results. This document provides the current review scope
and proposed PR text. No Issue number was fabricated; tracking IDs are W5-E01–06
and AWS-02, with linked items #26 and #46.

## Review scope

- Application creation, staff list/detail, and two upload endpoints; single-organization
  RBAC, grant digests, data minimization, and safe error responses.
- Atomic metadata and pending job persistence after real byte/MIME/signature/SHA-256
  verification; version-bound extraction, worker claiming, and immutable attempt results.
- S3 adapter draft and request layer adapted from Barkın's previously merged W5 client;
  dynamic signed headers and retry contract.
- Relevant OpenAPI, automated BDD/pytest and CI coverage; updated status/decision documents.

`HireTrack_CMPE331_REMEDIATION_TODO.md` had been modified by the user from the start
and is excluded from the package. Existing branch/commit history is preserved. No
manifest/lockfile changes, data migrations, or cloud deployments were performed.
Recommended dedicated task branch: `feature/w5-application-intake`; the user separately
authorized branch/fetch/commit/push and draft PR operations for this task.
All other authority boundaries in [AGENTS.md](../../../AGENTS.md) §2 remain in effect.

## Technical review outcome and reviewer questions

Fixed during the agent's self-review:

| Finding | Impact | Fix and evidence |
|---|---|---|
| R1 — `412` after a lost PUT response | Retrying the same target was repeatedly rejected, preventing completion | After `412`, backend byte/version verification is invoked; backend rejection is never converted into success. Added success and checksum-rejection tests. |
| R2 — `403` on an expired PUT URL | The client reused the expired target | The target is cleared and a fresh intent is requested for the same application. Added retry test. |

These findings were fixed locally. Agent review is not an independent human review.
Domain owners should inspect the following concrete points:

| Reviewer | Check / expected record |
|---|---|
| Oğuzhan | Single-organization manager read boundary and alignment of ObjectId `interviewer_ids` membership with the future assignment contract |
| Umut | 401/403/404/422/503 responses, resource scoping, byte rejection, concurrent completion, DB failure, and stale worker write prevention; verification that tests assert observable behavior |
| Kaan | Extraction from the verified version, parser error/uncertain states, attempt history, and non-persistence of raw text |
| Emirhan | Secret/token minimization, fail-closed behavior in unconfigured environments, index permissions; signer/bucket/retention/worker decisions for AWS-SHARED-04/05/06 |

W5-E01–03 product behaviors were accepted by the user in chat. No other team
member's opinion or PR approval was assumed. Real MongoDB concurrency/index
behavior and real S3 checks were not executed in this package; cloud/runtime
acceptance is a separate gate.

## Reproducible checks

Clean environment setup (at repository root):

```sh
uv python install 3.12 --install-dir /tmp/hiretrack-w5-review-python
uv venv --python /tmp/hiretrack-w5-review-python/cpython-3.12.16-linux-x86_64-gnu/bin/python3.12 /tmp/hiretrack-w5-review-venv --cache-dir /tmp/hiretrack-w5-review-cache
uv pip install --python /tmp/hiretrack-w5-review-venv/bin/python --require-hashes -r backend/requirements.lock --cache-dir /tmp/hiretrack-w5-review-cache
```

Enforced CI backend scope inside `backend/`:

```sh
/tmp/hiretrack-w5-review-venv/bin/python -m pytest tests/test_health.py tests/test_schema_validation.py tests/test_fixtures.py tests/test_recruitment_read.py tests/requirements/test_uc01_requisitions.py tests/requirements/test_nfr02_input_validation.py tests/requirements/test_nfr03_authentication.py tests/requirements/test_uc07_administration.py tests/requirements/test_uc02_applications.py tests/requirements/test_nfr06_processing_resilience.py tests/requirements/test_uc06_application_filters.py tests/test_resume_storage.py tests/ai -q --tb=short
```

**Actual result: 231 PASS, 1 Starlette/httpx deprecation warning.**

Other checks and actual results:

| Command | Result |
|---|---|
| `/tmp/hiretrack-w5-review-venv/bin/python -m pytest tests -q --tb=short` | 231 PASS, 4 FAIL, 2 SKIP |
| `/tmp/hiretrack-w5-review-venv/bin/python -m behave tests/bdd/features --tags @automated --format progress --no-snippets` | 11 scenarios PASS, 31 SKIP |
| `/tmp/hiretrack-w5-review-venv/bin/python -m ruff check --select E9,F63,F7,F82 app tests` | PASS |
| `pnpm test` (`frontend/`) | 67 PASS |
| `pnpm lint && pnpm build` (`frontend/`) | PASS |
| `git diff --check -- .github/workflows/ci.yml api backend docs frontend` (repo root) | PASS |

The four failures in the full suite at that stage were `404` responses from the
assessment, pipeline, scorecard, and notification endpoints. Two opt-in tests
require a real localhost MongoDB and browser setup. Assertions were not relaxed.
These results are not proof of GitHub Actions or live staging execution.

## Proposed PR text

**Title:** Implement scoped applications and verified resume intake

### Problem and change

Adds the missing application APIs and verified resume intake flow under W5-E01–03.
Applications to published job postings are created in the `Applied` state; staff reads
are role- and resource-scoped server-side. Following PDF verification, resume metadata
and a single logical extraction job are persisted atomically. Repeated completion calls,
worker interruptions, and stale worker results are handled safely.
Requirements: FR-03–05/16/18, NFR-03–06; AWS-02.

### Validation

With Python 3.12.16 and the hash-verified lockfile, the CI backend scope achieved
231 PASS; BDD 11 PASS/31 SKIP; frontend 67 PASS; lint/build/diff checks PASS.
Full pytest at this snapshot was 231 PASS/4 FAIL/2 SKIP: the later-week assessment,
pipeline, scorecard, and notification endpoints were still unimplemented at that step.

### Risks and impact

The S3 adapter and client contract provide local evidence. By default, the application
does not enable uploads without an injected store and policy; SDK/runtime/bucket,
TTL/retention, and live recovery await the AWS-SHARED-04/05/06 decisions. Integration
of the candidate form with Barkın's W5 branch and AWS-01/02 staging acceptance remain
open. Metadata and attempts are embedded in the application document; there is no
separate migration. Tokens and raw PDF text are not persisted; AI never initiates
pipeline transitions.

### Evidence

The [W5 report](WEEK_05_REPORT.md) and this review package contain the exact commands,
the user's 42 PASS terminal output, and the E01–03 product behavior acceptances.
[Draft PR #57](https://github.com/bufubro-1/HireTrack/pull/57) and the
[source CI result](https://github.com/bufubro-1/HireTrack/actions/runs/42512296202)
are available; independent human review is pending.

### AI-assisted development

Codex assisted with code, synthetic tests, contract updates, and documentation.
The user executed the test group in their own terminal and approved the E01–03
product behaviors. Independent human technical review is pending.
