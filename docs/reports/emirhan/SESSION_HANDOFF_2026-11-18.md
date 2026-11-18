# Session handoff — 18 November 2026

**Owner:** Emirhan Sandal (`@Emoli22`), DevOps/cloud/security<br/>
**Purpose:** continue from another computer. This file supersedes the operational
status in [SESSION_HANDOFF_2026-11-13.md](SESSION_HANDOFF_2026-11-13.md); older files
remain historical records.<br/>
**Verified `main` at handoff:** `eebb2b6`<br/>
**State at handoff:** everything actionable on my side is done. All remaining work waits
on teammates' decisions, reviews or inputs.

## Working rules (carry over)

- Follow `CLAUDE.md`. Chat with the agent in Turkish; project artifacts in English.
- Show and approve every remote or persistent action first: AWS create/change/stop/start,
  push, PR, Issue, comment.
- Never print secret values; report only names, ARNs and versions. Delete nothing.
- Never commit `.github/PULL_REQUEST_TEMPLATE.md`. Its local change is a Windows case-collision
  artifact (#179).
- `emirhan_feat` is personal continuity only. Do task work on feature branches from verified `main`.
- Every PR adds `@bufubro-1` as reviewer; re-request review after each review round.
- Commit trailer: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Environment setup on the new computer

- `gh` may not be on PATH (on the old Windows computer: `"/c/Program Files/GitHub CLI/gh.exe"`).
- AWS: `AWS_PROFILE=hiretrack AWS_REGION=eu-north-1 AWS_PAGER=""`. In Git Bash, `/hiretrack`
  paths need `MSYS_NO_PATHCONV=1`. Re-authenticate with `aws login --profile hiretrack`.
- The SCP denies every Region except `eu-north-1`. In IAM simulations, pass the context
  `aws:RequestedRegion=eu-north-1`.

## Live AWS state (18 November, read-only verified)

| Item | State |
|---|---|
| Stack `hiretrack-staging-resume-storage` (#141 `dce93c8`) | `CREATE_COMPLETE`, termination protection on. Bucket `...-resumebucket-i91zplrbpa4y` is empty. CORS origin `https://pending.invalid` |
| Stack `hiretrack-staging-runtime-host` (#156 `4afa1b6`) | `CREATE_COMPLETE`, termination protection on. Instance `i-0fe57c4321877900b` (t4g.small) **running**. EIP `13.51.244.223`. Role `hiretrack-staging-runtime-host-RuntimeRole-7keWzcYqa3do` |
| Host contents | Docker 25.0.14, no Compose plugin, 0 containers. Nothing on 80/443. `sshd` on 22, unreachable (no SG rule, no key pair) |
| Templates and drift | Byte-identical to the PR heads; drift `IN_SYNC` |
| Cost | $0.681 month to date; budget alarms at $1, $5, $20 |

The pre-execution authorization of both change sets is `UNVERIFIED`. The PM disposition
is "required changes": stacks kept temporarily, QA on hold, ingress closed, CORS on the
placeholder; each Compose/secret/AWS/Atlas/IAM change needs its own approval.
[Disposition](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6978088826) ·
[my A-F summary](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6978644959).

## Open PRs and Issues (mine)

| No | Branch / head | State | Waiting for |
|---|---|---|---|
| #181 | `docs/75-emirhan-week7-update` `0b676e7` | Draft; Week 7 report 18 Nov update | Efe's review |
| #171 | `docs/144-staging-deploy-evidence` `7c864e5` | Draft, `CHANGES_REQUESTED`, findings answered | Efe's re-review |
| #172 | `feature/90-ses-send-policy` `d6a1478` | Draft, `CHANGES_REQUESTED`, findings answered | Efe's re-review |
| #161 | `feature/102-ec2-release` `c731085` | Draft, `CHANGES_REQUESTED`, findings answered; pinned Compose v5.7.1 step | Efe's re-review |
| #177 | `feature/142-worker-entrypoint` `0ee8cec` | Draft; real startup disabled on purpose (exit 78) | Efe and Kaan reviews; Kaan's #165, #167, #168, #99 |
| #162 | `feature/86-ci-test-coverage` | Approved, open | Merge decision |
| #141, #156 | deployed heads `dce93c8`, `4afa1b6` | Approved, open | PM decision F (merge with deployed SHAs) |
| #179 | Issue | PR template case collision | PM decision |
| #180 | Issue | Smoke resource cleanup (2 instances, `launch-wizard-1` SG with 22 open, roles; ECR out of scope) | Approval of each step |

Review requested from me: **#178** (Oğuzhan, DEL-04 interviewer queue). Efe already
requested changes there. I posted a COMMENT review at `f2d957e` on 18 November: no
correctness defect in the diff (server-side `interviewer` role check, existing
`interviewer_ids` scope); I agreed the #178/#111 `filters` shape and the overlapping
`applications.py`/OpenAPI changes must be reconciled with Barkın (#173/#94) before merge.
Tests and the browser/API journey were not run locally. Next: re-review after the author
reconciles with #111.

New ownership: PM approved `DEPLOY-GAP-01` on #175. I own the replacement AWS deployment
workflow, **target merge 25 November 2026**. If it slips, record the reason and new date.
NFR-09 stays open until a verified GitHub Actions staging deploy.

## Waiting on teammates

- **Efe:** #144 decisions A-F (retention review 20 November, 17:00 Istanbul); reviews on
  #181, #171, #172, #161, #177; `13.51.244.223/32` on the Atlas allowlist; SSM SecureString
  parameters `/hiretrack/runtime/api/mongodb-uri` and `/hiretrack/runtime/api/jwt-secret`;
  #89 Atlas role and index; worker enable decision (#98); #179 decision.
- **Kaan:** merge #165, #167, #168; the `build_provider` factory (#99); #177 integration review.
- **Barkın:** exact HTTPS frontend origin (#101).

## Next actions, in order, each after its approval

1. If Efe approves C: `aws ec2 stop-instances --instance-ids i-0fe57c4321877900b`; record
   the time in #171. Condition of C: clean #180 smoke volumes by 20 November.
2. #180 cleanup, one approved step at a time; `launch-wizard-1` SG first.
3. After approval: install Compose v5.7.1 and release per the #161 runbook.
4. After Kaan's PRs merge: wire `default_components()` in #177. Add a `worker` service to
   the #161 compose: `init: true`, `restart: "on-failure:5"`, `stop_grace_period: 60s`,
   `read_only`, tmpfs `/tmp`, `cap_drop: [ALL]`, `pids_limit: 128`, `mem_limit: 768m`,
   separate `worker.env`.
5. When the origin is final (#101): CORS-only change set with `--use-previous-template` (decision D).
6. Start the `DEPLOY-GAP-01` AWS deployment workflow (due 25 November). It changes CI and
   needs an OIDC role, so propose it first and get approval.
7. #107: before the deployed journey, link web/API/worker digests and the HTTPS release
   handoff (freeze 27 November, acceptance 28-29 November).

## Local state on the old computer (not pushed)

- Local `emirhan_feat` has an unpushed merge of `main` (`0b1ff93`). This handoff commit was
  made on top of the remote `emirhan_feat` instead, so that merge was not published.
- The `.github/PULL_REQUEST_TEMPLATE.md` change is uncommitted in both checkouts; leave it.

## Update — 18 November 2026, afternoon PR recheck

Read-only recheck as `@Emoli22`. Requery on resume.

- **#178:** no review request remains for me (my COMMENT at 13:27 cleared it). The author pushed
  `27d741d` (13:14, OpenAPI only): `filters` echoes only supplied `job_id`/`state`, with no
  `scope` key. That matches #178's tests; #111 still needs to adopt it. PM `CHANGES_REQUESTED`
  stands. Re-review only if requested again.
- **#172:** PM re-reviewed `d6a1478` at 13:33, `CHANGES_REQUESTED`, one new P2: before executing
  the change set, compare its `SenderEmail` with the approved sender through the private operator
  channel, confirm the identity is verified in `eu-north-1`, stop on mismatch, and record only a
  sanitized result.
- **#161:** PM re-reviewed `c731085` at 13:32, `CHANGES_REQUESTED`: P2 keep secrets out of
  `env_file`/persistent container config (file mounts plus startup check of secret delivery and
  indexes); P2 recreate containers after ACME issuer change or secret rotation; P2 authenticate
  the host to private ECR; P2 remove `$uri` from the nginx CloudWatch log format; P2 reject
  trailing line breaks without changing the secret; P3 supply release inputs (for example
  `HIRETRACK_LOG_GROUP`) to the Compose `config --quiet` preflight.
- **#171:** still `CHANGES_REQUESTED`, assigned to me; no new review since the morning.
- Next, each after approval: address #172 (smallest), then #161 on their own branches.

## Update — 18 November 2026, review fixes prepared (local, not pushed)

User authorized starting the review work. Commits exist only in local worktrees;
push, PR replies and re-review requests still need the user's go-ahead.

- **#172** `feature/90-ses-send-policy` → local `01572c5` (worktree `../HireTrack-90`).
  `infra/aws/README.md` only: step 1 reads the sender from the private operator channel without
  echo and checks `aws sesv2 get-email-identity` (`EMAIL_ADDRESS True`); step 2 passes `"$SENDER"`;
  step 3 compares the change-set `SenderEmail` and prints only `MATCH`/`MISMATCH`.
  Check: `git diff --check`. No AWS call.
- **#161** `feature/102-ec2-release` → local `8994447` (worktree `../HireTrack-102`).
  - Secrets: `index-check`/`api` run as `10001:10001` and mount the tmpfs file read-only at
    `/app/.env` (pydantic-settings), no `env_file`; `create_host_path: false`.
  - Restarts: `on-failure:5`; new `deploy/staging/start.sh` is the only start path (secret
    delivery, `config --quiet` with `release.env`, ECR login/pull by digest/logout,
    `up -d --force-recreate`, index-check exit and API start-time checks).
  - nginx logs a fixed route label (`api`/`asset`/`page`) instead of `$uri`.
  - Writer keeps trailing newlines until validation and refuses them. It also refuses `${`,
    because python-dotenv 1.2.4 expands `${VAR}` inside single quotes (found by a synthetic probe).
  - Runbook updated: secrets, start, ACME issuer check with `openssl`, rollback via `start.sh`.
  - Checks run locally (Docker Desktop 29.9.3, synthetic values only):
    `bash -n` on all four scripts; `test-write-runtime-env.sh` in `python:3.12-slim` with
    python-dotenv 1.2.4, all checks passed; `nginx -t` on `nginx:stable-alpine`;
    `docker compose ... config --quiet` with synthetic `release.env`; pydantic-settings 2.16.2
    loads a 0600 `10001:10001` file as uid 10001 on a read-only root, and uid 10002 is denied.
  - Not run: real EC2/ECR/TLS/CloudWatch, `start.sh` end to end, the backend image build.
- **#171:** no new review; nothing to change.
