# HireTrack belgeleri

**16 November 2026 — AI-DELIVERY-01:** Efe accepted the [transport and reanalysis implementation directions](decisions.md#ai-delivery-01--transport-and-reanalysis-decisions--16-november-2026) for #99/#100: HTTPX, bounded synthetic verification, separate active/published references, combined result/run status, one active run and a quality-gated 768-dimensional embedding candidate. Emirhan/Kaan review and Barkin's API/UI confirmation remain pending; this record does not establish implementation, authorize live execution or enable the worker.

**14 November 2026 — SDD-01 TA revision:** The [design report](CMPE331/SOFTWARE_DESIGN_REPORT.md) now has a contents list, figure index and 17 embedded PNG diagrams with SVG/source links, including workflow, interview/scorecard, storage and worker module views. [Named decision attribution](decisions.md#sdd-review-01--decision-attribution--14-november-2026) separates responsibility from recorded approval; [verification evidence](design/VERIFICATION.md) is separate from the report narrative. The deployment model follows the already confirmed Stockholm AWS-REGION-01 decision. TA approval and external submission remain pending.

Local integration QA: [INT-01 Docker runbook and setup checkpoint](reports/umut/INT01_DOCKER_RUNBOOK.md) (#79; prerequisite for #80).

Bu dizin, ders teslimlerini, ürün sözleşmelerini ve haftalık çalışma kanıtlarını bir arada tutar. Güncel bir karar için önce aşağıdaki ana kaynağı okuyun; haftalık raporlar yazıldıkları tarihteki durumu gösterir. Bir raporda dalın veya dosyanın anılması, işin `main` dalına alındığı ya da kabul edildiği anlamına gelmez.

## Önce buradan başlayın

**10 November 2026 — SDD-D01:** The user accepted the remaining workflow, authorization, scorecard, S3 integrity/grant, durable outbox/worker, SES sandbox, retention, audit, AI-version and quality design choices. The [dated decision](decisions.md#sdd-d01--accepted-behavior-and-data-design--10-november-2026) and [design report](CMPE331/SOFTWARE_DESIGN_REPORT.md) supersede the corresponding earlier open alternatives; implementation, API alignment and independent team review remain pending.

**10 November 2026 — AWS-MVP-01:** The user accepted a classroom/demo deployment on one EC2 host in Frankfurt: self-hosted frontend/API/worker, AWS public-IP HTTPS, private S3 and Parameter Store SecureString, with Atlas retained in GCP Belgium. USD 160 credit is user-reported; live setup remains unverified. The [current AWS decision](architecture/AWS_TRANSITION.md#aws-mvp-01--accepted-course-demo-design--10-november-2026) supersedes the older open service choices below; [decision ownership](decisions.md#aws-mvp-01--accepted-course-demo-deployment-design--10-november-2026) and the [design report](CMPE331/SOFTWARE_DESIGN_REPORT.md) distinguish approved direction from pending implementation and review.

**6 Kasım 2026 — AWS-DOC-01:** Güncel bulut hedefi AWS'dir; servis seçimi açıktır. [AWS geçiş kaydı](architecture/AWS_TRANSITION.md) servis seçenekleri, sahipler, riskler ve kabul kapılarının ana kaynağıdır. Tarihli GCP raporları geçmiş kanıttır; manuel GCP workflow'u ve GCS upload sözleşmesi henüz AWS'ye uyarlanmadı. AWS dağıtımı doğrulanmış değildir.

**AWS-PLAN-02 — güncel çalışma hedefi:** Kullanıcı AWS kurulumunu **6 Kasım bugün** tamamlamayı hedefliyor; implementasyon sürüyor. [Proje planı](PROJECT_PLAN.md) AWS-01–05 görevlerinin 5–9. hafta tarih, sorumlu, bağımlılık ve kabul kaydıdır; personel planı, WBS ve PERT/Gantt bu takvime bağlıdır. Gerçek servis seçimleri/kurulum/test kanıtı kaydedilmeden hedefler tamamlandı sayılmaz.

Frontend agent continuation: [Frontend handoff](frontend/FRONTEND_HANDOFF.md) records Barkın's scope, current branch/PRs, verification and remaining integration gates. Recheck its dated snapshot before acting. [UI Spec Lite draft PDF](../output/pdf/UI_SPEC_LITE.pdf) is an export; the Markdown source remains authoritative.

| Konu | Ana kaynak | Yardımcı kaynak |
|---|---|---|
| Ders teslimi ve kapsam | [CMPE 331 syllabus](CMPE331/syllabus.md), [Charter](CMPE331/CHARTER.md) | [Gereksinim belirtimi](planning/REQUIREMENTS_SPECIFICATION.md) |
| Ürün davranışı ve yetki | [Gereksinimler](REQUIREMENTS.md), [use case'ler](requirements/USE_CASES.md) | [Analiz](ANALYSIS.md), [OpenAPI](../api/openapi.yaml) |
| Sahiplik ve haftalık hedef | [Personel planı](PERSONEL_PLAN.md), [güncel AWS görev ve hafta planı](PROJECT_PLAN.md) | [WBS](planning/WBS.md); [tarihsel 4. hafta planı](reports/weekly_plan/WEEK_04_PLAN.md) |
| Ortak karar ve PR incelemesi | [Açık karar ve inceleme kuyruğu](decisions.md) | [Haftalık rapor şablonu](reports/WEEKLY_REPORT_TEMPLATE.md) |
| AWS geçişi ve açık servis kararları | [AWS geçiş kaydı](architecture/AWS_TRANSITION.md) | [Charter](CMPE331/CHARTER.md), [personel planı](PERSONEL_PLAN.md) |
| Tarihler ve bağımlılıklar | [PERT ağı](CMPE331/pert_chart.plantuml), [Gantt çizelgesi](CMPE331/gantt_chart.plantuml) | [Proje planı karar özeti](PROJECT_PLAN.md) |
| Son durum ve devreden işler | [3. hafta kapanışı](reports/closure/WEEK_03_CLOSURE_2026-10-25.md) | [2. hafta kapanışı](reports/closure/WEEK_02_CLOSURE_2026-10-18.md) |

Takvim için `CMPE331/pert_chart.plantuml` ve `CMPE331/gantt_chart.plantuml`
esas alınır. `PROJECT_PLAN.md`, AWS-01–05 tarih/önkoşul/kabul tablosunu ve önceki takvim kararını açıklar.
Kabul ve dış teslim kanıtı için ilgili tarihli rapora bakın.

## Ders çıktıları ve analiz

- **Software design — SDD-01:** [Software Design Report](CMPE331/SOFTWARE_DESIGN_REPORT.md) and [editable UML models and rendering guide](design/README.md) cover component/deployment architecture, implementation and target class models, all eight use-case sequences, and NFR design decisions. Human review is pending; design coverage does not imply implemented features or verified AWS deployment.
- **Gereksinim tanımı:** [Gereksinimler](REQUIREMENTS.md), [use case tanımları](requirements/USE_CASES.md), [use case diyagramı](requirements/USE_CASE_DIAGRAM.puml), [gereksinim belirtimi](planning/REQUIREMENTS_SPECIFICATION.md) ve [gereksinim mühendisliği planı](planning/REQUIREMENTS_ENGINEERING_PLAN.md).
- **UC-06 QA scope — #105:** [Recruiter read-scope guidance](requirements/UC06_SCOPE_GUIDANCE.md) retains the existing single-organization role policy and specifies the explicit BDD correction, preserved denial/filter checks and required corrected-SHA evidence. Umut's QA review and implementation remain pending.
- **Analiz girdileri:** [Veri, rol ve API analizi](ANALYSIS.md), [workflow kapsamı](reports/oguzhan/WEEK_01_SCOPE.md), [2. hafta workflow analizi](reports/oguzhan/WEEK_02_WORKFLOW.md), [frontend kullanıcı akışları](frontend/FRONTEND_USER_FLOWS.md), [mockup açıklaması](frontend/MOCKUP_BRIEF.md) ve [UI Spec Lite](frontend/UI_SPEC_LITE.md).
- **Analiz raporu:** [Gereksinim analiz raporu](CMPE331/REQUIREMENTS_ANALYSIS_REPORT.md) ve [model kaynakları](analysis/) bu çalışma ağacındadır. 18 Ekim [kapanış raporu](reports/closure/WEEK_02_CLOSURE_2026-10-18.md) o tarihteki dal durumunu kaydeder; güncel dal ve kabul durumu ayrıca doğrulanır.
- **Ders planı diyagramları:** [PERT](CMPE331/pert_chart.plantuml) ve [Gantt](CMPE331/gantt_chart.plantuml) takvim bazı olarak korunur. Güncel hedef [AWS yetenek diyagramıdır](design/arch/TARGET_DEPLOYMENT.puml); [GCP bulut mimarisi](reports/emirhan/EMIRHAN_CLOUD_ARCHITECTURE.puml) tarihsel tasarımdır. Önceden üretilmiş analiz SVG/PDF çıktıları AWS geçişini yansıtmaz; güncel model kaynakları için [analiz indeksi](analysis/README.md) okunur.

## Haftalık çalışma ve kanıt

PM, pazar entegrasyonu ve haftalık değerlendirme için kök
[KONTROL.md](../KONTROL.md) talimatını **“KONTROL.md'yi uygula”** diyerek
çalıştırabilir. PR ve kişi dalları önce `docs/weekly-pm-control` entegrasyon
dalında toplanır; kontroller, kapanış raporu, gelecek hafta planı ve backlog
bu dalda hazırlanır. Sonuç PM'nin açık son onayından sonra PR ile `main`e
alınır; entegrasyon dalı korunur.
Issue/Project güncellemeleri ve ekip içi reviewer istekleri bu akışa dahildir;
açık kişi PR'larının entegrasyon dalına merge'i PM'nin PR bazındaki kararını,
`main`e aktarım ise ayrı toplu onayını bekler.

Gelecek haftanın görevlerini [haftalık backlog şablonuyla](reports/WEEKLY_BACKLOG_TEMPLATE.md)
`reports/backlog/WEEK_XX_BACKLOG.md` altında tutun. PM ekip planı hedef ve
öncelikleri, backlog ise aynı görev ID'leriyle kabul/test ayrıntıları, efor,
bağımlılık ve GitHub kanıtlarını taşır. Kişisel raporlar için
[haftalık rapor şablonunu](reports/WEEKLY_REPORT_TEMPLATE.md) kullanın.

| Dönem | Plan ve sahip kayıtları | Kapanış / test kanıtı |
|---|---|---|
| 1. hafta | [Backlog](reports/backlog/WEEK_01_BACKLOG.md), [workflow kapsamı](reports/oguzhan/WEEK_01_SCOPE.md) | [Kapanış](reports/closure/WEEK_01_CLOSURE_REPORT.md), [QA raporu](reports/umut/WeekOneReport.md) |
| 2. hafta | [Efe](reports/efe/WEEK_02_EFE.md), [Barkın](reports/barkin/WEEK_02_BARKIN.md), [Oğuzhan](reports/oguzhan/WEEK_02_WORKFLOW.md), [Kaan](reports/kaan/WEEK_02_DECISIONS.md), [Emirhan](reports/emirhan/EMIRHAN_WEEK_02.md) | [16 Ekim ekip durumu](reports/backlog/WEEK_02_TEAM_STATUS_2026-10-16.md), [18 Ekim kapanış](reports/closure/WEEK_02_CLOSURE_2026-10-18.md), [QA izlenebilirliği](reports/umut/WeekTwoTraceability.md) |
| 3. hafta | [Başlama ve kabul planı](reports/weekly_plan/WEEK_03_PLAN.md), [Efe](reports/efe/WEEK_03_REPORT.md), [Oğuzhan](reports/oguzhan/WEEK_03_REPORT.md), [Barkın](reports/barkin/WEEK_03_REPORT.md), [Kaan](reports/kaan/WEEK_03_REPORT.md), [Umut QA](reports/umut/WeekThreeQAReport.md) | [25 Ekim kapanışı](reports/closure/WEEK_03_CLOSURE_2026-10-25.md); Kaan raporu entegrasyonda, main aktarımı bekliyor; Emirhan 3. hafta raporu doğrulanamadı. |
| 4. hafta | [Ekip planı](reports/weekly_plan/WEEK_04_PLAN.md), [backlog](reports/backlog/WEEK_04_BACKLOG.md) | 1 Kasım kontrolünde gerçek kanıtla güncellenecek. |
| 5. hafta | [Efe başvuru/upload raporu](reports/efe/WEEK_05_REPORT.md), [inceleme paketi](reports/efe/W5_REVIEW_HANDOFF.md), [personel hedefleri](PERSONEL_PLAN.md) | Yerel uygulama/test kanıtı; AWS-02 canlı kabul ve ortak karar kapıları açık. |
| 5–9. hafta | [Güncel proje/AWS görev planı](PROJECT_PLAN.md), [personel hedefleri](PERSONEL_PLAN.md) | AWS-01 6 Kasım kurulum hedefi; sonraki haftalar AWS-02–05 ile izlenir. Gerçek kişi/hafta kabul kanıtı ilgili sahibin raporunda izlenir. |

Her ekip üyesi haftalık planını işe başlamadan önce
`reports/<isim>/WEEK_XX_REPORT.md` altında açar ve çalıştıkça günceller.
[Rapor şablonunu](reports/WEEKLY_REPORT_TEMPLATE.md) kullanın; klasör adları
ve zorunlu kanıt alanları kök [AGENTS.md](../AGENTS.md) dosyasındadır. Önceki
haftaların konu bazlı raporları tarihsel kanıt olarak kalır.

## Uygulama başvuruları

- **Canonical audit — AUDIT-DELIVERY-01 / #89:** [PM decisions and delivery handoff](architecture/CANONICAL_AUDIT_DELIVERY.md) records bounded independent materialization, stable and legacy identities, explicit management-command actors and visible per-event failures. Emirhan/Kaan/Umut review, implementation and runtime acceptance remain pending.
- **Initial administrator — DEL-08-01 / #84:** [Operator procedure and index/privilege handoff](operations/ADMIN_BOOTSTRAP.md). Local command and synthetic verification are separate from authorized runtime provisioning and independent acceptance.
- **EC2 release — #102 / #75:** [Release composition, secret delivery and verification runbook](operations/EC2_RELEASE_RUNBOOK.md). Draft procedure; deployment and acceptance remain separately authorized.
- **Runtime index readiness — DEL-08 / #75:** [Controlled setup and read-only HTTP checks](operations/RUNTIME_INDEX_SETUP.md). Prepare the fixed manifest before opening application/candidate routes; setup and live permission acceptance remain separate.
- **Synthetic cleanup — AWS-SHARED-05 / #146:** [API write quiescence and evidence gates](operations/CLEANUP_API_QUIESCENCE.md) covers ingress, API drain, and datastore settlement before inventory.
- **Staging deployment record — DEL-08-05 / #144:** [#141 storage and #156 runtime-host stacks, 18 November 2026](operations/STAGING_DEPLOYMENT_RECORD.md). Change sets, pinned sources, outputs, simulated runtime permissions and open handoffs; not release or runtime acceptance.
- **Candidate own-status runtime — DEL-09-05 / #127:** [SES composition and operator handoff](operations/CANDIDATE_ACCESS_RUNTIME.md). Explicit opt-in, reviewed secrets/SES/index/proxy inputs and independent live acceptance remain separate from offline runtime tests.
- **Synthetic cleanup operating procedure — AWS-SHARED-05 / #146:** [Fence, settlement, inventory, deletion and operator access](operations/CLEANUP_OPERATING_PROCEDURE.md). A proposal; identity creation, cleanup execution and independent verification remain separately approved.
- **Frontend:** [API entegrasyon rehberi](frontend/FRONTEND_API_INTEGRATION.md), [kullanıcı akışları](frontend/FRONTEND_USER_FLOWS.md), [tasarım özeti](frontend/MOCKUP_BRIEF.md), [UI Spec Lite](frontend/UI_SPEC_LITE.md).
- **AI/PDF:** [Güvenlik ve veri sınırları](ai/AI_PDF_BOUNDARIES.md), [profil ve assessment şeması](ai/PROFILE_ASSESSMENT_SCHEMA.md), [2. hafta kararları](reports/kaan/WEEK_02_DECISIONS.md).
- **DevOps:** [Bulut mimarisi](reports/emirhan/EMIRHAN_CLOUD_ARCHITECTURE.md), [CI ve kalite planı](reports/emirhan/EMIRHAN_CI_QUALITY_PLAN.md), [OIDC staging yönergesi](reports/emirhan/EMIRHAN_OIDC_RUNBOOK.md), [Project backlog aktarım verisi](planning/PROJECT_BACKLOG_IMPORT.json).
- **SES notifications — NOTIFY-DELIVERY-01 / #90:** [PM decisions and runtime handoff](architecture/SES_NOTIFICATION_DELIVERY.md) records separate code/status senders, an independent same-host notification process, explicit acceptance/unknown states and audited operator reconciliation. Emirhan's review, API/UI alignment, implementation and live acceptance remain pending.
- **AWS-02 teknik inceleme:** [Emirhan upload/worker karar paketi](architecture/AWS_UPLOAD_WORKER_REVIEW.md); W5 kod PR #57 ve ortak karar PR #55 ile ilişkili, canlı kabul bekliyor.
- **Test:** [1. hafta QA](reports/umut/WeekOneReport.md) ve [2. hafta gereksinim/test izlenebilirliği](reports/umut/WeekTwoTraceability.md).

Dosya adında üye adı bulunan belgeleri ve sahibi açıkça belirtilmiş haftalık
durum, karar, QA veya workflow kayıtlarını `reports/<isim>/` altında tutun.
Frontend akış, tasarım ve entegrasyon çıktıları `frontend/` altında; kişisel
haftalık raporlar üye klasöründe; [backlog](reports/backlog/) ve
[kapanış](reports/closure/) kayıtları kendi klasörlerinde kalır. Gereksinim
belirtimi `planning/`, analiz raporu `CMPE331/`, ekip durum raporları
`reports/` altındadır.
Tarihli raporları geçmiş kayıt olarak koruyun. Güncel karar veya açık iş
değiştiğinde ilgili ana plan/sözleşmeyi ve bu dizindeki yönlendirmeyi birlikte
güncelleyin.
