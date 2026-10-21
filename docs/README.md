# HireTrack belgeleri

Bu dizin, ders teslimlerini, ürün sözleşmelerini ve haftalık çalışma kanıtlarını bir arada tutar. Güncel bir karar için önce aşağıdaki ana kaynağı okuyun; haftalık raporlar yazıldıkları tarihteki durumu gösterir. Bir raporda dalın veya dosyanın anılması, işin `main` dalına alındığı ya da kabul edildiği anlamına gelmez.

## Önce buradan başlayın

| Konu | Ana kaynak | Yardımcı kaynak |
|---|---|---|
| Ders teslimi ve kapsam | [CMPE 331 syllabus](CMPE331/syllabus.md), [Charter](CMPE331/CHARTER.md) | [Gereksinim belirtimi](reports/REQUIREMENTS_SPECIFICATION.md) |
| Ürün davranışı ve yetki | [Gereksinimler](REQUIREMENTS.md), [use case'ler](requirements/USE_CASES.md) | [Analiz](ANALYSIS.md), [OpenAPI](../api/openapi.yaml) |
| Sahiplik ve haftalık hedef | [Personel planı](PERSONEL_PLAN.md), [3. hafta planı](WEEK_03_PLAN.md) | [WBS](planning/WBS.md) |
| Tarihler ve bağımlılıklar | [PERT/Gantt planı](PERT_GANTT_PLAN.md) | [Proje planı karar özeti](PROJECT_PLAN.md), [ders diyagramları](CMPE331/) |
| Son durum ve devreden işler | [2. hafta kapanışı](reports/WEEK_02_CLOSURE_2026-10-18.md) | [2. hafta ekip durumunun tarihsel kaydı](reports/WEEK_02_TEAM_STATUS_2026-10-16.md) |

Takvimde `PERT_GANTT_PLAN.md` esas alınır. `PROJECT_PLAN.md`, önceki çizelgeden bu karara geçişi açıklar. Kabul ve dış teslim kanıtı için ilgili tarihli rapora bakın.

## Ders çıktıları ve analiz

- **Gereksinim tanımı:** [Gereksinimler](REQUIREMENTS.md), [use case tanımları](requirements/USE_CASES.md), [use case diyagramı](requirements/USE_CASE_DIAGRAM.puml), [gereksinim belirtimi](reports/REQUIREMENTS_SPECIFICATION.md) ve [gereksinim mühendisliği planı](planning/REQUIREMENTS_ENGINEERING_PLAN.md).
- **Analiz girdileri:** [Veri, rol ve API analizi](ANALYSIS.md), [workflow kapsamı](workflow/WEEK_01_SCOPE.md), [2. hafta workflow analizi](workflow/WEEK_02_WORKFLOW.md), [frontend kullanıcı akışları](FRONTEND_USER_FLOWS.md), [mockup açıklaması](analysis/frontend/MOCKUP_BRIEF.md) ve [UI Spec Lite](analysis/frontend/UI_SPEC_LITE.md).
- **Analiz raporu:** 18 Ekim [kapanış raporu](reports/WEEK_02_CLOSURE_2026-10-18.md), rapor ve model kaynaklarının `docs/requirements-analysis-models` dalında olduğunu kaydeder. Daldaki dosyalar bu dizinde bulunana kadar onları `main` teslimi olarak göstermeyin.
- **Ders planı diyagramları:** [PERT](CMPE331/pert_chart.plantuml), [Gantt](CMPE331/gantt_chart.plantuml) ve [bulut mimarisi](planning/EMIRHAN_CLOUD_ARCHITECTURE.puml).

## Haftalık çalışma ve kanıt

| Dönem | Plan ve sahip kayıtları | Kapanış / test kanıtı |
|---|---|---|
| 1. hafta | [Backlog](WEEK_01_BACKLOG.md), [workflow kapsamı](workflow/WEEK_01_SCOPE.md) | [Kapanış](reports/WEEK_01_CLOSURE_REPORT.md), [QA raporu](qa/WeekOneReport.md) |
| 2. hafta | [Efe](WEEK_02_EFE.md), [Barkın](WEEK_02_BARKIN.md), [Oğuzhan](workflow/WEEK_02_WORKFLOW.md), [Kaan](ai/WEEK_02_DECISIONS.md), [Emirhan](planning/EMIRHAN_WEEK_02.md) | [16 Ekim ekip durumu](reports/WEEK_02_TEAM_STATUS_2026-10-16.md), [18 Ekim kapanış](reports/WEEK_02_CLOSURE_2026-10-18.md), [QA izlenebilirliği](qa/WeekTwoTraceability.md) |
| 3. hafta | [Başlama ve kabul planı](WEEK_03_PLAN.md) | Kanıtlar işlendikçe tarihli kayıtlara eklenir. |

Her ekip üyesi haftalık gerçekleşen işlerini `reports/<isim>/WEEK_XX_REPORT.md`
altında kaydeder. Klasör adları ve zorunlu kanıt alanları kök
[AGENTS.md](../AGENTS.md) dosyasındadır. İlk kişi bazlı 3. hafta kaydı:
[Efe raporu](reports/efe/WEEK_03_REPORT.md). Önceki haftaların konu bazlı
raporları tarihsel kanıt olarak kalır.

## Uygulama başvuruları

- **Frontend:** [API entegrasyon rehberi](FRONTEND_API_INTEGRATION.md), [kullanıcı akışları](FRONTEND_USER_FLOWS.md), [tasarım özeti](analysis/frontend/MOCKUP_BRIEF.md), [UI Spec Lite](analysis/frontend/UI_SPEC_LITE.md).
- **AI/PDF:** [Güvenlik ve veri sınırları](ai/AI_PDF_BOUNDARIES.md), [profil ve assessment şeması](ai/PROFILE_ASSESSMENT_SCHEMA.md), [2. hafta kararları](ai/WEEK_02_DECISIONS.md).
- **DevOps:** [Bulut mimarisi](planning/EMIRHAN_CLOUD_ARCHITECTURE.md), [CI ve kalite planı](planning/EMIRHAN_CI_QUALITY_PLAN.md), [OIDC staging yönergesi](planning/EMIRHAN_OIDC_RUNBOOK.md), [Project backlog aktarım verisi](planning/PROJECT_BACKLOG_IMPORT.json).
- **Test:** [1. hafta QA](qa/WeekOneReport.md) ve [2. hafta gereksinim/test izlenebilirliği](qa/WeekTwoTraceability.md).

Yeni bir belge eklerken onu uygun konu klasörüne koyun; tarihli raporları geçmiş kayıt olarak koruyun. Güncel karar veya açık iş değiştiğinde ilgili ana plan/sözleşmeyi ve bu dizindeki yönlendirmeyi birlikte güncelleyin.
