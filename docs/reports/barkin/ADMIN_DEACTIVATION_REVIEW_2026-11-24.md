# Administrator deactivation review and frontend handoff

Date: 24 November 2026 (Europe/Istanbul)
Owner: Barkin Yilmaz (@magicontroll)
Tracking: #96 / ADMIN-LIFECYCLE-01, FR-17, UC-07, NFR-03–04
Backend reviewed: PR #238, `56e5cbe6d50785aeec446feb8715ec05c515eb72`
Frontend base: main `06bcc094bf51f64c8aeaa81b1b07026f1e55c82d`
Status: Frontend prepared locally; backend integrity finding OPEN; no acceptance or merge approval.

## Review finding

**[P1] Enforce the last-administrator invariant before committing deactivation.**

Location: `backend/app/recruitment.py:249–274` on the reviewed PR head, especially the unconditional single-user update at lines 256–259 and the post-write count/rollback at lines 267–274.

The module-level `threading.Lock` serializes only requests in one Python process. Independent API processes can both count one remaining administrator, then deactivate each other's accounts. The update predicate pins only the target identity and active state; it does not atomically preserve an active administrator. A database failure during the subsequent count or compensating update is caught as 503 after deactivation has already committed, leaving no active administrator. This violates the PM's explicit database-atomic concurrency requirement on #96. The current five tests use a shared in-process lock and do not prove the invariant across processes or after a post-write database failure.

### Executed synthetic reproduction

Used the exact PR source in an ignored local archive, its existing `_make_fixture` / `_login`, and mongomock. Modeled two independent process-local locks by replacing the shared lock with a no-op context for this diagnostic only. Barriers forced both requests to finish the other-admin count before either write and both writes before post-write checks. Injected `OperationFailure` in the post-write counts to model database unavailability. No live host, database or account was touched.

Observed: `http_statuses: [503, 503]`, `remaining_active_administrators: 0`.

This is a deterministic interleaving/fault model, not a real multiprocess MongoDB acceptance test. The existing PR suite separately passed: `python -m pytest tests/requirements/test_admin_user_deactivation.py -q --tb=short -p no:cacheprovider --basetemp <unique-temp>`: **5 passed**, one TestClient deprecation warning.

Required next step: Efe must choose an approved database-atomic guard/transaction design, or explicitly narrow eligible targets before merge. A final count and rollback is insufficient. Include a deterministic independent-process interleaving, a post-write failure case and real-MongoDB proof of the chosen mechanism. Do not silently alter architecture or runtime process assumptions. No backend patch was made in the frontend task.

## Frontend implementation

Files: `frontend/src/users.ts`, `LiveUsers.tsx`, `users-copy.ts`, `LiveUsers.test.tsx`.

- Reuse the existing authenticated request helper for `POST /users/{id}/deactivate` with no request body. Validate returned identity and `active: false`; sanitize the public user fields.
- Add EN/TR confirmation and cancellation, disable own/inactive account actions, serialize mutations using the existing controller/busy guard, and abort requests when leaving the screen.
- Preserve 401 logout, safely handle 403/404/409 and hide raw backend details. After an unconfirmed 503, replay the same idempotent operation or refresh. A confirmed receipt survives a failed follow-up read; a contradictory directory read is explicitly unverified.
- No deletion/reactivation, new dependency, backend contract change, persistent credential storage, deployment or CI/security change. Server-side authorization remains the boundary.

## Executed frontend checks

Windows Node 24.22.3, existing installed dependencies, Vitest 3.2.7/jsdom, synthetic records and mocked Axios only. Commands from frontend/:

- Test-first: seven new UI cases failed before implementation because no deactivation control existed; all six original user-management tests passed.
- `node node_modules/vitest/vitest.mjs run --no-cache --configLoader runner`: **199 passed across 14 files**, including 12 new deactivation cases; exit 0.
- `node node_modules/eslint/bin/eslint.js .`: PASS.
- `node node_modules/typescript/bin/tsc -b`: PASS.
- `node node_modules/vite/bin/vite.js build`: PASS, 1677 modules.
- `git diff --check`: PASS.

Actual browser/API integration, Linux CI on this frontend change, real MongoDB deactivation races and hosted acceptance are NOT RUN. PR #238's earlier green CI is external evidence on its backend head, not new frontend acceptance. The dependency remains open and the integrity finding must not be waived by the passing frontend suite.

## Publication boundary

Barkin explicitly authorized committing and pushing this frontend slice on `codex/96-user-deactivation-ui` and publishing a REQUEST_CHANGES review on exact #238 head `56e5cbe6d50785aeec446feb8715ec05c515eb72` on 24 November 2026. This authorizes publication, not implementation of a backend redesign, creation of a replacement PR, main merge, deployment or account changes. The GitHub review links this source and evidence. Historical Week 7 reports and the separately published Week 8 record were preserved.
