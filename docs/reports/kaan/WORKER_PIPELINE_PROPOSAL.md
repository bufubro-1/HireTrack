# Proposal: reconciling the lease-based worker with the assessment pipeline

**Author:** Kaan Efe Taş (AI Pipeline)<br/>
**Date:** 11 November 2026<br/>
**Status:** Proposal. Not approved by Efe or any other owner; nothing here is implemented.<br/>
**Responds to:** [PR #55](https://github.com/bufubro-1/HireTrack/pull/55), AWS-SHARED-06, where I committed to a written proposal by 13 November.<br/>
**Related:** [PR #66](https://github.com/bufubro-1/HireTrack/pull/66) (assessment pipeline), [decision record](WEEK_02_DECISIONS.md) (W2-D06, W6-D02).

## 1. Problem

Two implementations of the same concern exist, written separately:

| | Efe's worker (`backend/app/resume_processing.py`) | My pipeline (`backend/app/ai/*`, PR #66) |
|---|---|---|
| Scope | One stage: text extraction. No AI provider call. | All stages: extraction, masking, profile, assessment, optional embedding. |
| Durability | Durable lease; only the current lease owner may commit; expired leases are reclaimed; run id is stable. | In memory only; no lease, no persistence. |
| Retry | One `resume.attempt` counter; only `PROCESSING_INTERRUPTED` is reclaimed; no backoff. | Per-stage attempts; 2 retries with 2 s / 8 s backoff for transient errors; 1 retry for schema mismatch; none for `PDF_*`. |
| Output | Status, anomaly code, attempt list, sanitized audit event. | `PipelineResult`: profile, criteria, rating, anomaly code, stage attempts, audit events. |

The software design report states that "the existing bounded stage-retry rules are
preserved". That holds for my modules but not yet for the worker path.

The read side already fixes a storage contract. `application_workflow.py` reads one
`ai_assessments` document per `{application_id, run_id}` and expects
`processing_status`, `profile`, `criteria`, `anomaly_code`, `model_version`,
`prompt_version`, `schema_version` and `created_at`. It recomputes the rating from
the stored criteria instead of trusting a stored rating. `PipelineResult` already
holds these values.

(The worker and read code were read on `feature/w6-live-applications-assessment`
at `f3181aa`; that branch is not yet in `main`, and its tests were not run.)

## 2. Proposal: one lease, the whole pipeline per claim

The worker keeps its claim, lease and fencing logic. Inside one claim it calls
`run_assessment_pipeline` instead of the bare extractor, then commits once under
the same lease check.

```text
claim (lease)  ->  read verified object version, re-check size/type/SHA-256
               ->  run_assessment_pipeline(pdf_bytes, ...)   [retries happen inside]
               ->  one fenced write: ai_assessments document + application resume status
```

Why this shape:

- A crash leaves an expired lease; the job is reclaimed and the pipeline reruns from
  the verified object. No intermediate result has to be stored, so resume text is
  still never persisted (W2-D04 and the PR #55 response).
- Provider retries (2 s / 8 s) run inside a claim; claim-level retries handle process
  loss. The two layers have different counters and must not be mixed.
- Cost: a crash repeats provider calls. Acceptable at 5,000,000 bytes / 10 pages.

Rejected: per-stage durable jobs (needs stored intermediates or repeated extraction,
too heavy for the MVP) and leaving both implementations separate (two retry/status
logics, report sentence stays inaccurate).

## 3. Responsibilities if accepted

**AI Pipeline (Kaan):**

1. Add `PipelineResult.to_persistence()` returning the `ai_assessments` document
   (fields listed above plus `run_id`; no resume text, prompts or provider responses).
2. Add a `claim` field (the worker's `resume.attempt`) to stage attempt records so
   stage attempts and claim attempts cannot be confused.
3. Stop using `processing.find_stale` and `processing.interrupt` (the lease replaces
   them); keep `retry_delay_seconds` and `aggregate_status`.
4. Tests with a fake clock, fake provider and an in-memory store.

**Backend/Data (Efe):**

1. Call the pipeline from `process_one_resume` and commit under the lease.
2. Write the `ai_assessments` document and `resume.processing_status` in one fenced
   update; keep the read side unchanged.
3. Confirm the storage names used by the read side.

## 4. Interim values (to be confirmed)

| Setting | Proposed | Basis |
|---|---|---|
| Claim attempts (`max_attempts`) | 3 | W2-D06b: `PROCESSING_INTERRUPTED` allows 2 retries, so 3 attempts |
| `lease_seconds` | 600 | W2-D06c: work stuck for 10 minutes is treated as interrupted |

The lease must be at least as long as the worst-case pipeline time (provider timeouts
times attempts plus 10 s of backoff). The provider timeout is not measured yet, so
600 s is a placeholder. A lease refresh (heartbeat) is deferred until a real adapter
exists.

## 5. Open points

- Per-attempt provider timeout and lease refresh: need measurements with a real
  adapter (week 7); no numbers are proposed before that.
- Whether the status shown by the API comes from the application document or from
  `ai_assessments`: the read code currently combines both; the write must not break
  that.
- The design report wording and the AI module list should be updated once this is
  agreed and PR #66 is merged.

## 6. Decision needed

Efe (worker and data owner) accepts, changes or rejects this proposal; Emirhan comments
on lease length and runtime cost; Umut on interruption and duplicate-run tests.
Record the outcome in [decisions.md](../../decisions.md) (AWS-SHARED-06).
