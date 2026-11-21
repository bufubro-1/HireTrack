# Kaan — Week 4 Work Report

**Owner:** Kaan Efe Taş, AI Pipeline<br/>
**Period:** 26 October–1 November 2026<br/>
**Initial plan date:** 1 November 2026 (report created on the last day of the week when starting work)<br/>
**Last updated:** 1 November 2026<br/>
**Working branch:** `feature/27-ai-job-record` (GitHub Flow; no work done on personal `kaan_feat` branch)

**Start-of-week branch state:** `feature/27-ai-job-record` was branched from
`origin/main` at `57c334d` (`git fetch` was run in this session; followed the
team's 1 November rule to "open a new feature branch from main"). There were no
commits on `kaan_feat` not already in `main`, and it was not deleted. Commit
`1668065` from Efe's `fix/27-ai-audit-boundary` branch was cherry-picked
preserving Efe's authorship (local `006a983`).

Sources: [Week 4 plan](../weekly_plan/WEEK_04_PLAN.md),
[backlog W4-04](../backlog/WEEK_04_BACKLOG.md), [issue #27](https://github.com/bufubro-1/HireTrack/issues/27),
[decision queue](../../decisions.md), [decision record](WEEK_02_DECISIONS.md),
[Week 3 report](WEEK_03_REPORT.md).

## Before starting work: plan

| Task / requirement | Detailed work steps and expected output | Acceptance criteria | Dependency / shared decision | Planned check |
|---|---|---|---|---|
| Audit boundary (W3-K01, FR-18) | Reject free-form `anomaly` text; restrict `action` to the service allowlist; constrain remaining free string fields (IDs, references, versions) with a token-like pattern; do not echo rejected values in error messages. | Synthetic email/sentence/CV text is rejected in these fields and does not appear in the error message. | Acceptance of Efe's fix (decision queue) | Pytest negative tests |
| Stage/attempt record (FR-05–08, NFR-06, W2-D06a) | Immutable record model per stage attempt; valid status transitions. | Terminal record is immutable; invalid transitions are rejected. | W2-D06 | Pytest |
| Retry policy (W2-D06b) | 2 retries for transient errors (2 s, 8 s), 1 retry for schema errors, no retry for `PDF_*`/language. | Policy table and runner behavior verified by tests. | W2-D06 | Pytest, fake `sleep` |
| Aggregate status and stuck job (W2-D06c) | Derive `processing_status` from latest attempts; close `processing` records older than 10 min with `PROCESSING_INTERRUPTED` and open a new attempt. | Exact one-to-one tests against decision record §1.3 rules. | W2-D06 | Pytest |
| Error states and safe audit (NFR-06) | Stage runner: maps provider error/timeout/schema error to codes, never records exception message text, emits an outcome event per attempt. | Exception text is absent from attempt and audit records. | — | Pytest |
| Security and human review | Open PR, request review from Efe/Emirhan/Umut. | Review recorded on PR. | AGENTS.md delivery rules | PR |

This section shows the plan; it is not evidence of completion or acceptance.

## Dated progress and completed work

| Date | Task | Actual output | PR / Project / decision link | Status |
|---|---|---|---|---|
| 1 November | Audit boundary decision | Kaan accepted Efe's fix approach and requested extending the boundary to the remaining free-form fields. | [decisions.md](../../decisions.md) W3-K01 | Decision written; review open |
| 1 November | Picking up Efe's fix | Cherry-picked `1668065` (Efe): free-form `anomaly` rejection, `action` service allowlist, `masked_counts` validation. | local `006a983` | Completed (on branch) |
| 1 November | Remaining free-field boundaries | Token-like pattern and length limit for `entity_id`, `input_reference`, `output_reference`, and the four version fields. | `backend/app/ai/audit.py` | Completed (on branch) |
| 1 November | Stage/attempt record and retry | `backend/app/ai/processing.py`: immutable attempt record, transition rules, retry policy, aggregate status, stuck-job scan. | issue #27 | Completed (module level) |
| 1 November | Stage runner | `backend/app/ai/runner.py`: error classification, retry loop, safe audit event per attempt. | issue #27 | Completed (module level) |

## Test and review evidence

| Date | Command or check | Actual result | Limitation / open risk |
|---|---|---|---|
| 1 November | `backend/.venv/bin/python -m pytest tests/ai -q` (Python 3.12.1) | **110 PASS**, 8 warnings | No Atlas, GCS, live provider, or running API. |
| 1 November | `python -m pytest tests/test_health.py tests/test_schema_validation.py tests/test_fixtures.py tests/ai -q` (same scope as CI) | **173 PASS**, 8 warnings | Full `pytest tests/` and Behave were not run; others' pending endpoint tests are separate. |
| 1 November | `git diff --check` | Clean | Markdown preview/linter was not run. |

**Unverified / limitations:**
- The record model and runner are **pure domain objects**; MongoDB persistence, wiring to `BackgroundTasks`, startup stuck-job scanning, and real-time timers are not yet implemented.
- Live Gemini adapter, embedding stage code, language detection, and rate-limit behavior are not yet implemented.
- The token pattern blocks sentences, emails, and pasted CV text; **it cannot block a single plain word**. Ensuring that ID and version values are strictly system-generated remains the caller's responsibility.
- All tests use synthetic data; there is no real data or live provider call.

## Carry-over items, blockers, and decisions

| Topic | Owner | Next step / target date | Source or evidence |
|---|---|---|---|
| Efe/Emirhan/Umut review and merge to main ([PR #50](https://github.com/bufubro-1/HireTrack/pull/50)) | Kaan + reviewers | After review | issue #27 |
| Persisting attempt records to MongoDB and wiring `BackgroundTasks` | Kaan + Efe | Week 5 | W2-D06, [OpenAPI](../../../api/openapi.yaml) |
| Gemini adapter, model name, rate-limit verification | Kaan | Week 5 | W2-D08 |
| Embedding stage and Atlas Vector Search | Kaan + Efe | Week 6 | W2-D04c, G-12 |
| Branch policy: whether the team switched to GitHub Flow or weekly branch rule still applies (HT-003-A) | Efe | Efe's decision | [decisions.md](../../decisions.md) |
| Umut's Turkish character test note (QA report) | Kaan → Umut | Informational | [Umut's report](../umut/WeekFourAIQAReport.md) |

## End-of-week PR and main merge

**PR:** [#50](https://github.com/bufubro-1/HireTrack/pull/50), `feature/27-ai-job-record` → `main`<br/>
**Reviewers to request:** Efe (API/data), Emirhan (security), Umut (testing)<br/>
**Human review and checks:** none yet<br/>
**Commit merged to main:** not merged yet

Items requiring shared approval are tracked in the [decisions.md](../../decisions.md) queue.
This report does not record another member's work as completed on their behalf.
