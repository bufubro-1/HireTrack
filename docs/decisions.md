# HireTrack — ortak karar ve inceleme kuyruğu

**Son yerel tarama:** 25 Ekim 2026<br/>
**Durum:** Aşağıdaki maddeler kaynak belgelerde açık olarak kayıtlıdır. Bu liste
hiçbir önerinin ortak onaylandığı veya bir PR reviewer'ının GitHub'da atandığı
anlamına gelmez.

Ortak kararlar ve bekleyen insan incelemeleri, bunlara bağlı uygulama işlerinden
önce ele alınır. PM haftalık kontrolünde önceliği ve hedef tarihi netleştirir.
Bir madde ancak tarihli karar/inceleme bağlantısı, etkilenen sözleşme veya test
güncellemesi ve ilgili sahiplerin onayı kaydedildiğinde kapatılır.

## SDD-D01 — Accepted behavior and data design — 10 November 2026

**Source / authority:** The user explicitly accepted the ten recommendations
from the final design discussion, following AWS-MVP-01. This is user approval
of the report's target design, not a claim of independent owner review, working
code, changed OpenAPI, configured providers or deployment. No conversation
permalink is available. Earlier dated alternatives and decisions remain below;
this record resolves the selected report-level questions prospectively.

| Area | Accepted target design | Rationale / boundary |
|---|---|---|
| Pipeline | `Applied -> Screened/Rejected`; `Screened -> Technical Interview/Rejected`; `Technical Interview -> Offer/Rejected`; no exits from `Offer`/`Rejected` | Six forward human transitions, no skipping/reopening. Replay of the same operation creates no additional effects; a competing state change returns target `409`, an invalid state pair `422`. AI and scorecards never initiate transitions. |
| Roles | Recruiter manages organization jobs/applications and alone assigns interviewers. Hiring manager reads the single organization's applications but transitions only applications for jobs explicitly assigned to that manager. Interviewer access is assignment-scoped, with own scorecard submission. Administrator has identity/role management and audited administrative reads, no pipeline transitions. Candidate has verified own-status access, no AI results. | Separate read scope from decision authority. Relevant-job assignment is checked server-side. This resolves the earlier UC-05 assignment conflict for the target report; source contracts still need later alignment. |
| Scorecard | Fixed criteria: technical knowledge, problem solving, solution reasoning and technical communication; integer 1–5 plus short written justification per criterion. Draft editable; submitted version immutable. Recruiter-authorized reopening creates a new version and preserves the old. | Predictable demo/review schema. No automatic hiring threshold or newly invented aggregate score. |
| Upload | Direct private S3 upload; unique object key, signed create-only condition and S3 versioning. Verify actual size/MIME/PDF signature/SHA-256 and persist the exact verified VersionId for worker reads. Upload-start secret 30 minutes from application creation; URL 10 minutes and completion token 15 minutes from initiation. | Grants are application/object-scoped and stored as hashes. URL reuse is not single-use authorization. Existing GCS wire fields remain unchanged pending a separate implementation task. |
| Durable work / outbox | Persist the verified reference and pending work intent atomically in the owning application document. Worker uses a renewable time-bound claim and rejects stale ownership. Transition state and audit/notification intents share an atomic owning-document write; dispatchers materialize canonical records using stable event IDs. | Single-document atomicity without adding a queue service. Interrupted work is reclaimed; repeated work must not create duplicate results/events. Lease timing and executable schema remain implementation details. |
| Notifications | One event per successful allowed human transition. Use SES sandbox with verified sender and demo recipients. Message contains status and safe tracking information only. At most two retries after an initial attempt, only when failure is known; ambiguous acceptance is visible and held for human reconciliation. | No domain purchase required for verified email identities. Sandbox is a restricted demo boundary, not unrestricted applicant delivery. Provider failure never reverses a human transition. |
| Retention / candidate access | Delete synthetic application data 30 days after the final course demo, including PDFs/versions, profile, embedding, scorecards and related notification/audit data. Keep course documentation and sanitized test evidence separately. Own-status email code: 10 minutes, at most 5 incorrect attempts; own-read token: 15 minutes. | Record the final-demo date before scheduling deletion. Real-candidate policy is not approved. Codes/tokens are hashed, scoped, never logged; application ID alone grants no access. |
| Audit | Separate append-only `audit_records` is the target canonical query source; embedded outbox entries are delivery intents. Preserve existing embedded `_audit` history; do not silently rewrite it. | Actor/action/time/entity/safe references and AI versions only. Normal operations cannot edit audit; authorized retention deletion is separate. |
| AI / result versions | Target `gemini-3.6-flash` and text embedding `gemini-embedding-001`, retaining synthetic-only use. Every reanalysis creates a new run/assessment version. Default display is the last successful assessment with date/version and separate visible status of any newer failed/pending run. | No silent stale-result presentation. Account quota/access and TR/EN adequacy remain untested. Deterministic `score_v1`, advisory output and uncertainty rules are preserved. |
| Delivery / quality | ECR image registry; CloudWatch Logs with 14-day retention; first administrator through a one-time management command, no public signup/default password. Metadata API performance target: p95 <= 1 second with 10 concurrent users for 5 minutes; AI processing measured separately. | Accepted design choices/targets, not installed services, executed commands or achieved measurements. |

