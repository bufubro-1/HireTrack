# HireTrack — AI Pipeline: Week 2 Decision Record

**Week:** 2 (12–18 October 2026)
**Decision owner:** Kaan Efe Taş (AI Pipeline)
**Sources:** [AI/PDF boundaries](../../ai/AI_PDF_BOUNDARIES.md), [Efe's Week 2 record](../efe/WEEK_02_EFE.md)
(W2-D04, W2-D05), [personnel plan](../../PERSONEL_PLAN.md)

This record maintains the dated decisions made by Kaan as the owner of AI/PDF
decisions. Efe reviews for API/data integration and Emirhan reviews for security
and retention boundaries; this record does not imply their approval. The
decisions have not yet been propagated into `openapi.yaml`, `REQUIREMENTS.md`,
`ANALYSIS.md`, and the use cases; required updates are listed in the "Affected
documents" section.

## 1. Decisions made (14 October 2026)

| ID | Topic | Decision |
|---|---|---|
| W2-D04a | Candidate AI visibility | **The candidate does not see the AI assessment result.** The candidate only sees their own application status; scores, gaps, uncertainties, anomalies, and extracted profiles are not exposed to the candidate. |
| W2-D04b | R-01 PDF numeric limits | **Maximum 5 MB, 10 pages, and up to ~30,000 characters sent to the LLM.** MIME `application/pdf` and the `%PDF-` signature are mandatory. These values will be validated with synthetic PDFs in the Week 3 PyMuPDF prototype; if adjusted based on data, a dated correction will be added to this record. |
| W2-D04c | Embedding | **Used in the MVP; generated from the extracted structured profile rather than raw resume text.** Stored via Atlas Vector Search. Until the retention period is defined under R-02, the embedding is deleted together with the application when the application is deleted. |
| W2-D04d | Anomaly codes | **Approved 12 codes and mappings** (section 1.1; `PROCESSING_INTERRUPTED` added on 15 October). Codes are stored as a machine-filterable `anomaly_code`; the free-text `anomaly` description contains no personal data. Closes G-09. |
| W2-D04e | AI audit events | **Only outcome events are written** (no `.started` event is written). In-progress work is tracked via `ai_processing.status`. The `ai.assessment.viewed` event **is written** (UC-03 access audit). Event list is in section 1.2. |
| W2-D06a | Processing record model (G-06) | **Each stage attempt is a separate `ai_processing` record:** `application_id`, `run_id`, `stage`, `attempt`, `status`, version fields, `anomaly_code`, timestamp. A record in a terminal state is immutable; a retry opens a new record. |
| W2-D06b | Retry policy | For transient errors (`PROVIDER_TIMEOUT`, `PROVIDER_ERROR`, `EMBEDDING_FAILED`), **at most 2 retries** (3 attempts total) with exponential backoff (e.g., 2 s, 8 s). For `SCHEMA_MISMATCH`, **1 retry**. `PDF_*` codes and `LANGUAGE_UNSUPPORTED` are deterministic and **are not retried**. |
| W2-D06c | Stuck jobs (G-08) | On application startup, **`processing` records older than 10 minutes are scanned**, marked `failed`, and a new `attempt` is opened according to the retry rules; anomaly code `PROCESSING_INTERRUPTED`. This covers `BackgroundTasks` process losses without additional infrastructure. |
| W2-D07a | Date information in profile | **Year ranges (`start_year`, `end_year`) are stored for experience.** Graduation year, employer names, and institution names are not stored (narrow interpretation; updated if changed). Year data is not used for age inference; residual risk is documented in [schema document §2.2](../../ai/PROFILE_ASSESSMENT_SCHEMA.md). |
| W2-D07b | `fit_rating` calculation | **Calculated deterministically in code from criterion results** (`score_v1`, required 0.7 / preferred 0.3; `unknown` is excluded from calculation). The LLM does not output a direct score. |
| W2-D07c | Uncertainty threshold | **If ≥ 50% of required criteria are `unknown`**, the result is `uncertain` with `LOW_CONFIDENCE`. |
| W2-D08a | R-03 AI provider | **Gemini API free tier (AI Studio key) for the MVP.** The model name will be selected and recorded in the Week 3 prototype using synthetic TR/EN CVs. The provider sits behind an adapter; migrating to Vertex AI or OpenAI is a configuration and adapter change. |
| W2-D08b | Data scope | **The MVP operates strictly on synthetic data; no real candidate data is sent to the provider.** On the free tier, inputs/outputs may be used for Google product improvement and read by human reviewers (see rationale). The provider configuration includes `allows_real_data=false`; transitioning to real data requires completing the checklist in §1.4. |
| W2-D09a | Personal identifier masking | **Rule-based masking in the MVP:** email, phone (+90/05xx formats), URL, Turkish national ID number (11 digits, with checksum validation), and IBAN are replaced with placeholders such as `[E-POSTA]`, `[TELEFON]`, etc. before reaching the LLM. Names and addresses are not captured; this is recorded as a **residual risk** and is mitigated by the synthetic data scope and provider guard (W2-D08). NER will be evaluated under §1.4 item 3 when transitioning to real data. Masked text is also not stored persistently. |
| W2-D09b | Masking audit | **Only the count of masked items by type** is written to the audit record (e.g., `masked_counts: {email: 1, phone: 2}`); raw values are never written. |
| W2-D10a | 5 MB byte interpretation (Week 3) | **5 MB = 5,000,000 bytes** (decimal); Efe's contract concretization was accepted. 23.10.2026. |
| W2-D10b | Page/character limit exceeded behavior | **`422` applies only to file type, signature, or exceeding 5,000,000 bytes (upload/completion).** When 10 pages or ~30,000 characters are exceeded, the application is preserved, content up to the limit is processed, and the result is `uncertain` + `PDF_TEXT_TRUNCATED`. The "limit exceeded `422`" note in §3 was updated according to this decision. 23.10.2026. |
| W2-D10c | `service_name` scope | **`service_name` is required only on service (`actor_type: service`) audit events;** on the human `ai.assessment.viewed` event, actor identity is sufficient. 23.10.2026. |
| W2-D05 | AI audit fields | **`service_name`** (value: `ai-pipeline`) and **separate version fields:** `model_version`, `prompt_version`, `schema_version`; plus `embedding_model_version` if an embedding is generated. Raw content, prompts, raw provider responses, and secrets are never written to audit records; inputs and outputs are tracked strictly by reference. |

### 1.1 Anomaly codes (W2-D04d)

Stages (`stage`): `text_extraction`, `profile_extraction`, `assessment`,
`embedding`. `failed`: no result could be produced; `uncertain`: a result was
produced with low confidence. In all cases, the application and PDF are preserved.

| Code | Stage | Status | Condition |
|---|---|---|---|
| `PDF_NO_TEXT` | text_extraction | `failed` | Text < 50 characters (scanned image); OCR is out of scope for MVP |
| `PDF_ENCRYPTED` | text_extraction | `failed` | Password-protected PDF |
| `PDF_CORRUPT` | text_extraction | `failed` | PDF cannot be opened |
| `PDF_LOW_TEXT_QUALITY` | text_extraction | `uncertain` | 50–199 characters or corrupted layout |
| `PDF_TEXT_TRUNCATED` | text_extraction | `uncertain` | 10-page / ~30,000-character limit exceeded |
| `LANGUAGE_UNSUPPORTED` | profile_extraction | `uncertain` | Language other than Turkish/English |
| `SCHEMA_MISMATCH` | profile_extraction, assessment | `failed` | Did not conform to the Pydantic schema after one retry |
| `LOW_CONFIDENCE` | assessment | `uncertain` | Model reported low confidence or ≥ 50% of required criteria are `unknown` (W2-D07c) |
| `PROVIDER_TIMEOUT` | any | `failed` | Provider timeout |
| `PROVIDER_ERROR` | any | `failed` | Provider error |
| `EMBEDDING_FAILED` | embedding | `failed` | Embedding could not be generated; assessment is still produced, application and primary result are preserved |
| `PROCESSING_INTERRUPTED` | any | `failed` | On process restart, a record stuck in `processing` for over 10 minutes was found (W2-D06c); a new attempt is opened per retry rules |

### 1.2 Audit events (W2-D04e)

| Event (`action`) | `actor_type` |
|---|---|
| `ai.text_extraction.completed` / `ai.text_extraction.failed` | `service` |
| `ai.profile.generated` / `ai.profile.failed` | `service` |
| `ai.assessment.generated` / `ai.assessment.failed` | `service` |
| `ai.embedding.generated` / `ai.embedding.failed` | `service` |
| `ai.assessment.viewed` (recruiter, relevant hiring manager, assigned interviewer, or audited administrator read) | `human_user` |

Each record carries `service_name` and the relevant version fields (W2-D05),
plus `anomaly_code` and a brief non-PII description when applicable.

### 1.3 Processing status model (W2-D06)

Per-record status: `pending → processing → completed | uncertain | failed`.
There are no backward transitions. A retry is a new record with `attempt + 1`
for the same `run_id` and `stage`.

The aggregate `processing_status` in the API is derived from **the latest
attempt of each stage** of a run:

1. If any primary stage (`text_extraction`, `profile_extraction`,
   `assessment`) is `failed` → `failed`.
2. Otherwise, if any is `pending`/`processing` → `processing`; if no stage
   has started → `pending`.
3. Otherwise, if any is `uncertain` → `uncertain`.
4. Otherwise → `completed`.

Even if the `embedding` stage fails, the aggregate status does not change
(`EMBEDDING_FAILED`, W2-D04d).

### 1.4 Real-data transition checklist (W2-D08b)

Before any real candidate data is sent to a provider, all of the following must
be proven. This list acts as a release gate; MVP validation was performed only
with synthetic data and makes no claims about real-data quality.

| # | Condition | Owner (proposed) |
|---|---|---|
| 1 | Provider switched to a **paid tier** guaranteeing no model training and no human review (billing-enabled Gemini/Vertex AI or OpenAI); `allows_real_data=true` configured. | Kaan / Emirhan |
| 2 | Startup in production with an `allows_real_data=false` provider is **rejected** (fail-closed); this behavior is proven by automated test. | Kaan / Umut |
| 3 | Masking method found sufficient for real CVs (NER if required); residual risk recorded. | Kaan |
| 4 | Thresholds (50/200 chars, 30,000 chars, 10 pages, 70%/30% weights, 50% uncertainty) re-evaluated on realistic data. | Kaan / Umut |
| 5 | R-02 retention and deletion periods defined; deletion of PDFs, profiles, embeddings, and audit references implemented and tested. | Efe / Emirhan |
| 6 | GCS access, signed URL TTL, TLS, and absence of personal data in logs passed security review. | Emirhan |
| 7 | Correlation of scores with protected attributes reviewed on a realistic distribution. | Kaan |
| 8 | KVKK disclosure/explicit consent, data processing agreement with the provider, and legal opinion for cross-border transfer obtained. | Team / accountable owner |

### Rationales

- **Candidate visibility:** Business rule 7 prohibits exposing internal AI
  reasoning in candidate notifications; `candidate-view` in ANALYSIS and UC-02
  already exclude the AI assessment. Exposing it would introduce score leakage
  and dispute management overhead.
- **PDF limits:** Covers a typical resume while bounding LLM cost and abuse surface.
- **Embedding:** PERSONEL_PLAN/PERT includes embedding matching in Week 6.
  Generating embeddings from the structured profile reduces the surface area for
  carrying raw text and identifying information.
- **Provider and data scope:** The free quota introduces no extra cost; because
  the MVP strictly uses synthetic data, the free tier's data usage terms are
  acceptable ([Gemini API terms](https://ai.google.dev/gemini-api/terms_preview)).
  Rate limits (especially for embeddings) must be verified in AI Studio in Week 3;
  `429` responses fall under the W2-D06b retry rule. Tests and CI use a mock provider.
- **Processing record and retry:** One record per stage attempt aligns with the
  existing ER model (`Application → AI_PROCESSING`, `stage`, `status`), preserves
  immutability, and simplifies audit references. Retries are performed only on
  transient errors; deterministic PDF issues will not resolve upon retry.
- **Stuck jobs:** `BackgroundTasks` loses in-flight work if the process restarts;
  a startup scan compensates for this without requiring additional queue infrastructure.
- **Audit fields:** Having versions as separate fields facilitates reproducibility
  and filtering; closes G-01 and G-10.

## 2. Not yet decided

The following recommendations in [AI_PDF_BOUNDARIES.md](../../ai/AI_PDF_BOUNDARIES.md)
remain **proposals**, not approved decisions:

- Implementation details of the page count limit (2.2). The 50/200-character
  thresholds are used via W2-D04d and will be tested with synthetic PDFs in the
  Week 3 prototype.
- Gemini model name and embedding model (to be selected in the Week 3 prototype)
- G-07 (assessment versioning: which record is returned on reanalysis)
- Post-upload byte validation and extraction trigger interface (with Efe)

## 3. Affected documents (files owned by others)

For consistency with these decisions, the following updates are required. These
files do not belong to Kaan; they should be updated together with the respective
owner in a separate PR.

| Document | Required change | Owner |
|---|---|---|
| `docs/REQUIREMENTS.md` (role-permission table) | Remove "AI assessment: own application" permission for candidate; clean up "awaiting Kaan's decision" notes. | Efe |
| `docs/ANALYSIS.md` (§4, §4.1) | No candidate access on the `assessment` row; finalize that `candidate-view` excludes AI. | Efe |
| `docs/requirements/USE_CASES.md` (UC-02, UC-03) | Replace "visibility decision is open" phrasing with the final decision. | Efe / Umut |
| `api/openapi.yaml` | `Assessment`: `stages` array for stage summary (`stage`, `status`, `attempt`, `anomaly_code`) and aggregate `processing_status` rule (§1.3); plus `service_name`, `model_version`, `prompt_version`, `schema_version`, `anomaly_code` (12-code enum); `AuditRecord`: `service_name`, version fields, `anomaly_code`, and `masked_counts`; assessment access closed to candidate roles. | Efe |
| `docs/reports/efe/WEEK_02_EFE.md` (R-03 row) | Update status from "Open" to "Decided: Gemini API free tier, synthetic data only (W2-D08); gate checklist open for real data". | Efe |
| `docs/qa` / BDD scenarios | Scenario where candidate cannot view AI results; file over 5,000,000 bytes or non-PDF returns `422`; exceeding 10 pages / ~30,000 characters is not `422`, but `uncertain` + `PDF_TEXT_TRUNCATED` (W2-D10b). | Umut |

## 4. Week 6 additions (11 November 2026)

Written in English under the project language policy; the sections above are
preserved as historical records. Source: the AI sections of the software design
report on `docs/sdd-01-ta-review` (`4dd4c59`), reviewed by Kaan.

Dated note (12 November 2026): the section 2 entries "Gemini model name and
embedding model" and "G-07 (assessment versioning)" are kept above exactly as
written in week 2. They are superseded by W6-D01 and W6-D02 below, decided
on 11 November. Where the two sections differ, this section is current.

| ID | Topic | Decision |
|---|---|---|
| W6-D01 | Gemini model IDs in the software design report | **Accepted as target IDs only, conditional on verification.** `gemini-3.6-flash` and `gemini-embedding-001` are not final model choices until (a) free-quota eligibility for the project account, (b) the current embedding model ID (the Gemini pricing page read on 15 Oct 2026 listed `gemini-embedding-2`, not `-001`) and (c) Turkish/English adequacy on synthetic resumes are verified with a real adapter. W2-D08 (free quota, synthetic data only, `allows_real_data=false`) is unchanged. |
| W6-D02 | Reanalysis versioning (G-07) | **Accepted.** Every reanalysis creates a new `run_id` and a new assessment version; earlier results are preserved. The default display is the last successful assessment with its date and version, plus the separate status of any newer failed or pending run. An old result is never shown as new and no rating is fabricated when evidence is absent. Compatible with `run_assessment_pipeline`, which takes a caller-supplied `run_id`. |

Open items raised by the same review (not decisions):

- The design report says the existing bounded stage-retry rules are preserved.
  That holds for `processing.py`/`runner.py`, not yet for `resume_processing.py`
  (no 2 s / 8 s backoff; one `max_attempts` counter). Reconciliation proposal due
  13 November (see PR #55 response).
- After PR #66 merges, the report's AI module list and section 4.2 should mention
  `run_assessment_pipeline`.
