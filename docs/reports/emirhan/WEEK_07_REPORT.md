# Emirhan - Week 7 report

**Owner:** Emirhan Sandal (`@Emoli22`), AWS/infrastructure, runtime, CI and non-functional evidence<br/>
**Period:** 16-22 November 2026<br/>
**First plan date:** 16 November 2026<br/>
**Last update:** 18 November 2026 (see [18 November update](#18-november-update))<br/>
**Working branches (all from `main`):** `feature/86-application-pagination` (#138), `feature/81-resume-storage-config` (#141), `feature/144-ec2-host-stack` (#156), `docs/75-emirhan-week6-update` (this report and the Week 6 update); added 18 Nov: `docs/144-staging-deploy-evidence` (#171), `feature/90-ses-send-policy` (#172), `feature/102-ec2-release` (#161), `feature/142-worker-entrypoint` (#177), `fix/remove-firebase-gcp` (#175), `docs/75-emirhan-week7-update` (this update)

**Start-of-week branch state.** The team uses GitHub Flow, so no personal-branch
sync was done. On 16 November `main` was verified at `c6446ab` with `git ls-remote`.
`emirhan_feat` keeps personal continuity records and unique staging work only; it was
not merged into `main`.

Sources: [delivery checklist](../../../HireTrack_DELIVERY_TODO_2026-11-16.md) (section 4,
EMI-01 to EMI-06; D2 checkpoint), [Week 6 report](WEEK_06_REPORT.md), Issues
[#75](https://github.com/bufubro-1/HireTrack/issues/75), [#81](https://github.com/bufubro-1/HireTrack/issues/81),
[#86](https://github.com/bufubro-1/HireTrack/issues/86), [#101](https://github.com/bufubro-1/HireTrack/issues/101),
[#102](https://github.com/bufubro-1/HireTrack/issues/102), [#103](https://github.com/bufubro-1/HireTrack/issues/103),
[#104](https://github.com/bufubro-1/HireTrack/issues/104), [#142](https://github.com/bufubro-1/HireTrack/issues/142),
[#144](https://github.com/bufubro-1/HireTrack/issues/144).

## Plan

Taken from the delivery checklist on 16 November. Due dates are the checklist's.

| Task / requirement | Planned work and expected output | Acceptance criterion | Dependency / shared decision | Planned check |
|---|---|---|---|---|
| EMI-01 host/release package (#144, #101, #102, #75); due 16-17 Nov, D2 on 17 Nov | Host-stack PR; execution package on #144; #102 release PR with a lock-based backend image, web image, compose/HTTPS proxy and startup ordering. | Package lists resources, effective permissions, deployment/recovery commands, missing Efe inputs, actual checks and a scoped AWS execution decision. | Efe: Atlas user, allowlist, secret parameters, index/bootstrap handoff, AWS authorization; Barkın: exact HTTPS origin | cfn-lint, cfn-guard with mutants, `validate-template`, Access Analyzer; image build from the hashed lock |
| EMI-02 storage configuration (#81, #141); handoff 17 Nov, integrated 18 Nov | Exact origin and host-policy attachment; joint synthetic upload after approval. | Real CORS, anonymous-denial, overwrite/checksum/expiry/replay, lost-response and outage evidence on a pinned release. | #144 host role; exact origin; AWS authorization | Live synthetic upload with Barkın/Umut |
| EMI-03 worker process (#142); due 17-18 Nov | Worker entrypoint, test-first, with Efe's and Kaan's conditions. | Disabled/unconfigured startup makes no claims; version mismatch and outages tested; opt-in real-MongoDB run; Kaan's review. | Efe's confirmation of the proposal; Kaan's review. The #90 SES handoff part is on hold | pytest, opt-in real MongoDB |
| EMI-04 pagination isolation and CI coverage (#138, #86); due 16-18 Nov | Multi-host URI guard fix; updated description; separate CI coverage proposal. | Corrected-SHA checks, actual CI selections and Barkın's final review recorded under #86. | CI change approval | Offline pytest, local `mongo:7.0`, CI |
| EMI-05 quality evidence (#103); due 19-20 Nov | Security, secret/dependency, IAM/storage/TLS/log checks; SonarQube; p95 measurement. | Umut receives versions, workload, metrics, findings and limits by 20 Nov. | Identified environment and permitted test scope | Tool runs; load test |
| EMI-06 recovery rehearsal (#104, #75); due 26-30 Nov | Restore a known-good integrated release. | Actual recovery evidence by 26 Nov. | Integrated release | Recovery run |

This section shows the plan only; it is not evidence of completion.

## Progress and completed work

| Date | Task | Output | PR / Project / decision link | Status |
|---|---|---|---|---|
| 16 Nov | EMI-04: #138 review fix (P2) | Efe requested changes on `5493a5f`: the opt-in MongoDB test accepted a mixed seed URI. Fixed in `f1bdf96` (`backend/tests/mongo_isolation.py` and its tests). | [#138](https://github.com/bufubro-1/HireTrack/pull/138) | Waiting for Efe's re-review and Barkın's final review |
| 16 Nov | EMI-04: #138 CI coverage | `a38a2ce` adds the pagination test file and the MongoDB URI guard tests to `ci.yml`. `5956072` merges `main` (`c6446ab`) into the branch and resolves the `ci.yml` conflict. This was done inside #138 instead of a separate change. | [#138](https://github.com/bufubro-1/HireTrack/pull/138) | CI green on `5956072`; the CI change is part of the pending #138 review |
| 16 Nov | EMI-02: #141 description | PR description updated to the final code and check results, as Efe asked. | [#141](https://github.com/bufubro-1/HireTrack/pull/141) | Done |
| 16 Nov | EMI-01: #144 EC2 host stack | `infra/aws/runtime-host.yml`, `runtime-host.guard` and README section at `6fc8076`: one EC2-only role/instance profile with three managed policies (SSM agent, the #141 resume policy as a parameter, scoped host policy), IMDSv2, encrypted volume, Elastic IP, ingress 443/80, 14-day logs, no SES permission. | [#156](https://github.com/bufubro-1/HireTrack/pull/156) | Draft; review requested from Efe. Nothing deployed |
| 16 Nov | EMI-01: #144 ownership and ETA | Ownership, delivered scope, read-only AWS inventory (correcting the 13 November #101 note: a stopped replacement host exists in `eu-north-1b`), targets and asks to Efe. | [#144 comment](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6921441551) | Posted |
| 16 Nov | EMI-01: #144 execution package for the D2 checkpoint | Reviewable package for the host stack (#156): resources, permissions, commands and open inputs. | [#144 comment](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6921767387) | Posted; nothing deployed. #102 draft PR not opened yet |
| 16 Nov | Reviews requested from me | COMMENT reviews (no approvals) on [#154](https://github.com/bufubro-1/HireTrack/pull/154#pullrequestreview-5922835536) (candidate-code SES runtime wiring), [#155](https://github.com/bufubro-1/HireTrack/pull/155#pullrequestreview-5922893713) (#153 revert), [#152](https://github.com/bufubro-1/HireTrack/pull/152#pullrequestreview-5922894332) (canonical audit, DEL-06-01), [#151](https://github.com/bufubro-1/HireTrack/pull/151#pullrequestreview-5922894929) (SES dispatcher, DEL-06-02) and [#149](https://github.com/bufubro-1/HireTrack/pull/149#pullrequestreview-5922895514) (AI transport and reanalysis). | Review links in the Output column | Submitted. #154: code is sound; one open point on runtime index creation. #155: confirmed it is an exact inverse of #153; the merge decision is left to the PM. #149/#151/#152: agree with the design direction; implementation follow-ups taken on (see below). Superseded later the same day by the approvals below |
| 16 Nov | Review verdicts on #149, #151, #152, #154, #155 | Replaced the five COMMENT reviews with approvals, so each PR has a decision. #149/#151/#152 are approved as decision records only; this is not a go for the DEL-06 implementation, and the runtime prerequisites stay open. #154: the runtime-index blocker is resolved by #158; an integration note is included. #155: approved as an exact revert; no dates confirmed. | [#154](https://github.com/bufubro-1/HireTrack/pull/154#pullrequestreview-5923590300), [#155](https://github.com/bufubro-1/HireTrack/pull/155#pullrequestreview-5923590788), [#152](https://github.com/bufubro-1/HireTrack/pull/152#pullrequestreview-5923591341), [#151](https://github.com/bufubro-1/HireTrack/pull/151#pullrequestreview-5923591861), [#149](https://github.com/bufubro-1/HireTrack/pull/149#pullrequestreview-5923592362) | Approved |
| 16 Nov | Reviews requested from me | Efe's [#158](https://github.com/bufubro-1/HireTrack/pull/158) (runtime index checks separated from operator setup) and [#159](https://github.com/bufubro-1/HireTrack/pull/159) (hash-locked default backend image). Answered Efe's four secret-delivery questions on #158. | [#158 review](https://github.com/bufubro-1/HireTrack/pull/158#pullrequestreview-5923369109), [#158 approval](https://github.com/bufubro-1/HireTrack/pull/158#pullrequestreview-5923403033), [#159 approval](https://github.com/bufubro-1/HireTrack/pull/159#pullrequestreview-5923368597) | Both approved. #158 approval covers the code and index separation only; Atlas grants, secret delivery and release ordering stay with #102/#144. One optional P3 on #158 (hidden indexes pass verification) |

## Test and review evidence

These checks were run by me in the 16 November sessions.

| Date | Command or check | Actual result | Limit / open risk |
|---|---|---|---|
| 16 Nov | #138 at `f1bdf96`: offline backend `pytest -q` (Python 3.12, hashed lock) | PASS: 797 passed, 6 skipped (opt-in MongoDB and browser tests) | At `f1bdf96` the new guard test was not in CI's file list; added in `a38a2ce` |
| 16 Nov | #138 at `f1bdf96`: three MongoDB integration files against local Docker `mongo:7.0` (v7.0.48); same list test with a mixed seed URI | PASS: 5 passed; the mixed seed fails at the guard before any connection | Local MongoDB, not Atlas |
| 16 Nov | #138 CI on `f1bdf96` | PASS: backend and frontend jobs | CI has no MongoDB service |
| 16 Nov | #138 CI on `5956072` (after `a38a2ce` and the `main` merge) | PASS: backend and frontend jobs, now including the pagination and URI guard tests (run 43902818004) | CI has no MongoDB service; the opt-in MongoDB tests still skip there |
| 16 Nov | #156 at `6fc8076`: `cfn-lint 1.60.1 --regions eu-north-1` | PASS: no findings | CI does not run cfn-lint |
| 16 Nov | #156 at `6fc8076`: `cfn-guard 3.2.1` with `infra/aws/runtime-host.guard`; 23 mutated templates | PASS: 10/10 rules; each of the 23 mutants fails its intended rule | CI does not run cfn-guard |
| 16 Nov | #156: `aws cloudformation validate-template`; `aws accessanalyzer validate-policy` on the host policy (read-only) | Valid (`CAPABILITY_IAM`); no findings | No resources created; SCP allowance for IAM creation UNVERIFIED |
| 16 Nov | #156 CI on `6fc8076` | PASS: backend and frontend jobs (run 43899878352) | CI does not validate the template |
| 16 Nov | #158 at `46d0cfb`, exact head via `git archive`: backend `pytest -q` offline, then against a temporary `mongo:7.0` (v7.0.48, `127.0.0.1`, tmpfs, removed afterwards) | PASS: 844 passed, 9 skipped offline; 852 passed, 1 skipped (browser) with MongoDB | Local MongoDB, not Atlas |
| 16 Nov | #158: `--auth` `mongo:7.0` with synthetic custom roles (`setup`: `createIndex`, `listIndexes`, `find`; `runtime`: `find`, `insert`, `update`, `listIndexes`) | Runtime `--check`/`--prepare` before setup: exit 4; runtime `create_index` denied (code 13); setup `--prepare`: exit 0 and repeatable; runtime `--check` afterwards: exit 0. `createIndex` alone created missing collections | Atlas custom-role behaviour UNVERIFIED |
| 16 Nov | #159 at `fc30bf9`: lock hashes compared with PyPI file metadata for Arm64 (`t4g` host) | All 66 pinned distributions have a hashed pure-Python or `manylinux` `aarch64` `cp312`/`abi3` wheel | Metadata check only; no arm64 image built |
| 16 Nov | #138 (`5956072`) and #158 (`46d0cfb`) trial merge with `git merge-tree` (no branch changed); backend `pytest -q` on the merged tree | Clean merge; PASS: 897 passed, 10 skipped offline; 906 passed, 1 skipped with temporary `mongo:7.0` | Trial merge only; merge order is the reviewers' decision |
| 16 Nov | #154 at `f7424e2`, exact head: backend `pytest -q` offline | PASS: 853 passed, 10 skipped | Offline only |
| 16 Nov | #154 + #158 trial merge (`git merge-tree`; additive conflicts in `test_uc02_applications.py` and `docs/README.md` resolved in a scratch copy only); backend `pytest -q` offline | 875 passed, 1 failed, 11 skipped. `test_candidate_runtime_index_failure_sends_nothing` (#154) still simulates a `create_index` failure, which #158 removes; it gets 202 instead of 503 | Integration finding; reported in the #154 approval |
| 16 Nov | Read-only AWS inventory in `eu-north-1` (`describe-*`, `list-*`) | No CloudFormation stacks or Elastic IPs; two stopped hand-made smoke instances | Inventory only; nothing changed |

## Carried-over work, blockers and decisions

| Topic | Owner | Next step / target date | Source or evidence |
|---|---|---|---|
| #144 host stack (#156) | Emirhan (author), Efe (review and AWS authorization) | Execution package on #144 for the 17 Nov D2 gate (resource changes, effective permissions, cost, operating window/stop, deployment/recovery commands, rollback); change set earliest 18 Nov after review and authorization | [#156](https://github.com/bufubro-1/HireTrack/pull/156), [#144 comment](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6921441551) |
| Runtime inputs | Efe | Scoped Atlas user, Elastic IP allowlist entry, `/hiretrack/runtime/` SecureString parameters, index/bootstrap handoff | [#144 comment](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6921441551) |
| Exact HTTPS origin | Barkın + Emirhan | Confirm under #101 | [#101](https://github.com/bufubro-1/HireTrack/issues/101) |
| IAM creation allowed by SCPs | Emirhan, Efe | UNVERIFIED: `iam:CreateRole`, `iam:CreateInstanceProfile`, `iam:CreatePolicy` | #144 |
| #138 re-review | Efe, Barkın | Efe re-reviews `5956072` (fix `f1bdf96`, CI change `a38a2ce`); Barkın's final review; #63/#111 reconciliation | [#138](https://github.com/bufubro-1/HireTrack/pull/138) |
| Same single-host MongoDB URI guard in other opt-in tests on `main` (#158 also edits three of these files; do the move after both merge) (`test_local_mongodb_integration.py`, `test_local_resume_mongodb_integration.py`, `test_s3_runtime_wiring.py`, `e2e/test_recruitment_browser.py`), #123 and #147 | Emirhan (proposal), test owners | Move them to `backend/tests/mongo_isolation.py` in a separate change after #138 is merged | #138 review |
| Controlled index setup (from the #154 review) | Efe (#158), Emirhan (release step) | Implemented by Efe in #158 (approved 16 Nov, not merged). Remaining for me: run `--check` with the runtime identity as a pre-start gate and `--prepare` with a separate setup identity in the #102 release; `ai_assessments(application_id)` stays with #75/#98. ETA to be shared in #102 and this report | [#154 review](https://github.com/bufubro-1/HireTrack/pull/154#pullrequestreview-5922835536), #102, #84 |
| Runtime follow-ups from the #149/#151/#152 reviews | Emirhan | Custom Atlas role (`find` + `insert` only on `audit_records`); separate checkpoint/state collection; controlled index and vector-index setup; systemd service/timer; SES sandbox and IAM package (shared instance profile, `ses:FromAddress` condition); hashed lock for the Dockerfile `standard` stage (addressed by Efe's #159, approved 16 Nov, not merged); external cancellation for the 45-second total deadline; check that the Atlas tier supports vector search. ETAs to be shared in #102 and this report. DEL-06 implementation stays on hold | [#149](https://github.com/bufubro-1/HireTrack/pull/149#pullrequestreview-5922895514), [#151](https://github.com/bufubro-1/HireTrack/pull/151#pullrequestreview-5922894929), [#152](https://github.com/bufubro-1/HireTrack/pull/152#pullrequestreview-5922894332) |
| #154 / #158 integration | Author of whichever PR merges second | Resolve the additive conflicts and rewrite `test_candidate_runtime_index_failure_sends_nothing` to fail index verification rather than `create_index` | [#154 approval](https://github.com/bufubro-1/HireTrack/pull/154#pullrequestreview-5923590300) |
| Worker entrypoint (#142, EMI-03) | Emirhan, Kaan, Efe | Implement test-first only after Efe confirms the proposal and its conditions | [#142](https://github.com/bufubro-1/HireTrack/issues/142) |
| #90 SES runtime handoff (part of EMI-03) | Emirhan | On hold (DEL-06); not started | #90, #102 |
| Hand-made smoke resources (two stopped instances, unattached SG with TCP 22 open to all) | Emirhan (proposal), Efe (approval) | Propose cleanup separately; nothing deleted without approval | [#144 comment](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6921441551) |
| Live S3/SES acceptance | Emirhan, Umut | UNVERIFIED: no bucket exists and nothing is deployed | #81, #85, #102 |

## End-of-week PR and main merge

**PR:** not opened yet.<br/>
**Human review and checks:** recorded per PR above. A merge or green CI is not acceptance.<br/>
**Commit merged to main:** not merged yet.

No other member's work is recorded here as completed on their behalf.

## 18 November update

The sections above are kept as the 16 November record. This section adds the
18 November evidence; it does not rewrite earlier rows.

**Correction (18 Nov).** The "End-of-week PR" note above said the report PR was not
opened. This report was added in [#157](https://github.com/bufubro-1/HireTrack/pull/157),
which was merged on 18 November (`6976bea`). #138 was also merged on 18 November.

### Progress and completed work (18 Nov)

| Date | Task | Output | PR / Project / decision link | Status |
|---|---|---|---|---|
| 18 Nov | EMI-01/EMI-02: staging stacks | Executed change sets `create-141-dce93c8` and `create-156-4afa1b6` in `eu-north-1`. They created `hiretrack-staging-resume-storage` and `hiretrack-staging-runtime-host`, with termination protection on. `FrontendOrigin` is the placeholder `https://pending.invalid`. No contemporaneous approval of this exact execution package was found; I disclosed this on #144. | [#144 disclosure](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6976818902), [#171](https://github.com/bufubro-1/HireTrack/pull/171) | Pre-execution authorization `UNVERIFIED` |
| 18 Nov | PM disposition on #144 | Required changes. Both stacks are kept temporarily for evidence and reconciliation. QA is on hold. Ingress stays inactive and CORS stays on the placeholder. Compose, secret, AWS, Atlas and IAM changes each need separate approval. | [PM disposition](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6978088826) | Recorded in #171 |
| 18 Nov | Deployment record and reconciliation package | `docs/operations/STAGING_DEPLOYMENT_RECORD.md`; section 10 holds the read-only reconciliation package. The summary on #144 asks the PM for decisions A-F (retention, budgets, operating window, CORS-only change, `sshd`, merging #141/#156). | [#171](https://github.com/bufubro-1/HireTrack/pull/171) at `7c864e5`, [#144 summary](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6978644959) | Draft; PM re-review requested; A-F decided 18 Nov (next row) |
| 18 Nov | PM decision on the reconciliation package (#144 A-F) | Conditional retention of both stacks through 30 November 2026, 23:59 Istanbul. App access and #106 QA stay on hold; CORS stays on the placeholder. A: retain with safeguards, review 20 November 17:00. B: keep the 1, 5 and 20 USD alerts. C: stop-first plan; later starts only on confirmed QA days, 09:00-21:00. D: CORS-only update after #101. E: `sshd` change deferred. F: reconcile #141/#156 at their current heads before a merge decision. Pre-execution authorization of the 18 November change sets stays `UNVERIFIED`. | [PM decision](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6979708719) | Decided |
| 18 Nov | PM execution approval for the one-time host stop | One normal EC2 stop of `i-0fe57c4321877900b` under decision C. Keep the Elastic IP, EBS volume, both stacks and termination protection. Any later start or other AWS action needs separate approval. | [stop approval](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6980542717) | Approved; awaiting execution evidence in #171 |
| 18 Nov | #90 SES send policy | `infra/aws/notification-sender.yml` with a scoped SES send policy for the runtime role. Fix `d6a1478` addresses the PM's two P2 findings; it derives the role name from the #156 stack output before execution. | [#172](https://github.com/bufubro-1/HireTrack/pull/172) | Draft; PM re-review requested. Not deployed |
| 18 Nov | #102 release runbook | `38f79e5` fixes the three P2 findings from the `edf59c6` review. `c731085` adds a pinned Docker Compose v5.7.1 plugin install step to the runbook. | [#161](https://github.com/bufubro-1/HireTrack/pull/161) | Draft; PM re-review requested. Nothing released |
| 18 Nov | EMI-03 worker entrypoint (#142) | `python -m app.worker`, disabled by default and fail-closed before any claim. Real startup stays disabled until Kaan's #167, #168 and #99 provider factory work is merged. | [#177](https://github.com/bufubro-1/HireTrack/pull/177) at `0ee8cec` | Draft; reviewers `@bufubro-1`, `@kaant7` |
| 18 Nov | Firebase/GCP removal | Removed the obsolete Firebase and GCP staging configuration and its manual workflow. The PM approved the temporary NFR-09 gap `DEPLOY-GAP-01`. I own the replacement AWS deployment workflow; target merge date is 25 November 2026. | [#175](https://github.com/bufubro-1/HireTrack/pull/175), [gap approval](https://github.com/bufubro-1/HireTrack/pull/175#issuecomment-6977689926) | Merged 18 Nov. NFR-09 stays open |
| 18 Nov | New tracking Issues | [#179](https://github.com/bufubro-1/HireTrack/issues/179): two case-colliding PR templates. [#180](https://github.com/bufubro-1/HireTrack/issues/180): cleanup of hand-made smoke resources (2 instances, the `launch-wizard-1` SG with TCP 22 open, roles). | #179, #180 | Opened; decisions with the PM. Nothing deleted |
| 18 Nov | Reviews requested from me | Approved [#160](https://github.com/bufubro-1/HireTrack/pull/160#pullrequestreview-5953688075), [#163](https://github.com/bufubro-1/HireTrack/pull/163#pullrequestreview-5954523539), [#165](https://github.com/bufubro-1/HireTrack/pull/165#pullrequestreview-5953777241), [#166](https://github.com/bufubro-1/HireTrack/pull/166#pullrequestreview-5953850440), [#167](https://github.com/bufubro-1/HireTrack/pull/167#pullrequestreview-5955532370), [#168](https://github.com/bufubro-1/HireTrack/pull/168#pullrequestreview-5953759112), [#170](https://github.com/bufubro-1/HireTrack/pull/170#pullrequestreview-5954330219). Commented on [#164](https://github.com/bufubro-1/HireTrack/pull/164#pullrequestreview-5954359949). | Review links in the Output column | Submitted |

### Test and review evidence (18 Nov)

These are read-only checks. Their details are in #171 section 10 and the #144 summary.

| Date | Command or check | Actual result | Limit / open risk |
|---|---|---|---|
| 18 Nov | `aws cloudformation get-template` (Original) on both stacks, compared with #141 `dce93c8` and #156 `4afa1b6` | Byte-identical | Template comparison only |
| 18 Nov | Drift detection on both stacks (12:13 UTC) | `IN_SYNC`, 0 drifted resources. The bucket policy is not covered by drift detection; a direct check showed its 3 template statements | Point-in-time check |
| 18 Nov | IAM read-only inspection of the runtime role | Exactly the three template policies (both custom policies at `v1`); no inline policy, no boundary; trust `ec2.amazonaws.com` only | IAM simulation needs `aws:RequestedRegion=eu-north-1` because of the SCP |
| 18 Nov | Access Analyzer `validate-policy` | No findings on the host policy; storage policy has only the known `WILDCARD_WITHOUT_LIKE_OPERATOR` warning | Static validation |
| 18 Nov | Read-only SSM Run Command on `i-0fe57c4321877900b` | Docker 25.0.14; `docker: 'compose' is not a docker command`; 0 containers. Nothing listens on 80/443. `sshd` listens on 22 but has no security group rule and no key pair | Host is running; it is not stopped yet |
| 18 Nov | Cost Explorer, month to date | $0.681 | Budget alarms at $1, $5 and $20 |

### Carried-over work, blockers and decisions (18 Nov)

| Topic | Owner | Next step / target date | Source or evidence |
|---|---|---|---|
| #144 retention checkpoint | Efe, Emirhan | Decisions A-F are made. At the 20 November 17:00 Istanbul review, confirm the cost forecast from the actual stop time and #180 status, or record the first remaining dependency, owner and revised ETA | [PM decision](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6979708719) |
| Stop the runtime host | Emirhan (execution approved) | Verify the region and instance against the stack output and confirm app access and #106 QA are inactive; run `aws ec2 stop-instances --instance-ids i-0fe57c4321877900b`; record the stop time, `stopped` state and retained Elastic IP in #171. Awaiting execution evidence | [stop approval](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6980542717) |
| Smoke resource cleanup | Emirhan (execution), Efe (approval of each step) | `launch-wizard-1` SG first; each step approved separately | [#180](https://github.com/bufubro-1/HireTrack/issues/180) |
| Runtime inputs | Efe | `13.51.244.223/32` on the Atlas allowlist; SSM SecureString parameters `/hiretrack/runtime/api/mongodb-uri` and `/hiretrack/runtime/api/jwt-secret`; #89 Atlas role and index | #144, #89 |
| PR reviews | Efe (and Kaan for #177) | Re-review #171, #172, #161; review #177 | #171, #172, #161, #177 |
| Worker integration | Kaan, then Emirhan | Merge #167, #168, #165 and the `build_provider` factory (#99); then wire `default_components()` in #177 and add the worker service to the #161 composition. Enabling the worker is the PM's decision (#98) | #177, #98 |
| Exact HTTPS origin | Barkın + Emirhan | Confirm under #101; then a CORS-only change set (decision D) | [#101](https://github.com/bufubro-1/HireTrack/issues/101) |
| Replacement AWS deployment workflow (`DEPLOY-GAP-01`) | Emirhan | Target merge 25 November 2026; record the reason and new date if it slips | [#175](https://github.com/bufubro-1/HireTrack/pull/175#issuecomment-6977689926) |
| PR template case collision | Efe (decision), Emirhan | Keep the local change uncommitted until the PM decides | [#179](https://github.com/bufubro-1/HireTrack/issues/179) |
| Live S3/SES acceptance | Emirhan, Umut | UNVERIFIED: the bucket is empty and nothing is released | #81, #85, #102 |

## 20 November update

This section adds the 20 November evidence. Earlier rows are kept as they were. Times are UTC.

### Progress and completed work (20 Nov)

| Date | Task | Output | PR / Project / decision link | Status |
|---|---|---|---|---|
| 20 Nov | One-time staging host stop (#144 decision C) | Checked the region and that the stack output matches `i-0fe57c4321877900b`. A read-only SSM check showed 0 containers and nothing listening on 80/443. Stopped the host at 10:38. The Elastic IP, the volume, both stacks and termination protection are retained. | [#171](https://github.com/bufubro-1/HireTrack/pull/171) `b150534`, [stop approval](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6980542717) | Done |
| 20 Nov | Smoke resource cleanup (#180) | Deleted `launch-wizard-1` (open TCP 22). Terminated both smoke instances and deleted their volumes; one volume had `DeleteOnTermination=False`, recorded on #180 before the deletion. Deleted the smoke security group, the smoke instance profile and role, and the two unused scheduler roles. | [#180 evidence](https://github.com/bufubro-1/HireTrack/issues/180#issuecomment-7037698957), [PM approval](https://github.com/bufubro-1/HireTrack/issues/180#issuecomment-7014925813) | Done; Issue closure with the PM |
| 20 Nov | Checkpoint inputs and cost reforecast (#144) | November forecast: about 3.0 USD without QA starts, at most about 4.6 USD with 96 QA hours; both below the 5 USD target. The first handoff blocker is the #101 origin. | [#144 inputs](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7037720439), [#171](https://github.com/bufubro-1/HireTrack/pull/171) `27a2af0` | Posted |
| 20 Nov | Review fixes on my PRs | #181 `98137a0`, #171 `d230266` (record and PR description), #177 `c63efd4` (exit 78 at the real CLI and a lock-free stop flag), #172 `01572c5` + `55a86f0` with `main` merged in at `9a9adee`, and #161 `8994447` | #181, #171, #177, #172, #161 | Pushed; re-review requested |
| 20 Nov | Reviews requested from me | #191: fix PR [#195](https://github.com/bufubro-1/HireTrack/pull/195) into its branch (keeps the late SES message ID; a pre-send database error becomes `retryable`). #190: approved for index and runtime-privilege scope. | [#191 note](https://github.com/bufubro-1/HireTrack/pull/191#issuecomment-7037509569), [#190 review](https://github.com/bufubro-1/HireTrack/pull/190#pullrequestreview-5991385718) | Submitted |
| 20 Nov | Reviews requested from me (continued) | #187 `eee459c`: changes requested. A new P2: `ai_last_result` is not read, so the last published result can be classified `orphan_replaced_run`. #186 `fbcb4cc`: changes requested. A P2: reanalysis is not gated on `Rejected`/`Offer`. Also my Phase B condition: no `ai_embeddings` privileges until retention, runtime-role scope and the filter field are covered. #192 `fa8269a`: approved with one P3 (observer identity for `$currentOp`). | [#187](https://github.com/bufubro-1/HireTrack/pull/187#pullrequestreview-5991402572), [#186](https://github.com/bufubro-1/HireTrack/pull/186#pullrequestreview-5991402894), [#192](https://github.com/bufubro-1/HireTrack/pull/192#pullrequestreview-5991403216) | Submitted |
| 20 Nov | AWS-SHARED-05 synthetic cleanup operating procedure (#146) | `docs/operations/CLEANUP_OPERATING_PROCEDURE.md` with the operator IAM proposal; it also covers the #192 observer-identity P3. Docs only; no AWS or Atlas command was run. | [#196](https://github.com/bufubro-1/HireTrack/pull/196) `2884d53` | Opened; review requested from Efe and Umut |
| 20 Nov | Second review round from Efe (10:46) | #161 `161a616`: Caddy error logs no longer carry the request target or headers (`request>uri` and `request>headers` deleted), plus a failure-path check and a runbook step. #177 `aa3a860`: no new lease write after SIGTERM during the expired-lease scan; `main` merged in at `9fd93de`; the PR is scoped as the fail-closed slice. #172 `48a4687`: change set built from the reviewed commit, stored template compared with it, only the approved ID executed; account, `ProductionAccessEnabled=false`, no domain identity and the approved identity set checked first | [#161](https://github.com/bufubro-1/HireTrack/pull/161#issuecomment-7038066220), [#177](https://github.com/bufubro-1/HireTrack/pull/177#issuecomment-7038327482), [#172](https://github.com/bufubro-1/HireTrack/pull/172#issuecomment-7038383124) | Pushed; re-review requested |
| 20 Nov | #142 runtime wiring tracked | `default_components()`, the CLI-level local-MongoDB claim check and the Compose `worker` service wait for the #99 provider factory | [#142 note](https://github.com/bufubro-1/HireTrack/issues/142#issuecomment-7038328059) | Tracked |
| 20 Nov | #191 review made blocking | My earlier note was only a comment. Submitted changes requested: two P2 dispatch-state defects (late SES message ID dropped; pre-send database error left `sending`), both fixed in #195 | [#191 review](https://github.com/bufubro-1/HireTrack/pull/191#pullrequestreview-5991711902) | Submitted |
| 20 Nov | `DEPLOY-GAP-01` staging release workflow (#102, NFR-09) | `.github/workflows/deploy-staging.yml`; `infra/aws/deploy-role.yml` (OIDC role with exact `aud`/`sub` `StringEquals` trust, scoped push/SendCommand policy, hex-restricted SSM document), guard rules, offline tests and a CI `infra-static` job. Reviewer: `@bufubro-1`. Nothing deployed; no AWS resource changed | [#197](https://github.com/bufubro-1/HireTrack/pull/197) `e4d2145` (base `f200e7f`) | Opened; NFR-09 stays OPEN |
| 20 Nov | #196 (#146) review fixes | Umut's two P2 findings: accepted-PUT settlement evidence; full-retention reference checks before S3 deletion | [#196](https://github.com/bufubro-1/HireTrack/pull/196) `73742db` | Pushed; re-review pending |
| 20 Nov | #196 (#146) review fixes, round 2 | Umut's `73742db` P2s: published assessments in full-retention cleanup; unresolved S3 entries make the run `INCOMPLETE` | [#196](https://github.com/bufubro-1/HireTrack/pull/196) `e6b0a79` (`main` merged in at `ad08563`) | Pushed; superseded by later rounds |
| 20 Nov | #196 (#146) review fixes, round 3 | Efe's `ad08563` P2s: `unknown` and `cross_references` assessments are never deleted; `ai_history.assessment_id` and unrecognized reference fields are checked | [#196](https://github.com/bufubro-1/HireTrack/pull/196) `fadfa58` (`main` merged in at `6fe40d5`) | Pushed; superseded by round 4 |
| 20 Nov | #196 (#146) review fixes, round 4 | Efe's four `fadfa58` P2s: MongoDB settlement by writer identity and open transaction; deferred applications with an unresolved S3 inventory; resume-less retained applications are inapplicable; reconciliation of surviving manifest assessments | [#196](https://github.com/bufubro-1/HireTrack/pull/196) `6e5b0e0`, [reply](https://github.com/bufubro-1/HireTrack/pull/196#issuecomment-7047505598), [#146 record](https://github.com/bufubro-1/HireTrack/issues/146#issuecomment-7047569055) | Pushed; Efe and Umut re-review pending |

### Test and review evidence (20 Nov)

| Date | Command or check | Actual result | Limit / open risk |
|---|---|---|---|
| 20 Nov | #177: `python -m pytest -q tests/test_worker_entrypoint.py` in `python:3.12-slim` | 26 passed, real SIGTERM subprocess tests included; the new CLI tests fail 2/2 on the old code | 5 runs cannot reproduce the rare old hang |
| 20 Nov | #177: full backend suite in `python:3.12-slim` | 1011 passed, 12 skipped | Local container |
| 20 Nov | #195: full backend suite in `python:3.12-slim` | 1081 passed, 12 skipped; the 2 new tests fail on the old code | No real MongoDB or SES |
| 20 Nov | After #180: drift detection on both stacks; inventory | `IN_SYNC`, 0 drifted. No inbound TCP 22 from `0.0.0.0/0` or `::/0`. Only the staging host and volume remain | Point-in-time check |
| 20 Nov | #161: `bash deploy/staging/test-caddy-error-log.sh` (pinned Caddy image, no upstream, synthetic path/query/Referer markers) | `8994447`: the 502 error log contains the markers (FAIL). `161a616`: 3 PASS | Local Docker on amd64; not run on the Arm64 host (stopped) |
| 20 Nov | #177: `test_sigterm_during_the_expired_claim_scan_writes_no_new_lease`; full backend suite after the `main` merge | Fails without the fix (one claim write), passes with it. `python:3.12-slim`: 1407 passed, 28 skipped. Windows: 1 failure in the POSIX-only `main` test `test_attempt_watchdog.py::test_the_defaults_are_the_monotonic_clock_and_the_real_timer` | No real MongoDB through the CLI (#99 factory missing) |
| 20 Nov | #172: `python -B -m unittest discover -s infra/aws/tests -p 'test_*.py'` | 6 tests OK; the policy-body variants are rejected | No AWS call; procedure not executed |
| 20 Nov | #197: `pytest infra/aws/tests`, actionlint 1.7.12, cfn-lint 1.60.1, cfn-guard 3.2.1; CI | 14 passed / 51 subtests; actionlint exit 0; cfn-lint exit 0; cfn-guard 9/9 PASS with 8/8 broken templates failing (earlier local run); CI `infra-static` and the other three jobs pass | `git merge-tree` clean against `main` `a8a908c`, #161 and #196; conflicts with #172 in `infra/aws/README.md` (append-only; keep both sections on the second merge) |
| 20 Nov | After merging `main` `a8a908c` into #161, #172, #171 and #181 | #161: `test-caddy-error-log.sh` and `test-write-runtime-env.sh` (`python:3.12-slim`) all passed; #172: `pytest infra/aws/tests` 6 passed | `git diff --check` warnings come only from `docs/reports/oguzhan/WEEK_07_REPORT.md` on `main` |
| 20 Nov | #196 `6e5b0e0`: `git diff --check`; CI | Clean (documentation only); all three exact-head CI jobs passed ([run 44793548200](https://github.com/bufubro-1/HireTrack/actions/runs/44793548200)) | Live Atlas, S3 and cleanup scenarios not run; Atlas `idleSessions`/`allUsers` support is `UNVERIFIED` |

### Carried-over work, blockers and decisions (20 Nov)

| Topic | Owner | Next step / target date | Source or evidence |
|---|---|---|---|
| Exact HTTPS origin | Emirhan + Barkın | Proposed on #101 at 11:03 (`https://<PublicIp>`, Let's Encrypt `shortlived` IP certificate); waiting for Barkın's confirmation. First blocker for the 23 November handoff | [#101 proposal](https://github.com/bufubro-1/HireTrack/issues/101#issuecomment-7037897288) |
| PR re-reviews | Efe (Kaan for #177) | #161, #171, #172, #177, #181, #195; #191 waits for #195 | PR links above |
| #186 Phase A audit mapping | Kaan (#186), Efe (#190) | Efe's open #186 P2: the #190 materializer rejects `ai.reanalysis.requested` for human actors, so #186 Phase A needs a #190 mapping change. My #190 approval covers index and privilege scope only | [#186](https://github.com/bufubro-1/HireTrack/pull/186), [#190](https://github.com/bufubro-1/HireTrack/pull/190) |
| Replacement AWS deployment workflow (`DEPLOY-GAP-01`) | Emirhan | PR #197 open; target merge 25 November 2026. **Blocker:** an SCP explicit deny blocks `iam:ListOpenIDConnectProviders`/`iam:GetOpenIDConnectProvider`, so whether the GitHub OIDC provider exists or can be created is `UNVERIFIED`; the customised `sub` string is also `UNVERIFIED`. Account-owner confirmation is required before any change set. A first verified run needs #161 merged, host prerequisites (Compose plugin, SSM parameters, `/opt/hiretrack`), admin settings (sub template, `staging` protection, environment variables) and a PM-approved host start | [#175](https://github.com/bufubro-1/HireTrack/pull/175#issuecomment-6977689926), [#197](https://github.com/bufubro-1/HireTrack/pull/197) |

## 21 November update

This section adds the 21 November evidence. Earlier rows are kept as they were. Times are UTC.

### Progress and completed work (21 Nov)

| Date | Task | Output | PR / Project / decision link | Status |
|---|---|---|---|---|
| 21 Nov | #144 Gate 2c: immutable Arm64 release images | Built from a clean `git archive` of `main` `9813023` (CI `success` on that SHA) with `docker buildx build --platform linux/arm64 --provenance=false --push`. api `sha256:26685215d5d929ff81b3d8af75647474fffd58bd012e056962857a63433bf826`, web `sha256:189539d496537da026ec37ae4d87d0aa0df100ec51a2ffda9ba0ea038bc4fc79`, both `linux/arm64`, tag = full SHA. The host was not started. | [Gate 2c go-ahead](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7051103649), [#144 record](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7063296970), [provenance addendum](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7063502127) | Done; Gate 3 waits for the PM's bounded window |
| 21 Nov | #199: remove `AWSEC2RoleforDefaultAWSServiceAccess` | Re-check: `RoleLastUsed` empty, 19 managed and 0 inline policies, no association in `eu-north-1`. Detached the 19 policies, removed the role from its instance profile, deleted the profile and the role. IAM roles 13 to 12; both staging stacks and the runtime host profile association unchanged. | [PM approval](https://github.com/bufubro-1/HireTrack/issues/199#issuecomment-7051255316), [#199 evidence](https://github.com/bufubro-1/HireTrack/issues/199#issuecomment-7063296500) | Done; Issue closure with the PM |
| 21 Nov | `DEPLOY-GAP-01` Free Plan proposal (#102, NFR-09) | Recommended keeping NFR-09 documented as BLOCKED by the Free Plan OIDC restriction and releasing staging only through the #161 SSM runbook. Rejected a static-key IAM user for the course timeline. | [#102 proposal](https://github.com/bufubro-1/HireTrack/issues/102#issuecomment-7063297446) | Proposed; PM decision |
| 21 Nov | #103 evidence status | SonarQube, k6 and security review: none complete. Targets: SonarQube 25 Nov, security review 27 Nov, k6 within one day of #144 Gate 4. | [#103 status](https://github.com/bufubro-1/HireTrack/issues/103#issuecomment-7063385369) | Posted |
| 21 Nov | Re-reviews requested from me | #186 `47fb358`: approved for Phase A; Phase B embedding conditions are listed in the review. #187 `fa9b6ac`: changes requested on Umut's `run_id` sanitization P2. I then pushed the fix as `2b1fe61` (`_is_run_id` accepts only 32 lowercase hex characters), and CI passed on that head. I dismissed my own change request because I authored the fix; final approval is left to an independent reviewer. | [#186 review](https://github.com/bufubro-1/HireTrack/pull/186#pullrequestreview-6005342125), [#187 review](https://github.com/bufubro-1/HireTrack/pull/187#pullrequestreview-6005342212), [#187 fix note](https://github.com/bufubro-1/HireTrack/pull/187#issuecomment-7063174185) | Submitted; #187 waits for Umut |

### Test and review evidence (21 Nov)

| Date | Command or check | Actual result | Limit / open risk |
|---|---|---|---|
| 21 Nov | `aws ecr describe-images` for both tags; `docker image inspect` | Digests match the local image IDs; both `linux/arm64`; repositories `IMMUTABLE` | Not run on the Arm64 host (stopped) |
| 21 Nov | `python --version` and `pip list --format=freeze` in the pushed api image, compared with `backend/requirements.lock` | `Python 3.12.16`; all 66 locked packages at the locked versions; only extra is `pip==25.0.1` | QEMU emulation on amd64; the lock still includes test tools |
| 21 Nov | #199 before/after IAM, CloudFormation and EC2 inventory | Role and profile return `NoSuchEntity`; stacks `CREATE_COMPLETE` with unchanged last-update times; runtime association unchanged | An SCP denies association reads outside `eu-north-1`, so those Regions are `UNVERIFIED` |
| 21 Nov | #187 CI on `2b1fe61` | [Run 44908167656](https://github.com/bufubro-1/HireTrack/actions/runs/44908167656) passed 4/4 | Fix written with AI assistance; independent review pending |

### Carried-over work, blockers and decisions (21 Nov)

| Topic | Owner | Next step / target date | Source or evidence |
|---|---|---|---|
| #144 Gate 3 | Efe (authorization), Emirhan (execution) | Authorization requested in [#212](https://github.com/bufubro-1/HireTrack/pull/212) (gate status, Gate 2c evidence, proposed window 22 Nov 10:00-13:00 Istanbul). Start the host only inside the PM's bounded window; then Compose install, `/opt/hiretrack` sync, `prepare_runtime_indexes --prepare`, `bootstrap_admin` with the Gate 2c digests | [#144](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7063296970) |
| PR #177 (#142 worker) | Emirhan, Kaan | Approved by the PM and CI green; still draft. Mark ready, then merge only with explicit human merge authorization | [#177](https://github.com/bufubro-1/HireTrack/pull/177) |
| NFR-09 scope | Efe | Decide on the #102 Free Plan proposal | [#102](https://github.com/bufubro-1/HireTrack/issues/102#issuecomment-7063297446) |
| #103 evidence | Emirhan | SonarQube 25 Nov, security review 27 Nov, k6 after Gate 4; #76 freeze 29 Nov 23:59 | [#103](https://github.com/bufubro-1/HireTrack/issues/103#issuecomment-7063385369) |