**Owner reviews / follow-up:** Efe coordinates product/API/data; Oğuzhan reviews
roles/workflow/scorecards, Kaan AI/worker/versions, Emirhan cloud/security/cost,
Barkın UI states and Umut negative/failure/acceptance scenarios. Their review is
not inferred from this conversation. The [Software Design Report](CMPE331/SOFTWARE_DESIGN_REPORT.md)
and [design models](design/README.md) carry the current design. Numeric limits
and SES/ECR/CloudWatch choices here supersede the corresponding open items in
AWS-MVP-01 for this report. Existing requirements, OpenAPI, historical personal
reports and remediation checkboxes are unchanged; contract alignment and all
implementation/live acceptance remain separate work.

## AWS-MVP-01 — Accepted course-demo deployment design — 10 November 2026

**Later design resolution:** SDD-D01 above supplies the subsequently approved
provider/registry/logging choices and behavior/security policies. The following
record preserves what was accepted at the earlier AWS-only discussion.

**Decision source:** The user reported **USD 160 in AWS credits**, confirmed
classroom/demo-only operation, and identified the existing Atlas location as
**GCP / Belgium (`europe-west1`)**. The user then accepted the revised deployment
recommendations and explicitly confirmed **self-hosting through an AWS public
IP address**. These are user-approved design choices, not independent team
review, verified credit eligibility, resource provisioning or live acceptance.
No direct conversation permalink is available.

**Accepted target:** One AWS EC2 host runs the Dockerized FastAPI API, built
React frontend and a separate PDF/AI worker. Frontend `/` and API `/v1` share
one public-IP HTTPS origin; purchasing a domain is unnecessary. Frankfurt
(`eu-central-1`) is selected, with a **2 vCPU / 4 GiB RAM starting candidate**
subject to rehearsal measurements, account availability and a cost estimate.
Use private S3 for PDFs, Parameter Store `SecureString` for runtime secrets,
MongoDB-backed durable job records for the separate worker, and GitHub Actions
with OIDC and version-identifiable container images. Retain Atlas in GCP Belgium;
connect using TLS, a scoped database user and an explicitly allowed stable
server egress IP. There is no Atlas migration or cross-cloud VPC peering decision.

**Operating boundary:** Run the host for rehearsals/classes rather than promise
continuous availability. A single host is an accepted demo tradeoff; persisted
jobs must survive restarts and be safely reclaimed without duplicate runs.
Public-IP HTTPS requires a publicly trusted IP certificate and automated
renewal. The reverse proxy/ACME client, exact IP allocation, instance SKU,
budget/credit expiry and eligibility, image registry, log service/retention,
grant lifetimes and operational limits still need implementation detail or
owner confirmation. Earlier numeric suggestions are not automatically policy.
The existing GCS API draft and deployment workflow still need reviewed AWS
adaptation; no current endpoint, header or CI behavior is changed here.

**Ownership / next evidence:** Efe coordinates/API/data; Emirhan owns cloud,
security and cost feasibility; Barkın reviews same-origin frontend; Kaan
reviews worker/PDF integrity; Umut verifies negative paths and interruption
recovery. Record their reviews and live acceptance separately. Current details,
tradeoffs and acceptance gates are in the [AWS transition record](architecture/AWS_TRANSITION.md)
and [Software Design Report](CMPE331/SOFTWARE_DESIGN_REPORT.md). SDD-01 records
this decision without closing AWS-01/02, DEP-01 or remediation checkboxes.

## Açık ortak kararlar

### AWS-PLAN-02 — Bugün kurulum ve 5–9. hafta uygulama takibi — 6 Kasım 2026

**Kullanıcı yönlendirmesi:** AWS kurulumunun bugün tamamlanması hedefleniyor; implementasyon sürüyor. İstenen çıktı plan dosyalarında görev/bağımlılık boşluğu kalmaması. Bu, kurulumun tamamlandığı veya servislerin seçildiği beyanı değildir; bu belge işi bulut/kod/CI değişikliği çalıştırmaz.

