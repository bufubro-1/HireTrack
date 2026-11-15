# DEL-05 Implementation and Verification Handoff

Tracking: #72. Owner: @bufubro-1. Requirements: UC-02, FR-16, NFR-03–07; SDD-D01.

## Plan and execution ledger

Baseline: `361bb115844b7e0f60d4074c761c1489998a62ec`. Isolated branch: `feature/72-candidate-own-status`.

1. Update assigned delivery Issues: complete. #72, #95, #102, #105 and #106 preserve original content and acceptance checkboxes; assignments verified.
2. Implement existing candidate-access APIs with test-first HTTP coverage: implemented locally; human acceptance pending.
3. Add SES boundary, atomicity/privacy/failure tests and automated BDD: implemented and locally verified; live-service gates pending.
4. Run targeted/full verification and independent agent review: local checks complete with disclosed skips/full-BDD gaps; one agent finding fixed and regression verified; human/live acceptance pending.

Selected policy: eight-digit single-use codes, 600-second expiry, five incorrect attempts; opaque 900-second read sessions. Request limits: three per application and normalized email per rolling 900 seconds, 60-second issuance cooldown, 20 per source IP per rolling 900 seconds. New code supersedes prior challenge without revoking existing sessions.

The candidate response is an explicit allowlist of application/job IDs, pipeline state and timestamps. Separate candidate authorization cannot grant staff/upload rights. Code HMACs and read-token hashes only persist. Background email recovery requires a fresh request; no durable plaintext mail payload or automatic uncertain resend is permitted.

Pre-flight: request policy and sender injection feed all three endpoints. Exchange and issuance share one candidate-access document; conditional revisions must preserve existing sessions and enforce single-use across processes. Counter reservations are conservative: a later failed reservation may consume an earlier budget without issuing a code; no partial reservation may exceed a configured limit.

## External delivery and acceptance

- Barkin: #95 frontend; existing owner @magicontroll verified.
- Emirhan: #102 SES, separate HMAC secret, trusted client-address forwarding and security review; owner @Emoli22 verified.
- Umut: #105 automated independent coverage, #106 live synthetic browser/email acceptance; owner @umuterginkaya verified.

No live SES, browser, cloud or independent human acceptance is established. No commit, push, PR, deployment or merge is authorized by this implementation request.

## Actual verification

Commands ran from `backend/` using Python 3.14.7 and `.venv/bin/python`, installed from the unchanged `requirements.lock` with `--require-hashes` after explicit user authorization. CI uses Python 3.12; no fresh CI, frontend, cloud, browser or real MongoDB acceptance is claimed.

- Baseline pytest excluding the four initial DEL-05 tests: **333 passed, 2 skipped**.
- Initial four DEL-05 HTTP tests: **4 failed** on missing routes, before implementation.
- Expanded pre-implementation candidate tests: **18 failed** on missing functionality.
- SES adapter tests before its implementation: **8 failed**.
- Candidate allowlist schema / expired background-send regressions before their fixes: **2 failed**.
- `.venv/bin/python -m pytest tests/requirements/test_uc02_applications.py tests/test_schema_validation.py -q --tb=line`: **73 passed**.
- `.venv/bin/python -m pytest tests -q -rs --tb=line`: **369 passed, 3 skipped**, eight dependency deprecation warnings. Skips: opt-in recruitment browser test, existing local MongoDB test and new real MongoDB candidate concurrency/restart test. No `mongod`, Docker or Podman executable was available; no additional service was installed or provisioned.
- `.venv/bin/python -m behave tests/bdd/features --tags @automated --format progress --no-snippets`: **16 scenarios / 54 steps passed; 31 scenarios / 115 steps skipped**.
- `.venv/bin/python -m behave tests/bdd/features --format progress --no-snippets`: **exit 1**, 16 scenarios passed / 31 error, 94 undefined steps. Existing undefined coverage is not accepted behavior.
- `.venv/bin/python -m ruff check --select E9,F63,F7,F82 app tests`: **PASS**.
- `git diff --check`: **PASS**.

The new real MongoDB test is opt-in and was not executed against a server. Mongomock concurrency/restart checks are local evidence, not proof of multi-process real MongoDB behavior. No issue acceptance checkbox was changed. Full-product/live acceptance and independent human review remain open.

## Runtime composition and security handoff

