# Emirhan - Week 7 report

**Owner:** Emirhan Sandal (`@Emoli22`), AWS/infrastructure, runtime, CI and non-functional evidence<br/>
**Period:** 16-22 November 2026<br/>
**First plan date:** 16 November 2026<br/>
**Last update:** 16 November 2026<br/>
**Working branches (all from `main`):** `feature/86-application-pagination` (#138), `feature/81-resume-storage-config` (#141), `feature/144-ec2-host-stack` (#156), `docs/75-emirhan-week6-update` (this report and the Week 6 update)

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
| 16 Nov | EMI-02: #141 description | PR description updated to the final code and check results, as Efe asked. | [#141](https://github.com/bufubro-1/HireTrack/pull/141) | Done |
| 16 Nov | EMI-01: #144 EC2 host stack | `infra/aws/runtime-host.yml`, `runtime-host.guard` and README section at `6fc8076`: one EC2-only role/instance profile with three managed policies (SSM agent, the #141 resume policy as a parameter, scoped host policy), IMDSv2, encrypted volume, Elastic IP, ingress 443/80, 14-day logs, no SES permission. | [#156](https://github.com/bufubro-1/HireTrack/pull/156) | Draft; review requested from Efe. Nothing deployed |
| 16 Nov | EMI-01: #144 ownership and ETA | Ownership, delivered scope, read-only AWS inventory (correcting the 13 November #101 note: a stopped replacement host exists in `eu-north-1b`), targets and asks to Efe. | [#144 comment](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6921441551) | Posted; execution package and #102 draft PR targeted for 17 Nov |

## Test and review evidence

These checks were run by me in the 16 November sessions.

| Date | Command or check | Actual result | Limit / open risk |
|---|---|---|---|
| 16 Nov | #138 at `f1bdf96`: offline backend `pytest -q` (Python 3.12, hashed lock) | PASS: 797 passed, 6 skipped (opt-in MongoDB and browser tests) | The new guard test is not in CI's file list |
| 16 Nov | #138 at `f1bdf96`: three MongoDB integration files against local Docker `mongo:7.0` (v7.0.48); same list test with a mixed seed URI | PASS: 5 passed; the mixed seed fails at the guard before any connection | Local MongoDB, not Atlas |
| 16 Nov | #138 CI on `f1bdf96` | PASS: backend and frontend jobs | CI has no MongoDB service |
| 16 Nov | #156 at `6fc8076`: `cfn-lint 1.60.1 --regions eu-north-1` | PASS: no findings | CI does not run cfn-lint |
| 16 Nov | #156 at `6fc8076`: `cfn-guard 3.2.1` with `infra/aws/runtime-host.guard`; 23 mutated templates | PASS: 10/10 rules; each of the 23 mutants fails its intended rule | CI does not run cfn-guard |
| 16 Nov | #156: `aws cloudformation validate-template`; `aws accessanalyzer validate-policy` on the host policy (read-only) | Valid (`CAPABILITY_IAM`); no findings | No resources created; SCP allowance for IAM creation UNVERIFIED |
| 16 Nov | #156 CI on `6fc8076` | PASS: backend and frontend jobs (run 43899878352) | CI does not validate the template |
| 16 Nov | Read-only AWS inventory in `eu-north-1` (`describe-*`, `list-*`) | No CloudFormation stacks or Elastic IPs; two stopped hand-made smoke instances | Inventory only; nothing changed |

## Carried-over work, blockers and decisions

| Topic | Owner | Next step / target date | Source or evidence |
|---|---|---|---|
| #144 host stack (#156) | Emirhan (author), Efe (review and AWS authorization) | Execution package on #144 for the 17 Nov D2 gate (resource changes, effective permissions, cost, operating window/stop, deployment/recovery commands, rollback); change set earliest 18 Nov after review and authorization | [#156](https://github.com/bufubro-1/HireTrack/pull/156), [#144 comment](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6921441551) |
| Runtime inputs | Efe | Scoped Atlas user, Elastic IP allowlist entry, `/hiretrack/runtime/` SecureString parameters, index/bootstrap handoff | [#144 comment](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6921441551) |
| Exact HTTPS origin | Barkın + Emirhan | Confirm under #101 | [#101](https://github.com/bufubro-1/HireTrack/issues/101) |
| IAM creation allowed by SCPs | Emirhan, Efe | UNVERIFIED: `iam:CreateRole`, `iam:CreateInstanceProfile`, `iam:CreatePolicy` | #144 |
| #138 re-review | Efe, Barkın | Efe re-reviews `f1bdf96`; Barkın's final review; #63/#111 reconciliation | [#138](https://github.com/bufubro-1/HireTrack/pull/138) |
| CI coverage for the #86 tests (EMI-04) | Emirhan (proposal), Efe (approval) | Propose adding the pagination and guard test files to `ci.yml` in a separate change | #138 |
| Same single-host MongoDB URI guard in other opt-in tests on `main`, #123 and #147 | Emirhan (proposal), test owners | Propose reusing `backend/tests/mongo_isolation.py` in a separate change | #138 review |
| Worker entrypoint (#142, EMI-03) | Emirhan, Kaan, Efe | Implement test-first only after Efe confirms the proposal and its conditions | [#142](https://github.com/bufubro-1/HireTrack/issues/142) |
| #90 SES runtime handoff (part of EMI-03) | Emirhan | On hold (DEL-06); not started | #90, #102 |
| Hand-made smoke resources (two stopped instances, unattached SG with TCP 22 open to all) | Emirhan (proposal), Efe (approval) | Propose cleanup separately; nothing deleted without approval | [#144 comment](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6921441551) |
| Live S3/SES acceptance | Emirhan, Umut | UNVERIFIED: no bucket exists and nothing is deployed | #81, #85, #102 |

## End-of-week PR and main merge

**PR:** not opened yet.<br/>
**Human review and checks:** recorded per PR above. A merge or green CI is not acceptance.<br/>
**Commit merged to main:** not merged yet.

No other member's work is recorded here as completed on their behalf.