**Takvim ve takip:** [Güncel proje planı](PROJECT_PLAN.md) AWS-01'i **6 Kasım bugün** (Emirhan), AWS-02 upload/runtime entegrasyonunu **6–13 Kasım** (Efe), AWS-03 canlı kalite kapısını **16–20 Kasım**, test raporunu **22 Kasım** (Umut), AWS-04 demo/geri dönüş/freeze'i **23–27 Kasım**, kabulü **29 Kasım** (Emirhan; Efe koordinasyon), AWS-05 teslimi **30 Kasım** (Efe) olarak izler. Personel/WBS/PERT/Gantt aynı ID ve kapılara bağlanır; önceki haftalar korunur. Hafta 5'in API geliştirme, yerel/sentetik test ve CI teslimleri devam eder.

**Karar kapısı:** Efe/Emirhan servis, bölge, erişim ve bütçeyi bugün kurulum öncesinde kaydeder; Barkın frontend/API, Kaan PDF/AI, Umut test etkisini inceler. AWS-01 mevcut çalışan sürümün altyapı/health/erişim kabulüdür; AWS-02 gerçek upload entegrasyonu ve AWS-03 tüm ürünün canlı kabulünden ayrıdır. Geçersiz veya eksik kanıt başarı sayılmaz. Bugünkü kurulum veya 13 Kasım ara teslimi kaçarsa Efe/Emirhan blokaj ve sonraki haftaya etkiyi aynı gün kaydeder; yeni saat eforu/kapasite uydurulmaz. Gerçek uygulama/karar/test kanıtları ilgili görev ve aynı haftalık rapora bağlanır; GCP kapatma/veri taşıma ayrı yetkilendirme bekler.

**Doğrudan main gönderim yetkisi — 6 Kasım:** Kullanıcı bu konuşmada AWS-PLAN-02 kapsamındaki dokuz plan dosyasının tek commit olarak doğrudan `main`e gönderilmesini açıkça istedi. Bu görev için PR akışı yerine normal fast-forward gönderim kullanılacak; bu talimat GitHub review kaydı veya genel ekip süreç değişikliği değildir. Uygulama/CI, gerçek AWS kaynakları ve mevcut remediation değişiklikleri kapsam dışındadır; force-push veya koruma bypass'ı yapılmaz. Doğrudan sohbet permalink'i yoktur; kaynak commit bu tarihli talimatı ve belge kontrol kanıtını taşır.

### AWS-DOC-01 — AWS'ye geçiş kararı ve açık servis seçimleri — 6 Kasım 2026

**Kaynak:** Kullanıcı bu görev konuşmasında acil GCP → AWS geçişini istedi; servis seçiminin açık kalmasını ve yönetim ile teknik belgelerin birlikte güncellenmesini seçti, ardından planın uygulanmasını istedi. Doğrudan sohbet permalink'i yoktur. Bu beyan sağlayıcı yönünü belirler; ekip review'u veya belirli AWS servislerinin onayı değildir.

**Güncel karar:** AWS hedef sağlayıcıdır. 18 Ekim Cloud Run ve W2-D03 GCS seçimleri gelecekteki dağıtım planlaması için önceki bazdır; tarihsel karar/kanıtları korunur. Güncel kaynak: [AWS geçiş kaydı](architecture/AWS_TRANSITION.md). EC2/ECS, frontend/depolama/secret/log servisleri, hesap/bölge, bütçe ve ağ seçimi açıktır. MongoDB Atlas, AI/email kararları ve ürün kapsamı korunur.

**Sahiplik:** Efe koordinasyon/API/veri/takvim; Emirhan servis, IAM/OIDC, ağ ve maliyet önerisi; Barkın frontend entegrasyonu; Kaan PDF/AI toparlanması; Umut sentetik kabul senaryoları. Gerekli incelemeler kaydedilmeden öneriler ortak onay sayılmaz.

