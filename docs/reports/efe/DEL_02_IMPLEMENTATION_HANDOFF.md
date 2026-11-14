# DEL-02 — Backend Upload Safety Handoff

**Date:** 12 November 2026
**Owner:** Efe Emin Uzundemir (`@bufubro-1`)
**Task:** [DEL-02 #69](https://github.com/bufubro-1/HireTrack/issues/69)
**Storage prerequisite:** [DEL-02-01 #81](https://github.com/bufubro-1/HireTrack/issues/81)
**Branch:** `fix/69-resume-intake`
**Inspected baseline:** `e65a9b1291f956ae06bc42583d793a00bbabe83a`
**Revision identification:** This handoff accompanies the implementation commit. Use the task PR's head SHA to identify the changes; the baseline SHA alone does not identify the implementation.

## Result and acceptance boundaries

| Work package | Current evidence |
|---|---|
| Durable rejection and retained cleanup references | Implemented; synthetic HTTP/concurrency regressions pass on Python 3.12.16. |
| Accepted grant lifetimes and three-issuance cap | Implemented; clock-boundary, environment configuration and replay tests pass on Python 3.12.16. |
| Approved SDK/runtime storage factory | Pending #81's approved SDK/version, dependency and runtime configuration handoff. No factory, SDK dependency or live adapter wiring is claimed. |
| Integrated persistence/browser/S3 acceptance | Partial: real MongoDB persistence/restart/concurrent completion and the existing login/job-publication browser baseline pass. Real S3 and the browser application/upload journey remain UNVERIFIED. |

Requirements: UC-02; FR-03–FR-05, FR-16, FR-18; NFR-02–NFR-07; AWS-02.
The duration policy follows SDD-D01 in [design PR #62](https://github.com/bufubro-1/HireTrack/pull/62).
The user selected three committed upload-intent issuances, retained rejection metadata without automatic deletion, and runtime integration after #81's handoff.

## Behavior and compatibility

- Invalid bytes are rejected by a compare-and-set on the current awaiting intent and absence of an accepted resume. The private version is retained; rejection time and observed VersionId are recorded. Database failure leaves the object available for retry.
- Re-initiation compares the previous intent identity and state, preventing concurrent rejection metadata from being overwritten. A conflicting change returns `409`; repeated terminal rejection returns `422`.
- `UploadTarget.expires_at` is a new required internal adapter field. The S3 adapter derives it from SigV4 signing parameters; missing, ambiguous or invalid signing expiry fails closed as `StorageUnavailable`. SDK compatibility still needs #81 verification.
- The API returns and persists the signed PUT expiry, separately from completion expiry. Temporary credentials may expire sooner. This timestamp alone does not authorize cleanup or resolve in-flight PUT races.
- Retired intents preserve only identity, key, state, expiry and known rejection metadata, without copying credential hashes. Legacy missing PUT expiry remains unknown (`None`); no bulk migration or deletion is performed.
- Explicit configuration must use the values below. Other configured values are rejected; unset policy still returns `503` from intake. Existing environments with different values need deliberate configuration alignment.

| Environment variable | Required value |
|---|---:|
| `APPLICATION_UPLOAD_SECRET_TTL_SECONDS` | `1800` |
| `RESUME_UPLOAD_URL_TTL_SECONDS` | `600` |
| `RESUME_COMPLETION_TTL_SECONDS` | `900` |
| `RESUME_UPLOAD_MAX_ATTEMPTS` | `3` |

The application secret is checked before and after signing. A valid late initiation receives independent URL/completion lifetimes. Exactly expired credentials are rejected. The persistent counter counts committed issuances, including replacements; completion retries and failed issuance do not consume attempts. The fourth issuance returns `429`.

Existing routes and response fields remain intact. Exact-version accepted resume metadata and one durable pending run remain an atomic application-document write. AI behavior, human workflow, canonical audit/notification dispatch, global gateway rate limiting and cleanup execution were not changed. No autonomous hiring decision was added.

## Fresh checks

Working directory: the isolated checkout's `backend/`. Interpreter:
`.venv/bin/python` (**3.12.16**), installed after explicit user authorization
for isolated local test setup. Dependencies were installed from the unchanged
hashed `requirements.lock`. The README's optional Playwright **1.64.1** and
Chromium were installed in that test environment without changing project dependencies.
Frontend checks used existing Node **26.13.0** and pnpm **12.17.0**, rather than
CI's Node 22.13.0 / pnpm 11.28.5. Matching-CI frontend verification remains pending.

| Exact command | Result |
|---|---|
| `HIRETRACK_RUN_BROWSER_TEST=1 HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:27018 .venv/bin/python -m pytest tests -q -rs --tb=short` | 308 passed, no skips; one existing Starlette/httpx deprecation warning. |
| `.venv/bin/python -m ruff check --select E9,F63,F7,F82 app tests` | PASS. |
| `.venv/bin/python -m behave tests/bdd/features --tags @automated --format progress --no-snippets` | 14 scenarios / 46 steps passed; 31 scenarios / 115 steps skipped. This selected suite is not whole-product acceptance. |
| `pnpm test` (working directory `frontend/`) | 67 tests passed. |
| `pnpm lint` (working directory `frontend/`) | PASS. |
| `pnpm build` (working directory `frontend/`) | PASS. |
| `git diff --check` | PASS. |

Initial preliminary verification on Python 3.14.9 produced 305 passes and three
opt-in skips. After user-authorized setup, all three opt-in tests also passed
in the full Python 3.12 run above. MongoDB 7.0 ran in
`hiretrack-del02-8808-mongo`, published only on `127.0.0.1:27018`, with named
volume `hiretrack-del02-8808-mongo-data`. The test container was stopped after
verification; its synthetic databases and volume were retained, not deleted.
No live S3, AWS resource or email operation was performed.

The new HTTP safety regressions are in the existing UC-02 test module so that
the unchanged CI workflow includes them. The new real MongoDB test uses a
memory storage double; its passing result does not establish S3 conditional
write/replay enforcement. The browser test covers login and job publication,
not PDF application intake: the current main application form remains disabled
in live mode, pending #56/#74 frontend integration.

New rejection tests were observed failing before implementation (four failures); grant/signer tests likewise exposed missing policy and expiry behavior before their fixes. Additional regressions reproduced rejection/re-initiation metadata loss and secret expiry during signing, then passed after fixes.

The frontend pnpm command unexpectedly performed a lockfile-based dependency
reconciliation before the initial tests. No manifest or lockfile was changed.
The Playwright installer also pruned an older shared Chromium cache entry while
installing its documented browser version. No system package was installed.

## Remaining verification and ownership

1. Umut independently reviews/reruns the evidence on the PR's exact head. The local setup and passing run do not automatically accept or close #79/#80; those owners retain their baseline/environment acceptance work.
2. For repeat resume persistence checks in an authorized test environment, run `HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:27018 .venv/bin/python -m pytest tests/test_local_resume_mongodb_integration.py -q`. This writes only a randomly named `hiretrack_synthetic_resume_*` database and uses a memory storage double; it proves no S3 behavior. Synthetic records are retained for inspection, with no automatic database deletion.
3. Emirhan supplies the #81 SDK/configuration handoff. Efe then implements the planned storage factory with explicit `RESUME_STORAGE_BACKEND=s3`, `RESUME_S3_BUCKET` and `AWS_REGION`, preserving explicit injected stores and failing closed when runtime configuration is unavailable. Dependency installation and provisioning/deployment retain their separate authorization gates.
4. Efe, Emirhan, Barkin and Umut verify real signed PUT/completion, exact VersionId, checksum/expiry/replay/authorization failures and browser recovery on the same identifiable revision. Kaan receives the verified object/run reference; AI/worker acceptance remains separate.
5. Complete an independent human review, record the implementation revision and actual acceptance links on #69 and in the current weekly report when authorized. Do not close #69 or change historical/remediation checkboxes from this local result.

The user authorized committing/pushing this scoped work and opening its review
PR. No merge, AWS deployment or live-data deletion is included. Existing work
in the original checkout, including its `backend/.env.example` deletion, was preserved.

A separate read-only agent inspected the tracked diff and both new test files
and reported no actionable introduced defect. It did not rerun runtime suites
or verify live services. This supplements, and does not replace, independent
human review or acceptance.

## Suggested PR text

**Title:** `fix: persist safe resume rejection and enforce upload grant policy`

**Description:**

Invalid resume completion previously deleted the current object before recording rejection, allowing a still-valid conditional PUT to become reusable and losing the object if the database write failed. Retain the private version, atomically persist rejection and preserve cleanup references across re-initiation. Enforce the approved 30/10/15-minute grant lifetimes and three committed issuances, and persist the signer's expiry.

Refs #69; storage runtime prerequisite #81. Local checks and unavailable acceptance gates are recorded above. Runtime SDK wiring, cleanup execution and real-service acceptance remain pending. Intended independent reviewers: Umut (`@umuterginkaya`) for tests/authorization and Emirhan (`@Emoli22`) for the storage handoff. Do not use an automatic closing keyword for #69.
