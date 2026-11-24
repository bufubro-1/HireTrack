# Emirhan - Week 8 report

**Owner:** Emirhan Sandal (`@Emoli22`), AWS/infrastructure, runtime, CI and non-functional evidence<br/>
**Period:** 23-29 November 2026<br/>
**First plan date:** 23 November 2026<br/>
**Last update:** 24 November 2026

**Start-of-week branch state.** The team uses GitHub Flow, so no personal-branch
sync was done. Local `main` was at `ff94e03` on 23 November (cached `origin/main`;
no fresh `git ls-remote` was recorded). `emirhan_feat` was not merged into `main`.

Sources: handover Issue [#225](https://github.com/bufubro-1/HireTrack/issues/225),
[#144](https://github.com/bufubro-1/HireTrack/issues/144), [#106](https://github.com/bufubro-1/HireTrack/issues/106),
[#103](https://github.com/bufubro-1/HireTrack/issues/103), [Week 7 report](WEEK_07_REPORT.md).
Times are UTC unless stated.

## Plan

| Task / requirement | Work steps and expected output | Acceptance criterion | Dependency / shared decision | Planned check |
|---|---|---|---|---|
| #225 / #144 DEL-08-05: host operations for the #106 QA window | Start the host inside the PM window, re-arm a safety stop, confirm release identity, health, TLS and CORS, post a running-release handoff, stop the host and record it | Host `stopped` and recorded before the window ends; handoff posted on #144 and linked on #106 | PM window and host-start approval on #144/#106 | `aws ec2 wait`, SSM read-only checks, `openssl`/`curl` from the workstation |
| #106 synthetic staff access | Create at most four synthetic staff accounts (one per required role) through the admin UI | Accounts exist; no credentials in any record | PM write budget on #106 | Admin UI user list |
| #103 evidence | SonarQube 25 Nov, security review 27 Nov, k6 after Gate 4 (carried over from Week 7) | Evidence posted on #103 | #76 freeze 29 Nov 23:59 | As recorded on #103 |

This section shows the plan; it is not evidence of completion or acceptance.

## 23 November update

### Progress and completed work (23 Nov)

| Date | Task | Output | PR / Project / decision link | Status |
|---|---|---|---|---|
| 23 Nov | #106 QA executor change and approval request | Recorded that Efe runs the QA in place of Umut and requested the window and host-start approval. The PM authorized 20:05-21:05 UTC with a 21:00 UTC safety stop. | [request](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7112313444), [#106 link](https://github.com/bufubro-1/HireTrack/issues/106#issuecomment-7112315686) | Done |
| 23 Nov | #144 host start | Identity checked against the `hiretrack-staging-runtime-host` stack outputs (#156). Start 20:05:00, `running` 20:05:20, SSM `Online` 20:05:25. Safety stop armed as `hiretrack-safety-stop.timer` for 21:00:00 UTC. | [first-blocker record](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7112557265) | Done |
| 23 Nov | First blocker: base services did not restart on boot | All four containers were `exited 0` after the start. The Compose configuration uses crash-only restart policies and a tmpfs secret file, so a stop/start needs `start.sh`. Recorded and returned to the PM; the PM authorized one same-release `start.sh` run. | [blocker](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7112557265) | Resolved by PM decision |
| 23 Nov | Same-release `start.sh` recovery | Host script sha256 matched source `9813023`. SSM command `0368fb28-12d0-44d7-886c-f8da094d2e39`: `START_EXIT=0` at 20:12:24; `index-check` exit 0 before API start; API healthy; HTTPS readiness on attempt 2. Same API/web/Caddy digests; `secrets.ref` unchanged. | [running-release handoff](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7112753033), [#106 link](https://github.com/bufubro-1/HireTrack/issues/106#issuecomment-7112754094) | Done |
| 23 Nov | #106 synthetic staff accounts | Four accounts created in the admin UI, one per role (`recruiter`, `hiring_manager`, `interviewer`, `administrator`); listed in the admin UI user list (operator observation). Credentials only through the private channel. | [#106 record](https://github.com/bufubro-1/HireTrack/issues/106#issuecomment-7112904899) | Done |
| 23 Nov | Host stop | Stop requested 20:59:32; `stopped` verified 20:59:52, before the 21:00 safety stop and the 21:05 deadline. | [stop record](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7113857473) | Done |
| 23 Nov | #106 QA run | Executed and recorded by Efe (PM-led QA, not independent acceptance). Not my work; see Efe's record. | [#106](https://github.com/bufubro-1/HireTrack/issues/106) | Recorded by Efe |

### Test and review evidence (23 Nov)

| Date | Command or check | Actual result | Limit / open risk |
|---|---|---|---|
| 23 Nov | `aws ec2 describe-instances`, `describe-addresses`, `describe-instance-attribute`; `aws cloudformation describe-stacks` | Instance, IP `13.51.244.223`, instance profile and account match the stack outputs; shutdown behavior `stop` | None |
| 23 Nov | SSM `docker inspect` after `start.sh` (20:12:49) | api/index-check `sha256:26685215…3bf826`, web `sha256:189539d4…bc4fc79`, Caddy `sha256:78bd3502…`; `CANDIDATE_ACCESS_ENABLED=false`; no worker container | Host-local `curl https://127.0.0.1/v1/health` returned no output; workstation check passed |
| 23 Nov | `openssl s_client`, `curl https://13.51.244.223/v1/health`, `curl /`, `aws s3api get-bucket-cors` (20:12:52) | Issuer Let's Encrypt YE1, `notAfter=Nov 29 08:52:48 2026 GMT`; health `ok`, database `connected`; web `200`; CORS origin `https://13.51.244.223`, `PUT`, 600 s | None |
| 23 Nov | `aws ec2 wait instance-stopped` | `stopped`, reason `User initiated (2026-11-23 20:59:35 GMT)` | None |

### Carried-over work, blockers and decisions (23 Nov)

| Topic | Owner | Next step / target date | Source or evidence |
|---|---|---|---|
| #106 independent acceptance | Efe (decision), independent reviewer | The 23 Nov run is PM-led QA; independent human verification is still pending | [#106](https://github.com/bufubro-1/HireTrack/issues/106) |
| #225 checkboxes and closure | Efe | Update after reviewing the 23 Nov records | [#225](https://github.com/bufubro-1/HireTrack/issues/225) |
| Cleanup follow-ups | Efe (decision), Emirhan (execution) | No action without a decision: remove `mongodb-uri:1`; clean `/root/gate4a.sh`, `/root/diag4a.py`, `/root/release.env.bak-gate4a`, `/root/release.env.bak-gate4b`; check `/root/.docker/config.json` for a leftover ECR credential (`docker login` warning seen on 23 Nov; not verified) | [#225](https://github.com/bufubro-1/HireTrack/issues/225), [handoff](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7112753033) |
| Host restart path | Efe | Every future host start needs an approved `start.sh` run; record this in the runbook if the PM agrees | [blocker](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7112557265) |
| Admin UI findings from QA support | Efe | Reported informally: user IDs are not shown (needed for interviewer assignment); no delete/deactivate for accounts; per-account role save button is always enabled. Issue creation pending the PM's decision | Operator observation, 23 Nov |
| 22 Nov evidence | Emirhan | The 22 Nov Gate 4a-4d records are on #144 but not yet summarized in the Week 7 report | [#144 handover](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7084349001) |
| #103 evidence | Emirhan | SonarQube 25 Nov, security review 27 Nov, k6 after Gate 4; #76 freeze 29 Nov 23:59 | [#103](https://github.com/bufubro-1/HireTrack/issues/103) |

## 24 November update

### Progress and completed work (24 Nov)

| Date | Task | Output | PR / Project / decision link | Status |
|---|---|---|---|---|
| 24 Nov | PR reviews | Approved #237 (systemd boot unit, two non-blocking notes on `flock -n` and no retry), #234 (live smoke attempt reporting) and #240 (optional SES/candidate-access passthrough, four non-blocking notes). | [#237](https://github.com/bufubro-1/HireTrack/pull/237), [#234](https://github.com/bufubro-1/HireTrack/pull/234), [#240](https://github.com/bufubro-1/HireTrack/pull/240) | Done |
| 24 Nov | #144 window start | PM window 14:35-16:05 UTC. Start notice posted; host `running` 14:36:38, SSM `Online`; `hiretrack-safety-stop.timer` armed for 16:00:00 UTC. | [start](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7134647832), [PM authorization](https://github.com/bufubro-1/HireTrack/issues/144) | Done |
| 24 Nov | Operator error: unintended `start.sh` run | A checksum command sent the file list one per line; `AWS-RunShellScript` ran each line, so `start.sh` (same pinned `9813023` release and secret versions) and the offline test scripts ran at 14:38. No data, secret, release or setting changed. Recorded as a deviation before continuing. | [deviation](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7134822338) | Recorded |
| 24 Nov | `bb4903b` release images | No CI deploy path exists (`deploy-staging.yml` never dispatched, no deploy-role stack), so both `linux/arm64` images were built from a clean `git archive` on the operator workstation and pushed: API `sha256:f8032867…abe078`, web `sha256:8c9391cc…b00c2`. | [digests](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7135139902) | Done |
| 24 Nov | `bb4903b` deploy | 12 host deploy files matched `bb4903b` by SHA-256; `release.env` backed up and set to the new digests; `start.sh` exit 0, readiness attempt 1. Anonymous `audit-records` returns `401` (#224 route live). | [record](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7135227055) | Done |
| 24 Nov | #237 boot unit | Installed and enabled `hiretrack-staging.service`. Stop/start test: `stopped` 14:56:12, `running` 14:56:32; the unit ran `start.sh` with no manual step (`Result=success`, exit 0 at 14:56:49); external health `200` at 14:56:47. Safety timer re-armed (transient, lost on stop). | [record](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7135227055) | Done |
| 24 Nov | #85 S3 check (support) | For the synthetic application `6b05a604…`, one object version exists under `resumes/<application id>/` (64 977 bytes, 14:58:13 UTC, `IsLatest=True`). Comparison with the application's stored `version_id` was not done by me. | Operator check, shared with Efe | Partial |
| 24 Nov | #172 change set | Created from `bb4903b` for review: one `Add SenderPolicy AWS::IAM::ManagedPolicy`; `SenderEmail: MATCH`, `Template: MATCH`. `cfn-lint`/`cfn-guard` not installed locally (CI static checks only). Executed after the PM approval naming the ID: stack `CREATE_COMPLETE` 15:29:01, termination protection on. | [review](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7135787971), [execution](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7136133444) | Done |
| 24 Nov | `06bcc09` images and HMAC secret | API `sha256:4bee4481…3885` built from `06bcc09` (#240); web unchanged. `/hiretrack/runtime/api/candidate-access-hmac-secret` v1 created under PM delegation; value never printed or logged. | [record](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7135963997) | Done |
| 24 Nov | `06bcc09` deploy and SES enablement | Deployed with SES off (start.sh exit 0), then enabled candidate access and dispatch with the approved sender and single PM recipient (start.sh exit 0). | [record](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7136133444) | Done |
| 24 Nov | #127 / #90 live SES test | Blocked: no email sent (`SentLast24Hours=0`). One synthetic connectivity send from the API container returned `AccessDenied` on the **recipient** identity resource; `notification-sender.yml` allows only the sender identity. Returned to fail-closed (`CANDIDATE_ACCESS_ENABLED=false`, `NOTIFICATION_DISPATCH_ENABLED=false`, start.sh exit 0 at 15:42). | [#127](https://github.com/bufubro-1/HireTrack/issues/127#issuecomment-7136499637), [#90](https://github.com/bufubro-1/HireTrack/issues/90#issuecomment-7136500615) | Blocked |
| 24 Nov | Host stop | Fail-closed state kept on the host; stop requested 15:55:00, `stopped` verified 15:55:24, before the 16:00 safety stop and the 16:05 deadline. | [stop record](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7136847628) | Done |
| 24 Nov | #103 hosted k6, #85/#89/#106 browser checks | Executed and recorded by Efe; not my work. | [PM record](https://github.com/bufubro-1/HireTrack/issues/144) | Recorded by Efe |

### Test and review evidence (24 Nov)

| Date | Command or check | Actual result | Limit / open risk |
|---|---|---|---|
| 24 Nov | `gh pr review` on #237, #234, #240 | Approved; CI 4/4 green on each reviewed head | Diff review only; tests not run locally |
| 24 Nov | SSM `sha256sum` of host deploy files vs `git archive` of `bb4903b` | 12/12 identical; only `hiretrack-staging.service` was missing | None |
| 24 Nov | `aws ecr describe-images` by tag for `bb4903b` and `06bcc09` | Digests as recorded | Base-image and `pip list` comparison (runbook section 2) not recorded for these releases |
| 24 Nov | `start.sh` (four runs: `bb4903b`, `06bcc09` SES off, SES on, fail-closed) | Exit 0 each, `index-check` passed, readiness attempt 1 | Plus the unintended 14:38 run on `9813023` |
| 24 Nov | EC2 stop/start with `hiretrack-staging.service` enabled | Automatic recovery, `Result=success`, external health `200` | One boot tested |
| 24 Nov | `execute-approved-change-set.sh`, `list-attached-role-policies` | `Change set: APPROVED ID`; `SenderPolicy` attached | Recipient resource missing (see blocker) |
| 24 Nov | SES v1 `send_email` from the API container (one synthetic message) | `AccessDenied` on the recipient identity | No email delivered |

### Carried-over work, blockers and decisions (24 Nov)

| Topic | Owner | Next step / target date | Source or evidence |
|---|---|---|---|
| SES recipient resource in `notification-sender.yml` | Emirhan (PR), Efe (approval) | PR adding approved recipient identity ARNs to `Resource` with tests; new change set and execution approval; one short window for #127/#90 | [#127](https://github.com/bufubro-1/HireTrack/issues/127#issuecomment-7136499637) |
| `test-write-runtime-env.sh` failure on the host | Emirhan | `access logs exclude request paths and query strings` failed during the unintended 14:38 run; check separately | [deviation](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7134822338) |
| Host backups from this window | Efe (decision), Emirhan (execution) | `/root/release.env.bak-24nov{,-2,-3,-4}`, `/root/secrets.ref.bak-24nov`, `/root/deploy-*.sh`, `/root/enable-ses.sh`, `/root/disable-ses.sh` join the #225 cleanup list | #144 records |
| Boot behaviour | Efe | Every host start now runs `start.sh` automatically with the current `release.env`; the safety-stop timer still has to be armed by the operator | [boot check](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7135227055) |
| #85 `version_id` comparison | Efe | Compare the stored `version_id` with the S3 version | Operator check |
| Release image provenance | Emirhan | Record base-image digests and `pip list` for `bb4903b` / `06bcc09` per runbook section 2 | Runbook section 2 |

## End-of-week PR and main merge

**PR:** not opened yet<br/>
**Human review and checks:** not yet<br/>
**Commit merged to main:** not merged yet

Prepared with Claude Code assistance at Emirhan's direction.
