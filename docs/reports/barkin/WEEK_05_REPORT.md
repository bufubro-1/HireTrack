# Barkın — 5. hafta çalışma raporu

**Sahip:** Barkın Yılmaz — Frontend Engineer<br/>
**Dönem:** 2–8 Kasım 2026<br/>
**İlk plan tarihi:** 6 Kasım 2026<br/>
**Son güncelleme:** 6 Kasım 2026<br/>
**Dal:** `feature/w5-candidate-application-upload` (baz: `origin/main` `37462ec`)

**Hafta başı branch eşitlemesi:** 6 Kasım'da uzak depo (`git fetch origin`) kontrol edildi; 4. hafta PR #51 (`feature/30-frontend-auth-requisitions`) `cdf1b26` ile `origin/main`'e birleşmiş ve AWS geçiş güncellemeleriyle `origin/main` `37462ec` seviyesine ilerlemiştir. Mevcut yerel dallar silinmeden veya üzerine yazılmadan `origin/main` (`37462ec`) üzerinden yeni görev dalı `feature/w5-candidate-application-upload` oluşturuldu. Başlangıçta mevcut 56 frontend testi geçti.

Kaynaklar: [Personel planı](../../PERSONEL_PLAN.md), [güncel proje planı](../../PROJECT_PLAN.md), [WBS](../../planning/WBS.md), [OpenAPI](../../../api/openapi.yaml), [API entegrasyon rehberi](../../frontend/FRONTEND_API_INTEGRATION.md), [UI Spec Lite](../../frontend/UI_SPEC_LITE.md), [AWS geçiş kaydı](../../architecture/AWS_TRANSITION.md) ve [ortak karar kuyruğu](../../decisions.md).

## İşe başlamadan önce: plan

| Görev / gereksinim | Ayrıntılı iş adımları ve beklenen çıktı | Kabul ölçütü | Bağımlılık / ortak karar | Planlanan kontrol |
|---|---|---|---|---|
| W5-FE-01 — Canlı aday başvuru ve PDF yükleme istemcisi (`FR-03–05`, `UC-02`) | `frontend/src/applications.ts`, `Application.tsx`, `application-copy.ts`, `jobs.ts` ve `App.tsx` üzerinde sağlayıcıdan bağımsız 3 adımlı canlı başvuru (`POST /applications`), imzalı yükleme başlatma (`POST /applications/{id}/resume-upload-initiation` + SHA-256), dinamik `upload_headers` ile doğrudan `PUT` ve tamamlama (`POST /applications/{id}/resume-upload-completion`) akışı | 5 MB (`5.000.000` bayt) ve `.pdf` kontrolü; `upload_secret` ve `completion_token` yalnız bellekte tutulur; yükleme hatasında ikinci başvuru oluşturulmadan yalnız özgeçmiş yüklemesi tekrar denenir; aday ekranında AI skoru gösterilmez | Canlı uçtan uca kabul Efe'nin 5. hafta başvuru/upload backend uçlarına ve `AWS-02` sözleşmesine bağlıdır | Vitest sözleşme testleri (`LiveApplication.test.tsx`), mevcut 56 regresyon testi, ESLint ve Vite/TS build |
| AWS-01 / AWS-02 & `AWS-TEAM-01` (`AWS-SHARED-03`, `04`, `08`) frontend karar ve hazırlığı (`FR-04/05/16`, `NFR-04`) | Canlı moda geçiş için gereken API rotaları, SPA deep-link, açık CORS origin'leri, imzalı upload başlıklarının dinamik iletimi ve kullanıcı hata/tekrar deneme davranışına ilişkin frontend görüşünün kaydedilmesi | Tarayıcıya AWS sırrı verilmez; IAM-health login yerine geçmez; istemci tüm `upload_headers` başlıklarını değiştirmeden gönderir | Efe (`API/auth/upload`), Emirhan (`AWS staging/CORS/S3`), Kaan (`PDF/AI`), Umut (`QA`) | Statik kod/sözleşme uyumu ve sözleşme testleri |

