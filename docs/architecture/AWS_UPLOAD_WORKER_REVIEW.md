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
**9 Kasım 2026 statik inceleme bazı:** PR #57
`aa0401a9602f96b2e9bcbd3ebf1c14709052df59`. Aşağıdaki mevcut davranış
bu commit'e aittir; sonraki uygulama ve canlı test sonuçları ayrı kaydedilir.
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
  aynı run yeniden hesaplanabilir. Sonuç yazma filtresi `lease_id` ve
  `processing` durumunu denetler; `lease_expires_at` denetlenmez.
  Başka worker devralıp lease ID değişince eski worker yazamaz; süre
  dolduğu halde devralma henüz yoksa eski worker hâlâ yazabilir.
  Web süreci worker başlatmaz; Lambda yaşam döngüsü için dayanıklılık
  henüz canlı olarak kanıtlanmadı.
- Ham PDF/metin, token ve imzalı URL log/audit kaydına yazılmaz.
  Önceki upload intent'lerinin nesne referansları cleanup takibi için korunur.
- Geçersiz PDF completion'ında reddedilen tam S3 sürümü hemen silinir.
  Aynı key altında güncel nesne kalmazsa geçerli koşullu PUT URL'si yeniden
  kullanılabilir. Intent `rejected` olduğunda completion reddedilir;
  bu davranış S3 replay'ini veya yetim nesne oluşmasını tek başına önlemez.

Bu maddeler kod önerisinin davranışıdır; bucket/IAM veya worker'ın
AWS'de kurulmuş olduğu anlamına gelmez.

## Emirhan'dan beklenen karar ve kanıt

| Başlık | Somut inceleme / yanıt | Gerekli diğer katılım |
|---|---|---|
| AWS-SHARED-02 — Atlas | Lambda/API → Atlas ağ yolu, TLS ve secret aktarımı; scoped DB kullanıcısı; indeks hazırlama/runtime yetki ayrımı. Global allowlist varsayılmayacak. | Efe veri/API; Umut negatif erişim |
| AWS-SHARED-04 — nesne güvenliği | Özel/versioned bucket, koşullu PUT zorunluluğu ve tam VersionId ile okuma. Aşağıdaki replay karar önerisine göre reddedilen sürümün silinme zamanı, PUT URL expiry kaydı ve yetim sürüm cleanup'ı; runtime/deploy kimliklerinin sınırları. | Efe API; Kaan aynı nesneden çıkarım; Umut replay/cleanup |
| AWS-SHARED-04 — süre/abuse | `APPLICATION_UPLOAD_SECRET_TTL_SECONDS`, `RESUME_UPLOAD_URL_TTL_SECONDS`, `RESUME_COMPLETION_TTL_SECONDS`, `RESUME_UPLOAD_MAX_ATTEMPTS` için gerekçeli değerler ve yenileme davranışı. Public başvuru/gateway abuse sınırı ayrıca belirlenecek. | Efe ürün/API; Umut expiry/tamper/retry |
| AWS-SHARED-04 — istemci/CORS | API origin ve iki credential başlığı; S3 PUT'taki tüm imzalı başlıklar; expired URL ve kaybolan PUT yanıtı sonrasında tekrar davranışı. | Barkın; Efe; Umut tarayıcı kabulü |
| AWS-SHARED-05 — retention | PDF/tüm sürümler, terk edilmiş intent nesneleri, metadata, deneme/audit ve erişim logları için veri türü bazlı süre, silme sahibi ve doğrulama. Bu belge varsayılan süre atamaz. | Efe, Kaan, veri sahibi; Umut silme kanıtı |
| AWS-SHARED-06 — worker | Runtime/tetikleyici, timeout, lease ve retry değerleri; aşağıdaki lease bitişi politikasının kararı ve devralmadan önce/sonra sonuç yazma testleri; shutdown/yeniden başlatmada kayıp iş/ikinci mantıksal run oluşmaması. Seçim ve maliyet açıkça kaydedilecek. | Kaan tasarım; Efe veri/API; Umut kesinti |
| SDK/deploy | Signer SDK/sürüm ve lockfile önerisi, kontrollü runtime bileşimi, gizli değerlerin frontend'e/loga ulaşmaması, seçilen SHA'nın deploy ve geri dönüş kaydı. | Efe/Kaan; Barkın; Umut |
| AWS-SHARED-08 — kapasite/takvim | Bütçe/uyarı önerisi, kalan AWS-01 maddeleri ve 13 Kasım AWS-02 ara teslimine etki. Free plan/kredi beyanı bütçe onayı sayılmaz. | Efe koordinasyon; ilgili sahipler |

