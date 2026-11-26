# HireTrack — AI Pipeline: Candidate Profile and Assessment Schema (Week 2)

**Week:** 2 (12–18 October 2026)
**Owner:** Kaan Efe Taş (AI Pipeline)
**Target ([PERSONEL_PLAN.md](../PERSONEL_PLAN.md)):** Defines the profile/assessment schema
and embedding approach.
**Status:** Draft, 15 October 2026. Based on the W2-D07 decisions in Kaan's
[decision record](../reports/kaan/WEEK_02_DECISIONS.md); awaiting Efe's API/data review
and incorporation into OpenAPI.

This document is read together with [AI/PDF boundaries](AI_PDF_BOUNDARIES.md) and
[`api/openapi.yaml`](../../api/openapi.yaml). Because job qualifications in OpenAPI
are **free-text lists** under `QualificationSet` (`required`, `preferred`; up to 30
items each, up to 200 characters per item), the assessment evaluates each qualification
individually.

## 1. Design Principles

- The output is strictly **advisory** (`advisory_only: true`); it does not produce a decision or transition.
- The profile carries **minimal** data. Name, email, phone, address, photograph, and
  special-category data are **excluded** from the profile (see AI/PDF boundaries 2.5).
- Evidence is a **reference to a profile item**, not a raw text quote.
- `fit_rating` is not a single number assigned by the LLM, but an explainable value
  **calculated in code** from criterion results.

## 2. CandidateProfile

Validated from the LLM response using Pydantic; if it fails schema validation, the
`SCHEMA_MISMATCH` rule (1 retry) applies.

| Field | Type / limit | Note |
|---|---|---|
| `skills` | `list[str]`, up to 50 items, item ≤ 80 characters | Skill/technology names |
| `experience` | `list[Experience]`, up to 20 items | Below |
| `education` | `list[Education]`, up to 10 items | Below |
| `total_experience_years` | `number`, ≥ 0 | **Derived**; overlapping years are counted once |

**Experience**

| Field | Type / limit | Note |
|---|---|---|
| `title` | `str`, ≤ 120 | Job title |
| `start_year` | `int` or `null`, 1970 … current year | Year only; no month/day. `null` (or absent) = the resume does not state it; the model must not guess a year (`schema-2`) |
| `end_year` | `int` or `null` | `null` = currently ongoing when `start_year` is stated, or dates unstated when both years are `null`/absent |
| `skills_used` | `list[str]`, up to 15, item ≤ 80 | |
| `summary` | `str`, ≤ 300 | Contains no personal identifiers or raw quotes |

**Education**

| Field | Type / limit | Note |
|---|---|---|
| `degree_level` | enum: `high_school`, `associate`, `bachelor`, `master`, `doctorate`, `other` | |
| `field_of_study` | `str`, ≤ 120 | |

### 2.1 Intentionally Excluded from the Profile

Name, email, phone, address, date of birth/age, gender, marital status, nationality,
photograph, religion, health/disability, union membership, sexual orientation; as well
as employer name, institution name, and **graduation year**. Because employer and
institution names are not required for qualification matching, they are omitted for
data minimization; when necessary, the recruiter can open the PDF in the private object
store via authorized access. The AWS storage service has not yet been selected; the
current API's GCS upload contract awaits separate adaptation
([AWS-DOC-01](../architecture/AWS_TRANSITION.md)). The profile/assessment schema and
AI provider decision do not change with this cloud transition.

### 2.2 Year Information and Age Inference Risk

The decision (W2-D07a) is to retain year ranges for experience. Year ranges can
indirectly allow age inference. Therefore:

- Year information is used **only for experience duration and recency**; the score
  contains no penalty/reward tied to age or seniority year.