**Bağımlılıklar:** W4-06 / [Issue #26](https://github.com/bufubro-1/HireTrack/issues/26), DEP-01, R-01/R-02/R-06 ve W2-D02/D03 açık kalır. Aşağıdaki eski kuyruk satırlarındaki GCS/Secret Manager ifadeleri mevcut sözleşme veya önceki sağlayıcı bağımlılığıdır; AWS eşdeğeri uygulanmış sayılmaz. OpenAPI hâlâ GCS başlığı/generation kullanır; sözleşme uyarlaması ayrı API/güvenlik incelemesi ve test ister.

**AWS-DOC-01 kapsamı ve kabulü (ilk belge güncellemesi):** Bu iş yalnız belgeleri güncelledi; kod, CI, cloud/GitHub ayarları, veriler ve remediation kutularını değiştirmedi, dağıtım çalıştırmadı. AWS erişim/dağıtımı o kontrolde **UNVERIFIED** idi; bu kayıt canlı kabul değildir. Uygulama takvimi artık yukarıdaki AWS-PLAN-02 ve güncel proje planındadır; gerçek kurulum/test kanıtı ayrıca beklenir. Canlı kabul için aynı commit'in API/frontend dağıtımı, `ok/connected` sağlık, negatif yetki/upload, kesinti toparlanması, sanitizasyon ve geri dönüş kanıtı gerekir. Veri taşıma ve GCP kapatma ayrıca yetkilendirilir. Review kanıtı bu kayda, yetki verildiğinde ilgili Issue/Project'e ve sahiplerin güncel haftalık raporuna bağlanır.

### 4. hafta PR entegrasyon kararı — 6 Kasım 2026

Kullanıcı bu görev konuşmasında #34, #35, #36, #48, #49, #50 ve #51'in
mevcut PR kayıtları ve yazar geçmişi korunarak sıralı merge commit'leriyle
`main`e alınmasını onayladı. Yalnız bu yedi PR için bağımsız insan review
koşuluna açık muafiyet verdi. Bu beyan GitHub review'u veya ürün kabulü
değildir; ilgili testler, güncel PR head kontrolleri ve GitHub koruma
kuralları geçerlidir. Force-push, rebase, dal silme ve koruma bypass'ı
onaylanmadı. Sohbet için doğrudan permalink mevcut değildir.

Onaylanan sıra: **#48 → #34 → #50 → #35 → #49 → #51 → #36**.
#49'un genişletilmiş backend davranışları ile #35'in CI/BDD/entegrasyon
katkıları korunacak; nihai canlı ilan arayüzü #51'in ayrı bileşeni olacaktır.
#50, #34'ün audit düzeltmesini zaten içerir; iki PR'ın katkısı korunur.

Kullanıcı ayrıca staging dağıtımının manuel kalmasını açıkça onayladı.
`deploy-staging.yml` yalnız `workflow_dispatch` ile çalışır; OIDC, IAM ve
ortam kontrolleri değiştirilmez. Bu görev dağıtım başlatmaz. İlk yönetici,
giriş hız sınırlaması, #46/#47, staging ve ürün kabulü açık kalır.
Issue/Project kapatma veya remediation kutucuklarını işaretleme yetkisi
verilmedi; mevcut tarihsel test raporları yeni sonuçlar gibi sunulmaz.

### Phase 0 çalışma anlaşması önerileri — 28 Ekim 2026

Bu maddeler öneridir; mevcut katkı ve haftalık dal kuralları geçerliliğini korur. Kanıt ve dal tablosu: [Phase 0 envanteri](reports/efe/PHASE_0_BASELINE_2026-10-28.md).

| ID / etki | Soru ve öneri | Sahip / gerekli onay | Hedef | Durum |
|---|---|---|---|---|
| HT-003-A / HT-002, HT-012, HT-020 | Kişisel haftalık dallarla devam mı, güncel main'den kısa ömürlü görev dalları mı? Öneri: eski işleri koruyarak küçük görev PR'ları; geçiş ayrıntıları ve dalların geleceği sahiplerce belirlenir. | Efe; altı üyenin katılımı | 1 Kasım kontrolü | Açık; onay yok |
| HT-003-B / HT-011, HT-014 | Review sayısı, gerekli CI kontrolleri ve acil istisna yetkisi/kanıtı ne olacak? Öneri: bağımsız insan review'u ve ilgili geçen kontroller; istisna ve bypass koşulları ayrıca kararlaştırılır. | Efe + Emirhan; ekip ve QA incelemesi | 1 Kasım kontrolü | Açık; canlı kurallar doğrulanmadı |
| HT-003-C / HT-001, HT-003 | GitHub/cloud yöneticileri kimler ve her üyenin teknik ve yönetim görevi ne? Öneri: mevcut teknik sahiplik korunsun, yönetim görevleri ekipçe atansın. | Efe + Emirhan; altı üye | 1 Kasım kontrolü | Açık; yönetim görevleri teyit edilmedi |

### W3-K01 audit sınırı inceleme önerisi — 31 Ekim 2026

**Karar sorusu:** Kaan, AI audit olayında hangi alanlar bulunabilir ve
`anomaly` açıklaması ile diğer serbest metin alanlarının kişisel veri veya ham
sağlayıcı içeriği taşımaması nasıl güvenceye alınacak?

**Etkilenen iş:** W3-K01, W4-04 / [issue #27](https://github.com/bufubro-1/HireTrack/issues/27), HT-010 ve FR-18.
**Karar sahibi:** Kaan. **Gerekli incelemeler:** Efe (API/veri), Emirhan
(güvenlik), Umut (sentetik testler). **Hedef:** 1 Kasım W4-04 kontrolü.
**Durum:** Açık; kullanıcı 31 Ekim'de henüz bir karar olmadığını bildirdi.
Kaan'ın kararı ve inceleme kanıtları bekleniyor; nihai karar kaydedilmedi.

Mevcut `build_ai_audit_event`, serbest `anomaly` metnini doğrudan çıktı
sözlüğüne kopyalar. Örneğin sentetik bir sağlayıcı hatası e-posta veya CV
alıntısı içeriyorsa, çağıran taraf bunu audit depolama ya da loga aktardığında
veri minimizasyonu ihlal edilebilir. Bu olası akışın üretimde bağlı olduğu
doğrulanmadı; kaynak aramasında builder çağrıları yalnız testlerde görüldü.
`action`, kimlik, sürüm ve referans alanları da serbest dizgedir; yalnız
`anomaly` alanını kapatmak tüm alanların güvenli olduğunu kanıtlamaz.

**Öneri, onay değil:** Serbest anomali açıklamasını kaldırmak veya güvenli,
önceden tanımlı koddan üretmek; diğer metin alanlarının kaynak ve doğrulama
sınırını ayrıca belirlemek. Kaan karar sahibi; Efe veri/API, Emirhan güvenlik,
Umut sentetik negatif testler için inceler. Saklama süresi R-02 kapsamında
açıktır. Bu öneri ekip onayı değildir; W3-K01 açık kalır.

**1 Kasım 2026 — Kaan kararı:** Kaan, Efe'nin `fix/27-ai-audit-boundary`
(`1668065`) düzeltme yaklaşımını **kabul etti**: serbest `anomaly` metni
reddedilir, servis olaylarında yalnız `anomaly_code` kullanılır; `action` yalnız
`AiAuditAction` servis listesinden gelir. Kaan'ın yönergesiyle sınır, kalan
serbest string alanlara genişletildi: `entity_id`, `input_reference`,
`output_reference` ve sürüm alanları yalnız boşluksuz, token benzeri karakterlerle
(uzunluk sınırlı) kabul edilir; reddedilen değer hata metninde tekrarlanmaz.
Bu desenler cümle, e-posta ve yapıştırılmış CV metnini engeller, ancak tek bir
düz kelimeyi engelleyemez; kimlik ve sürüm değerlerini yalnız sistemin üretmesi
çağıranın sorumluluğunda kalır. Bu **Kaan'ın sahip kararıdır**; Efe API/veri,
Emirhan güvenlik ve Umut test incelemeleri ile insan PR review'u hâlâ
gereklidir. Uygulama `feature/27-ai-job-record` dalındadır (henüz push/PR yok).

**31 Ekim uygulama notu:** Kullanıcı düzeltme istediği için audit builder'da
serbest `anomaly` metni güvenli hata ile reddedildi; `anomaly_code` korunur.
Bu davranış değişikliği önceden serbest metin gönderen çağrıları reddeder;
depo içi kaynak taramasında böyle bir çağrı bulunmadı. Sentetik negatif testler
eklendi. Diğer serbest kimlik/sürüm/referans alanlarının sınırları, Kaan'ın
kararı ve insan incelemesi hâlâ açıktır; bu not ekip onayı değildir.

**31 Ekim ek sertleştirme:** Builder yalnız OpenAPI `AiAuditAction` listesindeki
servis olaylarını kabul eder; maskelenen değer sayıları negatif olmayan tam
sayılarla sınırlandırılır. Desteklenmeyen maske anahtarı hata metninde
tekrarlanmaz. Bu değişiklik serbest referans/sürüm alanlarının veya gerçek
saklama/log zincirinin güvenli olduğunu göstermez; insan review'u bekler.

### PR #22 ve #23 review kanıtı — 31 Ekim 2026

GitHub API yeniden kontrolünde [PR #22](https://github.com/bufubro-1/HireTrack/pull/22)
kapalı ve birleşmiş, hedefi `main`; [PR #23](https://github.com/bufubro-1/HireTrack/pull/23)
kapalı ve birleşmiş, hedefi `docs/weekly-pm-control` olarak döndü. Her iki PR'ın
review listesi boş döndü. Bu sonuç, var olabilecek diğer sohbetleri veya
incelemeleri kapsamayan GitHub review kaydıdır. PR #23 için önceki PM istisnası
mevcut tarihsel kayıtta korunur; PR #22 için kullanıcı talimatıyla yapılan
teslim geçmişi aşağıdaki satırda korunur. Yeni review veya onay iddia edilmez.

### HT-021 salt okunur akış — 31 Ekim 2026

Kullanıcının devam talimatıyla recruiter/administrator için mevcut sözleşmedeki
ilan listesini kullanan yerel bir başlangıç hazırlandı. JWT HS256 ve 15 dakika,
aktif kullanıcı kontrolü, 32 bayt asgari anahtar ve MongoDB `internal_users` /
`job_requisitions` koleksiyonları bu ilk uygulamanın teknik seçimleridir;
ekip kararı veya review olarak kaydedilmez. Bcrypt 72 bayt sınırı, 128
karakterlik login sözleşmesiyle uyum, oturum iptali, login hız sınırı, hesap
sağlama ve gerçek veri ile çalışma kapıları Efe/Emirhan/Umut incelemesine
açıktır. Bu akış yönetici–başvuru kaynak kapsamı W2-D01 kararını çözmez;
başvuru veya insan işe alım geçişlerini uygulamaz.

**31 Ekim devamı:** Kullanıcı kapsamı tamamlama talimatıyla aynı akışa ilan
taslağı oluşturma, doğrulanmış taslağı yayınlama ve yalnız yayınlanan ilanları
listeleme eklendi. Oluşturma/yayınlama audit metadatası ilan belgesine atomik
olarak gömülür; `audit_records` koleksiyonu ve genel audit API'sine aktarım
henüz yoktur, Efe/Emirhan incelemesi bekler. Eski
`tests/requirements/test_uc01_requisitions.py` düz `required_qualifications`
alanı ve sentetik sabit bearer token kullanırken OpenAPI
`qualifications.required` ve gerçek JWT tanımlar; test bu uyumsuzluk
gizlenmeden başarısız kalır. Sözleşme ve kabul testi uyumu Efe/Umut incelemesine
açıktır; bu uygulama ortak onay veya tamamlanmış review değildir.

| ID | Karar / yapılacak iş | Mevcut öneri veya açık seçenek | Sorumlu ve gerekli katılım | Hedef | Durum ve kaynak |
|---|---|---|---|---|---|
| W2-D01 / W2-R08 | İnsan geçişleri, ilgili hiring manager'ın ilan/başvuru kapsamı ve atama API sınırı birlikte kararlaştırılacak; AI `Offer` veya `Rejected` başlatamaz. | Oğuzhan'ın altı ileri geçiş önerisi kayıtlı; manager kapsamı ve ortak API kabulü açık. | Efe + Oğuzhan; Umut yetki/ret testlerini inceler. | 3. hafta kontrolü, 25 Ekim | **Açık;** ortak kabul ve kaynak kapsamı kanıtı yok. [Efe'nin açık iş kaydı](reports/efe/WEEK_03_REPORT.md), [workflow kaydı](reports/oguzhan/WEEK_02_WORKFLOW.md). |
| W2-D01 / W2-R08 — 1 Kasım ek kayıt | Hiring manager okuma kapsamı ve aday eşleştirme | Efe bu konuşmada manager'ın kuruluşundaki tüm ilanları ve başvuruları görmesini ve anahtar kelimelerle aday eşleştirmesini istedi. Geçiş yetkisi ve eşleştirme ayrıntıları kararlaştırılmadı. | Efe + Oğuzhan; Umut test incelemesi. | Ortak API kabulünden önce | **Kısmi;** Oğuzhan/QA incelemesi ve kuruluş sınırının teknik temsili açık. UC-04 ilgili başvuru kapsamını şart koşar; etkisi ortak incelemeye sunulmalıdır. |
| W2-D01 / W2-R08 — tek kuruluş | İlk sürümde kuruluş kapsamı | Efe bu konuşmada kuruluş sınırının bir olarak kalmasını istedi; mevcut kurulum tek kuruluş kabul edilir. Hiring manager tüm ilanları ve başvuruları okuyabilir; bu karar yazma veya durum geçişi yetkisi vermez. | Efe; Oğuzhan workflow ve Umut QA incelemesi. | Ortak API kabulünden önce | **Ürün kararı kaydedildi;** başvuru okuma uygulaması ve ekip incelemesi açık. Çok kuruluş desteği gerekecekse ayrı tasarım ve güvenlik incelemesi gerekir. |
| W4-01 kullanıcı tekilliği ve ilk yönetici | Normalize e-posta için unique index'in dağıtımda hazırlanması ve ilk yöneticinin güvenli sağlanması | Yerel taslak kullanıcı oluştururken `uq_internal_users_email` indeksini doğrular/oluşturur; var olan yinelenen veri veya eksik indeks yetkisi işlemi engeller. Üretim bootstrap yöntemi belirlenmedi. | Efe + Emirhan; Umut test incelemesi. | Staging öncesi | **Açık;** indeks hazırlama yetkisi, mevcut veri kontrolü ve ilk yönetici sağlama yöntemi ekipçe kararlaştırılmalı; sırlar kayda yazılmaz. |

Takip: [Hiring Manager kapsamı ve eşleştirme #46](https://github.com/bufubro-1/HireTrack/issues/46), [ilk yönetici ve e-posta indeksi #47](https://github.com/bufubro-1/HireTrack/issues/47). Bu issue'lar ekip kabulü anlamına gelmez.
| W3-O01 / W2-D01 | Altı insan geçişi, 19 ret çifti ve geçişin audit/bildirim yan etkisi API kabulüne bağlanacak. | Oğuzhan'ın 25 çiftlik matrisi ve yedi sentetik kabul örneği [3. hafta raporunda](reports/oguzhan/WEEK_03_REPORT.md) inceleme önerisidir; çalışan transition endpointi yok. | Efe ürün/API ve manager kaynak ilişkisi; Oğuzhan workflow; Umut QA. | 3. hafta kontrolü, 25 Ekim | **Açık;** Efe/QA onayı, OpenAPI hizalaması ve API-level test kanıtı bekleniyor. |
| W2-O02 / W2-O-D07 | Interviewer atama yetkisi, scorecard puan şeması ve düzeltme yaşam döngüsü kararlaştırılacak. | Oğuzhan yalnız recruiter ataması ve kriter başına 1–5 tam sayı + boş olmayan yazılı gerekçe tercih etti; [PR #21](https://github.com/bufubro-1/HireTrack/pull/21) kapalı ve birleşmemiş. Kriter adları/sayısı, ayrı gerekçe, düzeltme ve saklama açık. `ANALYSIS.md` manager/administrator atamasına da izin veriyor; UC-05 yalnız recruiter diyor. | Efe ortak ürün/API/veri kararı; Oğuzhan workflow; Barkın UI ve Umut test incelemesi. | 4. hafta sözleşmesinden önce | **Açık;** Oğuzhan tercihi ortak onay veya çalışan özellik değildir. [3. hafta raporu](reports/oguzhan/WEEK_03_REPORT.md). |
| W2-D04/D05 | PDF için 5 MB bayt yorumu, sayfa/karakter aşımında `uncertain` ve `422` ayrımı, audit `service_name` alanı kararlaştırılacak. | Efe'nin 5 MB = 5.000.000 bayt yorumu taslak; Kaan'ın diğer alanları incelemesi açık. | Kaan karar sahibi; Efe API/veri, Emirhan güvenlik, Umut test incelemesi. | 3. hafta kontrolü, 25 Ekim | **Açık;** Efe'nin sözleşme taslağı Kaan/Emirhan incelemesi bekliyor. [Efe kaydı](reports/efe/WEEK_03_REPORT.md), [Kaan kararları](reports/kaan/WEEK_02_DECISIONS.md). |
| R-02 | Özgeçmiş, profil, embedding ve audit verilerinin GCS/Mongo saklama süresi ve silme akışı onaylanacak. | Bu kuyrukta onaylı süre ve silme seçenekleri henüz kayıtlı değil; veri sahipleri seçenekleri netleştirecek. | Efe + Emirhan; Kaan veri/AI alanlarını inceler. | 3. hafta kontrolü, 25 Ekim | **Açık;** onaylı süre ve silme testi yok. [Efe kaydı](reports/efe/WEEK_03_REPORT.md). |
| W2-D02/D03 | Upload/completion sırrının ömrü, yeniden deneme ve kötüye kullanım sınırları, GCS generation ve imzalı URL politikası kararlaştırılacak. | API taslağı mevcut; güvenlik parametreleri ve hata testleri açık. | Emirhan güvenlik incelemesi; Efe API, Kaan PDF, Umut hata testleri. | 3. hafta kontrolü, 25 Ekim | **Açık;** sözleşme taslağı ve güvenlik incelemesi ayrı. [Efe kaydı](reports/efe/WEEK_03_REPORT.md). |
| R-04 | Bildirim sağlayıcısı, retry/outbox ve hata/tekrar davranışı kararlaştırılacak. | Oğuzhan altı izinli geçişin her birinde tek aday durum bildirim olayı tercih etti; [PR #21](https://github.com/bufubro-1/HireTrack/pull/21) birleşmedi. Sağlayıcı, retry/backoff, dedup/outbox ve teslim/saklama politikası ortak karara bağlanmadı. | Oğuzhan + Emirhan; Efe API, Umut test incelemesi. | 3. hafta kontrolü, 25 Ekim | **Açık;** [3. hafta planı](reports/weekly_plan/WEEK_03_PLAN.md), [3. hafta workflow önerisi](reports/oguzhan/WEEK_03_REPORT.md). |
| DEP-01 | Yeni Atlas kimliğinin staging Secret Manager aktarımı, ağ erişimi ve bağlı sağlık kanıtı tamamlanacak; sır bu dosyaya yazılmayacak. | Secret Manager aktarımı ve staging health doğrulaması planlı; canlı kanıt açık. | Efe + Emirhan. | 3. hafta kontrolü, 25 Ekim | **Açık;** gerçek staging `ok/connected` doğrulanmadı. [Efe kaydı](reports/efe/WEEK_03_REPORT.md). |
| W3-K01 / PR #23 | AI audit kurucusundaki serbest `anomaly` metninin ham CV/sağlayıcı yanıtı taşımasını önleyen sınır. | `anomaly` parametresi sınırsız metin kabul ediyor; güvenli sabit/şablon yaklaşımı öneridir. | Kaan düzeltme; Efe API/veri, Emirhan güvenlik, Umut test incelemesi. | W4-04 kabulü, 1 Kasım | **Kaan kararı verildi (1 Kasım), uygulama dalda; review açık.** Önceki durum: **Açık risk;** 25 Ekim ilk taramasında PR #23'te review ve PM kararı yoktu. Ardından PM bu konuşmada `80c040f` için kabul verip yalnız bu PR'ın insan review'unu atladı; [PR #23](https://github.com/bufubro-1/HireTrack/pull/23) entegrasyona `751b456` ile alındı ve [AI CI](https://github.com/bufubro-1/HireTrack/actions/runs/40213163912) geçti. Sohbet izni GitHub review'u değildir; risk kapanmadı. [Kapanış](reports/closure/WEEK_03_CLOSURE_2026-10-25.md), [W4-04](reports/backlog/WEEK_04_BACKLOG.md). |

## Öncelikli PR incelemesi ve erişim işi

| İş | İlgili üyeler | Durum ve kapanış kanıtı |
|---|---|---|
| [PR #22](https://github.com/bufubro-1/HireTrack/pull/22) için kapsam incelemesi | Kaan: AI/PDF; Oğuzhan: workflow; Emirhan: güvenlik/CI/Project; Umut: testler. | 21 Ekim'de kullanıcı talimatıyla `efe_feat` (`05910bf`) yerel `main`e `7f4773a` commit'iyle birleştirilip `origin/main`e gönderildi. Reviewer ataması, insan incelemesi ve PR'ın GitHub durumu bu ortamda doğrulanmadı; bunlar GitHub PR kaydıyla ayrıca takip edilir. [Efe'nin raporu](reports/efe/WEEK_03_REPORT.md). |
| Altı üyenin GitHub hesapları ve reviewer erişimini doğrulama | Efe ve GitHub Project yöneticisi Emirhan. | [Charter](CMPE331/CHARTER.md) hesap eşleşmesini README'de istemektedir. Bu depoda doğrulanmış eşleşme yok; özel depo erişimiyle doğrulanıp [kök README](../README.md) güncellenecek. |
| 3. hafta kişisel raporları | Altı üye kendi kayıtlarının sahibidir. | 25 Ekim'de Efe, Oğuzhan ve Barkın'ın `WEEK_03_REPORT.md` dosyaları `main`dedir; Kaan'ınki önce PR #23 dalındaydı, sonra `751b456` ile entegrasyona alındı ve main'i bekliyor. Umut'un [konu bazlı QA raporu](reports/umut/WeekThreeQAReport.md) vardır. Emirhan'ın 3. hafta kişisel raporu görünmedi. Eksik rapor ve Project kanıtı [kapanışta](reports/closure/WEEK_03_CLOSURE_2026-10-25.md) açık tutulur; başkası adına başarı yazılmaz. |


## GitHub Flow — reported team agreement

The user reports that the team has approved GitHub Flow as its development strategy. Record the decision date, participating owners, agreement evidence, and any remaining naming or release details when available. This agreement does not authorize migration or deletion of existing branches, or establish that repository rules are active.
