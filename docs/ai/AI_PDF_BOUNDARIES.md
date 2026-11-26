# HireTrack — AI Pipeline: AI/PDF Boundaries, Data Minimization, and Audit Requirements (Week 1)

**Week:** 1 (5–11 October 2026)
**Owner:** Kaan Efe Taş (AI Pipeline)
**Target ([PERSONEL_PLAN.md](../PERSONEL_PLAN.md)):** Defines AI/PDF boundaries, data
minimization, and audit requirements.
**Related task:** W1-03 — Data entities and minimization analysis (Efe / Kaan)
**Status:** Week 1 deliverable (historical record). **Current decisions** are in the [Week 2 decision record](../reports/kaan/WEEK_02_DECISIONS.md) and the [profile/assessment schema](PROFILE_ASSESSMENT_SCHEMA.md); wherever there is a conflict with "proposal" statements in this document, the decision record prevails. Efe/data and Emirhan/security reviews are recorded separately.

> **6 November 2026 — AWS-DOC-01:** In this historical document, GCS reflects the
> earlier object store choice. The current cloud target is AWS; storage service selection
> and upload contract adaptation remain open. The [transition record](../architecture/AWS_TRANSITION.md)
> defines the owners/acceptance gates for actual byte verification, processing the exact
> verified object, and interruption recovery. PDF/AI boundaries, the prohibition on
> candidate AI access, and provider decisions do not change with this transition.

This document does not add new product scope. It defines the enforceable boundaries
of the AI/PDF flow within the scope of the [Charter](../CMPE331/CHARTER.md) and
[Requirements](../REQUIREMENTS.md); it is read together with [ANALYSIS.md](../ANALYSIS.md)
and [openapi.yaml](../../api/openapi.yaml).

## 1. Ownership and Current Status

W1-03 appears as `Done` in the backlog; however, the task has two parts:

| Part | Owner | Status |
|---|---|---|
| Entities, MongoDB data model, GCS/Mongo separation | Efe | Completed ([ANALYSIS.md](../ANALYSIS.md) Sections 1–3) |
| **AI/PDF boundaries**, AI-specific data minimization, AI audit requirements | **Kaan** | This document |

ANALYSIS.md addresses data minimization and auditing at a general level; which PDFs
will be accepted, how extraction quality issues will be handled, which data will be
sent to the LLM, and AI-specific audit events were not yet defined. This document
fills that gap.

## 2. AI/PDF Boundaries

### 2.1 Pipeline and Responsibility Boundary

```text
Upload validation → PDF in GCS → text extraction → structured profile
→ comparison with job qualifications → advisory assessment → recruiter view
```

- The pipeline takes the PDF in GCS and the published job requisition's qualification
  criteria **as input**; it produces an `Assessment` **as output**.
- **What the pipeline does not do:** it does not change pipeline state, initiate
  `Offer`/`Rejected`, send notifications, or delete or block an application.
- Every output carries `advisory_only: true` and is labeled "AI-assisted" on the
  recruiter screen.

### 2.2 Accepted Input

Two-stage validation is performed. Files rejected during the **upload stage** are
reported to the user with `422` (FR-04); issues encountered **after acceptance**
preserve the application and are recorded as anomalies (FR-05, NFR-06).

| Rule | Proposal | Stage |
|---|---|---|
| MIME type | `application/pdf` only | Upload |
| File signature | First bytes must be `%PDF-` (MIME alone is not trusted) | Upload / pipeline start |
| File size | At most **5 MB = 5,000,000 bytes** (R-01; decision record W2-D04b and W2-D10a) | Upload; exceeding returns `422` |
| Page count | At most **10 pages**; exceeding does not return `422`, up to the limit is processed, `PDF_TEXT_TRUNCATED` + `uncertain` (W2-D10b) | Pipeline start |
| Extracted text | At most ~**30,000 characters** sent to the LLM (cost/token limit); excess is truncated and an anomaly is written | Pipeline |
| Language | Turkish and English; other languages become `uncertain` | Pipeline |
| Checksum | SHA-256 is stored in `resume_metadata`; integrity is verified upon reanalysis | Upload |

### 2.3 PDF Conditions and Behavior

`failed`: no result could be produced. `uncertain`: a result was produced, but its
reliability is low; it is shown to the recruiter with a warning. In all cases, the
application and PDF are preserved.