Bu bölüm planı gösterir; canlı backend veya AWS staging kabulü anlamına gelmez.

## Tarihli ilerleme ve tamamlanan işler

| Tarih | Görev | Gerçekleşen çıktı | PR / Project / karar bağlantısı | Durum |
|---|---|---|---|---|
| 6 Kasım 2026 | W4-03 / Issue #30 kapanış doğrulaması | PR #51 (`feature/30-frontend-auth-requisitions`) `561dd2e` uzlaştırma commit'i ve `cdf1b26` merge commit'i ile `origin/main`'e birleşti; `Staff.tsx` ayrıştırılmış `LiveRequisitions` bileşenini korudu | [PR #51](https://github.com/bufubro-1/HireTrack/pull/51), `cdf1b26` | `main`'de birleşti; canlı AWS staging kabulü `AWS-01` ile izlenir |
| 6 Kasım 2026 | W5-FE-01 — Canlı aday başvuru ve PDF upload istemcisi | `applications.ts` (SHA-256, 5 MB sınır, bellek içi `upload_secret`/`completion_token`, dinamik `upload_headers` ile `PUT`, `401` hedef yenileme ve tekil başvuru koruyarak upload retry), `Application.tsx`, `application-copy.ts`, `jobs.ts` (`getJob`) ve `App.tsx` canlı aday akışı tamamlandı; 6 yeni sözleşme testi eklendi | `feature/w5-candidate-application-upload` (onay sonrası PR açılacak) | Yerel kod ve 62/62 test tamamlandı; canlı API bağlantısı Efe'nin W5 backend uçlarını bekliyor |
| 6 Kasım 2026 | `AWS-SHARED-03`, `04`, `08` frontend karar yanıtları | Aşağıdaki ortak karar bölümünde `AWS-TEAM-01` formatına uygun tarihli frontend görüşü kaydedildi | [Karar kuyruğu](../../decisions.md), `origin/docs/aws-shared-decisions` | Frontend görüşü hazır; diğer sahiplerin onayı bekliyor |

## Test ve inceleme kanıtı

| Tarih | Komut veya kontrol | Gerçek sonuç | Sınır / açık risk |
|---|---|---|---|
| 6 Kasım 2026 | `vitest run` (`frontend/`) | **PASS — 62/62 test (9 dosya)** (`56` mevcut regresyon + `6` yeni `LiveApplication.test.tsx` testi) | Sentetik Axios sözleşme testleridir; canlı backend/S3/MongoDB entegrasyonu kanıtı değildir |
| 6 Kasım 2026 | `eslint .` (`frontend/`) | **PASS** (0 uyarı/hata) | Statik kod analizi |
| 6 Kasım 2026 | `tsc -b && vite build` (`frontend/`) | **PASS** (`dist/` üretildi) | İlk jsdom testinde `File.prototype.arrayBuffer` eksikliği yakalandı ve `FileReader` yedek okumasıyla düzeltilerek 30 baytlık sentetik PDF'in tam iletildiği doğrulandı |
| 6 Kasım 2026 | `git diff --check` | **PASS** | Boşluk/biçim kontrolü |

## Ortak karar yanıtları (`AWS-TEAM-01` — Barkın / `magicontroll`, 6 Kasım 2026)

