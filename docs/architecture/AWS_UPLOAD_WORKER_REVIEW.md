# AWS-02 — Emirhan upload, secret ve worker incelemesi

**Takip:** AWS-02; AWS-SHARED-02/04/05/06/08; W5-E04/05<br/>
**Teknik inceleme sahibi:** Emirhan Sandal (`Emoli22`)<br/>
**API/veri:** Efe · **PDF/AI:** Kaan · **İstemci:** Barkın · **QA:** Umut<br/>
**Durum:** İnceleme/karar paketi; bu belge altyapı kurmaz veya canlı kabul vermez.

Kullanıcı AWS'ye bağlı konuların Emirhan'a ayrı PR ile sunulmasını istedi.
Bu dar kapsamlı paket [ortak karar PR #55](https://github.com/bufubro-1/HireTrack/pull/55)
ile koordineli ilerler; o PR'nin tüm ekip kararlarını tekrar onaylatmaz.
Kod girdisi [W5 taslak PR #57](https://github.com/bufubro-1/HireTrack/pull/57),
dağıtım girdisi [Emirhan'ın PR #54'üdür](https://github.com/bufubro-1/HireTrack/pull/54).
Kanonik takvim [proje planı](../PROJECT_PLAN.md), sağlayıcı/kabul bazı
[AWS geçiş kaydıdır](AWS_TRANSITION.md).

## İncelenecek mevcut davranış

- W5 intake, ayarsız ortamda `503` döner. `S3ResumeStore` enjekte edilen
  SDK istemcisi ister; SDK bağımlılığı ve production composition root
  henüz seçilmedi/etkinleştirilmedi.
- Taslak PUT, `Content-Type`, `If-None-Match: *` ve
  `x-amz-checksum-sha256` imzalar. API girişi hex SHA-256, imzalı başlık
  Base64'dür; istemci tüm dönen başlıkları iletir.
- Completion nesnenin tam sürümünden MIME, boyut, PDF imzası ve SHA-256
  doğrular. Metadata ve tek mantıksal çıkarım işi aynı Mongo belgesine
  atomik yazılır; geçersiz dosya bağlanmaz.
- Worker onaylı süre/deneme sınırıyla kalıcı işi claim eder. Kesintide
  aynı run yeniden hesaplanabilir; eski worker sonucu yazılamaz.
  Web süreci worker başlatmaz; Lambda yaşam döngüsü için dayanıklılık
  henüz canlı olarak kanıtlanmadı.
- Ham PDF/metin, token ve imzalı URL log/audit kaydına yazılmaz.
  Önceki upload intent'lerinin nesne referansları cleanup takibi için korunur.

Bu maddeler kod önerisinin davranışıdır; bucket/IAM veya worker'ın
AWS'de kurulmuş olduğu anlamına gelmez.

## Emirhan'dan beklenen karar ve kanıt

| Başlık | Somut inceleme / yanıt | Gerekli diğer katılım |
|---|---|---|
| AWS-SHARED-02 — Atlas | Lambda/API → Atlas ağ yolu, TLS ve secret aktarımı; scoped DB kullanıcısı; indeks hazırlama/runtime yetki ayrımı. Global allowlist varsayılmayacak. | Efe veri/API; Umut negatif erişim |
| AWS-SHARED-04 — nesne güvenliği | Özel/versioned bucket, koşullu PUT zorunluluğu, tam VersionId ile okuma ve reddedilen tam sürümü silme; runtime/deploy kimliklerinin sınırları. | Efe API; Kaan aynı nesneden çıkarım |
| AWS-SHARED-04 — süre/abuse | `APPLICATION_UPLOAD_SECRET_TTL_SECONDS`, `RESUME_UPLOAD_URL_TTL_SECONDS`, `RESUME_COMPLETION_TTL_SECONDS`, `RESUME_UPLOAD_MAX_ATTEMPTS` için gerekçeli değerler ve yenileme davranışı. Public başvuru/gateway abuse sınırı ayrıca belirlenecek. | Efe ürün/API; Umut expiry/tamper/retry |
| AWS-SHARED-04 — istemci/CORS | API origin ve iki credential başlığı; S3 PUT'taki tüm imzalı başlıklar; expired URL ve kaybolan PUT yanıtı sonrasında tekrar davranışı. | Barkın; Efe; Umut tarayıcı kabulü |
| AWS-SHARED-05 — retention | PDF/tüm sürümler, terk edilmiş intent nesneleri, metadata, deneme/audit ve erişim logları için veri türü bazlı süre, silme sahibi ve doğrulama. Bu belge varsayılan süre atamaz. | Efe, Kaan, veri sahibi; Umut silme kanıtı |
| AWS-SHARED-06 — worker | Runtime/tetikleyici, timeout, lease ve retry değerleri; shutdown/yeniden başlatmada kayıp iş/ikinci mantıksal run oluşmaması. Seçim ve maliyet açıkça kaydedilecek. | Kaan tasarım; Efe veri/API; Umut kesinti |
| SDK/deploy | Signer SDK/sürüm ve lockfile önerisi, kontrollü runtime bileşimi, gizli değerlerin frontend'e/loga ulaşmaması, seçilen SHA'nın deploy ve geri dönüş kaydı. | Efe/Kaan; Barkın; Umut |
| AWS-SHARED-08 — kapasite/takvim | Bütçe/uyarı önerisi, kalan AWS-01 maddeleri ve 13 Kasım AWS-02 ara teslimine etki. Free plan/kredi beyanı bütçe onayı sayılmaz. | Efe koordinasyon; ilgili sahipler |

**Yanıt biçimi:** karar ID'si; seçilen değer/yaklaşım ve gerekçe;
etkilenen API/kod/altyapı; sorumlu/tarih; gerekli diğer sahiplerin görüşü;
karar/review/test bağlantısı. Bir satırda Emirhan'ın teknik görüşü,
diğer karar sahiplerinin kabulü yerine geçmez.

## Canlı kabul için sentetik senaryolar

1. Aynı kaynak SHA'da API/frontend; TLS, SPA rota ve CORS;
   `/v1/health` için `ok/connected`.
2. Geçerli PDF'nin başvuru → initiation → imzalı PUT → completion →
   doğrulanan sürümden çıkarım akışı.
3. Missing/expired/tampered ve cross-application grant; private object
   erişim reddi; overwrite, MIME/imza/byte/checksum uyuşmazlığı.
4. Kaybolan PUT yanıtı, koşullu yazma `412`, süresi dolmuş URL,
   yinelenen/eşzamanlı completion: doğrulama ve tek mantıksal run.
5. Storage/DB/worker kesintisi ve yeniden başlatma; başvurunun korunması,
   görünür güvenli hata, lease/deneme sınırı ve eski worker yazma reddi.
6. Reddedilen ve terk edilmiş nesneler ile tüm sürümlerin onaylı politika
   doğrultusunda cleanup'ı; sır ve aday içeriği sızdırmayan log incelemesi.

Ortam/SHA, tam komut ve gerçek PASS/FAIL/SKIP sonucu kaydedilir.
Yerel mock testleri bu canlı senaryoların yerine geçmez.

## Bu PR'nin kabul sınırı

Emirhan'ın ilgili başlıklara teknik önerisini ve kalan blokajları kayıt
altına almak; gerekli ortak kararlar için sahip/tarih/kanıt bırakmak.
Kararlar ve canlı sonuçlar gelmeden W5-E04/05 veya AWS-01/02 kapatılmaz.
Kod, dependency lockfile, CI, kaynak, deployment, trafik veya veri
değişikliği bu belge PR'ının kapsamına girmez.