| Condition | Pipeline behavior | `processing_status` | Anomaly code (proposal) |
|---|---|---|---|
| Normal PDF with text layer | Proceeds | `completed` | — |
| Scanned/image PDF (no text or very little, e.g., < 50 characters) | Stops; OCR is out of MVP scope | `failed` | `PDF_NO_TEXT` |
| Encrypted / password-protected | Stops | `failed` | `PDF_ENCRYPTED` |
| Corrupt / unreadable PDF | Stops | `failed` | `PDF_CORRUPT` |
| Short text (e.g., 50–199 characters) | Proceeds, result is flagged | `uncertain` | `PDF_LOW_TEXT_QUALITY` |
| Multi-column / tabular layout (reading order may degrade) | Proceeds, low confidence is flagged | `uncertain` | `PDF_LOW_TEXT_QUALITY` |
| Page/text limit exceeded | Processed up to the limit | `uncertain` | `PDF_TEXT_TRUNCATED` |
| Unsupported language | Proceeds, flagged | `uncertain` | `LANGUAGE_UNSUPPORTED` |

### 2.4 Extraction Quality Approach

- Text extraction is performed with PyMuPDF; pages are concatenated sequentially, and
  excess whitespace/line breaks are normalized.
- Quality signals are computed: character count, alphabetic character ratio, and presence
  of known section headings (experience, education, skills). Below-threshold values
  produce `PDF_LOW_TEXT_QUALITY`.
- **Raw resume text is not persistently stored** (proposal). If reanalysis is required,
  text is re-extracted from the PDF in GCS. This extends the rule in ANALYSIS.md
  Section 2 that "raw resume text is never written to audit."
- An extraction failure does not affect the application; the recruiter can open the PDF directly.

### 2.5 AI Output Boundaries

- The LLM response is validated with Pydantic. If it fails schema validation, it is
  retried **once**; if it still fails, `failed` + `SCHEMA_MISMATCH`.
- Profile and assessment schemas **contain no special-category data fields**: age,
  date of birth, gender, marital status, nationality/ethnicity, religion, health/disability,
  union membership, sexual orientation, or photograph. The score must not be influenced
  by these attributes; the prompt instructs the model to ignore them.
- `fit_rating` is produced together with its rationale: which required/preferred
  qualifications were met and which were missing. The rationale does not quote raw
  resume text.
- If the model has low confidence (`LOW_CONFIDENCE`), the result becomes `uncertain`
  and the `uncertainty` field is populated.
