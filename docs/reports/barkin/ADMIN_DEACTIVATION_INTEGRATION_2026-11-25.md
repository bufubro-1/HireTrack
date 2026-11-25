# Administrator deactivation — local combined browser/API verification

Date: 25 November 2026 (Europe/Istanbul)
Owner: Barkin Yilmaz (@magicontroll)
Tracking: #96 / ADMIN-LIFECYCLE-01; PR #238 and PR #242
Requirements: FR-17, UC-07, NFR-03–04; PM Option A decision on #96.
Status: PASS for the bounded local synthetic scenarios below. Real-MongoDB combined browser acceptance, hosted acceptance and human re-review remain separate.

## Pinned source and environment

- Frontend: PR #242, `6dd6c865394a5a2fbe7f084ed8921469a0acf504`, existing clean `codex/96-user-deactivation-ui` worktree. No source integration, rebase, branch switch or merge was performed.
- Backend runtime: PR #238, `92d6c00670f2a7ca2cba305ff3a975d70a313b2b`. Reused the existing ignored `review238-v2` diagnostic source. Compared all 49 `backend/app/` files with this commit's Git blob hashes: all matched after UTF-8 BOM removal and CRLF-to-LF normalization. The remote `9c74e15...92d6c00` comparison changes only the Barrier test, not runtime code. This is two pinned cooperating sources, not a combined Git commit or release candidate.
- Windows; existing Python 3.14.3 virtualenv, FastAPI/Uvicorn, httpx, bcrypt and mongomock; existing Node 24.22.3 dependencies and Vite 6.4.4. No packages installed.
- Actual in-app Chromium browser, two separate tabs with independent in-memory application sessions. Frontend uses the live Axios API path, not mocked browser HTTP responses.
- API `127.0.0.1:18738`; frontend `127.0.0.1:18742`. Backend was loopback-only with explicit synthetic settings and no cloud adapters enabled.
- Database: mongomock, in memory. No real MongoDB, S3, SES, AI provider, production account or candidate data was used.

## Executed checks

| Scenario | Observed result |
| --- | --- |
| Administrator sign-in and Users and roles navigation | PASS; actual API session and four seeded synthetic users loaded. |
| Separate staff browser session before deactivation | PASS; signed in and loaded the protected job directory. |
| Own, other single-role and multi-role administrator rows | PASS; all three deactivation buttons disabled. |
| Confirmation then cancellation | PASS; confirmation disappeared; staff remained available for subsequent confirmation and deactivation. |
| Explicit staff deactivation confirmation | PASS; server-confirmed notice, Inactive state and disabled deactivation control displayed. |
| Manual directory refresh | PASS; inactive state and disabled control remained after a new API read. This is not database-restart persistence proof. |
| Existing staff browser session after deactivation | PASS; clicking Refresh jobs caused the next protected request to reject access and return to sign-in. |
| New staff browser sign-in after deactivation | PASS; sign-in rejected with safe account-access guidance; no protected workspace displayed. |
| Turkish presentation | PASS; policy, confirmed receipt, inactive label and disabled controls rendered in Turkish after switching language. English confirmation/cancel was exercised; a second Turkish mutation was not run. |
| Anonymous deactivation HTTP request | 401. |
| Non-administrator deactivation HTTP request | 403. |
| Self, other administrator and multi-role administrator direct HTTP requests | 409 each; no deactivation audit entries and all three remained active. |
| Previously issued staff token after deactivation | `/auth/me` and `/requisitions` returned 401; new login also returned 401. |
| Two repeat deactivation HTTP requests | 200 each with `active: false`; no hash or embedded audit fields in the returned public user. |
| Final stored synthetic state | Staff inactive with exactly one `user.deactivated` event; all three administrators active with zero deactivation events. |

The verifier acquired tokens before the browser action and retained them only in process memory. It observed the browser's committed state, then performed the rejection/repeat checks. Its final result has `done: true` and `single_audit_and_admins_preserved: true`, with no failure field.

## Commands and reproducibility

From the existing frontend worktree's `frontend/` directory, with process-only configuration:

```powershell
$env:VITE_USE_MOCKS = 'false'
$env:VITE_API_BASE_URL = 'http://127.0.0.1:18738/v1'
node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 18742 --strictPort
```

The ignored harness was started with the existing interpreter:

```text
C:/HireTrackV1/HireTrack-pr63/backend/.venv/Scripts/python.exe -B <worktree>/.venv/integration238242-20261125/verify_server.py
```

The harness injects a fresh mongomock client into `create_app`, seeds only synthetic accounts, binds Uvicorn to loopback and records only safe status/count metadata in `results.json` in that ignored directory. Browser actions used the actual sign-in, navigation, confirmation/cancel, refresh and language controls. No request interception or product-code edits were used. The temporary harness and safe result JSON remain local; they are not committed application endpoints or a new test dependency.

An initial harness-only fixture used `example.test`, which the existing email validator rejected with 422. Switched only the synthetic fixture to reserved example.com addresses, restarted with a fresh in-memory database, and completed the clean run above. A language-selector label lookup initially did not resolve; selecting the observed combobox succeeded. Neither issue required a product change.

`git diff --check` and a separate trailing-whitespace check of this new report passed. No product source changed, so no unrelated full-suite/lint/build rerun was performed for this evidence-only task.

## Limits and handoff

This closes the previously NOT RUN local actual-browser/API boundary for these scenarios only. It does not establish real-MongoDB browser persistence, restart behavior, multiprocess atomicity, concurrent promotion, lost-response recovery, hosted release acceptance or the entire user-administration flow. Previously inspected #238 CI real-MongoDB results remain separate evidence; they were not rerun in this task.

No product behavior, API contract, dependency, deployment, CI/security control or credential persistence changed. Existing work was preserved. AI remains advisory and no hiring transition was performed. No commit, push, PR/Issue mutation, thread resolution, acceptance checkbox or merge was performed.

Review evidence belongs on #242 and #96 when publication is explicitly authorized. Efe's independent re-review, backend integration into main, exact delivered-source validation and separately authorized merge remain required. Last-administrator role-demotion protection remains the PM's separately tracked follow-up outside this slice.

## Publication checkpoint — 25 November 2026

Before publication, GitHub confirmed that #238 merged as `efe4c81a54a13ed8fcc09b350f4e8eb87611d9dc` and #242 merged as `7e2715a911a1d32ad59bd7c502c55a9b6c865ada`. This supersedes the pending-merge/re-review wording in the pre-publication handoff above. The verification itself still covers the pinned cooperating sources and storage limits already stated; no new test on the merged main revision is implied.

The contributor explicitly authorized committing/pushing this report and updating #242. The existing remote frontend branch was verified at `6dd6c86`. This report is published as a separate documentation-only commit on that branch after the feature merge; it is not part of the merged #242 commit or proof that the report exists on main. No new review request is needed on the already merged PR, and no merge, Issue closure or acceptance-checkbox change is authorized by this publication.
