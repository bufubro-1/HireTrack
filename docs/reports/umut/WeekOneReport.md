# HireTrack — Week 1 QA Report

**Task:** W1-07 — Hafta 1 Kalite Kontrolü  
**QA Owner:** Umut Ergin Kaya  
**Date:** 07 October 2026  
**Branch:** `umut_feat`  
**Result:** PASS

## 1. Scope

W1-07 acceptance criteria kapsamında aşağıdaki kontroller gerçekleştirildi:

- Markdown yerel bağlantılarının doğrulanması
- Mermaid diyagramlarının syntax/render doğrulaması
- OpenAPI sözleşmesinin YAML ve OpenAPI standardı açısından doğrulanması
- Hafta 1 backlog issue satırlarında Owner, Acceptance Criteria ve Evidence alanlarının kontrolü

Ek olarak mevcut backend testleri ve geliştirme ortamındaki health/docs endpointleri kontrol edildi.

## 2. Test Results

| Check | Result | Evidence |
|---|---|---|
| Local Markdown links | PASS | Broken local link: 0 |
| Mermaid diagrams | PASS | 5/5 diagram successfully rendered with Mermaid CLI 12.0.0 |
| OpenAPI YAML syntax | PASS | YAML parsed successfully |
| OpenAPI specification | PASS | Redocly CLI validation: valid, 0 errors, 2 warnings |
| Week 1 backlog fields | PASS | 7/7 issues contain Owner, Acceptance Criteria and Evidence |
| Existing backend Pytest suite | PASS | 2 passed, 1 warning |
| Swagger docs | PASS | `GET /docs` → HTTP 200 |
| Generated OpenAPI document | PASS | `GET /openapi.json` → HTTP 200 |

## 3. Validation Commands

### Markdown local links

PowerShell ile `.venv`, `.pytest_cache`, `node_modules` ve `.git` dışarıda bırakılarak Markdown dosyalarındaki yerel bağlantılar `Test-Path` ile doğrulandı.

Result:

```text
PASS: Tum local Markdown linkleri gecerli.
```

### Mermaid

Repository içinde toplam 5 Mermaid bloğu bulundu:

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

Beş diyagram geçici `.mmd` dosyalarına çıkarıldı ve Mermaid CLI ile SVG render testi gerçekleştirildi.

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

`docs/WEEK_01_BACKLOG.md` içindeki W1-01 — W1-07 satırları incelendi.

| Field | Result |
|---|---|
| Owner / Sahip | PASS — 7/7 |
| Acceptance Criteria / Kabul kriteri | PASS — 7/7 |
| Evidence / Kanıt alanı | PASS — 7/7 |

## 5. QA Observations

### OBS-01 — OpenAPI lint warnings

OpenAPI sözleşmesi geçerli olmakla birlikte Redocly iki warning bildirdi:

1. `info.license` nesnesinde `url` veya `identifier` alanı bulunmuyor.
2. `/health` operasyonunda bir `4XX` response tanımı bulunmuyor.

**Severity:** Low  
**W1-07 impact:** Non-blocking

### OBS-02 — Planning document inconsistency

`docs/PERT_GANTT_PLAN.md` ve `docs/PROJECT_PLAN.md` arasında plan başlangıcı ve kritik yol açısından tutarsızlık gözlemlendi.

- `PERT_GANTT_PLAN.md`: plan başlangıcı 5 Ekim 2026; kritik yol `A → B → C → D → F → H → I`
- `PROJECT_PLAN.md`: plan başlangıcı 6 Ekim 2026; kritik yol `A → B → C → D → E → G → H`

Dokümanların tek kanonik plan üzerinde hizalanması önerilir.

**Severity:** Medium  
**W1-07 impact:** Non-blocking for syntax validation; documentation consistency follow-up recommended.

### OBS-03 — Development database health

Development backend çalışırken `/v1/health` endpointi HTTP 200 döndürdü ancak response:

```json
{
  "status": "degraded",
  "database": {
    "status": "unavailable"
  }
}
```

şeklindeydi. `/docs` ve `/openapi.json` HTTP 200 ile erişilebildi.

Bu bulgu environment/database connectivity kontrolü için backend ekibine iletilmelidir. Health response içinde credential/connection string gibi secret bilgi gözlemlenmedi.

**Severity:** Environment / integration observation  
**W1-07 impact:** Non-blocking for documentation validation.

### OBS-04 — Test dependency deprecation warning

Pytest çalıştırılırken FastAPI/Starlette TestClient tarafında `httpx` kullanımıyla ilgili bir deprecation warning gözlemlendi. Test sonucu etkilenmedi (`2 passed`).

**Severity:** Low  
**W1-07 impact:** Non-blocking

## 6. Acceptance Decision

W1-07 acceptance criteria karşılanmıştır:

- Markdown bağlantıları doğrulandı — PASS
- Mermaid diyagramları doğrulandı — PASS (5/5)
- OpenAPI doğrulandı — PASS (0 errors, 2 non-blocking warnings)
- Issue satırlarında Owner / Acceptance / Evidence alanları doğrulandı — PASS (7/7)

**Final QA Result: PASS**

Takip gerektiren non-blocking observation'lar ilgili ekip üyelerine/issue'lara aktarılmalıdır.
