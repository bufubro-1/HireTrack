# INT-02 — Current main baseline checkpoint

Date: 13 November 2026. Owner: @umuterginkaya. Tracking: #80; prerequisite: #79.
Requirements: UC-01; FR-01–FR-03, FR-16, FR-18; NFR-03–NFR-07.

## Source and execution status

Verified remote `main` and this worktree's baseline:
`fff646b5b6dbe6d301cdef19e8419287fe17418b`.
Branch: `docs/80-main-baseline-evidence`.
The runner lives in the separate `feature/79-docker-integration-environment`
worktree. Its Dockerfile context allowlist excludes reports and the existing
PR-template modification from the baseline image.

**PASS for the limited baseline; human acceptance pending.** After restart and
WSL setup, #79 verified Python 3.12.16, Node 22.13.0, pnpm 11.28.5, Playwright
1.64.1, actual Chromium 156.0.8078.4 launch, MongoDB 7.0.48 ping and clean
dependency consistency. Docker Desktop 4.99.0 runs Linux containers on Docker
server 29.9.3. No application code or test assertion was changed for this run.

The build used the #79 Dockerfile and this worktree's source, with
`HIRETRACK_DEBIAN_SECURITY_SNAPSHOT=20261113T000000Z` to avoid future-dated live
security metadata. APT validation remained enabled. Setup failure/resolution
is recorded in the sibling #79 runbook.

Runner: `sha256:58e8d873f0f0cbf548a79351533fabc55d92edd508f4448ac083007f301e1779`.
MongoDB: `sha256:9896df581dfd0718b7abe112f4c37598d0986c54060e4ec1384997e6503c8c71`.

Fresh commands from the #79 worktree:

| Command | Actual result |
|---|---|
| `docker compose -f infra/integration/compose.yaml run --rm runner python -m pytest tests/test_local_mongodb_integration.py -q -rs --tb=short` | Exit 0; **2 passed**, no skips, 1 warning; 1.17s |
| `docker compose -f infra/integration/compose.yaml run --rm runner python -m pytest tests/e2e/test_recruitment_browser.py -q -rs --tb=short` | Exit 0; **1 passed**, no skips, 1 warning; 13.88s |

Both runs emitted the existing Starlette/httpx TestClient deprecation warning.
No dependency was changed to suppress it. The MongoDB baseline case verifies
login, unauthenticated 401, draft creation, publication, public visibility,
application restart persistence and creation/publication audit events. Its
second case is additional DEL-04 replay/concurrency/scorecard-history coverage.
The browser case verifies live Vite/API login through publication, public
visibility after reload, unauthenticated 401 and persisted record/audit events.

PR #82's reported 308 passing tests belong to historical head
`2b34b0ee6659e6c2a1eb01a9f8bd45a204b7aef4`; its MongoDB/browser results and
PR #83's reported skips do not establish acceptance on this SHA. #82 used a
memory storage double for upload coverage and did not establish real S3 or a
full PDF browser journey.

## Reproduction and handoff

To reproduce this completed run, follow
`docs/reports/umut/INT01_DOCKER_RUNBOOK.md` in the sibling #79 worktree.
Build with this #80 worktree as source and the absolute #79 Dockerfile path.
Verify the source SHA again and record the runner image ID before execution.

Run, from the #79 worktree with its Compose variables configured:

```powershell
docker compose -f infra/integration/compose.yaml run --rm runner python -m pytest tests/test_local_mongodb_integration.py -q -rs --tb=short
docker compose -f infra/integration/compose.yaml run --rm runner python -m pytest tests/e2e/test_recruitment_browser.py -q -rs --tb=short
```

For a future rerun, record each command's exit code and counts. Required observations:
successful login, draft creation, publication, public listing after reload,
persisted creation/publication audit records, restart persistence and a 401 for
unauthenticated protected access. Opt-in skips do not satisfy acceptance.
Label the MongoDB module's additional DEL-04 case separately.

If blocked or failing, record the first failing boundary and a sanitized
synthetic reproduction. Runtime/database owner: @Emoli22; API/fixtures:
@bufubro-1; frontend: @magicontroll. Rerun affected checks after an authorized
fix. Stop containers while retaining the named synthetic volume.

Fresh teardown: `docker compose -f infra/integration/compose.yaml stop` exited 0;
`docker compose -f infra/integration/compose.yaml ps -a` showed MongoDB exited 0.
`docker volume ls --filter name=hiretrack-int-baseline` confirmed retained
`hiretrack-int-baseline_synthetic-mongo`. A name-only PyMongo inventory counted
three synthetic databases (browser, requisition baseline and DEL-04). No
records/credentials were exported and no database was deleted.

Hand the source/image identities, environment, exact commands/results, retained
data disposition and limitations to #69/#74. No product behavior, API, RBAC,
human decision boundary, dependency or CI changes are included. PDF/S3/worker/AI,
scorecards, SES, cloud and full UC-01–UC-08 acceptance remain outside this
baseline. The pinned baseline is ready for #69/#74 human review. The contributor
subsequently authorized commits, pushes and PR creation with @bufubro-1 as
reviewer. Independent human acceptance remains pending; no Issue checkbox,
Issue closure, merge or full-product acceptance is included.
