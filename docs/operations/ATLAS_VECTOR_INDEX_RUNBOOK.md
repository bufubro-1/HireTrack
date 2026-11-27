# Atlas Vector Search Index Runbook — DEL-03-04 (#100) Phase B

**Status:** Operator runbook for Phase B semantic matching (`#100`, PR #186 review conditions). This document grants no authorization to create Atlas indexes, modify database roles, enable the worker, or enable semantic matching in staging or production.

## 1. Purpose and scope

This runbook governs the MongoDB Atlas Vector Search index for candidate-profile embeddings used by the staff-only advisory semantic matching endpoint (`GET /v1/requisitions/{requisition_id}/semantic-matches`).

- **Version-controlled index specification:** [`infra/atlas/ai_embeddings_vector_index.json`](../../infra/atlas/ai_embeddings_vector_index.json)
- **Collection:** `ai_embeddings`
- **Index name:** `ix_ai_embeddings_vector`
- **Index type:** `vectorSearch`
- **Pinned embedding space (`atlas-vec-v1`):**
  - `model`: `gemini-embedding-001`
  - `dimensions`: `768`
  - `normalization`: `l2` (client-side L2 normalization; `gemini-embedding-001` only guarantees unit-length output at 3072 dimensions)
  - `similarity`: `cosine`
  - `text_prep_version`: `profile-job-v1`
  - `index_version`: `atlas-vec-v1`
- **Pre-filter fields:** `job_id`, `application_id`, `assessment_id`, `model`, `dimensions`, `normalization`, `text_prep_version`, and `index_version` are all declared as `filter` fields in `infra/atlas/ai_embeddings_vector_index.json` so Atlas executes scope and embedding-space version filtering as a server-side pre-filter before returning vector hits (`@Emoli22` PR #186 condition 3). `assessment_id` limits the search to each application's current published run, so embeddings from older reanalysis runs cannot consume the result limit (#265).
- **Advisory boundary:** Semantic similarity scores are advisory (`scoring_basis: semantic_similarity_v1`, `distinct_from_fit_rating: true`), remain separate from deterministic `fit_rating`, never expose raw vectors or candidate PII, and never mutate pipeline state or trigger `Offer`/`Rejected`.

Requisition qualification vectors are stored separately in `ai_job_embeddings` and queried by exact match on `(job_id, job_criteria_version, model, dimensions, normalization, text_prep_version, index_version)` without an Atlas vector search index.

## 2. Setup vs. runtime privilege separation (`@Emoli22` PR #186 condition 2)

Index DDL privileges and runtime query/write privileges MUST remain strictly separated across distinct identities:

| Identity | Scope | Allowed Actions | Explicitly Excluded |
| --- | --- | --- | --- |
| **Setup identity** (separate, time-limited Atlas admin) | `hiretrack.ai_embeddings` | `createSearchIndex`, `updateSearchIndex`, `dropSearchIndex`, `listSearchIndexes` (setup/verification window only) | Never assigned to EC2 runtime roles or `python -m app.prepare_runtime_indexes` |
| **Worker runtime role** (`hiretrack_worker`) | `hiretrack.ai_embeddings` | `insert`, `find` | Zero search-index management actions (`createSearchIndex`, `updateSearchIndex`, `dropSearchIndex`) |
| **Worker runtime role** (`hiretrack_worker`) | `hiretrack.ai_job_embeddings` | `find`, `insert`, `update` | Zero search-index management actions |
| **API runtime role** (`hiretrack_api`) | `hiretrack.ai_embeddings` | `find` (including `$vectorSearch` aggregation) | Zero write actions (`insert`, `update`, `remove`) and zero search-index management actions |
| **API runtime role** (`hiretrack_api`) | `hiretrack.ai_job_embeddings` | `find` | Zero write actions and zero search-index management actions |

- **`GEMINI_API_KEY` isolation:** `GEMINI_API_KEY` (and the worker's `MONGODB_URI`) remain strictly in `/run/hiretrack/worker.env`, regenerated from SSM SecureString references in `deploy/staging/worker-secrets.ref` by [`deploy/staging/write-runtime-env.sh`](../../deploy/staging/write-runtime-env.sh), and are never placed in `deploy/staging/release.env` or `/run/hiretrack/api.env`. The worker generates and stores `ai_job_embeddings` via `sync_one_job_embedding`, so the API reads precomputed job vectors from MongoDB without calling Gemini.

## 3. Rollout and enablement order

Execute the steps below only during an authorized Atlas staging window with PM (`@bufubro-1`) and infrastructure (`@Emoli22`) sign-off:

1. **Create the Atlas Vector Search index (setup admin identity only).**
   Using the separate, time-limited Atlas administrative identity, create `ix_ai_embeddings_vector` on `ai_embeddings` from `infra/atlas/ai_embeddings_vector_index.json` (via Atlas UI, Atlas CLI, or Atlas Admin API). Wait until Atlas reports the index status as **`READY`**, then revoke/retire the temporary setup identity.
2. **Grant scoped runtime collection privileges.**
   Confirm `hiretrack_worker` and `hiretrack_api` hold only the scoped collection privileges in Section 2, with zero search-index management actions and no `GEMINI_API_KEY` exposure to the API service.
3. **Enable worker-side embedding version pinning via `deploy/staging/release.env`.**
   Set the non-secret pin `ATLAS_VECTOR_INDEX_VERSION=atlas-vec-v1` in `deploy/staging/release.env` (matching [`deploy/staging/release.env.example`](../../deploy/staging/release.env.example)) and restart via `sudo deploy/staging/start.sh` (with `WORKER_ENABLED=true` separately authorized). Do **not** edit `/run/hiretrack/worker.env` manually: `deploy/staging/start.sh` regenerates `/run/hiretrack/worker.env` from `deploy/staging/worker-secrets.ref` on every run (keeping `GEMINI_API_KEY` and `MONGODB_URI` strictly in SSM-backed secret files), and [`compose.staging.yaml`](../../compose.staging.yaml) passes `ATLAS_VECTOR_INDEX_VERSION` from `release.env` as an OS environment variable, which overrides `/app/.env` in `pydantic-settings`. Once active, newly processed or reanalyzed synthetic applications and published requisitions populate `ai_embeddings` and `ai_job_embeddings` with matching metadata.
4. **Enable the API matching route only after index and synthetic checks pass.**
   Confirm `ix_ai_embeddings_vector` is `READY` and synthetic end-to-end matching verification succeeds before setting `SEMANTIC_MATCHING_ENABLED=true`, `ATLAS_VECTOR_INDEX_NAME=ix_ai_embeddings_vector`, and matching `ATLAS_VECTOR_INDEX_VERSION=atlas-vec-v1` in `deploy/staging/release.env` and recreating containers via `sudo deploy/staging/start.sh`. Until then, the endpoint fails closed with `state: "unavailable"` (`unavailable_reason: "index_unavailable"`).

## 4. Retention and cleanup

- `ai_embeddings` documents are personal-data derivatives bound to `(application_id, run_id, assessment_id)` and follow the same 30-day post-demo synthetic retention boundary as `ai_assessments`.
- Read-only orphan and reference inventory is implemented in `backend/app/ai/assessment_inventory.py` via `inventory_embeddings` and `classify_embedding` (which never project raw `vector` values and fail closed on unreadable references).
- Any deletion of `ai_embeddings` or owning synthetic applications must follow [`docs/operations/CLEANUP_OPERATING_PROCEDURE.md`](CLEANUP_OPERATING_PROCEDURE.md) under separate operator authorization.

## 5. Verification status

- **Offline unit and contract tests (local mock/fake DB scope):** Implemented in `backend/tests/ai/test_semantic_matching.py`, `backend/tests/ai/test_assessment_inventory.py`, and `backend/tests/ai/test_schemas_match_openapi.py`.
- **Live Atlas index creation, live runtime privilege checks, and live `$vectorSearch` execution:** **`NOT RUN` / `UNVERIFIED`** until an authorized staging Atlas maintenance window is scheduled with `@bufubro-1` and `@Emoli22`.
- **Opt-in live Atlas verification harness:** Implemented in `backend/tests/test_atlas_vector_search_optin.py` (gated by `HIRETRACK_TEST_ATLAS_URI` and `HIRETRACK_TEST_ATLAS_VECTOR_INDEX`; live Atlas execution remains **`NOT RUN` / `UNVERIFIED`**). Do not claim live `$vectorSearch` readiness without executing an authorized opt-in Atlas check and recording the sanitized evidence.
