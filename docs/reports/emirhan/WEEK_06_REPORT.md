# Emirhan - Week 6 report

**Owner:** Emirhan Sandal (`@Emoli22`), AWS/infrastructure and DEL-02 takeover<br/>
**Period:** 9-15 November 2026<br/>
**First plan date:** 15 November 2026. This report was written at the end of the week, so the plan section below is reconstructed from the assigned Issues and is not a plan recorded in advance.<br/>
**Last update:** 16 November 2026 (see "Update — 15 November 2026 (afternoon)")<br/>
**Working branches (all from `main`):** `feature/102-aws-sdk-dependency` (#133), `feature/81-s3-runtime-client` (#135), `feature/102-ses-runtime-client` (#134), `fix/81-s3-sdk-test-isolation` (#136), `feature/85-s3-runtime-wiring` (#137), `feature/86-application-pagination` (#138), `docs/75-emirhan-week6-report` (this report)

**Start-of-week branch state.** The team uses GitHub Flow, so no personal-branch
sync was done. On 15 November `main` was verified at `796038b`, both by fetch and by
`git ls-remote`, and the task branches above were created from it or from its
predecessors. `emirhan_feat` keeps personal continuity records and unique staging
work only; it was not merged into `main`.

Sources: [personnel plan](../../PERSONEL_PLAN.md), [decision queue](../../decisions.md),
[AWS transition record](../../architecture/AWS_TRANSITION.md), Issues
[#75](https://github.com/bufubro-1/HireTrack/issues/75), [#81](https://github.com/bufubro-1/HireTrack/issues/81),
[#85](https://github.com/bufubro-1/HireTrack/issues/85), [#86](https://github.com/bufubro-1/HireTrack/issues/86),
[#102](https://github.com/bufubro-1/HireTrack/issues/102).

## Plan

| Task / requirement | Planned work and expected output | Acceptance criterion | Dependency / shared decision | Planned check |
|---|---|---|---|---|
| #81 DEL-02-01 S3 runtime integration (AWS-02) | Reviewed SDK, runtime-client construction and a bucket/IAM/CORS proposal. | Private/versioned bucket, scoped IAM and CORS applied; synthetic live upload shown. | Efe's choice between option A (instance role) and option B (STS worker role) | Unit tests; later a live synthetic upload |
| #102 DEL-08-03 SES runtime handoff for #90 | Reviewed SES client construction with bounded timeouts and SDK retries disabled. | Client reviewed and merged; scoped `ses:SendEmail` access; mailbox check with Efe and Umut. | Dependency approval (#133); 18 November feature gate | Unit tests; later a synthetic mailbox check |
| #85 DEL-02-02 (taken over from Efe on 15 November) | Compose the reviewed `S3ResumeStore` in `create_app`. | Store built from configuration; safe failure; signed PUT -> completion -> exact `VersionId`. | #81 for live S3 | Test-first pytest; opt-in local MongoDB |
| #86 DEL-02-03 (taken over from Efe on 15 November) | Paginated and filtered `GET /v1/applications`. | Contract confirmed by Barkın; deterministic pages; scope before pagination. | Barkın (#92, #63) | Contract review; API tests |
| Reviews requested from me | Review #129, #130, #132. | Review submitted. | - | Code review; local run for #132 |

This section shows the plan only; it is not evidence of completion.

## Progress and completed work

| Date | Task | Output | PR / Project / decision link | Status |
|---|---|---|---|---|
| 9 Nov | #54 review follow-up | Technical answer to Efe's review points. | [#54 comment](https://github.com/bufubro-1/HireTrack/pull/54#issuecomment-6745237295) | Done; #54 merged on 13 Nov as `fff646b` |
| 13 Nov | Stockholm Region decision | Region decision reconciled in the docs. | [#116](https://github.com/bufubro-1/HireTrack/pull/116), merged as `5033ee6` | Merged |
| 13 Nov | #102 SES readiness | Dated checkpoint of the sandbox identities and CLI test. | [#102 comment](https://github.com/bufubro-1/HireTrack/issues/102#issuecomment-6856504808) | Historical checkpoint, not acceptance |
| 15 Nov | Dependency approval | boto3/botocore 1.44.3 added to the hashed lock. | [#133](https://github.com/bufubro-1/HireTrack/pull/133), merged as `796038b` | Merged |
| 15 Nov | #81 S3 client | `app/s3_client.py`: SigV4, regional virtual host, bounded timeouts. | [#135](https://github.com/bufubro-1/HireTrack/pull/135), merged as `bd50528` | Merged |
| 15 Nov | #81 test isolation | Real-SDK presign tests isolated from host AWS configuration. | [#136](https://github.com/bufubro-1/HireTrack/pull/136) | Open; review requested from `@bufubro-1` |
| 15 Nov | #102 SES client | SES client construction; Efe's isolation request fixed in `c698204`. | [#134](https://github.com/bufubro-1/HireTrack/pull/134) | Open; still `CHANGES_REQUESTED` until Efe re-reviews |
| 15 Nov | #81 proposal | Proposal for the bucket, runtime IAM and CORS. Nothing applied. | [#81 comment](https://github.com/bufubro-1/HireTrack/issues/81#issuecomment-6892573664) | Waiting on Efe's A/B choice |
| 15 Nov | #75 / #102 status | SES handoff status, #132 local check and a release-image lock finding. | [#102 comment](https://github.com/bufubro-1/HireTrack/issues/102#issuecomment-6892199152), [#75 comment](https://github.com/bufubro-1/HireTrack/issues/75#issuecomment-6892566607) | Open |
| 15 Nov | Reviews | Approved #129, #130 and #132. | [#129](https://github.com/bufubro-1/HireTrack/pull/129#pullrequestreview-5910045218), [#130](https://github.com/bufubro-1/HireTrack/pull/130#pullrequestreview-5910045133), [#132](https://github.com/bufubro-1/HireTrack/pull/132#pullrequestreview-5910033699) | #129 and #130 merged; #132 open and approved |
| 15 Nov | #85 takeover | Takeover note; `S3ResumeStore` composed in `create_app` (`53d9089`); failure-path tests (`116523e`). | [#85 note](https://github.com/bufubro-1/HireTrack/issues/85#issuecomment-6892895246), [#137](https://github.com/bufubro-1/HireTrack/pull/137) | Open; CI passed; review requested from `@bufubro-1` |
| 15 Nov | #86 takeover | Takeover note, `job_id` correction, OpenAPI-only contract proposal. No implementation yet. | [#86 correction](https://github.com/bufubro-1/HireTrack/issues/86#issuecomment-6893165820), draft [#138](https://github.com/bufubro-1/HireTrack/pull/138) | Waiting on Barkın's confirmation |

## Test and review evidence

Only the 15 November rows for #137 and #138 were run in the session that wrote this
report. Results for the earlier PRs are recorded in the linked PR comments and CI runs
and were not re-run here.

| Date | Command or check | Actual result | Limit / open risk |
|---|---|---|---|
| 15 Nov | #137: `unshare -rn … python -m pytest tests -q --ignore=tests/e2e` in `backend/` (Python 3.12, hashed lock) | PASS: 758 passed, 5 skipped (opt-in MongoDB tests without URI) | Stub S3 client only |
| 15 Nov | #137: `HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:<port> python -m pytest tests/test_s3_runtime_wiring.py tests/test_local_mongodb_integration.py tests/test_local_resume_mongodb_integration.py` against a local Docker `mongo:7.0` (v7.0.48) | PASS: 19 passed, 0 skipped | Local MongoDB, not Atlas; no live S3 |
| 15 Nov | #137: `ruff check --select E9,F63,F7,F82 app tests`; `behave tests/bdd/features --tags @automated` | PASS; 21 scenarios passed | - |
| 15 Nov | #137 CI on `116523e` | PASS: backend and frontend jobs | CI has no MongoDB service, so the opt-in MongoDB test is skipped there |
| 15 Nov | #138: OpenAPI parsed with PyYAML; backend pytest suite | PASS: 744 passed, 4 skipped | No OpenAPI linter in the project; the contract is not implemented yet |

## Carried-over work, blockers and decisions

| Topic | Owner | Next step / target date | Source or evidence |
|---|---|---|---|
| #81 bucket/IAM: option A or B | Efe (decision), Emirhan (apply) | Choose the option, then open a PR before any AWS change | [#81 proposal](https://github.com/bufubro-1/HireTrack/issues/81#issuecomment-6892573664) |
| #134 re-review and #136 review | Efe | Re-review #134; review #136 | #134, #136 |
| #137 review and merge; send the verified reference to Kaan | Efe (review), Emirhan | After merge, post the exact SHA in #85 | #137 |
| Worker exact-version S3 composition | Emirhan | Propose separately from #85 | [#85 note](https://github.com/bufubro-1/HireTrack/issues/85#issuecomment-6892895246) |
| #86 contract | Barkın, Emirhan | Barkın confirms #138; then a test-first implementation in the same PR; #63 drops its backend part | #138, #86 |
| #82 real-MongoDB evidence | Emirhan | Post the 15 November local MongoDB result on #82/#69 | #82 review, this report |
| Release image installs `requirements.txt`, not the lock | Emirhan | Scoped PR for the lock-based EC2 Dockerfile | [#75 comment](https://github.com/bufubro-1/HireTrack/issues/75#issuecomment-6892566607) |
| Live S3/SES, Atlas roles, EC2 clock source | Emirhan | UNVERIFIED; needs an AWS session on this computer and authorized checks | - |

## End-of-week PR and main merge

**PR:** #133 and #135 merged; #134, #136, #137 and #138 (draft) open; this report's PR is open.<br/>
**Human review and checks:** recorded per PR above. A merge or green CI is not acceptance.<br/>
**Commit merged to main:** `796038b` (#133) and `bd50528` (#135). This report itself is not merged yet.

## Update — 15 November 2026 (afternoon)

Added on 16 November on `docs/75-emirhan-week6-update` (from `main` `c6446ab`). The
sections above are kept unchanged as the morning record; where a status above has
changed, the state at the end of 15 November is given here. Follow-up from 16 November
onward is recorded in the [Week 7 report](WEEK_07_REPORT.md).

### Merged into `main` on 15 November

| PR | Task | Merge commit |
|---|---|---|
| [#136](https://github.com/bufubro-1/HireTrack/pull/136) | #81 real-SDK presign test isolation | `ec00fba` |
| [#137](https://github.com/bufubro-1/HireTrack/pull/137) | #85 `S3ResumeStore` composed in the API runtime | `bb9dd88` |
| [#139](https://github.com/bufubro-1/HireTrack/pull/139) | This report (first version) | `d048dc7` |
| [#134](https://github.com/bufubro-1/HireTrack/pull/134) | #102 SES runtime-client construction | `8588c85` |
| [#140](https://github.com/bufubro-1/HireTrack/pull/140) | #102/#81 client-construction network claim qualified | `a6cba4a` |
| [#132](https://github.com/bufubro-1/HireTrack/pull/132) | #84 one-time administrator bootstrap (reviewed by me) | `c5cb9ea` |
| [#143](https://github.com/bufubro-1/HireTrack/pull/143) | #85 isolated AWS SDK fixture shared through `backend/tests/conftest.py` | `ebbe695` |

A merge is not acceptance; live S3/SES acceptance remains open (see blockers).

### Progress

| Date | Task | Output | PR / Project / decision link | Status |
|---|---|---|---|---|
| 15 Nov | #86 implementation | Scoped cursor pagination and `job_id`/`state` filters in `backend/app/applications.py` at `5493a5f`; contract confirmed by Barkın. | [#138 evidence](https://github.com/bufubro-1/HireTrack/pull/138#issuecomment-6893745971), [Barkın on #138](https://github.com/bufubro-1/HireTrack/pull/138#issuecomment-6893629908), [Barkın on #86](https://github.com/bufubro-1/HireTrack/issues/86#issuecomment-6893621076) | Efe's earlier approval covered only the contract head `8295f3e` |
| 15 Nov | #81 storage configuration | CloudFormation stack: private versioned bucket, create-only bucket policy, CORS and `RuntimeResumeAccessPolicy`; no role or instance profile (owned by the #75/#101 host stack). Review response at `dce93c8`. | [#141](https://github.com/bufubro-1/HireTrack/pull/141), [review response](https://github.com/bufubro-1/HireTrack/pull/141#issuecomment-6893886114) | Draft; approved by Efe at `dce93c8` for the configuration scope only. Nothing deployed |
| 15 Nov | #85 handoff | Evidence and exact-version handoff to Kaan; Kaan acknowledged the reference. | [#85 handoff](https://github.com/bufubro-1/HireTrack/issues/85#issuecomment-6893921614), [Kaan's acknowledgement](https://github.com/bufubro-1/HireTrack/issues/85#issuecomment-6894362221) | Done for the handoff; live acceptance open |
| 15 Nov | Worker S3 composition proposal | Issue for a worker entrypoint that builds the S3 store (none exists yet). Kaan and Efe added conditions. | [#142](https://github.com/bufubro-1/HireTrack/issues/142), [Efe's conditions](https://github.com/bufubro-1/HireTrack/issues/142#issuecomment-6894445718) | Proposal; not implemented |
| 15 Nov | #82 real-MongoDB evidence | Local Docker MongoDB results on three revisions. | [#82 evidence](https://github.com/bufubro-1/HireTrack/pull/82#issuecomment-6894131940) | Posted |

### Test and review evidence

These checks were run by me in the 15 November sessions and are recorded in the
linked comments.

| Date | Command or check | Actual result | Limit / open risk |
|---|---|---|---|
| 15 Nov | #138 at `5493a5f`: offline backend `pytest -q` (Python 3.12, hashed lock) | PASS: 776 passed, 5 skipped (opt-in MongoDB tests without URI) | CI's explicit file list does not run `tests/requirements/test_uc06_application_list_pagination.py` |
| 15 Nov | #138 at `5493a5f`: list, resume and general MongoDB integration tests against local Docker `mongo:7.0` (v7.0.48) | PASS: 5 passed | Local MongoDB, not Atlas |
| 15 Nov | #141 at `dce93c8`: `cfn-lint 1.60.1 --regions eu-north-1` | PASS: no findings | CI does not run cfn-lint |
| 15 Nov | #141 at `dce93c8`: `cfn-guard 3.2.1` with `infra/aws/resume-storage.guard`; 12 mutated templates | PASS: 6/6 rules; each of the 12 mutants fails its intended rule | CI does not run cfn-guard |
| 15 Nov | #141: `aws cloudformation validate-template`; `aws accessanalyzer validate-policy` (read-only) | Valid (`CAPABILITY_IAM`); only the expected `WILDCARD_WITHOUT_LIKE_OPERATOR` warning | No resources created |
| 15 Nov | #82: full backend suite with local Docker `mongo:7.0` on `2b34b0e`, `aa7d689`, `c5cb9ea` | PASS: 307 passed / 1 skipped; 474 passed / 1 skipped; 828 passed / 1 skipped | The skip is the browser e2e test; not Atlas |

### Updated blockers and decisions

These rows replace the matching rows in "Carried-over work, blockers and decisions" above.

| Topic | Owner | Next step / target date | Source or evidence |
|---|---|---|---|
| #81 option A or B | Efe | Resolved: option A selected | [PM decision](https://github.com/bufubro-1/HireTrack/issues/81#issuecomment-6893314395) |
| #134 re-review, #136 and #137 review | Efe | Resolved: all three merged | Merge table above |
| #138 re-review | Efe, Barkın | Efe reviews the implementation head `5493a5f`; Barkın's final review; #63/#111 reconciliation | #138 |
| CI coverage for the #86 tests | Emirhan (proposal), Efe (approval) | Propose adding the pagination and guard test files to `ci.yml` in a separate change | #138 |
| #141 deployment | Barkın + Emirhan (origin), Efe + Emirhan (AWS authorization) | Exact HTTPS frontend origin (#101); review of the policy attachment to the host-owned role; IAM/SCP check (`iam:CreatePolicy` UNVERIFIED); then a reviewed change set | [#141](https://github.com/bufubro-1/HireTrack/pull/141), [#101](https://github.com/bufubro-1/HireTrack/issues/101) |
| Worker S3 composition (#142) | Emirhan, Kaan, Efe | Implement test-first only after Efe agrees with the proposal and its conditions | [#142](https://github.com/bufubro-1/HireTrack/issues/142) |
| #82 real-MongoDB evidence | Emirhan | Resolved: posted | [#82 evidence](https://github.com/bufubro-1/HireTrack/pull/82#issuecomment-6894131940) |
| Live S3/SES acceptance | Emirhan, Umut | UNVERIFIED: no bucket exists and nothing is deployed | #81, #85, #102 |

No other member's work is recorded here as completed on their behalf.
