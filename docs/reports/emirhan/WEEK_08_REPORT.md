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

## 25 November update

### Progress and completed work (25 Nov)

| Date | Task | Output | PR / Project / decision link | Status |
|---|---|---|---|---|
| 25 Nov | #144 window confirmation | PM window 09:45–11:45 UTC. Confirmed the release `06bcc09`, the API/web digests, the rollback target `9813023` and that no SES recipient change set existed yet. | [confirmation](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7158451163) | Done |
| 25 Nov | Host start and handoff | `running` 09:45:20, SSM `Online` 09:45:22. #237 boot unit `Result=success`. Safety stop armed for 11:40 UTC. `/v1/health` `ok`/`connected`; `check-routes.sh` 27/27. | [handoff](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7158784733) | Done |
| 25 Nov | #247 SES sandbox recipient fix (#90, #127) | Added the `SandboxRecipientEmail` parameter. `Resource` = sender plus one recipient identity. Added a `ses:Recipients` condition (`ForAllValues:StringEquals` + `Null` false). Updated the guard rules, a compare_template test and the runbook (CREATE/UPDATE parameter, recipient-aware simulation, UPDATE replacement check). Two PM review rounds addressed. Merged as `703836c`; post-merge approval by Efe. | [#247](https://github.com/bufubro-1/HireTrack/pull/247) | Done |
| 25 Nov | #247 change set | `update-90-a3502bdb73af`: one `Modify` `SenderPolicy`, `Replacement: False`; template and all 3 parameters `MATCH`. Executed after the PM approval naming the ID: `UPDATE_COMPLETE` 10:23:43, policy `v2`. | [approval](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7159602399), [execution](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7159655580) | Done |
| 25 Nov | #104 restart/rollback/restore rehearsal | Same-release `start.sh` (~16 s probe downtime). EC2 stop/start through the boot unit (~49 s). Rollback to `9813023` (~16 s). Restore `06bcc09` (~14 s). All exit 0, readiness attempt 1, health ok, routes 27/27. PM verified the same application and S3 PDF `VersionId` after the restore: PASS. | [results](https://github.com/bufubro-1/HireTrack/issues/104#issuecomment-7159990737), [PM verification](https://github.com/bufubro-1/HireTrack/issues/104#issuecomment-7160170599) | Done |
| 25 Nov | SES runtime test (#127, #90) | Flags enabled 11:05:29 UTC under the PM approval. #127: the PM confirmed candidate-code receipt, exchange and own-status read (PASS, PM-led). #90: one `dispatch --max-batch 1` at 11:20:53 exited `2` (`command unavailable; verify inputs and privileges`); no send; all 5 intents of the day stay `pending`. | [enable](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7160589479), [#127 PASS](https://github.com/bufubro-1/HireTrack/issues/127#issuecomment-7160678649), [#90 result](https://github.com/bufubro-1/HireTrack/issues/90#issuecomment-7160981196) | #127 Done; #90 Blocked |
| 25 Nov | #90 record correction | The PM's 11:09 UTC #90 PASS has no matching dispatch evidence. The operator recorded one status-notification dispatch at 11:20:53 UTC, which exited `2` before any send. The mailbox item was most likely the #127 code mail. Proposed a dated correction; reopening is the PM's decision. | [#90 result](https://github.com/bufubro-1/HireTrack/issues/90#issuecomment-7160981196) | Proposed |
| 25 Nov | Fail-closed and stop | Both flags `false` 11:21:45 (start.sh exit 0, health ok, routes 27/27). Stop requested 11:22:05; `stopped` verified 11:22:40 UTC, before the 11:40 safety stop and the 11:45 deadline. | [close-out](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7160975071) | Done |
| 25 Nov | PR reviews | Approved #244 (live smoke 90 s call bound, #99), after checking the PM's 90 s approval on #99. One non-blocking note: `MAX_TIMEOUT_SECONDS` is duplicated in `gemini.py` and `gemini_transport.py`. Approved #246 (live smoke response facts, #99) at `01fec78` with 2 non-blocking notes: `KeyboardInterrupt` is masked by `UnboundLocalError` in `_Recorder._call`, and the row mapping assumes sequential requests. | [#244](https://github.com/bufubro-1/HireTrack/pull/244), [#246 notes](https://github.com/bufubro-1/HireTrack/pull/246#issuecomment-7158883794) | Done |
| 25 Nov | #142 default components | PR #245 merged as `f31e667` at 10:00 UTC, reviewed and approved by kaant7 on `e47b559`; CI 4/4 on the head and green on main `f31e667`. Wires `default_components()` and adds two #177 follow-ups: exit 78 when a watchdog prerequisite is lost mid-attempt, and a Mongo timeout `check_against` before the client is built. | [#245](https://github.com/bufubro-1/HireTrack/pull/245), [record](https://github.com/bufubro-1/HireTrack/issues/142#issuecomment-7159116760) | Done |
| 25 Nov | #142 Compose worker | PM approved the staging Compose worker design at 10:40 UTC: separate tmpfs `worker.env`, pinned refs under `/hiretrack/runtime/worker/`, default-off `worker` profile, scoped `start.sh` wiring; target review-ready before the 27 Nov freeze. PR #249 opened at `4bab8ee` (base `703836c`), reviewer kaant7; CI 4/4 pass, review pending. | [PM approval](https://github.com/bufubro-1/HireTrack/issues/142#issuecomment-7160008815), [#249](https://github.com/bufubro-1/HireTrack/pull/249) | In review |
| 25 Nov | #90 dispatch diagnostics | PR #253 at `3d9862e` (base `703836c`), reviewer @bufubro-1. The dispatch CLI keeps exit 2 and the generic line and adds `stage=<config\|client\|operate\|materialize\|dispatch> error=<class> code=<int>`; it never prints exception text, the URI or a recipient. Test-first (4/4 red before the change); full backend pytest 2042 passed / 66 skipped / 2 known Windows-only failures; CI 4/4 pass. Inferred, not verified on the host: the staging exit 2 comes from `hiretrack_api_role` lacking `notification_events` privileges. | [#253](https://github.com/bufubro-1/HireTrack/pull/253) | In review |
| 25 Nov | #90 privilege proposal | Proposed per `SES_NOTIFICATION_DELIVERY.md`: add `find` on `notification_events` to `hiretrack_api_role`; create a separate `hiretrack_dispatch` identity (`find` on `applications`; `find`/`insert`/`update` on `notification_events`) with its URI in SSM; one ~20 min validation window. With dispatch on, the staff `notification-events` route returns `503` without the API grant (inferred from code). | [proposal](https://github.com/bufubro-1/HireTrack/issues/90#issuecomment-7162779167) | Awaiting PM |
| 25 Nov | #251 review (Efe, staff session restore) | CHANGES_REQUESTED at `3b1ccce`. F1: `index-check` fails until `ttl_staff_sessions` is prepared; resolved at `5a25178` by rollout docs. APPROVED at `c7d5902` after F2 (403 restore/logout handling), F3 (login insert failure test) and F4 (origin, Fetch Metadata and invalid-role negatives). CI 4/4. Local tests ran at `3b1ccce` only (backend green except the known Windows-only tests); `c7d5902` not rerun locally. The PR is still a draft. | [approval](https://github.com/bufubro-1/HireTrack/pull/251#pullrequestreview-6057790562) | Done |
| 25 Nov | CLN-01 #229 | Acknowledged with a #146 backlink. Proposed ETA: refreshed access proposal and check plan by 26 Nov 2026. All live Atlas/S3 checks NOT RUN. | [ack](https://github.com/bufubro-1/HireTrack/issues/229#issuecomment-7161474126) | Acknowledged |
| 25 Nov | #252 Week 8 report (update) | Merged by @bufubro-1 at 12:57 UTC as `249cec3`, with a PM commit (`a494563`) that clarifies the status-notification dispatch evidence. | [#252](https://github.com/bufubro-1/HireTrack/pull/252) | Done |
| 25 Nov | #253 dispatch diagnostics (update) | Merged by @bufubro-1 at 12:57 UTC as `d5bdf48`. Status-notification dispatch itself stays blocked on the `notification_events` privilege decision; #90 is still closed. | [#253](https://github.com/bufubro-1/HireTrack/pull/253), [proposal](https://github.com/bufubro-1/HireTrack/issues/90#issuecomment-7162779167) | Done; #90 Blocked |
| 25 Nov | #251 staff session restore (update) | Merged at 12:45 UTC as `d1a2753`, after the approval at `c7d5902`. Rollout prerequisite: prepare `ttl_staff_sessions` with the setup identity and grant `staff_sessions` privileges before the next main deploy; otherwise `index-check` blocks the API. | [#251](https://github.com/bufubro-1/HireTrack/pull/251) | Done |
| 25 Nov | CLN-01 #229 correction | Section 6 `head-object --version-id` needs `s3:GetObjectVersion`. The 26 Nov proposal will choose between a `list-object-versions` `VersionId` match (preferred) and keeping `GetObjectVersion`. | [correction](https://github.com/bufubro-1/HireTrack/issues/229#issuecomment-7163215920) | Open |
| 25 Nov | #249 Compose worker (update) | CI 4/4; merges cleanly into `d5bdf48`; @kaant7 review pending. | [#249](https://github.com/bufubro-1/HireTrack/pull/249) | In review |

### Test and review evidence (25 Nov)

| Date | Command or check | Actual result | Limit / open risk |
|---|---|---|---|
| 25 Nov | `python -B -m unittest discover -s tests` in `infra/aws` (#247 heads) | OK (4 skipped) | `cfn-lint`/`cfn-guard` not installed locally; NOT RUN |
| 25 Nov | `aws cloudformation validate-template` (`notification-sender.yml`) | Valid, 3 parameters | Syntax check only |
| 25 Nov | `aws iam simulate-custom-policy` on the resolved #247 policy | Approved recipient `allowed` on both ARNs. Approved + other, other only, and no recipients: all `implicitDeny` | Policy document only; not the deployed role or the SCP |
| 25 Nov | Change set review and `execute-approved-change-set.sh` | `Template: MATCH`, parameters `MATCH`, `Change set: APPROVED ID`, `UPDATE_COMPLETE` | — |
| 25 Nov | `start.sh` (7 runs: boot, same release, boot after stop/start, rollback, restore, SES on, SES off) | Exit 0 / `Result=success` each, `index-check` passed, readiness attempt 1 or 2 | — |
| 25 Nov | External `/v1/health` probe, every ~2 s, 09:46–11:22 UTC | 20 non-200 samples, all inside the four #104 steps | Reachability only; 2–5 s resolution |
| 25 Nov | `check-routes.sh` after each change | 27 ok / 0 fail each time | — |
| 25 Nov | `dispatch --max-batch 1` (#90) | Exit 2, no send | Exception hidden by the CLI; cause unverified |
| 25 Nov | Read-only `find` on `notification_events` as the runtime API user | `AtlasError` 8000, not authorized | Likely blocker for dispatch |
| 25 Nov | #142 worker tests (Windows, CPython 3.12 venv) | Full suite at `e47b559`: 1956 passed, 65 skipped, 2 failed (Windows-only, also failing on main). Worker entrypoint tests: 30 passed, 2 skipped | — |
| 25 Nov | #142 real MongoDB and Linux CLI checks at `3410cd6` | Opt-in real-MongoDB suite against local Docker `mongo:7` (7.0.48): 56 passed. Linux container CLI: `--init` + SIGTERM exit 0; PID 1 exit 78; empty `AI_PROVIDER` exit 78 | — |
| 25 Nov | #249 checks on `703836c` | Container (`python:3.12-slim`, LF copy): `test_compose_worker_wiring` + `test_compose_ses_wiring` OK; `test-start-readiness.sh` 15 PASS. Windows `pytest infra/aws/tests`: 44 passed, 4 skipped. `git diff --check` clean | NOT RUN: deployment, a worker start against Atlas, an end-to-end claim with S3 and a live key |

### Carried-over work, blockers and decisions (25 Nov)

| Topic | Owner | Next step / target date | Source or evidence |
|---|---|---|---|
| #90 dispatch privileges | Efe (decision), Emirhan (execution) | Approve or change the [privilege proposal](https://github.com/bufubro-1/HireTrack/issues/90#issuecomment-7162779167) and review #253; then one bounded window. Decide whether to reopen #90 and correct the 11:09 record | [#90 result](https://github.com/bufubro-1/HireTrack/issues/90#issuecomment-7160981196) |
| #251 rollout prerequisite | Efe (setup identity), next deploy operator | Before the next main deploy to staging: prepare `ttl_staff_sessions` and grant `staff_sessions` privileges, otherwise `index-check` blocks the API | [#251](https://github.com/bufubro-1/HireTrack/pull/251) |
| #142 worker key exposure | Efe | The shared host role and IMDS hop limit 2 let any container read the worker key parameter. `GEMINI_API_KEY` is not provisioned until an enforcement option is recorded. The worker stays disabled (#98) | [PM approval](https://github.com/bufubro-1/HireTrack/issues/142#issuecomment-7160008815) |
| Host residue | Efe (decision), Emirhan (execution) | Add `/root/release.env.bak-25nov{,-2,-3}` to the #225 cleanup list | [close-out](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7160975071) |
| `DEPLOYED_SHA` | Emirhan | `release.env` has no `DEPLOYED_SHA` line; the manual rollback/restore did not record one | #104 results |
| #106 independent acceptance | Efe | Today's QA was PM-led; an independent reviewer is still needed | [#127 PASS](https://github.com/bufubro-1/HireTrack/issues/127#issuecomment-7160678649) |

## 26 November update

### Progress and completed work (26 Nov)

| Date | Task | Output | PR / Project / decision link | Status |
|---|---|---|---|---|
| 26 Nov | #258 review (Efe, worker provider timeout, #99/#142) | CHANGES_REQUESTED twice: missing decision addendum and `max_lease_seconds`, then `ATTEMPT_MONGO_OPERATIONS = 5` undercounting the real 11 operations. APPROVED at `e0121c6` after CI 4/4, with a `stop_grace_period: 60s` follow-up note; `WORKER_ENABLED` stays `false` until #75. Merged by @bufubro-1 as `7f2a900`. Diff review only; tests not run locally. | [approval](https://github.com/bufubro-1/HireTrack/pull/258#pullrequestreview-6074791354) | Done |
| 26 Nov | CLN-01 #229 option A | PR #261: verifier keeps only prefix-scoped `s3:ListBucketVersions`; procedure §6.2 uses an exact `Key + VersionId` match in the complete `list-object-versions` result (existence evidence only). Efe added `a570d4a` (dropped `s3:GetObjectVersion` from the operator policy too), approved and merged as `ed9c141`. | [#261](https://github.com/bufubro-1/HireTrack/pull/261), [PM decision](https://github.com/bufubro-1/HireTrack/issues/229#issuecomment-7164126484) | Done |
| 26 Nov | CLN-01 #229 S3 PUT test plan | PR #262: `CLEANUP_S3_PUT_SETTLEMENT_TEST_PLAN.md` with isolated synthetic tests T1–T7 and settlement paths A/B/C for a PM decision. Efe added `6a0a2b9` (T5 precondition, temporary deleter role), approved and merged as `55db3ff`. No AWS resource, IAM, CloudTrail or test run. | [#262](https://github.com/bufubro-1/HireTrack/pull/262) | Done |
| 26 Nov | CLN-01 #229 Atlas preflight | No direct Atlas access, so I posted a read-only script for the PM. The PM ran it: `M0`, 3-member replica set, MongoDB 8.0.39, clock offset max 18 ms; `$currentOp` with `allUsers: true` denied (`AtlasError` 8000). The §3.3 observer settlement path is blocked on M0. | [handoff](https://github.com/bufubro-1/HireTrack/issues/229#issuecomment-7194863552), [PM result](https://github.com/bufubro-1/HireTrack/issues/229#issuecomment-7195041756) | Blocked on M0 |
| 26 Nov | CLN-01 #229 margin and M0 options | Proposed a 5 s clock margin (re-measure from the operator host; stop if the absolute offset exceeds 1 s). M0 options: A upgrade to M10+, B add `timeoutMS` to the API client (separate Issue), C hold. Recommended C until A or B is approved. | [proposal](https://github.com/bufubro-1/HireTrack/issues/229#issuecomment-7195109697) | Awaiting PM |

### Test and review evidence (26 Nov)

| Date | Command or check | Actual result | Limit / open risk |
|---|---|---|---|
| 26 Nov | CI on #261 and #262 heads | 4/4 pass each | Docs-only changes |
| 26 Nov | `git diff --check` on #261 and #262 | Clean | — |
| 26 Nov | `cln01_atlas_preflight.py` (run by the PM, read-only) | Output as in the PM result | PM workstation, not the operator host |
| 26 Nov | Static search for API timeouts and transactions (`main` `7f2a900`) | API `MongoClient` has no `timeoutMS`; no `start_session`/`with_transaction` in `backend/app` | Static only; deployed builds not checked |
| 26 Nov | S3 accepted-PUT tests T1–T7 | NOT RUN | Need the PM decisions listed in #262 §6 |

### Carried-over work, blockers and decisions (26 Nov)

| Topic | Owner | Next step / target date | Source or evidence |
|---|---|---|---|
| CLN-01 clock margin | Efe | Accept or change the 5 s proposal | [proposal](https://github.com/bufubro-1/HireTrack/issues/229#issuecomment-7195109697) |
| CLN-01 MongoDB settlement on M0 | Efe | Choose option A, B or C; the cleanup window stays on hold meanwhile | [proposal](https://github.com/bufubro-1/HireTrack/issues/229#issuecomment-7195109697) |
| CLN-01 S3 PUT tests | Efe (decision), Emirhan (execution) | Approve the test bucket, roles, CloudTrail data events and T3 durations, then choose path A/B/C. Without approval before the deadline the tests stay NOT RUN | [#262](https://github.com/bufubro-1/HireTrack/pull/262) |

## 27 November update

### Progress and completed work (27 Nov)

| Date | Task | Output | PR / Project / decision link | Status |
|---|---|---|---|---|
| 27 Nov | #264 review (Efe, DEL-03-04 #100 Phase B semantic matching) | Production-code review at `6bf076c`: `GEMINI_API_KEY` stays worker-only, server-side RBAC in prefilter and post-search verification, no vector or driver-error leakage, advisory only, default-off. APPROVED with 3 non-blocking follow-ups. Efe pushed `ab37428` (failed job embeddings deferred 60 s, no head-of-line blocking), which resolved follow-up 1; re-approved at `ab37428` after CI 4/4. Merged by @bufubro-1 as `91a9674`. Tests and docs not read line by line; tests not run locally for the review. | [approval 1](https://github.com/bufubro-1/HireTrack/pull/264#pullrequestreview-6089413865), [approval 2](https://github.com/bufubro-1/HireTrack/pull/264#pullrequestreview-6089645088) | Done |
| 27 Nov | #265 follow-up Issue | Opened #265 for the remaining follow-ups: stale-run hits consuming the `$vectorSearch` limit, and the missing `ai_job_embeddings` index. | [#265](https://github.com/bufubro-1/HireTrack/issues/265) | Open (item 2) |
| 27 Nov | #265 item 1 fix | PR #266: `execute_semantic_matching` prefilters on each application's current published `assessment_id`; `assessment_id` added as an Atlas `filter` field in `infra/atlas/ai_embeddings_vector_index.json` and the runbook. Approved and merged by @bufubro-1 as `fd83346`. | [#266](https://github.com/bufubro-1/HireTrack/pull/266) | Done |
| 27 Nov | #265 item 2 decision request | Not implemented: adding the index to `prepare_runtime_indexes` needs a `hiretrack_setup_role` grant on `ai_job_embeddings` and would block `--check` until prepared. Asked the PM to choose A (add now, prepare in the vector index enablement window; recommended) or B (defer). | [request](https://github.com/bufubro-1/HireTrack/issues/265#issuecomment-7221132100) | Awaiting PM |
| 27 Nov | #265 item 2 decision | PM chose Option B: the `ai_job_embeddings` index is outside the course release scope; #265 closed by the PM. | [decision](https://github.com/bufubro-1/HireTrack/issues/265) | Done |
| 27 Nov | #100 live worker window (18:00-19:30 Istanbul, PM-approved) | Started the stopped host, armed the 16:30 UTC safety stop, built and pushed `fd83346` images (API `sha256:b54e4b345a5a…`, web `sha256:856f1931c3b7…`), synced host files from a SHA-checked archive and deployed by digest with the worker off, then enabled the worker (`WORKER_ENABLED=true`, `ATLAS_VECTOR_INDEX_VERSION=atlas-vec-v1`). Ran the synthetic TR/EN cases; the PM triggered a TR reanalysis. With separate PM approval, `SEMANTIC_MATCHING_ENABLED` was set to `true` for the PM's HTTPS checks and restored to `false`. Host stopped 15:50:12 UTC. | [handback](https://github.com/bufubro-1/HireTrack/issues/100#issuecomment-7222547239), [PM results](https://github.com/bufubro-1/HireTrack/issues/100#issuecomment-7222502829) | Done |

### Test and review evidence (27 Nov)

| Date | Command or check | Actual result | Limit / open risk |
|---|---|---|---|
| 27 Nov | CI on #264 heads `6bf076c` and `ab37428` | 4/4 pass each | — |
| 27 Nov | New test `test_prefilter_excludes_stale_runs_so_limit_is_filled_with_current_matches` (#266) | Failed before the fix (`[] == ['run-active-1', 'run-prev-1']`), passed after | Synthetic mongomock data and a stubbed `$vectorSearch` |
| 27 Nov | `pytest tests/ai/test_semantic_matching.py tests/requirements/test_del0304_semantic_matching_e2e.py tests/test_atlas_vector_search_optin.py -q` | 145 passed, 1 skipped | Local Windows run |
| 27 Nov | `pytest tests -q` with the POSIX-only watchdog test deselected | 2321 passed, 67 skipped, 1 failed (`test_live_smoke.py::test_the_entry_point_refuses_without_arguments_and_without_a_key`) | The failing test and the deselected test also fail on the unmodified base locally; local-environment related |
| 27 Nov | CI on #266 head `564c117` | 4/4 pass | — |
| 27 Nov | Live Atlas index creation with `assessment_id` and the opt-in Atlas smoke test | NOT RUN | Needs the vector index enablement window |
| 27 Nov | Read-only preflight (SSM) | Deployed release was `7f2a900`; `index-check` 0; health `ok`/`connected`; `GEMINI_API_KEY` 0 in API env/file | Before the deploy |
| 27 Nov | Runtime grants via `connectionStatus` (actual identities) | `hiretrack_api`: `find` on `ai_embeddings` and `ai_job_embeddings`; `hiretrack_worker`: `find`, `insert` / `find`, `insert`, `update` | Privilege listing plus `find`; no write probes |
| 27 Nov | Gemini key isolation after worker enablement | `api.env` 0, `worker.env` 1; not in either container's `Config.Env` | — |
| 27 Nov | Synthetic TR `6b09a1b4…` and EN `6b09a1f7…` worker cases | Both `completed`, attempt 1, committed; `ai_embeddings` rows bound to the published assessment; pipeline `state` stays `Applied`; job embedding persisted | Synthetic data; 10 Gemini requests, all `200` |
| 27 Nov | TR reanalysis (triggered by the PM) | Previous result kept in `ai_last_result` through `pending` and `processing`; new run `completed` with its own embedding | Failed newer run: NOT RUN |
| 27 Nov | Semantic smoke, read-only pre-check in the API container (flag off) | Recruiter `available`, 2 matches, stale TR run excluded by the `assessment_id` prefilter; unassigned interviewer `empty`; no vector or contact data in the payload | In-memory synthetic users |
| 27 Nov | Semantic HTTPS checks (run by the PM, flag on) | Recruiter `200` with 2 matches; unassigned interviewer `200` `empty` | Flag restored to `false` afterwards |
| 27 Nov | Correction to the earlier "Live Atlas index creation" row | `ix_ai_embeddings_vector` with the `assessment_id` filter is `READY` (created and confirmed by the PM at 15:17 UTC). The opt-in `backend/tests/test_atlas_vector_search_optin.py` suite was still not run | Live smoke above replaces it for this window |

### Carried-over work, blockers and decisions (27 Nov)

| Topic | Owner | Next step / target date | Source or evidence |
|---|---|---|---|
| #265 `ai_job_embeddings` index | Efe | Resolved on 27 Nov: Option B, out of course scope; #265 closed | [decision](https://github.com/bufubro-1/HireTrack/issues/265) |
| Staging `WORKER_ENABLED=true` left in `release.env` | Efe | Keep or set back to `false` before the next host start (the boot unit runs `start.sh` and would start the worker) | [handback](https://github.com/bufubro-1/HireTrack/issues/100#issuecomment-7222547239) |
| Live preservation through a failed newer run | Efe (decision) | NOT RUN; covered by offline tests only | [handback](https://github.com/bufubro-1/HireTrack/issues/100#issuecomment-7222547239) |

## End-of-week PR and main merge

**PR:** not opened yet<br/>
**Human review and checks:** not yet<br/>
**Commit merged to main:** not merged yet

Prepared with Claude Code assistance at Emirhan's direction.
