# Kaan — Week 3 Work Report

**Owner:** Kaan Efe Taş, AI Pipeline<br/>
**Period:** 19–25 October 2026<br/>
**Initial plan date:** 23 October 2026 (report created mid-week while reviewing the Week 3 plan)<br/>
**Last updated:** 23 October 2026<br/>
**Working branch:** `kaan_feat`

**Start-of-week branch sync:** `kaan_feat` was fast-forwarded to `origin/main`
`06eed58` on 23 October (58 commits behind, no unique commits on the branch;
no conflicts occurred). After syncing, the `docs/` link check found no broken
links. This record reflects the sync completed before creating the report.

Sources: [Week 3 plan](../weekly_plan/WEEK_03_PLAN.md),
[decision record](WEEK_02_DECISIONS.md), [AI/PDF boundaries](../../ai/AI_PDF_BOUNDARIES.md),
[profile/assessment schema](../../ai/PROFILE_ASSESSMENT_SCHEMA.md),
[shared decision queue](../../decisions.md).

## Before starting work: plan

| Task / requirement | Detailed work steps and expected output | Acceptance criteria | Dependency / shared decision | Planned check |
|---|---|---|---|---|
| Adapter interface (FR-06, FR-07, R-03) | `AiProvider` interface, `allows_real_data` flag, fail-closed guard on real data, and deterministic mock provider. Gemini adapter is not written this week. | Mock provider rejects real data; tests do not call a hosted model. | W2-D08 (Gemini free tier, synthetic only) | Pytest |
| PyMuPDF prototype (FR-04, FR-05, R-01) | Byte validation and text extraction; mapping encrypted, corrupt, textless, short, >10-page, and >30,000-character cases to anomaly codes. | Success and error tests for PDF type/signature, 5,000,000 bytes, 10 pages, and ~30,000 characters. | W2-D04b, W2-D04d, W2-D10; Efe's completion contract | Pytest, synthetic TR/EN PDF |
| Masking (W2-D09) | Email, phone, URL, Turkish national ID number, and IBAN masking; type counts only. | Text sent to provider contains none of these patterns; counts match `masked_counts`. | W2-D09a/b | Pytest |
| Scoring and uncertainty (FR-07, W2-D07) | `score_v1` and 50% `unknown` rule. | Weight, weight redistribution, `unknown`, and threshold tests. | W2-D07b/c | Pytest |
| Safe audit builder (FR-18, NFR-06) | AI audit record builder carrying no raw content. | `service_name`, versions, `anomaly_code`, `masked_counts` present; no text, prompt, or response. | W2-D05, W2-D09b | Pytest |
| W2-D04/D05 three contract details | Decision on 5 MB byte interpretation, `422`/`uncertain` distinction, and `service_name` scope. | Dated decision record. | Efe API review | Decision record |
| Alignment of AI documents | Align older embedding and `.started` rows in `AI_PDF_BOUNDARIES.md` with the decision record. | No contradicting rows remain. | — | Link check |

This section shows the plan; it is not evidence of completion or acceptance.

## Dated progress and completed work

| Date | Task | Actual output | PR / Project / decision link | Status |
|---|---|---|---|---|
| 23 October | W2-D04/D05 three contract details | W2-D10a: 5 MB = 5,000,000 bytes; W2-D10b: `422` only for type/signature/bytes, page/character overflow is `uncertain` + `PDF_TEXT_TRUNCATED`; W2-D10c: `service_name` required only on service events. | [Decision record](WEEK_02_DECISIONS.md) | Kaan's decision recorded; Efe/Emirhan/Umut review open |
| 23 October | Alignment of AI documents | `AI_PDF_BOUNDARIES.md` linked to current decisions. | same PR | Completed (documentation) |
| 23 October | Prototype modules | `backend/app/ai/`: anomaly enums, PDF validation and extraction, masking, schemas, scoring, provider interface and mock, audit builder. | — | Partial: Gemini adapter and pipeline wiring not yet included |
| 23 October | Prototype tests | `backend/tests/ai/` (results below). | — | Completed (module level) |

## Test and review evidence

| Date | Command or check | Actual result | Limitation / open risk |
|---|---|---|---|
| 23 October | `backend/.venv/bin/python -m pytest tests/test_health.py tests/test_schema_validation.py tests/test_fixtures.py tests/ai -q` (Python 3.12.1) | **67 PASS**, 8 warnings | CI workflow runs only the first three files; `tests/ai` needs to be added to CI (Emirhan/Umut). No Atlas-connected tests. |
| 23 October | `tests/ai/test_schemas_match_openapi.py` | PASS | Pydantic models and anomaly/stage enums compared against `api/openapi.yaml`. |
| 23 October | Docs link check (`docs/ai`, `docs/reports/kaan`) | No broken links | Markdown preview or linter was not run. |

**Unverified / limitations:**
- All PDFs in tests are **synthetic** files generated in memory; layout diversity of real CVs (scanned, multi-column, tabular) was not tested. The 50/200-character thresholds, 30,000 characters, 50% uncertainty, and 70%/30% weights remain uncalibrated assumptions.
- Language detection (`LANGUAGE_UNSUPPORTED`) is not implemented.
- Gemini adapter, rate-limit behavior, embedding, and retry/background job are not implemented; these are outside this week's scope ([personnel plan](../../PERSONEL_PLAN.md): Week 4 job record and error states, Week 5 text extraction and background recording, Week 6 embedding).
- Masking does not capture names and addresses (W2-D09a residual risk). 11-digit numbers failing the national ID checksum may be masked as phone numbers (over-masking, fail-safe direction).
- Setup note: due to compatibility risk with local Python 3.14.5, tests were executed in a Python 3.12 virtual environment (CI also runs 3.12).

## Carry-over items, blockers, and decisions

| Topic | Owner | Next step / target date | Source or evidence |
|---|---|---|---|
| Adding `tests/ai` tests to the CI workflow | Emirhan / Umut | 25 October check | `.github/workflows` (not my file) |
| Installing `pymupdf` dependency in Dockerfile and CI | Emirhan | 25 October check | `backend/requirements.txt` |
| Integrating byte validation with Efe's completion contract | Efe + Kaan | Weeks 4–5 | [OpenAPI](../../../api/openapi.yaml), [decisions.md](../../decisions.md) |
| Gemini adapter, rate limits, and model name | Kaan | Week 5 (PDF/AI implementation) | W2-D08 |
| Embedding generation and Atlas Vector Search index | Kaan + Efe | Week 6 | W2-D04c, G-12 |
| Language detection, retry, and stuck-job scan implementation | Kaan | Weeks 4–5 | W2-D06 |
| PR #22 AI/PDF scope review outcome | Kaan | 25 October check | [decisions.md](../../decisions.md) |

## End-of-week PR and main merge

**PR:** [#23](https://github.com/bufubro-1/HireTrack/pull/23), `kaan_feat` → `main`<br/>
**Requested reviewers:** Efe (API/data), Emirhan (CI/security), Umut (testing); assigned to PR on 23 October 2026<br/>
**Human review and checks:** none yet; not considered approved until review outcomes are recorded on the PR<br/>
**Commit merged to main:** not merged yet

Items requiring shared approval are tracked in the [decisions.md](../../decisions.md) queue.
This report does not record another member's work as completed on their behalf.