The default `app.main:app` intentionally has candidate access disabled. The reviewed runtime must inject a `CandidateCodeSender` through `create_app(settings, candidate_code_sender=sender)`. `SesCandidateCodeSender(reviewed_ses_client, verified_sender_email)` accepts an existing SES client; no AWS SDK dependency or cloud connection was added. Its client must have positive connect/read timeouts of at most five seconds and no SDK retries (`total_max_attempts=1`, or `max_attempts=0` when total attempts is absent).

The separately reviewed SES runtime supplies verified synthetic sender/recipients, credentials, IAM and client construction. The adapter uses [SES SendEmail](https://docs.aws.amazon.com/boto3/latest/reference/services/ses/client/send_email.html) and checks [Botocore timeout/retry configuration](https://docs.aws.amazon.com/botocore/latest/reference/config.html); SDK/package approval remains in #102/#81. Provider acceptance and real mailbox receipt are different evidence.

Required environment configuration (all values are explicit):

```text
CANDIDATE_ACCESS_ENABLED=true
CANDIDATE_ACCESS_CODE_TTL_SECONDS=600
CANDIDATE_ACCESS_MAX_ATTEMPTS=5
CANDIDATE_ACCESS_SESSION_TTL_SECONDS=900
CANDIDATE_ACCESS_REQUEST_WINDOW_SECONDS=900
CANDIDATE_ACCESS_REQUEST_LIMIT=3
CANDIDATE_ACCESS_REQUEST_COOLDOWN_SECONDS=60
CANDIDATE_ACCESS_IP_REQUEST_LIMIT=20
```

Supply `CANDIDATE_ACCESS_HMAC_SECRET` separately through approved secret delivery (at least 32 random bytes); do not put its value in this report or a committed file. Missing/unsupported policy, missing sender or short/missing secret makes candidate access unavailable without disabling staff APIs. New settings do not enable the default runtime automatically.

Use only the verified ASGI client address. The app does not read forwarding headers; nginx/uvicorn trusted-proxy handling is an explicit #102 deployment/security gate. Confirm proxy/application/SDK logging excludes Authorization and request/mail bodies. Feature initialization creates the `candidate_access.sessions.token_hash` index and a TTL index on the dedicated `candidate_access_limits.expires_at` field; index permissions/bootstrap must be reviewed. No TTL index is placed on applications or access-session documents. Authorization checks expiry itself, independent of cleanup.

Unfinished `started` delivery metadata denotes an unknown outcome to operators, not permission to resend. A `pending` send lost with its process cannot reconstruct its plaintext code; a new user request is required. No recovery worker reads/replays these records. No stronger durable email delivery or exactly-once external delivery guarantee is claimed.

Ruling: synchronize mongomock's TTL clock with the endpoint clock in synthetic tests. The original historical fixed clock caused automatic deletion of counters against the real current time; production rate logic was not weakened.

## Independent agent review and final fix

A separate read-only reviewer inspected the diff and untracked implementation files, excluding the pre-existing PR-template edit. It reported one P2 defect: TTL deletion/recreation could reuse a counter revision and allow a stale CAS update to erase new reservations. No other material finding was reported. This is agent review, not independent human approval.

The forced-interleaving regression `test_candidate_rate_counter_ttl_recreation_cannot_erase_new_reservations` failed before the fix (**1 failed**) and passed after it (**1 passed**). Counter initialization now assigns an unpredictable incarnation identifier, and CAS checks both that identifier and the revision. A recreated counter cannot match the stale generation even if its revision repeats. The final full pytest run after this fix passed **369 tests, 3 skipped**, and selected automated BDD passed **16 scenarios**. No second agent review is claimed.

Deferred material findings: none. External/live acceptance remains open. The only execution ruling was synchronizing the synthetic TTL/application clocks; incorrect synchronization would invalidate timing-test evidence, so explicit boundary/cooldown/rolling-window regressions remain in place. No unsupported runtime clock policy or architecture change was introduced.

## Tested source identity

No commit was created. The tested source is the working tree on baseline `361bb115844b7e0f60d4074c761c1489998a62ec`; use the following SHA-256 manifest to identify the uncommitted code/contract/test contents. Documentation and the unrelated PR template are excluded.

```text
3574a3619b5c3c6c6305cbf2ad4db087ee3bae55b4674810d0730e8d3026d7b1  api/openapi.yaml
96d1319603043052b33cfa91501c205adacd07192df74f786d2dcca9398efe3d  backend/app/config.py
64ec3790eb589f2de339076390332b331960ff65e9e8b4e7903620b5627ae7b2  backend/app/main.py
7ad30761e2e10a5426a06f9cd4bf4657f8122f49c9b9ac31a652aff2475a6971  backend/app/candidate_access.py
90542d0c67c4694225b58c78d167b290173edf35dc0f6b31f4c1c6dfdbb5c25d  backend/app/candidate_access_delivery.py
efede988749d2d08c18280f60d48d8d3f2ec6dbf3d3bedc462118a63da2c61c7  backend/tests/application_support.py
f526d33b860c59db4a55a899b31ea1e43af9a08e664dc8b7ad2e492a19963566  backend/tests/candidate_access_support.py
e0aac06ddfd9396eb311aab2aad6be4b2260376687880e9620184885e2a44a7d  backend/tests/requirements/test_uc02_applications.py
0f6542474942bb2d637a39449718463d1c8b8a0f06841cceca3747285f78a973  backend/tests/test_local_mongodb_integration.py
7128dfd8efe6bd739a8f699f25f7eecfbac8a045b24009c21c90dcab7533e3c7  backend/tests/test_schema_validation.py
a832950553405cf017a25bb5c1d5030ae2260ccc9a6ce64b8258210d8eefb4b3  backend/tests/bdd/features/applications.feature
3da32bdeda645b88b140a4c5b46f5cd2de954fe2e4ad370e5cda39621f11200b  backend/tests/bdd/features/steps/candidate_access_steps.py
```

## Local MongoDB installation and verification follow-up

The user authorized Docker Desktop and native MongoDB installation. MongoDB Community **7.0.48** and mongosh **2.14.2** were installed through MongoDB's official Homebrew tap. Docker Desktop **4.99.0** was installed from the checksum-verified official Apple Silicon DMG after Homebrew's optional system kubectl link required unavailable sudo authentication; the application signature was verified. The user completed the Rosetta update. Docker CLI/server **29.9.3** both respond successfully. No administrator password or cloud credentials were collected.

The isolated MongoDB server is running only on **127.0.0.1:27018**, with data/log/PID files under `~/Library/Application Support/HireTrack/del05-mongodb/`. It was started manually, without registering a login service. Synthetic test databases are retained; no existing/production database was used or deleted.

Fresh commands from `backend/`:

- `HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:27018 .venv/bin/python -m pytest tests/test_local_mongodb_integration.py -q -rs --tb=line`: **2 passed**, one existing TestClient deprecation warning. This includes the actual MongoDB six-way candidate-code exchange and restart/shared-cooldown test.
- `HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:27018 .venv/bin/python -m pytest tests -q -rs --tb=line`: **371 passed, 1 skipped**, eight dependency deprecation warnings. The remaining skip is the opt-in browser test.
- `mongosh --quiet mongodb://127.0.0.1:27018 --eval 'JSON.stringify({ping:db.adminCommand({ping:1}).ok,version:db.version()})'`: ping **1**, version **7.0.48**.
- `docker version --format 'Client={{.Client.Version}} Server={{if .Server}}{{.Server.Version}}{{else}}not-running{{end}}'`: client/server **29.9.3**, exit **0**.

This supersedes the earlier local MongoDB-unavailable/skip limitation; earlier run counts remain historical evidence. No application code, dependency manifest/lockfile or CI changed during this follow-up. The existing source manifest still identifies the tested application changes. Live SES, browser, Atlas/staging and independent human acceptance remain unverified; local real MongoDB success does not establish them.

## AWS region decision follow-up

Efe explicitly selected **Stockholm (`eu-north-1`)** in the current task conversation. [AWS-REGION-01](../../decisions.md#aws-region-01--confirmed-stockholm-staging-region) supersedes earlier Frankfurt wording for the region only and resolves the region-choice blocker. Emirhan's #102 SES/runtime handoff must use the selected region after regional identities, access and service configuration are verified. No AWS resource or Atlas location changed; SES/browser/independent acceptance and publishing remain open.

## PR publication handoff

The user subsequently authorized publishing the DEL-05 PR and adding the required reviewers. This supersedes the earlier no-publication authorization boundary for task-scoped commit/push/PR creation only; merging, deployment and unrelated changes remain outside this request. Earlier uncommitted/source-manifest statements describe the pre-publication snapshot.

Fresh pre-publication checks used the same twelve manifest-verified code/contract/test files, Python 3.14.7 and isolated native MongoDB 7.0.48:

- `HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:27018 .venv/bin/python -m pytest tests -q -rs --tb=line`: **371 passed, 1 skipped**, eight dependency deprecation warnings. The browser opt-in remains skipped.
- `.venv/bin/python -m behave tests/bdd/features --tags @automated --format progress --no-snippets`: **16 scenarios/54 steps passed; 31 scenarios/115 steps skipped**.
- `.venv/bin/python -m ruff check --select E9,F63,F7,F82 app tests`: **PASS**.
- `git diff --check`: **PASS**.

Verified remote main before publication: `c9959cfadeb059349df81a266aa25c905f2aae20`; the task branch retains its original verified `361bb11` baseline. No main merge/rebase is performed as part of publication. The resulting PR/source SHA and current review assignments are recorded in [#72](https://github.com/bufubro-1/HireTrack/issues/72), which is the publication evidence index.

Requested independent reviewers: @umuterginkaya (backend, privacy and acceptance tests), @magicontroll (frontend contract/#95), @Emoli22 (Stockholm SES, runtime, HMAC/proxy/index permissions and abuse-policy security review/#102). Reviewer assignment is not review approval. The PR references #72 without automatically closing it.

Live SES, browser/Atlas/staging verification and independent human acceptance remain pending. The previously reported full Behave run still has 94 undefined steps; selected automated coverage is not passing full BDD acceptance. No frontend implementation, dependency/lockfile, CI or infrastructure/deployment changes are published. The unrelated PR-template modification is preserved outside the commit.

**Published implementation source:** `2879a62de65a5b0b020c988a653fb3d9e4bc5b8e` (the following documentation-only publication commit does not change tested application code). A read-only merge simulation against verified main `c9959cfadeb059349df81a266aa25c905f2aae20` completed without conflicts. No branch was merged or rebased. The staged whitespace check identified Markdown hard-break trailing spaces in the new weekly report; they were replaced with explicit HTML breaks before push.


## Integrated main verification — 13 November 2026

Tracking: DEL-05 / #72, PR #115 and Emirhan's [integration review](https://github.com/bufubro-1/HireTrack/pull/115#pullrequestreview-5890950287).

**Integrated main:** `5033ee6adadd9c725210b494255499d4cb48f4e3` (including #56, #109, #83 and the #116 region record). **Tested integration commit:** `b2e06de5ac02aa4db6da4f845f89185412b4d2cf`. The checks below ran on the resolved tree immediately before this merge commit; committed code and tests match that tested tree. A subsequent evidence-only commit does not change application, contract or test contents.

The merge preserves the candidate-access sender/state/middleware and interview/workflow routers, all three real-MongoDB tests, both frontend contract handoffs and both dated Week 6 session records. #116 supplies the single canonical [AWS-REGION-01](../../decisions.md#aws-region-01--confirmed-stockholm-staging-region); current architecture, frontend and runtime handoff links use its anchor. The frontend handoff's obsolete unpublished-implementation wording is corrected to reference #115. Earlier session reports and the simulation against `c9959cfadeb059349df81a266aa25c905f2aae20` remain historical; they do not describe the current integration result.

Fresh checks from `backend/`, using existing Python **3.14.7** dependencies and isolated native MongoDB **7.0.48** at localhost `127.0.0.1:27018`:

| Command | Actual result | Limits |
|---|---|---|
| `HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:27018 .venv/bin/python -m pytest tests -q -rs --tb=line` | **450 passed, 1 skipped**, eight dependency deprecation warnings | Only the opt-in recruitment browser test skipped; all three real-MongoDB tests executed |
| `.venv/bin/python -m behave tests/bdd/features --tags @automated --format progress --no-snippets` | **16 scenarios / 54 steps passed; 31 scenarios / 115 steps skipped** | Selected automated BDD only |
| `.venv/bin/python -m ruff check --select E9,F63,F7,F82 app tests` | **PASS** | Syntax and undefined-name checks |
| `git diff --cached --check` (repository root, before merge commit) | **PASS** | No unresolved conflicts or whitespace errors; unrelated PR-template edit excluded |

The real-MongoDB tests cover login/read persistence, DEL-04 concurrent replay and scorecard history/restart, and DEL-05 six-way code exchange (one success), replay denial, session persistence and shared cooldown. The full pytest run includes candidate field exclusion, cross-application/credential-scope denial, uniform request responses, code/token expiry boundaries, attempt exhaustion and rate-limit regressions, plus affected upload, processing and human-workflow tests. Inline local link assertions verified one canonical region heading and all four current handoff/report references.

No backend/frontend dependencies, CI/security controls, cloud configuration, deployment, data migration or automated hiring decisions changed. Candidate access remains disabled until separately reviewed runtime configuration and sender injection. The pre-existing PR-template edit is preserved outside the commits. Tests use synthetic fixtures; no candidate production data or credentials were published.

Remote CI uses Python 3.12 and runs frontend test/lint/build; its final-head results are recorded separately in PR #115. Local frontend checks were not run because the task worktree has no installed frontend dependencies or `pnpm`; none were installed. The earlier full Behave result with **94 undefined steps** remains a historical outstanding coverage gap; it was not rerun or represented as passing. SES/mailbox, browser, Atlas/staging, independent human review, Issue acceptance/closure and merge into `main` remain separate gates. This task does not request another review, close Issues or deploy.

**Fresh read-only agent review:** The separate reviewer inspected integration commit `b2e06de` against both parents and the documentation follow-up; no actionable findings were reported. It verified preservation of credential separation, candidate response allowlists, atomic consumption/session preservation, human-only transitions, the three MongoDB tests and canonical region links. Its independent whitespace checks passed; it did not rerun tests. This supplements, and does not replace, independent human review. Runtime activation/infrastructure, changing selected access policy, historical-report rewrites/full-BDD remediation and the unrelated PR-template edit remain outside this task as planned.

**Latest-base follow-up — 13 November 2026:** While publication was in progress, #112 advanced `main` to `03cf0738058b3b298d923284dd250aa7b30c1568`. That documentation-only decision entry was also merged without conflicts and preserved alongside the single canonical region decision. The follow-up changes only documentation; SHA-256 assertions confirm every backend/API source and test remains identical to the tested `b2e06de` tree, so the passing runtime checks were not repeated. Its staged whitespace check passed. The final publication SHA and final-head CI results are recorded in PR #115; the separate agent review above covers `b2e06de` and the initial evidence follow-up.

## Post-54 current-main integration — 13 November 2026

Tracking: #72 / PR #115. After #54 merged, verified `main` advanced to `fff646b5b6dbe6d301cdef19e8419287fe17418b`, also containing #82's upload correction and #108's AI evidence-format tests. It is integrated by merge commit `94db0d177c8add4b5f90718296567691d39442e8`, preserving previous head `ebe7b3e` and both histories. The following new results supersede earlier integration counts for current readiness; previous results remain historical.

The reproduced conflicts were in upload/candidate settings and the UC-02 test module, arising from #82's upload changes overlapping DEL-05 additions. #54's historical AWS documents merged automatically. Resolution retains approved 1800/600/900-second upload settings and three issuances, alongside all opt-in candidate-access fields. All 32 current-main UC-02 functions and all 25 DEL-05 functions are semantically preserved, including upstream's updated/renamed retained-object rejection test. Shared fixtures retain actual target expiry and candidate-sender injection. The single canonical Stockholm decision and both historical handoffs remain intact.

Fresh checks on the resolved source immediately before committing, from `backend/`, using existing Python 3.14.7 and isolated native MongoDB 7.0.48 at localhost `127.0.0.1:27018`:

- `HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:27018 .venv/bin/python -m pytest tests -q -rs --tb=line`: **511 passed, 1 browser test skipped**, eight dependency deprecation warnings. All **four** real-MongoDB tests executed, including upload rejection/completion and candidate exchange/replay/restart/concurrency.
- `.venv/bin/python -m behave tests/bdd/features --tags @automated --format progress --no-snippets`: **16 scenarios / 54 steps passed; 31 scenarios / 115 steps skipped**.
- `.venv/bin/python -m ruff check --select E9,F63,F7,F82 app tests`: **PASS**.
- Repository-root `git diff --cached --check`: **PASS**. Static AST and canonical-link assertions passed. A SHA-256 manifest identifies the tested backend/API sources and tests; the subsequent evidence-only commit leaves those contents unchanged.

Fresh final-head CI/publication evidence is recorded in PR #115, separate from these local checks. The earlier full-BDD gap (94 undefined steps) remains historical and open; full BDD was not rerun. Local frontend/container, live SES/S3/Atlas/browser and independent human acceptance were not executed or claimed. Candidate access stays disabled pending reviewed runtime composition. No new dependency, CI/security-control, deployment, Issue closure or hiring automation is introduced; upstream changes and the unrelated local PR-template edits are preserved. No additional review request or merge into main is part of this conflict repair.

**Fresh read-only integration review:** A separate reviewer checked `94db0d1` against both parents and the evidence append, with no actionable findings. It independently confirmed all 32 current-main and 25 DEL-05 UC-02 functions, upload/candidate settings, sender injection, main upload/infrastructure records and canonical decisions are preserved; both parent-to-merge whitespace checks passed. It read existing logs but did not rerun tests, independently verify remote/live services or re-audit unchanged candidate implementation. This is agent evidence, not independent human acceptance.