**Yanıt biçimi:** karar ID'si; seçilen değer/yaklaşım ve gerekçe;
etkilenen API/kod/altyapı; sorumlu/tarih; gerekli diğer sahiplerin görüşü;
karar/review/test bağlantısı. Bir satırda Emirhan'ın teknik görüşü,
diğer karar sahiplerinin kabulü yerine geçmez.

## PR #58 review düzeltmesi — 9 Kasım 2026

Bu bölüm iki kararı incelemeye sunar; ortak onay veya #57'de uygulanmış
davranış beyanı değildir. **Hedef:** AWS-02 canlı kabulü öncesi, 13 Kasım.
Kaynak gereksinimler: FR-04/05/18, NFR-04/05/06.

### AWS-SHARED-06 — Süresi dolmuş lease ile sonuç yazma

[Review yorumu](https://github.com/bufubro-1/HireTrack/pull/58#discussion_r4515050055).
Mevcut #57 `backend/app/resume_processing.py` sonuç yazma filtresi süre
bitişini denetlemez. Devralma sonrası koruma, devralmadan önceki süre
aşımında koruma olduğu anlamına gelmez.

**Karar önerisi:** Başka worker devralmasa da süresi dolmuş lease sonuç
yazamaz. Atomik sonuç yazma filtresi uygulama ID, geçerli lease ID ve
`processing` durumuyla birlikte yazma anında `lease_expires_at > now`
koşulunu sağlamalıdır; eşitlik süresi dolmuş sayılır. Reddedilen yazma
başvuruyu, sonucu, audit'i veya deneme geçmişini değiştirmez. İş, mevcut
lease/retry sınırları içinde aynı mantıksal run ile toparlanabilir kalır.

**Gerekçe / alternatif:** Yalnız devralma olduğunda eski yazmayı kesmek
mevcut davranıştır; süreyi gerçek bir yazma sınırı olarak uygulamaz.
Bu alternatif ancak sahiplerin gerekçeli kararı ve buna uygun sözleşme/test
ile seçilebilir. Önerilen katı süre kontrolü henüz uygulanmış sayılmaz.
**Karar/uygulama:** Kaan tasarım, Efe veri/API; Emirhan runtime/saat ve
maliyet incelemesi; Umut test. Lease/retry sayısal değerleri açık kalır.

| Kabul vakası | Sentetik kurulum ve eylem | Önerilen politika için beklenen sonuç | #57 bazındaki statik durum |
|---|---|---|---|
| LEASE-01 — devralmadan önce expiry | Worker A'nın lease'iyle işi başlat; kontrollü saati tam expiry'ye ve ayrı bir vakada sonrasına ilerlet; B'yi çalıştırmadan A'yı bitir. | Her iki sınırda `committed=false`; resume sonucu/audit/deneme geçmişi değişmez, başvuru korunur; sonraki toparlanma aynı run ile mümkündür. | Süre filtresi yok; A'nın yazması mümkün. Uygulama/test açığı. |
| LEASE-02 — devralmadan sonra eski sonuç | A'yı beklet; expiry sonrası B aynı işi yeni lease ID ile devralsın; sonra A'yı bitir, B'yi kendi süresi içinde tamamla. | A `committed=false`; B'nin lease/durumu korunur; yalnız B bir sonuç yazar, mantıksal run ID değişmez. | Lease ID/durum filtresi mevcut; güncel yerel test ve canlı kanıt ayrıca gerekir. |

Süre dolmadan geçerli lease ile normal sonuç yazma da pozitif kontrol olarak
çalıştırılır. Yerel test kontrollü saat ve eşzamanlılık bariyeriyle yapılır;
canlı worker kesinti/devralma kanıtı aynı kaynak SHA için ayrıca kaydedilir.

### AWS-SHARED-04/05 — Reddedilen S3 sürümü ve PUT replay

[Review yorumu](https://github.com/bufubro-1/HireTrack/pull/58#discussion_r4515050071).
[S3 koşullu yazma belgesi](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html)
`If-None-Match: *` kontrolünün güncel nesne sürümüne uygulandığını açıklar;
key boşsa veya güncel sürüm delete marker ise yazma mümkün olabilir.
[Presigned URL belgesi](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)
URL'nin geçerlilik süresince tekrar kullanılabildiğini belirtir. Bu nedenle
tam VersionId ile hemen silme tek başına replay koruması değildir.

**Karar önerisi:** Reddedilen intent kalıcı olarak terminal işaretlenir;
PUT URL'si geçerliyken key'i yeniden yazılabilir yapan sürüm silme veya
delete marker oluşturma yapılmaz. Reddedilen güncel sürüm özel bucket'ta
kalır; completion'a bağlanmaz ve worker'a verilmez. Son imzalı PUT'nin
gerçek expiry'si kalıcı cleanup kaydında tutulur; completion token expiry'si
bu zamanın yerine kullanılmaz. Süre dolmadan başlamış PUT'ların bitişi ve
eşzamanlı cleanup/replay riski de ele alındıktan sonra tam sürüm temizliği
yapılır; eşdeğer erken silme önlemi ancak yazmayı engellediği kanıtlanırsa
seçilebilir. Lifecycle kuralları da bu bekleme sınırını korumalıdır.

**Uygulama açığı / takip:** #57 PUT expiry'sini yanıtta döndürür ancak
intent'te kalıcı saklamaz; reddedilen sürümü hemen siler. Terminal durumun
silmeden önce güvenle yazılması, key/VersionId/expiry içeren asgari cleanup
kaydı, deneme/tekrar ve yetim sürüm taraması ayrı uygulama/test ister.
İmzalı URL, token, PDF veya aday içeriği cleanup/log kanıtına alınmaz.
**Karar:** Efe API/veri ve Emirhan depolama/güvenlik; Kaan çıkarım sınırı,
Umut negatif kabul ve veri sahibi retention incelemesi. Saklama, cleanup
takvimi ve devam eden PUT'lar için sayısal sınırlar onay bekler.

| Kabul vakası | Sentetik kurulum ve eylem | Beklenen sonuç / kanıt |
|---|---|---|
| REPLAY-01 — URL geçerliyken tekrar | İmzalı checksum'u eşleşen fakat PDF imzası geçersiz sentetik nesneyi yükle, completion ile reddet; aynı URL/başlık/gövde ile PUT'yi tekrar et. | Önerilen korunan güncel sürümle koşullu PUT `412` döner. Eski hemen-silme davranışı ayrıca regresyon vakası olarak çalıştırılır: yeniden PUT başarılı olsa bile terminal intent completion'ı reddeder; resume bağı kurulmaz, worker claim'i/run oluşmaz. Başvuru korunur. |
| REPLAY-02 — expiry ve yetim cleanup | Reddedilmiş/terk edilmiş key'in tüm sürümlerini izle; expiry sınırında başlamış PUT ile cleanup yarışını da çalıştır. URL artık geçersiz ve devam eden yazmalar ele alınmışken cleanup'ı tekrar çalıştır. | Expiry sonrası yeni PUT reddedilir; replay'den kalan yetim sürümler dahil tüm hedef sürümler onaylı politikaya göre temizlenir. Sürüm listeleme ile silme doğrulanır, cleanup tekrarı güvenlidir. Hiçbir aşamada resume bağı veya worker işi oluşmaz. |

**Kanıt ayrımı:** Yukarıdaki vakalar **PENDING**. Bu belge düzeltmesinde
yerel runtime testi veya canlı AWS testi çalıştırılmadı. #57'deki uygulama
değişikliği ve sentetik yerel testler kendi commit/komut/sonuçlarıyla;
gerçek versioned bucket/IAM ve worker testleri ortam/SHA/komut/sonuçlarıyla
ayrı kaydedilecek. Belge kontrolleri bu kabul vakalarını PASS yapmaz.
Karar, uygulama ve canlı kabul kanıtları PR #58'e ve ilgili sahiplerin
güncel haftalık raporlarına bağlanacak; AWS-02 kapısı açık kalır.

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
   görünür güvenli hata, lease/deneme sınırı; LEASE-01 ve LEASE-02 ile
   devralmadan önce/sonra eski worker yazma politikası ayrı doğrulanır.
6. Reddedilen ve terk edilmiş nesneler ile tüm sürümlerin onaylı politika
   doğrultusunda cleanup'ı; REPLAY-01 ve REPLAY-02 ile geçerli URL replay'i,
   başvuru/worker izolasyonu ve yetim sürüm silinmesi; sır ve aday içeriği
   sızdırmayan log incelemesi.

Ortam/SHA, tam komut ve gerçek PASS/FAIL/SKIP sonucu kaydedilir.
Yerel mock testleri bu canlı senaryoların yerine geçmez.

## Bu PR'nin kabul sınırı

Emirhan'ın ilgili başlıklara teknik önerisini ve kalan blokajları kayıt
altına almak; gerekli ortak kararlar için sahip/tarih/kanıt bırakmak.
Kararlar ve canlı sonuçlar gelmeden W5-E04/05 veya AWS-01/02 kapatılmaz.
Kod, dependency lockfile, CI, kaynak, deployment, trafik veya veri
değişikliği bu belge PR'ının kapsamına girmez.
