# Kaan - Week 6 report

**Owner:** Kaan Efe Taş, AI Pipeline<br/>
**Period:** 9-15 November 2026<br/>
**First plan date:** 11 November 2026 (created on the third day of the week)<br/>
**Last update:** 14 November 2026 (dated additions only; earlier entries are kept as written)<br/>
**Working branch:** `feature/ai-assessment-pipeline` (code), created from `origin/main` `eab765c`<br/>
**Working branches after 12 November (all from `main`):** `feature/98-ai-worker-integration` (#110), `docs/98-fencing-decision-record` (#112), `feature/98-pipeline-persistence-shape` (#114), `feature/98-worker-pipeline-publication` (#124), `feature/99-provider-adapter-skeleton` (#125), `docs/70-kaan-week6-report-update` (this update)

**Start-of-week branch state.** The team uses GitHub Flow, so no personal-branch
sync was done. On 11 November the local `main` was fast-forwarded from `005f2bc`
(170 commits behind) to `origin/main` `eab765c`, and the task branches were
created from it. The earlier branch `feature/27-ai-job-record` is fully contained
in `main` (PR #50) and was left untouched. A case-collision between
`.github/PULL_REQUEST_TEMPLATE.md` and `.github/pull_request_template.md` (both
tracked) makes one of them show as modified on case-insensitive file systems;
it was reported to Efe and no change to it was committed.

Sources: [personnel plan](../../PERSONEL_PLAN.md), week 5 report ([PR #65](https://github.com/bufubro-1/HireTrack/pull/65), `WEEK_05_REPORT.md`, not yet in `main`),
[decision record](WEEK_02_DECISIONS.md), [decision queue](../../decisions.md),
[AWS transition record](../../architecture/AWS_TRANSITION.md).

## Plan

| Task / requirement | Planned work and expected output | Acceptance criterion | Dependency / shared decision | Planned check |
|---|---|---|---|---|
| Structured assessment (FR-06, FR-07, FR-08) | One pipeline function that runs extraction, masking, profile extraction and the criterion-by-criterion assessment with the code-computed `score_v1` rating, using the existing retry policy. | Output matches the OpenAPI `Assessment` shape; failures become stage attempts with anomaly codes. | W2-D06, W2-D07, W2-D09, W2-D10 | Pytest with synthetic PDFs and the mock provider |
| Anomaly record (FR-18, NFR-06) | Each stage records an attempt and a result-only audit event with the anomaly code. | No resume text, prompt or provider response in results or audit events. | W2-D04d/e, W2-D05 | Pytest |
| Embedding (W2-D04c) | Optional embedding stage that never fails the assessment (`EMBEDDING_FAILED`). | Failure leaves `processing_status` unchanged. | Real embedding model and Atlas Vector Search index not chosen | Pytest with a fake embedder |
| AWS-02: extraction from the same verified object, interruption and repeat safety | Align the stage pipeline with Efe's lease-based worker (`resume_processing.py`). | Design agreed with Efe; interruption visible and recoverable. | AWS-SHARED-04/06, Efe's branch not yet in `main` | Design note, then tests |
| Shared decisions | Respond to PR #55 (AWS-SHARED-06 as follow-up owner; -04 and -05 AI-side input). | Response posted on the PR. | PR #55 | PR comment |
| Software design report (due 15 Nov) | Check the AI sections of the report for accuracy. | AI sections consistent with the decision record and code. | Efe's report is on `docs/sdd-01-ta-review` | Read-through |

This section shows the plan only; it is not evidence of completion.

## Progress and completed work

| Date | Task | Output | PR / Project / decision link | Status |
|---|---|---|---|---|
| 11 Nov | Week 5 report | Retrospective report written and submitted. | [PR #65](https://github.com/bufubro-1/HireTrack/pull/65) | Open, review pending |
| 11 Nov | Assessment pipeline | `backend/app/ai/pipeline.py` with `run_assessment_pipeline`; `run_stage` accepts a `classify` callable; 14 tests in `backend/tests/ai/test_pipeline.py`. Mock provider only. | [PR #66](https://github.com/bufubro-1/HireTrack/pull/66) | Open, review pending |
| 11 Nov | Contract finding | Two patterns in `api/openapi.yaml` are double-escaped in single-quoted YAML and accept no valid value (`CriterionResult.evidence_refs`, `ResumeUploadInitiation.filename`). Marked with `xfail(strict=True)` in PR #66; mentioned in the PR #55 response. | PR #66, PR #55 | Reported; not fixed (Efe's file) |
| 11 Nov | PR #55 response | Response posted for AWS-SHARED-06 (durable job state with recoverable execution; numeric limits only after measurement), AWS-SHARED-04 (verified object version, limits, 422 vs `uncertain`) and AWS-SHARED-05 (AI data inventory, deletion together, no retention numbers proposed). | [PR #55](https://github.com/bufubro-1/HireTrack/pull/55) | Posted (per Kaan); GitHub record not checked from this environment |
| 11 Nov | Software design report, AI/PDF sections | Reviewed against `main` (design report at `docs/sdd-01-ta-review`, `4dd4c59`): sections 3.3, 4.2, UC-03, the class diagram and the AI rows of sections 5-7. Section 4.2 and the diagram match the code. Four points raised: Gemini model IDs shown as selected, reanalysis versioning shown as accepted, the claim that stage-retry rules are preserved is not yet true for the worker path, and the AI module list predates PR #66. Findings sent to Efe by message (per Kaan); no comment was left on the design report PR, by choice. | [decision record §4](WEEK_02_DECISIONS.md) | Reviewed; the rest of the report (AWS, workflow, notification) was not read |
| 11 Nov | Decisions W6-D01 and W6-D02 | Model IDs `gemini-3.6-flash` and `gemini-embedding-001` accepted as target IDs only, conditional on quota, current embedding ID and Turkish/English adequacy; reanalysis creates a new run and assessment version (G-07). | [decision record §4](WEEK_02_DECISIONS.md) | Recorded and pushed in `9dda563` |
| 11 Nov | Worker and pipeline reconciliation | Written proposal: keep Efe's lease, run the whole pipeline inside one claim, write one fenced `ai_assessments` document; interim `max_attempts=3` and `lease_seconds=600`. | [proposal](WORKER_PIPELINE_PROPOSAL.md) | Proposal only; not sent to Efe yet, not approved by any owner |
| 12 Nov | Review findings on PR #66 (code) | The PM's CHANGES_REQUESTED review found two defects: returned criteria were not reconciled with the requested set (omitted, duplicated, invented or retyped criteria were accepted), and evidence references were not checked against the profile bounds. Fixed in `5b53052`: `reconcile_criteria` raises `SCHEMA_MISMATCH` (existing bounded retry), and a requisition with no criteria now yields `uncertain` + `LOW_CONFIDENCE` without calling the provider. 14 negative tests added; 13 of them fail against the earlier pipeline. | [PR #66](https://github.com/bufubro-1/HireTrack/pull/66), [DEL-03-01 #97](https://github.com/bufubro-1/HireTrack/issues/97) | Fixed and pushed; the PM's re-review is pending |
| 12 Nov | CI failure on PR #66 after the fix | The Backend job failed on the merge ref because Efe's OpenAPI pattern fix is now in `main`, so the `xfail(strict=True)` test passed unexpectedly. `43fa9bf` removes the marker and the `evidence_refs` filter in the schema test. | PR #66 | Fixed; CI green after `43fa9bf` (per Kaan, from the PR page) |
| 12 Nov | Review finding on PR #67 (this report's PR) | The PM objected that two week-two entries in `WEEK_02_DECISIONS.md` section 2 had been rewritten. They are restored to their original wording and a dated note in section 4 records that W6-D01 and W6-D02 supersede them. The diff against `main` is now an append only. | [PR #67](https://github.com/bufubro-1/HireTrack/pull/67), `e757278` | Fixed and pushed; re-review pending |
| 12 Nov | Delivery issues assigned to Kaan | DEL-03 (#70) and its tasks DEL-03-01 (#97, 13 Nov), DEL-03-02 (#98, 15 Nov), DEL-03-03 (#99, 16 Nov), DEL-03-04 (#100, 18 Nov). Only #97 has implementation work in progress; #98 to #100 are not started. | [#70](https://github.com/bufubro-1/HireTrack/issues/70) | Planned; no acceptance established |
| 12 Nov | Merges and issue #97 | PRs #66 and #67 were approved and merged into `main` on 12 Nov (`37fb34f`, `b6db386`). Issue #97 (DEL-03-01) shows CLOSED as completed on 12 Nov 14:14 UTC (read with `gh` on 13 Nov); Kaan reports that the PM approved and ticked its acceptance boxes. | [#97](https://github.com/bufubro-1/HireTrack/issues/97), [PR #66](https://github.com/bufubro-1/HireTrack/pull/66), [PR #67](https://github.com/bufubro-1/HireTrack/pull/67) | Merged; #97 closed by the PM side, not by this author |
| 13 Nov | Format-boundary regression for evidence references | Parametrized tests pin the evidence-reference format boundary in the pipeline (5 valid and 16 malformed forms, schema and pipeline level), complementing the OpenAPI-side regression in PR #83. | [PR #108](https://github.com/bufubro-1/HireTrack/pull/108), merged 13 Nov (`9ab85c4`) | Merged; human approval recorded by the PM |
| 13 Nov | Bounded lease renewal | `renew_lease` in `backend/app/resume_processing.py`: extension never passes `started_at + max_lease_seconds`, an expired or lost lease is never revived. Two reviewer-found races were fixed and covered (an older renewal could shorten a newer grant; a renewal landing between the stale scan and its cleanup write was invalidated); cleanup now revalidates expiry. | [PR #110](https://github.com/bufubro-1/HireTrack/pull/110), merged 13 Nov (`c9959cf`) | Merged; helper only, not wired to a worker until PR #124 |
| 13 Nov | Decision record DEL-03-02-D01 | Fencing the assessment publication: option C (each attempt stores its own document; only the fenced application update publishes its ID through `resume.assessment_id`) recorded with seven conditions and owners, plus the workflow assertion requested by Oğuzhan. The PM-requested assessment on #98 recommended C as the direction; conditions 3 (legacy fallback), 4 (expiry boundary) and 5 (index and privileges) are **open**. | [PR #112](https://github.com/bufubro-1/HireTrack/pull/112), merged 13 Nov (`03cf073`); [`decisions.md`](../../decisions.md) | Recorded; owner answers not recorded as of 14 Nov |
| 13 Nov | Per-attempt assessment document | `PipelineResult.to_persistence()`: immutable, minimized `ai_assessments` document that the existing reader (`StoredAssessment`, `assessment_view`) validates; refuses unfinished results, malformed IDs and versions. | [PR #114](https://github.com/bufubro-1/HireTrack/pull/114), merged 13 Nov (`361bb11`) | Merged; nothing calls it until PR #124 |
| 13 Nov | Worker runs the pipeline and publishes by pointer | `backend/app/assessment_worker.py`: one claim for the whole pipeline on the verified object version, lease renewal before every stage (new `heartbeat` hook and `LeaseLost` in the pipeline), one stored document per attempt, publication only through the fenced update (lease, logical run, `processing` status, strict expiry). Claim and verified-object read were extracted from `process_one_resume` without changing its behavior. | [PR #124](https://github.com/bufubro-1/HireTrack/pull/124); progress comment on [#98](https://github.com/bufubro-1/HireTrack/issues/98) | Open; **must not be enabled**: the reader still returns the newest document and ignores the pointer |
| 13 Nov | Gemini adapter skeleton | `backend/app/ai/gemini.py` and `gemini_prompts.py`: transport-based adapter behind `AiProvider` (`allows_real_data` is False), versioned prompts, failure mapping, strict validation of answers. No network code, no concrete transport, no real call; no unverified model ID is hard-coded. The reference pages confirmed the paths and response fields but not the host, the API-key header or the 429 body. | [PR #125](https://github.com/bufubro-1/HireTrack/pull/125); progress comment on [#99](https://github.com/bufubro-1/HireTrack/issues/99) | Open; DEL-03-03 acceptance not met |
| 14 Nov | PM change requests on PR #124 and PR #125, addressed | #124 (reviewed at `fa9a9d1`): the publication expiry check used the time captured before the document insert, so a slow insert could publish after expiry; it is now judged at publication time, after the insert (`3171959`). #125 (reviewed at `eeeb6c9`): non-finite profile numbers (`1e400`, `Infinity`) were accepted, and the embedding model version was lost at the pipeline boundary; the shared schema now rejects them and the version is kept in the result, the persisted document and the embedding audit event (`740e8a9`). Replies were posted on both PRs (per the review records, 14 Nov 12:02 and 12:04 UTC). | [PR #124](https://github.com/bufubro-1/HireTrack/pull/124), [PR #125](https://github.com/bufubro-1/HireTrack/pull/125) | Fixed and pushed; re-review pending, both still show CHANGES_REQUESTED |
| 14 Nov | This report | Updated with dated entries for 12 to 14 Nov. | this PR | Open |

## Tests and review evidence

| Date | Command or check | Actual result | Limit / open risk |
|---|---|---|---|
| 11 Nov | `ruff check --select E9,F63,F7,F82 app tests` (Python 3.12) | Pass | CI result of PR #66 not checked |
| 11 Nov | `pytest tests/test_health.py tests/test_schema_validation.py tests/test_fixtures.py tests/test_recruitment_read.py -q` | 75 passed | Local run |
| 11 Nov | `pytest tests/requirements/test_uc01_requisitions.py tests/requirements/test_nfr02_input_validation.py tests/requirements/test_nfr03_authentication.py tests/requirements/test_uc07_administration.py -q` | 4 passed | Local run |
| 11 Nov | `pytest tests/ai -q` | 124 passed, 1 xfailed | The xfail is the known OpenAPI pattern defect |
| 11 Nov | `behave tests/bdd/features --tags @automated --format progress --no-snippets` | 6 scenarios passed, 36 skipped | Skipped scenarios belong to endpoints not yet implemented |
| 12 Nov | `python -m pytest tests -q` (Python 3.12) on `git merge-tree` of `origin/feature/ai-assessment-pipeline` (`43fa9bf`) and `origin/main` (`e65a9b1`), extracted to a scratch directory | **312 passed, 2 skipped, 0 failed** | Local run; the cause of the 2 skips was not inspected; no Atlas, hosted model or running API |
| 12 Nov | Same merged tree: `ruff check --select E9,F63,F7,F82 app tests`; base files; four requirement files; `tests/ai`; `behave --tags @automated` | ruff pass; 75 passed; 4 passed; **139 passed**; 14 scenarios passed, 31 skipped | The `origin/main` ref is the locally cached one fetched on 12 Nov |
| 12 Nov | PR #110 at `a68ddfe`: `pytest tests/requirements/test_del0302_lease_renewal.py tests/requirements/test_nfr06_processing_resilience.py -q`; `pytest tests -q`; the reviewer's two interleaving probes (unchanged) | 16 passed; **322 passed, 2 skipped**; probes: 2 failed on the earlier head, 2 passed on `a68ddfe` | `mongomock` interleavings, not real MongoDB concurrency |
| 13 Nov | `pytest tests -q` on a snapshot of `origin/main` (`a6dc0c6`) extracted to a scratch directory; `ruff check --select E9,F63,F7,F82 app tests` | **519 passed, 5 skipped**; ruff pass | Local run; baseline before PRs #124 and #125 |
| 13 Nov | PR #114 at `d0a6209`: `pytest tests/ai/test_persistence.py -q`; `pytest tests -q`; 3 mutation checks | 21 passed; **333 passed, 2 skipped**; each mutation failed at least one test | Local, `mongomock` |
| 13 Nov | PR #124 at `fa9a9d1`: new worker and heartbeat tests; `pytest tests -q`; `behave --tags @automated`; mutation checks on the fence conditions | 20 + 5 passed; **544 passed, 5 skipped**; 21 scenarios passed, 26 skipped; the lease-ID and run-ID fences were first not caught and two tests were added | Local, `mongomock`, mock provider; `ci.yml` does not list the two new worker and renewal test files |
| 13 Nov | PR #125 at `2a3931b`: `pytest tests/ai/test_gemini_provider.py -q`; `pytest tests -q`; 9 mutation checks | 65 passed; **584 passed, 5 skipped**; each mutation failed at least one test | Fake transport only; no network, no real call |
| 14 Nov | PR #124 at `3171959`: `pytest tests/requirements/test_del0302_assessment_worker.py -q`; `pytest tests -q`; `behave`; 3 mutation checks on the write-time clock | 23 passed; **547 passed, 5 skipped**; 21 scenarios passed; mutations failed 2, 1 and 3 tests | Local, `mongomock`; CI for this head reported SUCCESS on both jobs (read with `gh`) |
| 14 Nov | PR #125 at `740e8a9`: `pytest tests/ai -q`; `pytest tests -q`; `behave`; 5 mutation checks | 354 passed; **619 passed, 5 skipped**; 21 scenarios passed; mutations failed 1 to 8 tests | Local, fake transport; CI for this head reported SUCCESS on both jobs (read with `gh`) |
| 14 Nov | PRs #124 head `3171959` and #125 head `740e8a9` combined with `git merge-tree` in a scratch directory, then `pytest tests -q`, `ruff`, `behave` | **no merge conflict**; **647 passed, 5 skipped**; ruff pass; 21 scenarios passed | Local; shows only that the two branches combine cleanly |

**Corrections (12 Nov), without rewriting the 11 Nov records above:**
- The 11 Nov `tests/ai` result (124 passed, 1 xfailed) and the `xfail` description of the OpenAPI pattern defect are superseded: Efe fixed the patterns in `main`, and the marker was removed in `43fa9bf`.
- "Efe's worker was read, not run" and "Efe's branch must reach `main` first" are outdated: the worker is in `main` (PR #57, `e65a9b1`). It has still not been run by this author, and the worker proposal is not updated yet.

**Corrections (14 Nov), without rewriting earlier records:**
- "Efe's answer to the worker and pipeline proposal" and the proposal's "one fenced write" design are superseded by `DEL-03-02-D01` (PR #112): the direction is the pointer design (option C), conditions 3 to 5 stay open. `WORKER_PIPELINE_PROPOSAL.md` still says the worker is not in `main` and was not run; it was not updated and is historical.
- "Wire the stage pipeline to the worker ... Efe's branch must reach `main` first": the worker is in `main` (PR #57); the wiring is in PR #124 (open, not enabled).
- "Gemini adapter ... Week 7": a skeleton is in PR #125 (open); live verification is not done.
- The two skipped tests in the full run were inspected by the PM's review of PR #108: they need an opt-in browser flag and a local MongoDB URI. In that review's own run with an isolated local MongoDB 7.0.45 and the browser flag, 352 tests passed with 0 skipped (reported in the PR review, not run by this author).
- Setup: the GitHub CLI was installed with Homebrew and authenticated as `kaant7` on 13 Nov; it is used read-only for PR and issue status. No repository file changed.

Setup note: project dependencies were installed into the local, git-ignored
`backend/.venv` from `requirements.lock` with `--require-hashes`; no repository
file changed.

**Not verified.** No hosted model, Atlas, S3 or running API was used; every input
is synthetic. Efe's worker was read, not run. Thresholds and weights are not
calibrated against real resumes. Only the AI sections of the software design report were read (the AWS, workflow and notification parts were not).

**Not verified (14 Nov addition).** The worker was run only against `mongomock` with the mock provider: no real MongoDB concurrency, no Atlas index or privileges (#75), no S3, no hosted model. The Gemini adapter ran only against a scripted fake transport; model access, quota, Turkish and English adequacy, the API-key header, the host and the 429 body are unverified, and the two target model IDs stay targets (W6-D01). The reader ignores the pointer, so no end-to-end assessment through the worker is shown. CI green on #124 and #125 does not exercise the worker and renewal test files, because `ci.yml` does not list them. Human acceptance of DEL-03-02 and DEL-03-03 is not claimed.

## Carried-over work, blockers and decisions

| Topic | Owner | Next step / target date | Source or evidence |
|---|---|---|---|
| Relation between Efe's lease-based worker and `processing.py`/`runner.py` (two retry/status implementations) | Kaan + Efe | Written proposal by 13 Nov (stated in the PR #55 response) | [PR #55](https://github.com/bufubro-1/HireTrack/pull/55) |
| Wire the stage pipeline to the worker | Kaan + Efe | After the proposal; Efe's branch must reach `main` first | Efe's [W5 handoff](https://github.com/bufubro-1/HireTrack/blob/feature/w6-live-applications-assessment/docs/reports/efe/W5_REVIEW_HANDOFF.md) |
| Gemini adapter, model name, rate-limit check, language detection | Kaan | Week 7 | W2-D08 |
| Real embedding model and Atlas Vector Search index | Kaan + Efe | Week 7 | W2-D04c, G-12 |
| Numeric timeout/retry limits for the worker | Kaan + Efe + Emirhan | After measurement with a real adapter | AWS-SHARED-06 |
| Fix the two double-escaped OpenAPI patterns | Efe | Efe | PR #66 |
| Efe's answer to the worker and pipeline proposal (accept, change or reject) | Efe | Before the 13 Nov commitment lapses; record in `decisions.md` (AWS-SHARED-06) | [proposal](WORKER_PIPELINE_PROPOSAL.md) |
| Design report wording on model IDs and stage-retry rules (findings sent to Efe) | Efe | Before 15 Nov | [decision record §4](WEEK_02_DECISIONS.md) |
| Weekly team plans for weeks 5 and 6 are not in `main` | Efe (PM) | Efe to publish | [decision queue](../../decisions.md) |
| Re-review of PR #124 and PR #125 after the 14 Nov fixes | PM (reviewer), Kaan | Pending | [PR #124](https://github.com/bufubro-1/HireTrack/pull/124), [PR #125](https://github.com/bufubro-1/HireTrack/pull/125) |
| Reader honors `resume.assessment_id` and shows no uncommitted newest document (`DEL-03-02-D01` conditions 2 and 3), plus negative read cases | Efe | Before the worker can be enabled; no date recorded | [decisions.md](../../decisions.md), [#98](https://github.com/bufubro-1/HireTrack/issues/98) |
| `DEL-03-02-D01` conditions 3, 4, 5: legacy fallback, strict expiry boundary, index and runtime privileges; reviewed lease, maximum-runtime and attempt bounds | Efe, Emirhan, Kaan | The PM asked for a decision by 14 Nov; no answer is recorded as of 14 Nov | [#98](https://github.com/bufubro-1/HireTrack/issues/98), [#75](https://github.com/bufubro-1/HireTrack/issues/75) |
| CI coverage of `test_del0302_lease_renewal.py` and `test_del0302_assessment_worker.py` | CI owner (Emirhan) | Not requested by a change in this report | `.github/workflows/ci.yml` |
| Orphan documents, deletion and late inserts | Efe, Emirhan, Kaan, Umut | Separate work under AWS-SHARED-05; no retention value approved | [decisions.md](../../decisions.md) |
| #99 live verification: free-tier key for synthetic data only (not committed or shared), explicit authorization for a live call, and a decision on the transport dependency (`httpx` is installed in both images but listed under development dependencies in `requirements.txt`) | Kaan, Emirhan, Efe | Target 16 Nov (#99); not started | [#99](https://github.com/bufubro-1/HireTrack/issues/99) |
| #100 semantic matching, Atlas vector index and assessment version history | Kaan with Emirhan and Efe | Target 18 Nov; depends on #98 and on #75 | [#100](https://github.com/bufubro-1/HireTrack/issues/100) |

## Weekend PR and merge

**PR:** [#66](https://github.com/bufubro-1/HireTrack/pull/66) (code), `feature/ai-assessment-pipeline` to `main`; [#65](https://github.com/bufubro-1/HireTrack/pull/65) (week 5 report)<br/>
**Reviewers:** Efe and Umut intended for #66, Efe for #65; assignment to be confirmed on each PR<br/>
**Independent review and checks:** on 11 Nov the PM requested changes on #66 and #67 (both addressed on 12 Nov, see above); no approval recorded yet. Fresh local checks for `43fa9bf` are in the test table; CI for `43fa9bf` was reported green by Kaan.<br/>
**Commit merged into `main`:** none yet (as written on 12 Nov; see the update below)

**Update (14 Nov).**
- PRs #65, #66 and #67 are merged into `main` (11 Nov `36362e2`; 12 Nov `37fb34f`, `b6db386`). PRs #108, #110, #112 and #114 were approved and merged on 13 Nov (`9ab85c4`, `c9959cf`, `03cf073`, `361bb11`).
- Open: [PR #124](https://github.com/bufubro-1/HireTrack/pull/124) (worker, head `3171959`) and [PR #125](https://github.com/bufubro-1/HireTrack/pull/125) (adapter skeleton, head `740e8a9`). The PM is the requested reviewer on both and requested changes on 14 Nov at the earlier heads; the fixes are pushed and CI is green on both jobs for the new heads, re-review pending.
- A merge or green CI is not acceptance. #98 (DEL-03-02), #99 (DEL-03-03), #100 (DEL-03-04) and #70 (DEL-03) stay open.

Shared decisions are tracked in [decisions.md](../../decisions.md). This report
does not record another member's work as completed.