1. **`AWS-SHARED-03` (Canlı UI/API rotaları, JWT akışı, CORS ve SPA yönlendirmesi):**
   - **Seçilen seçenek / öneri:** İncelenmiş canlı backend uçları hazır ve doğrulanmış olana kadar varsayılan `VITE_USE_MOCKS=true` (demo modu) korunur; IAM korumalı `/v1/health` smoke testi kullanıcı girişi veya canlı ürün modu yerine geçmez. Canlı mod (`VITE_USE_MOCKS=false`) yalnızca `VITE_API_BASE_URL` üzerinden FastAPI `/v1` origin'ine bağlanır; tarayıcıya hiçbir koşulda kalıcı veya geçici AWS IAM kimliği ya da sunucu sırrı (`VITE_*` dahil) verilmez.
   - **Gerekçe:** İstemci tarafı rol kontrolleri yalnızca UX amaçlıdır (`FR-16`, `NFR-03/04`); JWT yalnız bellek içinde (`useAuth`) tutulur ve `401` yanıtında oturum derhal temizlenir.
   - **Etkilenen API/kod/plan/test:** Canlı modda kullanılan rotalar: `POST /v1/auth/login`, `GET /v1/auth/me`, `GET/POST /v1/requisitions`, `POST /v1/requisitions/{id}/publish`, `GET /v1/jobs`, `GET /v1/jobs/{id}`, `POST /v1/jobs` sonrası aday akışında `POST /v1/applications`, `POST /v1/applications/{id}/resume-upload-initiation`, imzalı `PUT` ve `POST /v1/applications/{id}/resume-upload-completion`. Barındırma katmanında (CloudFront/Amplify) tüm SPA rotaları (`/jobs/:id`, `/jobs/:id/apply`, `/staff/*`, `/interviews/*`) `index.html`'e fallback yapmalı ve API Gateway/FastAPI üzerinde yalnız seçilen HTTPS frontend origin'ine açık CORS (`Authorization`, `Content-Type`, `X-Application-Upload-Secret`, `X-Upload-Completion-Token`) tanımlanmalıdır.
   - **Takip sorumlusu ve tarih:** Barkın (frontend), Efe (API/auth), Emirhan (staging/CORS), Umut (kabul testi) — hedef: `AWS-01` staging doğrulaması ve **13 Kasım `AWS-02` ara teslimi**.

