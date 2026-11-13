# INT-01 — Isolated Docker integration environment

Owner: @umuterginkaya. Tracking: #79; handoff: #80. Requirements: UC-01,
NFR-01, NFR-03–NFR-07. This runner is local QA tooling, not a deployment image.

## Source and historical evidence

The implementation worktrees started at verified remote `main`
`fff646b5b6dbe6d301cdef19e8419287fe17418b` on 13 November 2026.
PR #82's [handoff](https://github.com/bufubro-1/HireTrack/blob/2b34b0ee6659e6c2a1eb01a9f8bd45a204b7aef4/docs/reports/efe/DEL_02_IMPLEMENTATION_HANDOFF.md)
reports Python 3.12.16, real MongoDB/browser tests and retained synthetic data.
Those are historical results on another revision and machine. They do not
establish readiness here. The host initially had Python 3.14 only, no Docker
installation, no active hypervisor, and firmware virtualization enabled.

## Build and environment verification (PowerShell)

Install Docker Desktop with the WSL2 backend and start it. Complete any required
Windows restart before continuing; do not reboot automatically. The daemon must
report Linux containers. Run commands below from the #79 worktree root. Use a
clean #80 worktree pinned to the SHA above as build input, so the runner tests
pristine main without copying the tooling into the application source.

```powershell
docker version
docker info --format '{{.OSType}}'
$env:HIRETRACK_TEST_SOURCE = 'C:/Users/Msi/Desktop/HireTrack-INT80'
$env:HIRETRACK_RUNNER_DOCKERFILE = 'C:/Users/Msi/Desktop/HireTrack-INT79/infra/integration/Dockerfile'
$compose = 'infra/integration/compose.yaml'
git -C $env:HIRETRACK_TEST_SOURCE rev-parse HEAD
git -C $env:HIRETRACK_TEST_SOURCE status --short
docker compose -f $compose config --quiet
docker compose -f $compose build runner
docker compose -f $compose up -d --wait mongo
docker compose -f $compose run --rm runner python --version
docker compose -f $compose run --rm runner python -m pip check
docker compose -f $compose run --rm runner node --version
docker compose -f $compose run --rm runner pnpm --version
@'
from pymongo import MongoClient
from playwright.sync_api import sync_playwright
with MongoClient("mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=3000) as client:
    print(client.admin.command("ping"))
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(headless=True)
    print(browser.version)
    browser.close()
'@ | docker compose -f $compose run --rm -T runner python -
docker compose -f $compose images
docker image inspect hiretrack-int-runner:local mongo:7.0 --format '{{.Id}} {{json .RepoDigests}}'
```

Expected: Python 3.12.x, clean `pip check`, Node 22.13.0, pnpm 11.28.5,
successful MongoDB ping and actual headless Chromium launch. Record actual
versions and image IDs; base-image tags can move. Python dependencies install
with `--require-hashes` from the unchanged lockfile; optional Playwright follows
the README. Frontend install uses `--frozen-lockfile`. No host virtual environment
or `node_modules` is copied. The Dockerfile-specific context allowlist excludes
host `.env`, Git history, personal reports and caches.

If APT rejects future-dated live security metadata, do not disable its date or
signature checks and do not change the host clock to bypass them. A temporary
official Debian security snapshot can be selected before the build:

```powershell
$env:HIRETRACK_DEBIAN_SECURITY_SNAPSHOT = '20261113T000000Z'
docker compose -f $compose build runner
```

On 13 November this snapshot's signed metadata is dated 12 November 23:08:28 UTC,
valid through 19 November 23:08:28 UTC. It is a dated QA workaround, not a
permanent dependency pin: after expiration use current valid metadata or a newer
official snapshot and record the new identity. With the variable unset the
runner uses the base image's normal repositories. APT signature, future-date
and expiry validation remain enabled in both modes.

MongoDB binds only loopback in its container. The runner shares its network
namespace; no ports are published to Windows or the LAN. Do not change the URI
to a shared/production database. Existing tests generate unique synthetic
database names and ephemeral JWT secrets. The browser test starts the actual
API and Vite on temporary loopback ports, sets matching CORS/API URLs and
`VITE_USE_MOCKS=false`. No host `.env` is mounted.

## INT-02 commands

After every readiness check passes, use the same source/image for both commands:

```powershell
docker compose -f $compose run --rm runner python -m pytest tests/test_local_mongodb_integration.py -q -rs --tb=short
docker compose -f $compose run --rm runner python -m pytest tests/e2e/test_recruitment_browser.py -q -rs --tb=short
```

Record exit codes and real counts separately. Do not accept skipped opt-in tests.
The MongoDB module includes additional DEL-04 coverage; report it separately
from the login/job-publication baseline. Do not infer PDF/S3/AI, SES, cloud or
whole-product acceptance. If a check fails, capture sanitized output and the
first failing boundary without altering assertions; route database/runtime
issues to @Emoli22, API/fixture issues to @bufubro-1 and frontend issues to
@magicontroll. An authorized fix requires an affected-check rerun.

## Teardown and retained data

```powershell
docker compose -f $compose stop
docker compose -f $compose ps -a
docker volume ls --filter name=hiretrack-int-baseline
```

