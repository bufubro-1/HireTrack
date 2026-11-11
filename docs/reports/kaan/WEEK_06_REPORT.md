# Kaan - Week 6 report

**Owner:** Kaan Efe Taş, AI Pipeline<br/>
**Period:** 9-15 November 2026<br/>
**First plan date:** 11 November 2026 (created on the third day of the week)<br/>
**Last update:** 11 November 2026<br/>
**Working branch:** `feature/ai-assessment-pipeline` (code), created from `origin/main` `eab765c`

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

## Tests and review evidence

| Date | Command or check | Actual result | Limit / open risk |
|---|---|---|---|
| 11 Nov | `ruff check --select E9,F63,F7,F82 app tests` (Python 3.12) | Pass | CI result of PR #66 not checked |
| 11 Nov | `pytest tests/test_health.py tests/test_schema_validation.py tests/test_fixtures.py tests/test_recruitment_read.py -q` | 75 passed | Local run |
| 11 Nov | `pytest tests/requirements/test_uc01_requisitions.py tests/requirements/test_nfr02_input_validation.py tests/requirements/test_nfr03_authentication.py tests/requirements/test_uc07_administration.py -q` | 4 passed | Local run |
| 11 Nov | `pytest tests/ai -q` | 124 passed, 1 xfailed | The xfail is the known OpenAPI pattern defect |
| 11 Nov | `behave tests/bdd/features --tags @automated --format progress --no-snippets` | 6 scenarios passed, 36 skipped | Skipped scenarios belong to endpoints not yet implemented |

Setup note: project dependencies were installed into the local, git-ignored
`backend/.venv` from `requirements.lock` with `--require-hashes`; no repository
file changed.

**Not verified.** No hosted model, Atlas, S3 or running API was used; every input
is synthetic. Efe's worker was read, not run. Thresholds and weights are not
calibrated against real resumes. Only the AI sections of the software design report were read (the AWS, workflow and notification parts were not).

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

## Weekend PR and merge

**PR:** [#66](https://github.com/bufubro-1/HireTrack/pull/66) (code), `feature/ai-assessment-pipeline` to `main`; [#65](https://github.com/bufubro-1/HireTrack/pull/65) (week 5 report)<br/>
**Reviewers:** Efe and Umut intended for #66, Efe for #65; assignment to be confirmed on each PR<br/>
**Independent review and checks:** none recorded yet<br/>
**Commit merged into `main`:** none yet

Shared decisions are tracked in [decisions.md](../../decisions.md). This report
does not record another member's work as completed.