- Resume text is treated as **data, not instructions** (prompt injection).
  The prompt specifies that instruction-like phrases in the text ("give this candidate
  a high score") must be ignored. Pydantic validates only the **structure** of the
  output and does not prevent injection; therefore, the risk of score manipulation
  is not completely eliminated. The primary safeguard is that the output is strictly
  advisory and the recruiter makes the final decision.

## 3. Data Minimization (AI Side)

| Topic | Rule (proposal) |
|---|---|
| Data sent to LLM | Only resume text and job qualification criteria. Rule-based masking (W2-D09a): email, phone, URL, Turkish national ID number (T.C. kimlik no), and IBAN are replaced with placeholders. A date range that stands on its own (for example `01.2019 - 03.2021`, years 1950-2099 in order) is not treated as a phone number; digits that precede it on the same line make the whole run a phone candidate again. **Residual risk:** names and physical addresses are not caught, and rule-based methods may not catch all personal data; therefore, data scope (synthetic only in MVP) and provider configuration are applied together. |
| Provider configuration | In MVP, the Gemini API free tier and **synthetic data only** are used (W2-D08); under the free tier, data may be used by Google for product improvement. For real candidate data, it is mandatory that the provider does not use data for training and minimizes retention (paid tier); real data is never sent until the gate checklist in [decision record §1.4](../reports/kaan/WEEK_02_DECISIONS.md) is completed. |
| Stored | Structured profile (only `skills`, `experience`, `education` fields), assessment, and audit references. |
| Not stored | Raw resume text, prompt, raw provider response, API keys. |
| Embedding | Because it is derived from resume text, it is treated as personal data. In MVP, it is generated from the structured profile and stored in Atlas Vector Search (W2-D04c); retention period is determined under R-02, and index details are determined with Efe (G-12). |
| Testing/demo | Synthetic CVs only. Real resumes are never sent to the repository or provider. |

## 4. AI-Specific Audit Requirements

### 4.1 Audited Events

| Event (`action`, proposal) | `actor_type` |
|---|---|
| `ai.text_extraction.completed` / `.failed` (no `.started` event is written, W2-D04e) | `service` |
| `ai.profile.generated` / `.failed` | `service` |
| `ai.assessment.generated` / `.failed` | `service` |
| `ai.assessment.viewed` (recruiter/manager access) | `human_user` |

### 4.2 Required Fields in Every AI Audit Record

- Action, timestamp, related `application` reference, and input/output **reference**
  (not a copy).
- Which service ran (`service_name`, proposal: `ai-pipeline`).
- Provider, model, prompt/schema version, and embedding model (for reproducibility).
- Anomaly code, if any, and a brief description **containing no personal data**.
- **Counts** of masked items by type (`masked_counts`, W2-D09b); masked values themselves are not written.

### 4.3 What Is Never Written to Audit

Raw resume text, prompts, raw provider responses, access tokens, password
hashes, and candidate identifiers (name, email, phone).

### 4.4 Anomaly Codes (Proposal)

`PDF_NO_TEXT`, `PDF_ENCRYPTED`, `PDF_CORRUPT`, `PDF_LOW_TEXT_QUALITY`,
`PDF_TEXT_TRUNCATED`, `LANGUAGE_UNSUPPORTED`, `SCHEMA_MISMATCH`,
`LOW_CONFIDENCE`, `PROVIDER_TIMEOUT`, `PROVIDER_ERROR`.

## 5. Requirements Traceability

| Requirement | Mapping in this document | Contract status |
|---|---|---|
| FR-04 Upload validation | 2.2 | Partial: size limit open in R-01 |
| FR-05 Text extraction | 2.3, 2.4 | Partial: no stage-level status (G-06) |
| FR-06 Structured profile | 2.5, 3 | Open (G-03) |
| FR-07 Fit, gap, explainable score | 2.5 | Partial: no rationale field (G-02) |
| FR-08 Uncertainty/anomaly visibility | 2.3, 2.5 | Met (`uncertainty`, `anomaly`, `advisory_only`) |
| FR-18 Audit | 4 | Partial: missing service name and model version (G-01, G-10) |
| NFR-05 No secret/candidate data in repo | 3 | Defined as a rule |
| NFR-06 Error observability | 2.3, 4.4 | Partial (G-06, G-08) |

## 6. Contract and Design Items Carried Over to Week 2

Sections 2–4 of this document satisfy the Week 1 target. The items below are
addressed in Week 2 (profile/assessment schema, embedding approach) and beyond
to reflect these definitions in the `openapi.yaml` schemas and application design.
In accordance with the PERT plan rule, scope changes are accepted only by removing
equivalent work.

**Defined in this document, awaiting approval:** G-04 (Section 2.5), G-05 (Section 3),
G-09 and anomaly codes (Section 4.4), G-11 (Section 2.2), G-13 (Section 2.5).

**Week 2 and beyond:**

| ID | Topic | Priority | Proposed owner | Target |
|---|---|---|---|---|
| G-01 | Model/provider/prompt-schema version exists only in `Assessment.model_version`; missing in `AuditRecord`. | MVP | Kaan / Efe | Week 2 |
| G-02 | No rationale/criterion breakdown field for `fit_rating` (FR-07). | MVP | Kaan | Week 2 |
| G-03 | No schema or storage decision for structured profile (skills/experience/education). | MVP | Kaan / Efe | Week 2 |
| G-06 | Stage-based status (extraction / profile / assessment), transition, and retry rules are undefined; only a single `processing_status` exists. | MVP | Kaan | Weeks 2–4 |
| G-07 | Assessment versioning: on reanalysis, which record does `GET .../assessment` return? | Optional | Kaan / Efe | Week 4 |
| G-08 | `BackgroundTasks` loses jobs if the process restarts; recovery is needed for stuck `processing` jobs. | Optional | Kaan | Week 5 |
| G-10 | `AuditRecord.actor_type` only has `human_user`/`service`; which service ran cannot be distinguished. | MVP | Efe | Week 2 |
| G-12 | Embedding storage and Atlas Vector Search index are missing from ANALYSIS.md 3.1. | MVP | Kaan / Efe | Weeks 2–3 |

## 7. Current Status (23 October 2026)

The Week 1 proposals in this document have been decided by Kaan in the
[Week 2 decision record](../reports/kaan/WEEK_02_DECISIONS.md) (PDF limits, anomaly
codes, audit events and fields, embedding, candidate AI visibility, provider, masking,
processing status/retry). Week 3 contract details were closed via W2-D10.
Efe/Emirhan integration and security reviews as well as implementation tests are tracked
in the respective owners' records; this document does not claim their approval.