Keep the named synthetic volume for investigation. Never run `down --volumes`
or volume pruning without explicit deletion authorization. No real candidate
records, credentials or provider responses belong in evidence. Attach sanitized
commands, source/image identities, results and limitations to the #80 handoff.
Issue/PR edits and closure require separate authorization and human acceptance.

## Initial setup checkpoint — 13 November 2026 (superseded below)

- `winget install --id Docker.DockerDesktop --exact --silent --accept-package-agreements --accept-source-agreements --disable-interactivity`:
  exit 0; Docker Desktop 4.99.0 installed, installer hash verified by winget.
- `docker --version`: Docker 29.9.3. `docker compose version`: v5.7.0.
- `docker compose -f infra/integration/compose.yaml config --quiet`: exit 0,
  including the external #80 build context and absolute #79 Dockerfile path.
- `git diff --check` in both task worktrees: exit 0. A Python inspection of
  Compose's resolved JSON confirmed no published ports, shared MongoDB network
  namespace, loopback binding and the external source/Dockerfile paths. It also
  confirmed unchanged backend/frontend lockfiles and no trailing whitespace in
  new files. These are static checks, not container/runtime verification.
- `docker version`: client available, daemon unavailable. No images built,
  no test services started and no synthetic database created by this task.
- Installer log `C:/ProgramData/DockerDesktop/install-log-admin.txt` reports:
  `Enabled Windows features that require computer restart: Microsoft-Windows-Subsystem-Linux, VirtualMachinePlatform`.
  Docker backend also reports no virtualization available before restart.
- **BLOCKED:** restart Windows manually, start Docker Desktop, then resume the
  readiness commands above. Owner: @umuterginkaya; runtime support: @Emoli22.
  Python 3.12/dependencies, Chromium launch and MongoDB ping remain UNVERIFIED.

The task branches contain uncommitted changes. Existing PR-template changes in
the worktrees were left untouched. No Issue checkbox, commit, remote PR/Issue,
CI configuration, application code, dependency manifest or lockfile was changed.

## Verified readiness after restart — 13 November 2026

**READY for INT-02; human acceptance pending.** After Windows restart, the
hypervisor became active. `wsl --update` did not complete. Direct non-elevated
`winget install --id Microsoft.WSL --exact --silent --accept-package-agreements --accept-source-agreements --disable-interactivity`
failed with `0x80073d28` (administrator privileges required). The same installer
was launched with `Start-Process -Verb RunAs`. `docker desktop restart` then
completed. Observed `wsl --version`: 3.0.1.0, kernel 6.18.40.1-1;
`wsl --list --verbose`: docker-desktop running under WSL2. The observed version,
rather than the catalog's advertised version, is the evidence.

First build failed: live Debian security metadata was dated 13 November
12:52:57 UTC, ahead of the observed Windows/WSL clock (~09:25 UTC).
Rebuilding with `HIRETRACK_DEBIAN_SECURITY_SNAPSHOT=20261113T000000Z` passed;
APT signature/date/expiry checks remained enabled. Source/Dockerfile variables
were set exactly as in the runbook above.

| Fresh command/check | Result |
|---|---|
| `docker info --format '{{.OSType}}'` | `linux`; server 29.9.3 |
| `docker compose -f infra/integration/compose.yaml build runner` | Exit 0 with snapshot variable; hashed/frozen installs passed |
| `docker compose -f infra/integration/compose.yaml up -d --wait mongo` | Exit 0; healthy |
| `docker compose -f infra/integration/compose.yaml run --rm -T runner python -` | Readiness script exit 0 |

Readiness script checked `sys.version`, `python -m pip check`, `node --version`,
`pnpm --version`, Playwright package version, PyMongo server version/ping,
actual `chromium.launch(headless=True)` and browser version. It also asserted
that `/workspace` contained no `.env` file.

Observed: Python **3.12.16**, Node **22.13.0**, pnpm **11.28.5**, Playwright
**1.64.1**, Chromium **156.0.8078.4**, MongoDB **7.0.48**, ping **1.0**;
`pip check`: **No broken requirements found.**

Image IDs from `docker image inspect hiretrack-int-runner:local mongo:7.0 --format '{{.Id}} {{json .RepoDigests}}'`:

- Runner: `sha256:58e8d873f0f0cbf548a79351533fabc55d92edd508f4448ac083007f301e1779`.
- MongoDB: `sha256:9896df581dfd0718b7abe112f4c37598d0986c54060e4ec1384997e6503c8c71`.
- Python build base: `sha256:935c3c5b12357a7e10caa9c1e6ca5692344d97cf229832ef584be2cec9fc03df`.
- Node build base: `sha256:f5a0871ab03b035c58bdb3007c3d177b001c2145c18e81817b71624dcf7d8bff`.

INT-02 subsequently passed two MongoDB cases and one browser case on this
source/image. Detailed evidence is in the sibling #80 worktree's
`docs/reports/umut/INT02_BASELINE_EVIDENCE.md`. Containers were stopped;
three synthetic databases remain in `hiretrack-int-baseline_synthetic-mongo`.
No data was deleted. This is local QA evidence; full product/course acceptance
and separately authorized remote evidence updates remain pending.