2. **`AWS-SHARED-04` (İmzalı PDF upload/completion başlıkları, CORS ve hata/retry davranışı):**
   - **Seçilen seçenek / öneri:** `frontend/src/applications.ts` istemcisi sağlayıcıdan bağımsız (`provider-agnostic`) olarak tasarlandı: PDF boyutunu (`1..5.000.000` bayt) ve `SHA-256` özetini hesaplar, `resume-upload-initiation` yanıtındaki `upload_headers` sözlüğünde yer alan **tüm** imzalı başlıkları (`Content-Type` ve GCS veya S3'e özgü koşullu/checksum başlıklarını) değiştirmeden imzalı `upload_url` `PUT` isteğine ekler.
   - **Gerekçe:** İstemci sabit GCS başlığı kodlamaz; böylece Efe ve Emirhan `api/openapi.yaml` içinde S3 imzalı başlıklarını kesinleştirdiğinde frontend ek kod değişikliği olmadan aynı sözleşmeyle çalışır. Yükleme veya `complete-upload` başarısız olduğunda (`503`, ağ hatası veya süresi dolmuş `401` completion token), mevcut `applicationId` ve bellek içi `upload_secret` korunarak **ikinci bir başvuru (`POST /applications`) oluşturulmadan** yalnızca yükleme adımı yeniden denenir (`Retry resume upload`).
   - **Etkilenen API/kod/plan/test:** `frontend/src/applications.ts`, `frontend/src/Application.tsx`, `frontend/src/LiveApplication.test.tsx`; S3 bucket CORS politikasında seçilen frontend origin'inden `PUT` metoduna ve `upload_headers` içindeki tüm başlıklara izin verilmelidir.
   - **Takip sorumlusu ve tarih:** Efe (sözleşme), Emirhan (S3/CORS/güvenlik), Barkın (istemci), Kaan (PDF/AI), Umut (negatif/tekrar testleri) — hedef: **13 Kasım `AWS-02`**.

3. **`AWS-SHARED-08` (Staging seçimi ve takvimin frontend teslimlerine etkisi):**
   - **Seçilen seçenek / öneri:** 5. haftanın sağlayıcıdan bağımsız aday başvuru ve PDF yükleme istemcisi (`W5-FE-01`) yerel sözleşme testleriyle tamamlanmıştır; AWS servis seçimi yerel frontend geliştirmesini bloke etmez. Canlı tarayıcı kabulü ise `AWS-01` (mevcut çalışan sürümün staging/CORS/SPA doğrulaması) ve `AWS-02` (13 Kasım canlı S3 upload ara teslimi) kapılarına bağlıdır.
   - **Takip sorumlusu ve tarih:** Efe ve Emirhan (bütçe/servis kararı: 6 Kasım), Barkın (staging UI/CORS doğrulaması: `AWS-01` / `AWS-02` 13 Kasım).

## Devreden işler, blokajlar ve kararlar

| Konu | Sahip | Sonraki adım / hedef tarih | Kaynak veya kanıt |
|---|---|---|---|
| 5. hafta başvuru ve upload backend uçlarının (`POST /applications`, `initiation`, `completion`) canlı implementasyonu | Efe / Kaan | Backend uçları hazır olduğunda `VITE_USE_MOCKS=false` ile canlı aday başvuru + PDF yükleme tarayıcı testi | `api/openapi.yaml`, `AWS-02` (13 Kasım) |
| `AWS-01` staging dağıtımı üzerinde SPA rotaları ve CORS doğrulaması | Emirhan / Barkın / Umut | Staging URL'si paylaşıldığında `/`, `/jobs/:id`, `/staff/login` deep-link ve CORS kontrolü | [AWS geçiş kaydı](../../architecture/AWS_TRANSITION.md) |
| `W2-O02` scorecard kriter adları, 1–5 ölçeği ve düzeltme politikası | Efe / Oğuzhan / Barkın / Umut | Ortak karar onaylandığında 7. hafta scorecard ekranına bağlanması | [Karar kuyruğu](../../decisions.md) |

## Hafta sonu PR ve main birleşmesi

**4. Hafta PR:** [PR #51](https://github.com/bufubro-1/HireTrack/pull/51) — 6 Kasım 2026'da `cdf1b26` merge commit'i ile `main`'e birleşti.<br/>
**5. Hafta Görev Dalı:** `feature/w5-candidate-application-upload` (yerelde hazır; kullanıcı onayı sonrası commit/push ve PR açılacak).<br/>
**İnsan incelemesi ve kontroller:** Yerel `62/62` Vitest testi, `eslint` ve `tsc -b && vite build` PASS.<br/>
**Main'e alınan commit:** 5. hafta dalı henüz birleşmedi.

## Follow-up review fixes & main merge (13 November 2026 — PR #56)

- **Resolved merge conflict with `origin/main`:** Merged `origin/main` into `feature/w5-candidate-application-upload` and preserved `origin/main`'s `frontend/src/applications.ts` and `frontend/src/applications.test.ts` (strict `Applied` response validation, expanded `ProcessingStatus`, `targetSha256` digest tracking, `403` expired-PUT renewal, `412` lost-PUT completion verification, and `401`/`422` upload-state reset), while reconciling `frontend/README.md`.
- **Resolved all three P2 `CHANGES_REQUESTED` findings from `@bufubro-1`:**
  1. **Expired signed PUT renewal (`403`):** Covered in `frontend/src/applications.ts` and `frontend/src/applications.test.ts` (`renews an expired PUT target after 403 while keeping the application`).
  2. **Lost PUT acknowledgement (`412`) recovery:** Covered in `frontend/src/applications.ts` and `frontend/src/applications.test.ts` (`recovers a lost PUT acknowledgement by verifying the existing object after 412` and `does not accept a pre-existing object when backend verification rejects it`).
  3. **Candidate replacement of `422`-rejected PDFs without duplicate application creation:** Updated `frontend/src/Application.tsx` (`ApplicationForm` locks contact inputs once `hasGrant` is true, resets `target` / `uploaded` / `targetSha256` on file change, and exposes `.file-picker` during `step === 'review'`) and added regression coverage in `frontend/src/LiveApplication.test.tsx`.
- **Verification on `feature/w5-candidate-application-upload`:**
  - `vitest run`: **10/10 test files, 74/74 tests passed** (`applications.test.ts`: 11/11, `LiveApplication.test.tsx`: 7/7).
  - `eslint .`: **PASS**.
  - `tsc -b && vite build`: **PASS** (`built in 3.32s`).
