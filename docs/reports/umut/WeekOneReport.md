# HireTrack — Week 1 QA Report

**Task:** W1-07 — Week 1 Quality Check
**QA Owner:** Umut Ergin Kaya
**Date:** 07 October 2026
**Branch:** `umut_feat`
**Result:** PASS

## 1. Scope

Under the W1-07 acceptance criteria, the following checks were executed:

- Validation of local Markdown links
- Syntax and render validation of Mermaid diagrams
- Validation of the OpenAPI contract against YAML and OpenAPI standards
- Verification of Owner, Acceptance Criteria, and Evidence fields across Week 1 backlog issue rows

In addition, existing backend tests and the health/docs endpoints in the development environment were verified.

## 2. Test Results

| Check | Result | Evidence |
|---|---|---|
| Local Markdown links | PASS | Broken local link: 0 |
| Mermaid diagrams | PASS | 5/5 diagrams successfully rendered with Mermaid CLI 12.0.0 |
| OpenAPI YAML syntax | PASS | YAML parsed successfully |
| OpenAPI specification | PASS | Redocly CLI validation: valid, 0 errors, 2 warnings |
| Week 1 backlog fields | PASS | 7/7 issues contain Owner, Acceptance Criteria and Evidence |
| Existing backend Pytest suite | PASS | 2 passed, 1 warning |
| Swagger docs | PASS | `GET /docs` → HTTP 200 |
| Generated OpenAPI document | PASS | `GET /openapi.json` → HTTP 200 |

## 3. Validation Commands

### Markdown local links

Using PowerShell, local links in Markdown files were validated with `Test-Path`, excluding `.venv`, `.pytest_cache`, `node_modules`, and `.git`.

Result:

```text
PASS: Tum local Markdown linkleri gecerli.
```

### Mermaid

A total of 5 Mermaid blocks were found in the repository:

- `docs/ANALYSIS.md`: 1
- `docs/PERT_GANTT_PLAN.md`: 2
- `docs/PROJECT_PLAN.md`: 2

Mermaid CLI:

```powershell
npx.cmd -y @mermaid-js/mermaid-cli --version
```

Version:

```text
12.0.0
```

All five diagrams were extracted into temporary `.mmd` files and tested for SVG rendering with Mermaid CLI.

Result:

```text
PASS: Mermaid 1
PASS: Mermaid 2
PASS: Mermaid 3
PASS: Mermaid 4
PASS: Mermaid 5

PASS: Tum 5 Mermaid diyagrami gecerli.
```

### OpenAPI YAML syntax

```powershell
.\backend\.venv\Scripts\python.exe -c "import yaml; yaml.safe_load(open('api/openapi.yaml', encoding='utf-8')); print('PASS: openapi.yaml YAML syntax valid')"
```

Result:

```text
PASS: openapi.yaml YAML syntax valid
```

### OpenAPI specification lint

```powershell
npx.cmd -y @redocly/cli lint api/openapi.yaml
```

Result:

```text
api\openapi.yaml: validated
Woohoo! Your API description is valid.
You have 2 warnings.
```

No OpenAPI validation errors were reported.

### Backend tests

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Result:

```text
2 passed, 1 warning
```

## 4. Backlog Field Validation

Rows W1-01 through W1-07 in `docs/WEEK_01_BACKLOG.md` were inspected.

| Field | Result |
|---|---|
| Owner | PASS — 7/7 |
| Acceptance Criteria | PASS — 7/7 |
| Evidence | PASS — 7/7 |

## 5. QA Observations

### OBS-01 — OpenAPI lint warnings

While the OpenAPI contract is valid, Redocly reported two warnings:

1. The `info.license` object does not contain a `url` or `identifier` field.
2. The `/health` operation does not define a `4XX` response.

**Severity:** Low
**W1-07 impact:** Non-blocking

### OBS-02 — Planning document inconsistency

An inconsistency was observed between `docs/PERT_GANTT_PLAN.md` and `docs/PROJECT_PLAN.md` regarding the plan start date and critical path.

- `PERT_GANTT_PLAN.md`: plan start date 5 October 2026; critical path `A → B → C → D → F → H → I`
- `PROJECT_PLAN.md`: plan start date 6 October 2026; critical path `A → B → C → D → E → G → H`

Aligning the documents around a single canonical plan is recommended.

**Severity:** Medium
**W1-07 impact:** Non-blocking for syntax validation; documentation consistency follow-up recommended.

### OBS-03 — Development database health

While the development backend was running, the `/v1/health` endpoint returned HTTP 200 with the following response:

```json
{
  "status": "degraded",
  "database": {
    "status": "unavailable"
  }
}
```

`/docs` and `/openapi.json` were accessible with HTTP 200.

This finding should be forwarded to the backend team for an environment/database connectivity check. No secret information such as credentials or connection strings was observed in the health response.

**Severity:** Environment / integration observation
**W1-07 impact:** Non-blocking for documentation validation.

### OBS-04 — Test dependency deprecation warning

While running Pytest, a deprecation warning related to `httpx` usage in FastAPI/Starlette `TestClient` was observed. The test outcome was unaffected (`2 passed`).

**Severity:** Low
**W1-07 impact:** Non-blocking

## 6. Acceptance Decision

W1-07 acceptance criteria have been satisfied:

- Markdown links validated — PASS
- Mermaid diagrams validated — PASS (5/5)
- OpenAPI validated — PASS (0 errors, 2 non-blocking warnings)
- Owner / Acceptance / Evidence fields on issue rows validated — PASS (7/7)

**Final QA Result: PASS**

Non-blocking observations requiring follow-up should be forwarded to the respective team members and issues.
