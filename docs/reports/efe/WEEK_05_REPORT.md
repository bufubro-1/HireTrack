# Efe — 5. hafta başvuru ve upload tamamlama raporu

**Sahip:** Efe Emin Uzundemir — PM / Backend/Data<br/>
**Dönem:** 2–8 Kasım 2026<br/>
**İlk plan / son güncelleme:** 8 Kasım 2026<br/>
**Durum:** Yerel uygulama incelemeye hazır; canlı AWS kabulü açık.

**Güncel kapsam genişlemesi — WF-API-01:** Kullanıcının dört eksik testin
çözülmesi isteğiyle assessment, insan geçişi, scorecard ve güvenli
notification-event API'leri eklendi. Son yerel tam paket **283 PASS,
0 FAIL, 2 SKIP**; BDD **14 PASS, 31 SKIP**. Aşağıdaki önceki
231 PASS / 4 FAIL tabloları o aşamanın tarihli kanıtıdır.
AWS konuları için [PR #58](https://github.com/bufubro-1/HireTrack/pull/58)
açıldı; reviewer `Emoli22`, iki CI işi SUCCESS, teknik görüş bekleniyor.

WF-API-01'de sabit sahte token/ID kullanan dört test, gerçek imzalı JWT
ve sentetik DB kayıtlarıyla çalışacak şekilde düzeltildi. Başarı ve
ret beklentileri gevşetilmedi; testler skip/xfail yapılmadı.
Ek testler 25 durum çiftini eski bağımsız QA fixture'ına karşı,
manager yazma kapsamını, servis/admin reddini, immutable puanları,
eşzamanlı geçişi, DB kesintisinde atomikliği ve rating/privacy sınırını doğrular.

Uygulama sınırları: assessment yalnız mevcut run'ın kayıtlı verisini okur;
eksik kanıt `pending/uncertain` olarak görünür ve skor uydurulmaz.
İnsan geçişi audit referansı ve `pending` notification olayını atomik
yazar. İnsan gerekçesi özel decision kaydında kalır. Assignment yönetimi
ve gerçek bildirim teslimi bu kapsamda uygulanmadı; AI otomasyonu yoktur.
Kullanıcının 1–5 iki puan/feedback/tek gönderim ve açık manager yazma
yetkisi tercihleri [karar kaydına](../../decisions.md) eklendi.

Son komutlar (`backend/`, temiz Python 3.12.16/lockfile ortamı):

- `/tmp/hiretrack-w5-review-venv/bin/python -m pytest tests -q --tb=short`:
  **283 PASS, 2 SKIP**, bir Starlette/httpx deprecation warning.
- `/tmp/hiretrack-w5-review-venv/bin/python -m behave tests/bdd/features --tags @automated --format progress --no-snippets`:
  **14 senaryo PASS, 31 SKIP**.
- `/tmp/hiretrack-w5-review-venv/bin/python -m ruff check --select E9,F63,F7,F82 app tests`:
  **PASS**; yeni workflow dosyaları için ilave lint de **PASS**.

İki SKIP mevcut opt-in gerçek MongoDB ve browser testidir.
Gerçek AWS, e-posta sağlayıcısı veya yeni bir model çağrısı test edilmedi.
Bu yeni kapsamın uzak CI'ı ve bağımsız insan review'u PR #57'de izlenir.

**Başlangıç ve dal:** `docs/aws-shared-decisions`, HEAD `d2c9705`;
önceden alınmış `main`/`origin/main` bazı `37462ec`. İlk yerel aşamada fetch,
dal değiştirme/oluşturma, commit, push, PR veya deployment yapılmadı;
uzak durumun güncelliği doğrulanmadı. Başlangıçtaki
`HireTrack_CMPE331_REMEDIATION_TODO.md` değişikliği korundu.
Eski `.projects/hiretrack` hafta 2–3 kaydı değiştirilmedi.

**8 Kasım — yetkilendirilen PR hazırlığı:** Kullanıcı W5 değişiklikleri
için main doğrulama/fetch, görev dalı, commit/push ve taslak PR açılmasını
ayrıca onayladı. Uzak main fetch ile `37462eca5b7ab635210ee8a681a473c7ff4fbcd6`
olarak doğrulandı. Teslim dalı `feature/w5-application-intake`,
çalışma ağacı `/tmp/hiretrack-w5-delivery`.
Özgün çalışma ağacı ve kullanıcı TO-DO değişikliği korunur. W5 değişiklikleri
yalnız bu görev dalına taşınır; ayrı [AWS önerisi PR #55](https://github.com/bufubro-1/HireTrack/pull/55)
metni bu PR'a alınmaz. Kaynak commit
[`19d3ee7`](https://github.com/bufubro-1/HireTrack/commit/19d3ee73bbcb73e121e59c906a37c22976de216c)
görev dalına gönderildi ve [taslak PR #57](https://github.com/bufubro-1/HireTrack/pull/57)
`main` hedefiyle açıldı. Kaynak commit'in
[CI run `42512296202`](https://github.com/bufubro-1/HireTrack/actions/runs/42512296202)
backend ve frontend işleri **SUCCESS** döndürdü. Bu, yalnız o kaynak
commit'in CI kapsamına aittir; tüm ürün/canlı kabulü veya insan review'u değildir.

Kaynaklar: [personel planı](../../PERSONEL_PLAN.md),
[AWS-02 takvimi](../../PROJECT_PLAN.md),
[OpenAPI](../../../api/openapi.yaml), [UC-02](../../requirements/USE_CASES.md),
[karar kapıları](../../decisions.md).

## İşe başlamadan önce: plan

Kullanıcı sohbet içinde yerel teslim + 13 Kasım AWS kabulü, oluşturma +
personel liste/detay + upload kapsamını seçti; ortak kararlar ayrı kapılar
olarak bırakıldı ve ardından planın uygulanmasını istedi.

| Görev / gereksinim | Çıktı ve kabul ölçütü | Bağımlılık / kontrol |
|---|---|---|
| W5-E01 / FR-03–04 | Yayımlanmış ilana `Applied` başvuru ve yalnız yanıt anında verilen upload sırrı | Sentetik HTTP, giriş doğrulama, sır minimizasyonu |
| W5-E02 / FR-16, NFR-03/04 | Sunucuda rol/kaynak kapsamlı liste/detay; auditli admin okuması | Tek kuruluş kararı; interviewer atama temsili incelemesi |
| W5-E03 / FR-04/05/18, NFR-05/06 | Gerçek PDF doğrulama, atomik metadata/iş kaydı, tekrar ve kesinti güvenliği | Yerel depo adaptörü; worker ve güvenlik parametreleri canlıda karar kapısı |
| W5-E04 / AWS-02 | S3 sözleşme/adaptör ve istemci uyumu | AWS-SHARED-04/05/06; gerçek SDK/bucket/runtime incelemesi |
| W5-E05 / AWS-01/02 | Aynı SHA'da API/frontend ve gerçek upload/Atlas kabulü | Emirhan altyapı; Barkın UI, Kaan PDF/AI, Umut canlı test |
| W5-E06 | Gerçek komut, sonuç, review ve açık karar kanıtları | Bu rapor; GitHub/Project güncellemeleri ayrıca yetkilendirilir |

## Tarihli ilerleme ve tamamlanan işler

| Tarih | Görev | Gerçekleşen çıktı | Durum |
|---|---|---|---|
| 8 Kasım | W5-E01/02 | Beş uygulama/upload yolu eklendi; yalnız yayımlanmış ilan kabul edilir. Recruiter/manager tek kuruluştaki başvuruları, interviewer yalnız atandıklarını okur; admin okuması auditlidir. | Yerel test kanıtı; Oğuzhan/Umut incelemesi açık |
| 8 Kasım | W5-E03 | 5.000.000 bayt/MIME/PDF imzası/SHA-256 doğrulaması; tek belgede metadata ve pending iş kaydı; token özetleri ve süre kontrolü; concurrent completion ve DB hata sonrası retry. | Yerel sentetik kanıt; gerçek MongoDB/nesne deposu kabulü açık |
| 8 Kasım | W5-E03 | Worker aynı doğrulanmış sürümü okur; süreli claim, eski worker yazmasını engelleme, immutable terminal denemeler ve sınırlı retry. Başvuru korunur; personel güvenli durum/anomali kodunu görür. | Çağrılabilir worker fonksiyonu; runtime/zamanlayıcı aktivasyonu açık |
| 8 Kasım | W5-E04 | SDK istemcisi enjekte edilen S3 adaptörü: koşullu PUT/checksum, sürümlü ve boyutu sınırlı okuma, reddedilen tam sürümün silinmesi. | Mock sözleşme testleri; canlı AWS ve gerçek SDK doğrulanmadı |
| 8 Kasım | W5-E04 | Barkın'ın önceden alınmış `d238d28` istemcisindeki `applications.ts` yeniden kullanıldı. Terminal completion durumları, checksum reddinde yeni intent ve dosya değişiminde hedef yenileme uyarlandı. | İstemci testleri; ayrı W5 aday formuyla birleşme ve tarayıcı kabulü açık |
| 8 Kasım | W5-E06 | Beş UC-02 BDD senaryosu otomatikleştirildi; başvuru/worker/depo testleri mevcut CI'a eklendi; sözleşme ve entegrasyon açıklamaları güncellendi. | Yerel kanıt; uzak CI/review çalıştırılmadı |

## Test ve inceleme kanıtı

Komutlar aksi belirtilmedikçe `backend/` içinden çalıştırılır.
TestClient sandbox içinde kilitlendi; aynı testler sandbox dışında çalıştı.
Ruff ortamda eksikti; mevcut lockfile'daki `ruff==0.17.3` yerel sanal
ortama kuruldu. Manifest ve lockfile değiştirilmedi. Frontend'in mevcut
lockfile bağımlılıkları `pnpm test` tarafından kuruldu.

| Komut / kontrol | Gerçek sonuç | Sınır |
|---|---|---|
| `.venv/bin/python -m pytest tests/requirements/test_uc02_applications.py tests/requirements/test_nfr06_processing_resilience.py tests/requirements/test_uc06_application_filters.py tests/test_resume_storage.py -q --tb=short` | **42 PASS**; CI'a eklenen son kontrol grubu | Sentetik MongoDB/depo ve enjekte SDK mock'u; UC-06 yalnız mevcut kimliksiz erişim reddi testi |
| `.venv/bin/python -m pytest tests -q --tb=short` | **231 PASS, 4 FAIL, 2 SKIP** | Aşağıdaki dört kapsam dışı uç eksik; gerçek MongoDB ve tarayıcı testleri opt-in |
| `.venv/bin/python -m behave tests/bdd/features --tags @automated --format progress --no-snippets` | 11 senaryo PASS, 31 SKIP | Skipped senaryolar uygulanmış/kabul edilmiş sayılmaz |
| `.venv/bin/python -m ruff check --select E9,F63,F7,F82 app tests` | PASS | Mevcut CI statik kontrol kapsamı |
| `.venv/bin/python -m ruff check app/applications.py app/resume_processing.py app/resume_storage.py tests/application_support.py tests/requirements/test_uc02_applications.py tests/requirements/test_nfr06_processing_resilience.py tests/test_resume_storage.py tests/bdd/features/steps/application_steps.py` | PASS | Yeni/değişen intake dosyalarında ek lint |
| `pnpm test` (`frontend/`) | **64 PASS** | Axios sözleşme testleri; gerçek tarayıcı/backend/S3 akışı değil |
| `pnpm lint && pnpm build` (`frontend/`) | PASS | ESLint, TypeScript ve Vite üretim derlemesi |
| `git diff --check -- .github/workflows/ci.yml api backend docs frontend` (depo kökü) | PASS | Başlangıçta değişmiş remediation TO-DO kapsam dışında |
| Yerel Markdown bağlantı / YAML `$ref` taraması (sohbette inline Python) | 151 bağlantı, 160 OpenAPI referansı; yeni whitespace sorunu yok | Önceden mevcut `docs/decisions.md → reports/efe/PHASE_0_BASELINE_2026-10-28.md` hedefi eksik; tarihsel bağlantı bu işte değiştirilmedi |

Tam backend çalıştırmasında açık kalanlar:
`test_uc03_assessments.py`, `test_uc04_pipeline.py`,
`test_uc05_scorecards.py`, `test_uc08_notifications.py` içindeki dört
test, uygulanmamış uçlardan `404` alır. Beklentileri veya CI kapıları
yumuşatılmadı; bu işte bu sonraki hafta özellikleri uygulanmadı.
Starlette/httpx deprecation uyarısı sürüyor.

### PR hazırlığı — temiz Python 3.12 doğrulaması

Kullanıcının ilerleme talimatıyla mevcut `backend/.venv` değiştirilmeden
`/tmp/hiretrack-w5-review-python` altında CPython 3.12.16, ayrı
`/tmp/hiretrack-w5-review-venv` ortamı kuruldu.
`uv pip install --python /tmp/hiretrack-w5-review-venv/bin/python --require-hashes -r backend/requirements.lock --cache-dir /tmp/hiretrack-w5-review-cache`
depo kökünden çalıştırıldı; tüm 60 paket lockfile/hash'leriyle kuruldu.
Bu yerel doğrulamadır; GitHub Actions çalıştırıldığı anlamına gelmez.

`backend/` içinde `/tmp/hiretrack-w5-review-venv/bin/python` ile:

- CI'daki foundation dosyaları, dört mevcut implemented requirement dosyası,
  dört intake dosyası ve `tests/ai` tek pytest çağrısında çalıştırıldı:
  **231 PASS, 1 deprecation warning**. Tam komut
  [inceleme paketinde](W5_REVIEW_HANDOFF.md) bulunur.
- `-m pytest tests -q --tb=short`: **231 PASS, 4 FAIL, 2 SKIP**.
  Dört hata yukarıda listelenen sonraki hafta uçlarıdır.
- `-m behave tests/bdd/features --tags @automated --format progress --no-snippets`:
  **11 senaryo PASS, 31 SKIP**; UC-02'nin beş senaryosu bu sonuca dahildir.
- `-m ruff check --select E9,F63,F7,F82 app tests` ve intake dosyalarının
  ilave lint kontrolü: **PASS**.

Yerel agent kod incelemesinde iki istemci retry sorunu düzeltildi:
PUT başarılı olup yanıtı kaybolduğunda sonraki koşullu PUT `412` alırsa
backend completion doğrulamasına geçilir; backend reddederse başarı
gösterilmez. Upload URL'sinden `403` gelirse aynı başvuru korunarak
yeni hedef alınabilir. Üç regresyon testi eklendi.
Son `frontend/` kontrolleri: `pnpm test` **67 PASS**,
`pnpm lint && pnpm build` **PASS**.

Bu inceleme uygulamayı yazan agent tarafından yapıldı; bağımsız insan
review'u yerine geçmez. Kullanıcının ayrıca BDD çıktısı paylaşmadığı
kaydı korunur; yerel BDD yürütme kanıtı artık temiz 3.12 ortamında mevcuttur.
Güncel PR metni, dosya kapsamı ve reviewer soruları
[W5_REVIEW_HANDOFF.md](W5_REVIEW_HANDOFF.md) içindedir.

### Kullanıcının terminal doğrulaması — 8 Kasım 2026 sohbet paylaşımı

Kullanıcı, önerilen dört test dosyasını kendi fish terminalinde `-v` ile
çalıştırdığını ve tam çıktıyı bu konuşmada paylaştı:

`.venv/bin/python -m pytest tests/requirements/test_uc02_applications.py tests/requirements/test_nfr06_processing_resilience.py tests/requirements/test_uc06_application_filters.py tests/test_resume_storage.py -v`

**Bildirilen sonuç:** 42 PASS, 0 FAIL, 1 warning; 1,18 saniye.
**Çıktıdaki ortam:** Linux, Python 3.14.9, pytest 8.4.2, pluggy 1.6.0,
anyio 4.15.1. Uyarı Starlette TestClient/httpx deprecation bildirimidir;
başarısız test değildir. Yeni bağımlılık eklenmedi.

Bu kanıt kullanıcı tarafından paylaşılan terminal çıktısıdır; bu kaydı
eklerken test yeniden çalıştırılmadı. Çıktı çalıştırılan commit/çalışma
ağacı hash'i veya çalışma tarihi içermiyor; tarih paylaşım kaydıdır.
CI Python 3.12 kullanır ve mevcut lockfile pytest 9.2.0 içerir; bu sonuç
o temiz ortamın veya uzak CI'ın çalıştırıldığı anlamına gelmez.
Kullanıcının BDD çıktısı ve bağımsız teknik inceleme henüz kaydedilmedi.
W5-E01/02/03 ürün davranışı kabulleri aşağıda ayrı sohbet kayıtlarıyla
belgelenmiştir. Kullanıcının BDD sonucu, bağımsız teknik inceleme ve
canlı kabul bu beyanlarla varsayılmadı.

### W5-E01 ürün davranışı kabulü — 8 Kasım 2026 sohbet kaydı

Kullanıcıya W5-E01 için şu davranışlar sunuldu: yayımlanmış ilana geçerli
başvuruda `201/Applied`; taslak, kapalı veya bulunamayan ilanda
`404` ve kayıt oluşturulmaması; geçersiz iletişimde `422` ve hata
mesajında kişisel girdinin tekrar edilmemesi; DB erişim hatasında
`503` ve bağlantı ayrıntılarının gizlenmesi; upload sırrının yalnız
oluşturma yanıtında verilmesi ve veritabanında yalnız özetinin saklanması.

Kullanıcı **“hepsi uygun duruyor”** diyerek bu davranışları uygun buldu.
Bu, W5-E01 için sohbet üzerinden alınan **ürün davranışı kabulüdür**;
bağımsız kod/güvenlik incelemesi veya GitHub PR approval kaydı değildir.
Doğrudan sohbet permalink'i yoktur. Kullanıcının BDD sonucu bu beyanla
varsayılmadı. W5-E01'in uygulaması, paylaşılan 42 PASS yerel pytest
kanıtı ve ürün davranışı kabulü mevcut; bağımsız teknik inceleme ve
review/teslim bağlantıları açık kalır. Sonraki W5-E02/03 ürün kabulleri
aşağıda ayrıca kaydedilmiştir.

### W5-E02 erişim davranışı kabulü — 8 Kasım 2026 sohbet kaydı

Kullanıcıya recruiter'ın tüm başvuruları, hiring manager'ın tek kuruluş
içindeki tüm başvuruları, interviewer'ın yalnız atandığı başvuruları
okuyabilmesi; atanmamış başvuruya interviewer erişiminde `404`,
girişsiz erişimde `401` dönmesi ve administrator okumasının audit
kaydına yazılması sunuldu. Yanıtlarda upload token'ları, nesne anahtarları
ve iç işlem kayıtlarının gösterilmediği açıklandı.

Kullanıcı **“Uygun”** diyerek bu erişim davranışlarını uygun buldu.
Bu kayıt W5-E02 için **ürün davranışı kabulüdür**. Doğrudan sohbet
permalink'i yoktur. `interviewer_ids` ObjectId listesinin workflow atama
API'siyle teknik uyumu için Oğuzhan/Umut incelemesi, bağımsız kod incelemesi
ve PR/teslim kanıtları açık kalır. Bu beyan diğer üyelerin onayı veya
canlı AWS kabulü olarak yorumlanmadı.

### W5-E03 upload davranışı kabulü — 8 Kasım 2026 sohbet kaydı

Kullanıcıya şu mevcut davranışlar sunuldu:

- PDF harici, boş veya 5.000.000 bayttan büyük dosya `422` ile reddedilir.
- Gerçek MIME, PDF imzası veya SHA-256 uyuşmazlığında dosya başvuruya
  bağlanmaz ve çıkarım başlamaz.
- Geçersiz/süresi dolmuş upload veya completion token'ı `401`;
  başka başvuruya ait geçerli token `404` ile reddedilir.
- Tekrarlanan completion mevcut işlem durumunu döndürür; ikinci mantıksal
  iş oluşturulmaz.
- İşleme hatası/kesintisinde başvuru korunur; güvenli durum/anomali kodu
  personel tarafından görülebilir.
- Başvuruya tek kabul edilmiş özgeçmiş bağlanır; sonraki upload başlatma
  `409` döndürür. Bu sürümde kabul edilmiş özgeçmiş değiştirilmez.
- Kabul öncesinde yeni upload başlatılması eski completion token'ını iptal eder.
- Token'lar, imzalı URL'ler ve ham PDF metni kalıcı işlem/audit kaydına yazılmaz.

Kullanıcı **“Hepsi uygun”** diyerek bu davranışları, özellikle tek kabul
edilmiş özgeçmiş sınırı dahil, uygun buldu. Bu **W5-E03 ürün davranışı
kabulüdür**; doğrudan sohbet permalink'i yoktur. Üretim token/URL süreleri,
deneme sınırları, retention ve worker runtime seçimi bu beyanla
kararlaştırılmadı. Kaan/Emirhan/Umut alan incelemeleri, bağımsız teknik
review, kullanıcının BDD sonucu ve canlı AWS kabulü açık kalır.

## Veri modeli ve çalıştırma sınırı

`create_app(settings, resume_store=reviewed_store)` depo enjeksiyon sınırıdır.
Varsayılan `app.main:app` depo adaptörü kurmaz. Dört policy ayarı boşken
veya depo yokken başvuru/upload canlıya açılmaz (`503`):
`APPLICATION_UPLOAD_SECRET_TTL_SECONDS`,
`RESUME_UPLOAD_URL_TTL_SECONDS`, `RESUME_COMPLETION_TTL_SECONDS`,
`RESUME_UPLOAD_MAX_ATTEMPTS`. Testlerdeki değerler sentetik fixture'dır;
üretim kararı değildir. Oluşturulan URL ve completion süresi başvuru
sırrının kalan süresini aşmaz.

`process_one_resume(db, store, lease_seconds=..., max_attempts=...)`
ayrı incelenmiş worker runtime'ından çağrılmalıdır. Web süreci worker
başlatmaz. Süre dolunca aynı mantıksal run altında hesaplama tekrar
edilebilir; yalnız güncel lease sonuç yazabilir. Son denemede kesilen
iş görünür `failed/PROCESSING_INTERRUPTED` durumuna geçer.

Doğrulanmış metadata, işlem ve terminal deneme geçmişi aynı application
belgesinde gömülüdür; bu sayede metadata bağlanıp iş kaydının kaybolduğu
ayrı yazma penceresi oluşmaz. Ayrı metadata/processing koleksiyonları
oluşturulmadı; [analiz farkı](../../ANALYSIS.md) kaydedildi.
Grant özetleri için unique/sparse indeksler doğrulanır; application
belgesine TTL konmaz. Runtime indeks yetkileri staging öncesi incelenir.
Interviewer ataması ObjectId içeren `interviewer_ids` listesidir;
atama yazma API'si bu işte yoktur.

Ham PDF, çıkarılmış metin, token, imzalı URL veya exception içeriği
Mongo/audit'e yazılmaz. Candidate iletişimi yalnız gerekli application
alanlarındadır. Değiştirilen intent'lerin eski nesne referansları sınırlı
deneme sayısıyla cleanup takibi için tutulur; retention politikası
uydurulmadı. AI hiçbir durum geçişi başlatmaz.

## Devreden işler, blokajlar ve kararlar

| Konu | Sahip | Somut sonraki çıktı / kapı |
|---|---|---|
| AWS-SHARED-04: süre, yenileme, abuse ve özel/versioned S3 | Efe + Emirhan; Kaan/Barkın/Umut inceleme | Üç süre ve deneme sınırının gerekçeli değerleri; signer SDK seçimi/lockfile onayı, bucket/IAM/CORS ve gerçek overwrite/checksum testleri |
| AWS-SHARED-05: retention/silme | Efe + Emirhan + Kaan + veri sahibi; Umut doğrulama | PDF/sürümler, metadata/attempt/audit ve erişim kayıtları için süre, silme yetkisi ve sentetik doğrulama; gerçek veri kullanımından önce |
| AWS-SHARED-06: worker yürütme | Kaan + Efe + Emirhan; Umut doğrulama | Runtime/zamanlama, lease/retry değerleri ve aynı mantıksal işin canlı kesinti/toparlanma kanıtı |
| AWS-SHARED-01/02/08: staging | Efe/Umut test kapısı; Emirhan altyapı | Dört kapsam dışı testin disposition'ı; Atlas ağ/secret, OIDC ve bütçe kararı, aynı SHA TLS/SPA/CORS ve `ok/connected` |
| W5-E02 atama temsili | Oğuzhan + Efe; Umut inceleme | `interviewer_ids` okuma sözleşmesinin atama API'siyle uyum kararı; eşleşme yoksa erişim kapalı kalır |
| W5-E04 aday formu | Barkın + Efe; Umut kabul | Barkın W5 form dalıyla istemci değişikliğini uzlaştırma; canlı browser → API → depo → completion testi |
| W5-E05 hedefi | Efe + Emirhan | 13 Kasım AWS-02 ara teslimi korunur; gecikme varsa tarihli sorumlu/etki kaydı; 15 Kasım tasarım ve 16 Kasım canlı test başlangıcı etkisi değerlendirilir |

## Hafta sonu PR ve main birleşmesi

**PR:** [#57 — taslak, açık](https://github.com/bufubro-1/HireTrack/pull/57);
`main ← feature/w5-application-intake`. Project değişikliği yapılmadı.<br/>
**Kaynak commit:** [`19d3ee7`](https://github.com/bufubro-1/HireTrack/commit/19d3ee73bbcb73e121e59c906a37c22976de216c).<br/>
**Kaynak CI:** [`42512296202`](https://github.com/bufubro-1/HireTrack/actions/runs/42512296202):
backend foundation ve frontend test/lint/build **SUCCESS**. Sonraki dokümantasyon
commit'lerinin head kontrolleri PR üzerinde ayrıca izlenir.<br/>
**İnsan incelemesi:** W5-E01–03 ürün davranışları kullanıcı tarafından uygun bulundu; bağımsız teknik inceleme bekliyor.<br/>
**Main'e alınan commit:** Henüz birleşmedi; kaynak commit yalnız görev dalındadır.<br/>
**Kabul:** W5-E01–03 yerel test kanıtı ve ürün davranışı kabulü mevcut; bağımsız teknik incelemeleri açık. W5-E04 kısmi,
W5-E05 canlı kabulü `UNVERIFIED`, W5-E06 yerel raporlama mevcut.

Önerilen PR başlığı: **Implement scoped application APIs and verified resume intake**.
PR açıklaması; beş uç, atomik metadata/iş, güvenli yetki/grant sınırı,
gerçek test sonuçları, dört açık sonraki hafta testi ve AWS canlı
kapılarını içerir. Review kanıtı PR'ye, bu rapora ve yetkilendirildiğinde
ilgili Issue/Project kayıtlarına bağlanır.