- Graduation year and education dates are not stored (this is a narrow interpretation
  of Kaan's decision; if a different approach is desired, the record will be updated).
- The prompt instructs the model not to infer or consider age/generation.
- **Residual risk:** As long as year ranges exist in the database, indirect inference
  remains technically possible; access is restricted via RBAC and auditing.

## 3. Assessment

An `Assessment` consists of a run's stage summary and criterion results.

| Field | Type / limit | Note |
|---|---|---|
| `application_id` | `EntityId` | |
| `processing_status` | `pending \| processing \| completed \| failed \| uncertain` | Derived using the rule in [decision record §1.3](../reports/kaan/WEEK_02_DECISIONS.md) |
| `advisory_only` | `true` (constant) | |
| `profile_summary` | `str`, ≤ 5000 | Contains no personal identifiers |
| `criteria` | `list[CriterionResult]`, up to 60 | Below |
| `qualification_gaps` | `list[str]`, up to 30 | **Derived** from `criteria` (`not_met`, `partially_met`) |
| `fit_rating` | `number` 0–100 or absent | Calculated with the formula in §4; **absent** if all criteria are `unknown` |
| `rating_basis` | `str`, e.g., `score_v1` | Formula version |
| `uncertainty` | `str`, ≤ 2000 | |
| `anomaly_code` | 12-code enum or absent | |
| `anomaly` | `str`, ≤ 2000 | Contains no personal data |
| `stages` | `list[StageSummary]` | `stage`, `status`, `attempt`, `anomaly_code` |
| `service_name`, `model_version`, `prompt_version`, `schema_version` | `str` | W2-D05 |
| `created_at` | `date-time` | |

**CriterionResult**

| Field | Type / limit | Note |
|---|---|---|
| `criterion` | `str`, ≤ 200 | Exact qualification text from the job requisition |
| `type` | `required \| preferred` | |
| `result` | `met \| partially_met \| not_met \| unknown` | `unknown`: insufficient evidence |
| `evidence_refs` | `list[str]`, up to 5 | Pattern: `^(skills\|experience\|education)\[\d+\]$`; not a raw quote |
| `note` | `str`, ≤ 300 | Brief rationale; contains no quotes or identifiers |

## 4. `fit_rating` Calculation (`score_v1`)

The LLM produces only `result` and `evidence_refs` for each criterion; **code**
calculates the score.

1. Score mapping: `met = 1`, `partially_met = 0.5`, `not_met = 0`.
2. `unknown` criteria are **excluded** from the score calculation.
3. `required_score` = average of known required criteria; `preferred_score`
   = average of known preferred criteria.
4. `fit_rating = round(100 × (0.7 × required_score + 0.3 × preferred_score))`.
   If there are no known criteria of one type, its weight is transferred to the other type;
   if there are no known criteria at all, `fit_rating` is not produced.
5. How the score was derived is traceable from the `criteria` list; this satisfies
   the "explainable score" criterion of FR-07.

The weights (0.7 / 0.3) and mappings are tested with synthetic CVs in the Week 3
prototype; if changed, the `rating_basis` version is incremented.

## 5. Uncertainty Rule

If **at least 50% of required criteria are `unknown`**, the result becomes `uncertain`,
`anomaly_code = LOW_CONFIDENCE` is recorded, and the `uncertainty` field specifies which
criteria lacked evidence. If the requisition has no required criteria, the threshold is
applied across all criteria. A score may still be produced, but it is displayed to the
recruiter with a warning.

## 6. Embedding (W2-D04c)

- The embedding is generated from **`CandidateProfile`** (not from raw resume text); the
  input consists only of `skills`, `experience.title/skills_used/summary`, and `education`.
- The job requisition side is generated separately from `QualificationSet` texts.
- Embeddings are stored in Atlas Vector Search; the model version is recorded as
  `embedding_model_version`. When an application is deleted, its embedding is also
  deleted (until the R-02 retention period is determined).
- Embeddings only **assist matching** (e.g., pre-matching a criterion with profile
  items); the final `result` comes from criterion-based evaluation.
  `EMBEDDING_FAILED` does not invalidate the assessment.

## 7. Handoff to Efe (OpenAPI / Data)

- Updating the `Assessment` schema according to §3 (`criteria`, `stages`,
  `rating_basis`, `anomaly_code`, version fields).
- Decision between a separate collection for `CandidateProfile` (`candidate_profiles`,
  linked via `processing_id`) or embedded storage within `ai_assessments` (Efe/data).
- Atlas Vector Search index and `application_id`-focused query indexes.

## 8. Open Points

- Separate collection vs. embedded storage for the profile (Efe).
- Testing the weights (0.7 / 0.3) and 50% threshold with synthetic data (Week 3).
- Language detection method (`LANGUAGE_UNSUPPORTED`).
- Is the upper limit on criterion count (60) sufficient for very short/long job qualifications?
