# Local continuation verification — 13 November 2026

Owner: Emirhan Sandal. Tracking: W4-06 / [#26](https://github.com/bufubro-1/HireTrack/issues/26), AWS-01 deployment preparation.
Continuation source: [new-computer handoff](CONTINUE_ON_NEW_COMPUTER.md).

## Change and source revision

The user authorized continuing the local integration before reviewing current AWS decisions.
Local branch `emirhan_feat` merged the verified `main` revision
`b6db386b09d3477b370248604c0babc7b282528c` without conflicts. The resulting
merge is `6cefce1ae3ea358333fbc8fe6f4bbaae4c89870e`, with the prior handoff
revision `e538f21` preserved in its history. No push, PR update or deployment
was performed.

The merged changes include application intake, assessment and human workflow
code and their tests. The branch's staging Compose files, Dockerfiles, nginx
configuration and Caddyfile are unchanged from `e538f21`. The tracked Python
and frontend dependency lockfiles were not changed. This record adds local
verification evidence; it does not close #26 or change acceptance checkboxes.

## Environment and reproducibility

Fresh checks used Windows, Python 3.12.14 in `backend/.venv`, Node 24.11.1
and pnpm 11.25.0. CI specifies Node 22.13.0 and pnpm 11.28.5, so these
frontend results do not establish an exact CI-environment reproduction.

`pnpm install --frozen-lockfile` completed successfully. The direct backend
command `python -m pip install --require-hashes -r requirements.lock` failed
because the unconditionally pinned `uvloop==0.23.0` reports that Windows is
unsupported. A local, ignored `.venv/requirements.windows.lock` copy adds
`sys_platform != "win32"` to that one pin, preserving every version and hash.
Installation from this copy succeeded; `python -m pip check` found no broken
requirements. The shared lockfile and Linux container installation remain
unchanged. These are Windows tests without uvloop, not Linux/Arm64 image tests.

From `backend/`, the local copy can be reproduced in PowerShell:

```powershell
$localLock = [IO.File]::ReadAllText((Join-Path (Get-Location) 'requirements.lock'))
$windowsLock = $localLock.Replace('uvloop==0.23.0 \', 'uvloop==0.23.0 ; sys_platform != "win32" \')
if ($windowsLock -eq $localLock) { throw 'Expected uvloop pin not found' }
[IO.File]::WriteAllText((Join-Path (Get-Location) '.venv/requirements.windows.lock'), $windowsLock)
.\.venv\Scripts\python.exe -m pip install --require-hashes -r .venv/requirements.windows.lock
```

## Fresh verification

Backend commands below used `.\.venv\Scripts\python.exe` from `backend/`.
Frontend commands ran from `frontend/`.

| Command | Result |
|---|---|
| `python -m pytest tests -q -rs --tb=short` | 312 passed, 2 skipped, 1 warning |
| `python -m ruff check --select E9,F63,F7,F82 app tests` | Passed |
| `python -m pip check` | Passed |
| `python -m behave tests/bdd/features --tags '@automated' --format progress --no-snippets` | 14 scenarios passed, 31 skipped; 46 steps passed, 115 skipped |
| `pnpm test` | 9 files, 67 tests passed |
| `pnpm lint` | Passed |
| `pnpm build` | Passed |
| `$env:VITE_API_BASE_URL = '/v1'; $env:VITE_USE_MOCKS = 'false'; pnpm build` | Passed with staging build settings |
| `git diff --check HEAD^ HEAD` and `git diff --check` | Passed |
| `git merge-base --is-ancestor origin/main HEAD` | Passed |
| `git diff --exit-code e538f21 HEAD -- compose.staging.yaml compose.https.yaml backend/Dockerfile frontend/Dockerfile frontend/nginx.staging.conf deploy/staging/Caddyfile` | Passed; staging files preserved |

The skipped pytest cases require an isolated real MongoDB and opt-in browser
integration. BDD results cover only `@automated`; the full BDD suite was not
run. The warning is the existing Starlette/TestClient httpx deprecation.
The first unquoted PowerShell `--tags @automated` invocation failed argument
parsing; the quoted command above passed. Initial restricted frontend runs
failed file access; the successful reruns had the required access.

## Remaining boundaries and next work

- Docker was unavailable; Compose rendering, container runtime, TLS and
  Linux/Arm64 image checks were not repeated on this computer.
- AWS CLI is installed, but no configured profile was listed. No live AWS
  state, credit balance, capacity, IAM, S3, Atlas or HTTPS was verified here.
- Main's default app has no injected resume storage adapter; its upload
  policy values also remain unset. Local test success does not enable live
  submissions or demonstrate a deployed worker. Those remain AWS-02 gates.
- No application behavior, shared dependency declarations, IAM, cloud
  resources, secrets or CI security controls were changed by this continuation
  beyond incorporating the existing main changes. Tests used synthetic data.
- Windows still reports `.github/PULL_REQUEST_TEMPLATE.md` modified because
  the repository tracks both uppercase and lowercase template names. This
  pre-existing clone collision was preserved and was not included in the merge.
- Review current AWS decisions next, then establish this computer's authorized
  AWS session and container tooling before any cloud rehearsal. Deployment,
  push and PR actions need their applicable authorization and human review.

Keep this record with the Week 6 evidence and reference it in a future
authorized PR or #26 update. It is local verification, not independent human
acceptance or a claim of staging readiness.
