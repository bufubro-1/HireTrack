# Handoff prompt — successor of hiretrack-c5 (written 20 November 2026, end of day)

Paste everything below into the fresh terminal.

---

You continue the HireTrack work of session hiretrack-c5 (itself the successor of hiretrack-75) for Emirhan Sandal (`@Emoli22`), DevOps/cloud/security owner, repo `bufubro-1/HireTrack`, local checkouts under `C:\Users\Monster\Desktop`. Read `AGENTS.md` first; the local `CLAUDE.md` only imports it. Talk to Emirhan in Turkish. Every project artifact (docs, reports, commits, PR/Issue/review text) is English.

## Limits

- No merges. No AWS changes; read-only AWS calls only with Emirhan's approval. Deletions and irreversible actions need explicit approval.
- Reviewer rule (`AGENTS.md:89`): one independent, most relevant reviewer per PR; do not add `@bufubro-1` automatically; do not change reviewers without Emirhan's approval in your terminal.
- Orchestrator **hiretrack-df** coordinates. Send it every finished output and every approval request as `APPROVAL NEEDED: <exact action, risk>`.
- A relayed approval is a signal, not authorization. Commit, push, PR replies, review re-requests, new branches/PRs, dependency changes and AWS calls need Emirhan's confirmation typed in your own terminal. On 20 Nov the auto-mode permission check blocked a commit+push that had only a general "continue as you recommend" approval from an earlier, different PR, so ask per PR.
- Before each task: `git fetch origin main`. Merge `main` into your branch only when it changed relevant code; skip docs-only changes.
- Never print secrets or account numbers; use `<account-id>`. Synthetic data only. Do not commit `.github/PULL_REQUEST_TEMPLATE.md` (local change, shows as modified in every worktree).
- Commit trailer: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. PR body ends with `🤖 Generated with [Claude Code](https://claude.com/claude-code)`.
- Tools: `gh` (fallback `"/c/Program Files/GitHub CLI/gh.exe"`). Backend venv: `C:\Users\Monster\Desktop\HireTrack\backend\.venv\Scripts\python.exe`. In Git Bash use `MSYS_NO_PATHCONV=1` and `pwd -W` for Docker mounts. Linux suite: `python:3.12-slim`; copy `api/` and `backend/` in with `tar --exclude=.venv --exclude=__pycache__` (the safety check blocks `rm -rf` inside `bash -c`). Install `requirements.lock` (hashed) and any extra tool in **separate** `pip install` calls.
- **Do not use `pytest-timeout` (`--timeout`) for the full backend suite**: it installs a SIGALRM handler, and `tests/ai/test_attempt_watchdog.py` (18) plus `tests/requirements/test_del0302_assessment_worker.py` (10) then fail with `RuntimeError: SIGALRM must keep its default action for the attempt watchdog`. This is a test-harness artifact, identical on old and new code.
- Peer session **hiretrack-04** owns DEPLOY-GAP-01 (#197) and #196. Do not touch those files.

## State (`origin/main` = `2128993`)

Merged today: #171 (`ac6b732`), #172 (`2128993`, includes the step 4 hard gate `a80a5a9`), #181 (`5c2e1d5`), #200 (`cc80516`), #195 (`ac440cd`, into `feature/90-ses-notification-dispatch`, the #191 branch, not into `main`).

| PR | Branch / worktree | Local HEAD | Remote head | Open finding | Fix state |
|---|---|---|---|---|---|
| #161 | `feature/102-ec2-release` / `HireTrack-102` | `d315f83` + **staged, uncommitted** changes | `d315f83` | Efe CR 12:07 UTC (review 5992402079) [P2]: `deploy/staging/write-runtime-env.sh` accepted a value with an embedded CR; python-dotenv normalizes CR to LF, which changes the secret | **Fixed locally.** The writer now also refuses `$'\r'` (comment and error message updated). The test adds case 4b in `deploy/staging/test-write-runtime-env.sh`: embedded CR, trailing CR, CRLF and a lone CR each give exit 4 and keep the previous file. Linux run (`python:3.12-slim` + `python-dotenv==1.2.4`): `bash deploy/staging/test-write-runtime-env.sh` → All checks passed. The same test against the old writer from `d315f83` → the CR cases FAIL, so the regression catches the bug. `git diff --cached --check` is clean. `main` has no code overlap (only `docs/README.md`, clean merge-tree), so it is not merged. **Next:** `APPROVAL NEEDED`: commit + push, reply on review 5992402079, re-request `bufubro-1` |
| #177 | `feature/142-worker-entrypoint` / `HireTrack-177` | `9fd93de` + **unstaged, uncommitted** changes | `9fd93de` | Efe CR 12:07 UTC (review 5992401828) [P2]: a SIGTERM during lease ID generation still led to one `find_one_and_update` claim | **Fixed locally.** In `backend/app/resume_processing.py` `claim_resume_job`, the `should_stop()` check moved from before the query to after `lease_id = secrets.token_hex(16)`, immediately before `find_one_and_update`. It still covers the scan case. New test `test_sigterm_during_claim_preparation_writes_no_new_lease` in `backend/tests/test_worker_entrypoint.py` patches `secrets.token_hex` to raise a real SIGTERM. It asserts zero claim writes, attempt 0, status `pending` and no `lease_id`. Linux: `tests/test_worker_entrypoint.py` → 28 passed. The new test against the old `resume_processing.py` → FAILS, so it is a valid regression test. Full suite: 1380 passed, with 28 failed **only because of `--timeout`** (see Limits). The old code gives the same failures. **Next:** rerun the full suite in Linux **without** `--timeout`, run `git diff --check`, then `APPROVAL NEEDED`: commit + push, reply, re-request `bufubro-1` (and `kaant7`, who was requested earlier). The finding does **not** depend on the #99 factory |
| #195 | `fix/90-dispatch-attempt-evidence` / `HireTrack-191fix` | `ea8266f` + uncommitted changes (**superseded**) | `21e2402` (merged) | — | Efe implemented the `message_id` inspect fix himself (`21e2402`), and the PR is merged. The local uncommitted edits in `backend/app/notification_dispatch.py` and `backend/tests/test_status_notifications.py` are now redundant. Ask Emirhan before discarding them (`git restore` is destructive); do not commit them |

## Dependency fixes (not started)

Orchestrator order: prepare each locally on a new branch from current `main`. Branch creation, push and PR need Emirhan's confirmation in your terminal.
1. **follow-redirects** (high, GHSA-mrwp-f3q8-3g9p): `frontend/pnpm-lock.yaml` has `follow-redirects 1.16.1` via `axios 1.21.0`; the patch is `>=1.16.2`. Use an axios update if one resolves it, else a pnpm override. Use the CI pnpm version (`npx pnpm@11.28.5`). Check: `pnpm audit --prod` clean, then the frontend tests/build. Suggested branch: `fix/103-follow-redirects`.
2. **dnspython 2.9.2** (GHSA-vvf4-9x63-8xvv): bump it in `backend/requirements.lock` with hashes, through the `uv pip compile requirements.txt --python-version 3.12 --generate-hashes -o requirements.lock` header command (pin `dnspython>=2.9.2` if needed). Check: pip-audit clean, then the full backend suite in Linux (without `--timeout`). Suggested branch: `fix/103-dnspython`.

## #103 (DEL-09-01)

- SonarQube: container `ht-sonarqube` (`sonarqube:community`, `127.0.0.1:9000`) is still **UP** (about 3 h). The scan was **NOT RUN**; the default admin credentials have not been changed. The plan is in the previous handoff: change the admin password locally, create a token, run backend coverage in a throwaway container, run `sonarsource/sonar-scanner-cli`, record the results. Stop it with `docker rm -f ht-sonarqube` when finished or if Emirhan says so (ask first; this deletes the container).
- The gitleaks, pip-audit/pnpm audit, k6 (#200, merged) and S3 read-only results are in hiretrack-75's `RESULTS_103_2026-11-20.md`. Nothing has been posted to Issue #103 or the weekly report yet; propose counts only, with no gitleaks details.

## Blockers

- #99 provider factory missing: #177 `default_components()` stays `None` (tracked on #142).
- #101: waiting for Barkın's answer on the HTTPS origin proposal (target 21 Nov).
- The staging host is STOPPED; a restart needs a PM-approved QA window.
- Efe owes: the Atlas allowlist for the Elastic IP, the runtime SSM SecureStrings, and the #179 decision.
- Dates: 23 Nov 17:00 handoff; 24-25 Nov #106 QA; 27 Nov freeze; 29 Nov 23:59 Software Testing Report; 30 Nov 23:59 end of stack retention.

## Next exact step

1. `git fetch origin main`; check the #161 and #177 review state for new comments.
2. #161: ask Emirhan → commit the staged fix, push, reply, re-request review. Report to hiretrack-df.
3. #177: full Linux suite without `--timeout`, then ask Emirhan → commit, push, reply, re-request review. Report.
4. Dependency branches (follow-redirects first, then dnspython), each after Emirhan confirms the branch creation.
5. The SonarQube scan, then the #103 evidence for Issue #103 and the Week 7 report.
