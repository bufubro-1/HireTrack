# HireTrack — Analiz ve Sözleşme Tabanı

**Baz:** [REQUIREMENTS.md](REQUIREMENTS.md) v1.0.2 taslağı (14 Ekim 2026); Efe'nin
onayladığı v1.0 baz commit'i `3ca0ed0` (01 Ekim 2026). Bu analiz yeni ürün
kapsamı eklemez; uygulanacak tasarım kararlarını, sınırları ve açık
parametreleri kaydeder.

## 1. Varlıklar ve ilişkiler

```mermaid
erDiagram
    INTERNAL_USER }o--o{ ROLE : atanir
    JOB_REQUISITION ||--o{ APPLICATION : kabul_eder
    CANDIDATE ||--o{ APPLICATION : gonderir
    APPLICATION ||--o| RESUME_METADATA : icerir
    APPLICATION ||--o{ AI_PROCESSING : tetikler
    AI_PROCESSING ||--o| AI_ASSESSMENT : uretir
    APPLICATION ||--o{ SCORECARD : degerlendirilir
    APPLICATION ||--o{ NOTIFICATION_EVENT : tetikler
    INTERNAL_USER ||--o{ AUDIT_RECORD : eylemi_yapar
    APPLICATION ||--o{ AUDIT_RECORD : iliskilidir
    JOB_REQUISITION ||--o{ AUDIT_RECORD : iliskilidir
```

| Varlık | Asgari veri / ilişki | Sınır |
|---|---|---|
| Internal user / role | kullanıcı kimliği, e-posta, bcrypt parola özeti, aktiflik; çoktan çoğa roller | Aday hesabı değildir; parola veya JWT audit'e yazılmaz. |
| Job requisition | başlık, açıklama, konum, istihdam bilgisi, gerekli/tercih edilen nitelikler, yayın durumu | İlan sahibi/işlem yapan insan audit edilir. |
| Candidate / application | adayın gerekli iletişim bilgisi ve hedef ilan; pipeline durumu | Başvuru bir ilan içindir; başlangıç durumu `Applied`dir. |
| Resume metadata | application ID, GCS nesne anahtarı, MIME, boyut, doğrulama/işlem durumu | PDF baytı MongoDB'ye konmaz. |
| AI processing / assessment | işlem türü, durum, model/sağlayıcı sürümü, zaman, profile/fit/gap özeti, belirsizlik | Sonuç tavsiyedir; karar veya geçiş yetkisi yoktur. |
| Scorecard | application, atanmış interviewer, dereceler, geri bildirim, gönderim zamanı | Yalnız atanmış interviewer oluşturur/okur; yetkili recruiter/manager inceler. |
| Notification event | alıcı, tetikleyen geçiş, teslim durumu, zaman | AI promptu, ham çıktı veya iç gerekçe içermez. |
| Audit record | actor/service, eylem, zaman, ilgili varlık referansı, girdi/çıktı referansı, anomali | Değiştirilemez olay kaydı; hassas ham içerik yerine referans/özet. |

## 2. Veri minimizasyonu ve saklama sınırları

- PDF resume yalnızca Google Cloud Storage'da saklanır. MongoDB'deki
  `resume_metadata` GCS nesne anahtarı, boyut, MIME türü, checksum ve işlem
  durumu gibi metadata taşır; PDF içeriği veya base64 kopyası taşımaz.
- Başvuru formu yalnızca FR-03'ü karşılayan iletişim verisini ister. İş ilanı
  eşleştirmesi için gereksiz profil verisi toplanmaz.
- Audit, yeniden üretilebilirlik için sürüm, zaman, actor/service, referans ve
  anomali özetini tutar. Ham resume metni, prompt, erişim belirteci, parola
  özeti ve ham sağlayıcı yanıtı audit'e yazılmaz.
- Depoya gerçek aday verisi, özgeçmiş, kimlik belgesi, sağlık/engellilik,
  ırk/etnik köken, din, sendika, cinsel yönelim gibi özel nitelikli veri,
  parolalar, JWT veya sağlayıcı anahtarları konmaz. Test/demo yalnız sentetik
  veri kullanır.
- Saklama süreleri, silme/anonimleştirme akışı, GCS bölgesi ve erişim günlükleri
  NFR-04/NFR-05'i koruyacak biçimde operasyon tasarımında kararlaştırılacaktır.

## 3. Audit ve AI işlem akışı

Kabul edilmiş PDF → GCS nesne kaydı → asenkron metin çıkarımı → yapılandırılmış
profil → advisory assessment/gap → recruiter görünümü. Her aşama işlem durumu,
zaman, sürüm ve varsa anomali ile audit edilir. PDF parse veya AI işlemi
başarısız olduğunda başvuru korunur; sonuç `failed`/`uncertain` olarak görünür
ve insan değerlendirmesi devam eder. Hiçbir AI hizmet kimliği `Offer` veya
`Rejected` geçişi başlatamaz.

## 3.1 Atlas geliştirme indeksleri

Atlas geliştirme cluster'ında oluşturulduğu kullanıcı tarafından doğrulanan
indeksler aşağıdadır. Backend, alan adlarını ve sorgu sırasını bu kayıtla uyumlu
tutar; `_id` için MongoDB'nin varsayılan indeksi ayrıca oluşturulmaz.

| Collection | İndeks adı | Anahtar | Seçenek | Amaç |
|---|---|---|---|---|
| `internal_users` | `uq_internal_users_email` | `email: 1` | `unique: true` | Login aramasını hızlandırır ve yinelenen e-postayı engeller. |
| `applications` | `ix_applications_job_state` | `job_id: 1, state: 1` | — | İlan ve pipeline durumuna göre recruiter listelerini hızlandırır. |
| `audit_records` | `ix_audit_entity_time` | `entity_id: 1, occurred_at: -1` | — | Bir varlığın audit geçmişini en yeniden eskiye getirir. |
| `job_requisitions` | `ix_requisitions_status` | `status: 1` | — | Yayımlanmış ilanların sorgusunu hızlandırır. |

Bu indeksler işlevsel sorgular için başlangıç setidir. Yeni sorgu kalıpları
ortaya çıktığında Atlas Performance Advisor ve sorgu ölçümüyle ek indeks
gereksinimi değerlendirilir; kullanılmayan indeks eklenmez.

## 3.2 MongoDB koleksiyon tasarımı (Hafta 2)

Bu tablo mantıksal varlıkları fiziksel saklama sınırına bağlar. Alanlar asgari
tasarım alanlarıdır; henüz uygulanmış koleksiyon veya migration değildir.
`Candidate` ayrı bir hesap/koleksiyon değildir: iletişim bilgileri yalnız ilgili
`application` içinde tutulur. `Role` sabit yetki adıdır ve `internal_users.roles`
içinde saklanır. Böylece gereksiz aday kopyaları ve rol belgeleri üretilmez.

| Koleksiyon | Asgari alanlar ve ilişki | Saklama / erişim sınırı |
|---|---|---|
| `internal_users` | `_id`, normalize `email`, `display_name`, `password_hash`, `roles[]`, `active`, oluşturma/güncelleme zamanı | Yalnız iç kullanıcı; parola özeti API veya audit yanıtına çıkmaz. |
| `job_requisitions` | `_id`, başlık, açıklama, konum, istihdam türü, gerekli/tercih edilen nitelikler, `status`, zamanlar | Kamu sorgusu yalnız `published` kayıtları döndürür. |
| `applications` | `_id`, `job_id`, gömülü asgari `candidate` iletişimi, `state`, zamanlar; görüşmeci atama referansı | `job_id` ilanı gösterir. Aday iletişimi tüm listeleme/okuma yollarında kaynak kapsamında korunur. Atama biçimi Oğuzhan'ın workflow kararıyla kesinleşir. |
| `resume_metadata` | `_id`, `application_id`, GCS nesne anahtarı, MIME, boyut, SHA-256 checksum, doğrulama/işlem durumu, zamanlar | PDF baytları yalnız GCS'dedir; nesne anahtarı yetkisiz kullanıcıya verilmez. Bölge/erişim ayarları Emirhan incelemesini bekler. |
| `candidate_access` | `_id`, `application_id`, amaç, belirteç özeti, son geçerlilik ve kullanım zamanı | İlk upload sırrı ve doğrulanmış e-posta erişim belirteci ayrı amaç/kapsam taşır; ham belirteç saklanmaz, audit/log'a yazılmaz. Süre/yenileme ayarları güvenlik incelemesini bekler. |
| `ai_processing` | `_id`, `application_id`, `run_id`, aşama, deneme numarası, durum, sürümler, `anomaly_code`, zaman | Kaan W2-D06: her aşama denemesi ayrı kayıt; terminal deneme değiştirilmez. Hata başvuruyu silmez. Ham metin, prompt ve sağlayıcı yanıtı kalıcı saklanmaz. |
| `ai_assessments` | `_id`, `application_id`, gömülü asgari profil, kriter sonuçları/kanıt referansları, gap, kodla hesaplanan puan, belirsizlik, aşama özeti, sürümler, zaman | Yalnız karar desteği; `Offer`/`Rejected` üretmez. Profil yapısı [Kaan'ın şemasına](ai/PROFILE_ASSESSMENT_SCHEMA.md) dayanır; ayrı `candidate_profiles` koleksiyonu bu on koleksiyonlu taslakta yoktur. |
| `scorecards` | `_id`, `application_id`, `interviewer_id`, yapılandırılmış puan ve geri bildirim, gönderim zamanı | Yalnız atanmış görüşmeci gönderir; yetkili recruiter/manager inceler. |
| `notification_events` | `_id`, `application_id`, alıcı referansı, tetikleyen geçiş, teslim durumu, zaman | Adaya güvenli içerik; ham AI çıktı ve iç gerekçe içermez. |
| `audit_records` | `_id`, `entity_type`, `entity_id`, insan/servis aktör referansı, `action`, zaman, girdi/çıktı referansı, `service_name`, ayrı sürüm alanları, `anomaly_code`, `masked_counts` | Eklemeli kayıt; aday iletişimi, maskeleme değerleri, sırlar ve ham içerik tutulmaz. AI servis adı `ai-pipeline` (Kaan W2-D05). |

`candidate_access` için belirteç özeti araması ve süre sonu temizliği ancak
uygulama sorgusu ve Emirhan'ın saklama kararıyla indeks olarak değerlendirilir;
oluşturulmuş indeks değildir.

`application_id` ve `job_id` ilişkileri uygulama doğrulamasıyla korunur;
MongoDB bunlara otomatik foreign key uygulamaz. Silme ve saklama süresi R-02
kararına bağlıdır. İndeks veya koleksiyon oluşturma bu belge değişikliğinin
parçası değildir.

**17 Ekim tasarım uyumu:** Kaan'ın [W2 kararları](ai/WEEK_02_DECISIONS.md)
adayın AI sonucunu görmeyeceğini, 5 MB/10 sayfa/~30.000 karakter PDF sınırlarını,
Gemini ücretsiz kotasında yalnız sentetik veriyi, maskeleme/audit alanlarını ve
yapılandırılmış profilden embedding üretimini kararlaştırdı. Efe veri-modeli
tercihi bu analiz çalışmasında profili `ai_assessments` içine gömülü tutmaktır;
ayrı koleksiyon veya oluşturulmuş Atlas Vector Search indeksi iddia edilmez.
Vektör alanının ve ilandaki nitelik embedding'inin nihai indeks/yerleşimi
uygulama tasarımı incelemesine açıktır. Bu ek Kaan'ın kararlarını Efe veya
Emirhan'ın ayrı güvenlik ve API incelemesi olarak sunmaz.

## 3.3 Sorgu ve indeks gerekçesi

Mevcut dört Atlas indeksi bölüm 3.1'deki gibi kalır. Aşağıdaki erişim kalıpları
ek indeks ihtiyacının nasıl doğrulanacağını gösterir; **öneriler oluşturulmuş
indeks değildir**.

| Sorgu / ihtiyaç | Mevcut destek | Sonraki ölçüm veya karar |
|---|---|---|
| İç kullanıcıyı normalize e-posta ile bulma | `uq_internal_users_email` | Giriş aramasında eşitlik kullanılır; `email` normalizasyonu yazma/arama yolunda aynı olmalı. |
| Yayındaki ilanları listeleme | `ix_requisitions_status` | `/jobs` sayfalamasında sıralama kesinleşirse `(status, _id)` için `explain` karşılaştırması yap. |
| Recruiter başvurularını ilan ve duruma göre filtreleme | `ix_applications_job_state` | Rol/kaynak filtresinin seçiciliğini ve sayfalama sırasını gerçek sorguyla ölç. |
| Varlığın audit geçmişini son olaydan başlayarak okuma | `ix_audit_entity_time` | `entity_type` ayırımı ve sıralama ihtiyacını sorgu planında doğrula; audit erişimini ayrıca yetkilendir. |
| Başvurunun PDF metadata'sını bulma | `_id` dışında henüz kayıtlı indeks yok | Bire bir ilişki ve upload tekrar politikası kesinleşirse `resume_metadata.application_id` tekilliğini değerlendir. |
| Başvurunun assessment, scorecard veya bildirim geçmişini okuma | `_id` dışında henüz kayıtlı indeks yok | Kaan/Oğuzhan'ın sürüm, atama ve retry kararlarından sonra `application_id` odaklı sorguları ölç. |

İndeks kabul kanıtı: sorgu şekli, `explain` çıktısı, beklenen sıralama,
tekillik gerekçesi ve yazma maliyeti birlikte kaydedilir. Belirsiz sorgular
için Atlas'ta erken indeks oluşturulmaz.

## 4. RBAC izin matrisi

`Own` adayın kendi başvurusu; `Assigned` atanmış görüşmecinin başvurusu;
`Relevant` işe alım yöneticisinin ilgili/kısa listedeki başvurusu demektir.
Yönetici erişimi operasyonel destekle sınırlı ve audit altındadır; aday verisini
gereksiz görüntülemek yetki değildir.

| Yetenek | Candidate | Recruiter | Hiring Manager | Interviewer | Administrator |
|---|---:|---:|---:|---:|---:|
| Yayındaki ilanları listele/detay gör | Evet | Evet | Evet | Evet | Evet |
| Başvuru oluştur / kendi başvurusunu oku | Evet / doğrulanmış e-posta ile Own | — | — | — | — |
| İlan oluştur, düzenle, yayınla, kapat | — | Evet | İncele | — | Evet |
| Başvuru oku | Own | Evet | Relevant | Assigned | Auditli operasyonel |
| AI assessment oku | Hayır (Kaan W2-D04a) | Evet | Relevant | Assigned | Auditli operasyonel |
| Başvuruları ilan/durumla listele | — | Evet | Relevant | Assigned | Auditli operasyonel |
| Pipeline geçişi başlat | — | Evet | Relevant başvurular | — | — |
| Interviewer ata; scorecard incele | — | Evet | Evet | Kendi gönderimi | Evet |
| Scorecard gönder | — | — | — | Assigned | — |
| Kullanıcı, rol ve atama yönet | — | — | — | — | Evet |

### 4.1 API işlemi ve kaynak kapsamı

Bu tablo [OpenAPI taslağını](../api/openapi.yaml) işlemlere açar;
henüz uygulanmış yetkilendirme kanıtı değildir. `R` recruiter, `M` hiring
manager, `I` interviewer, `A` administrator; `Relevant` ve `Assigned` yukarıdaki
kapsamlardır. Aday için dahili JWT/rol tanımlanmamıştır.

| İşlem | Mevcut sözleşmedeki erişim | Kaynak kuralı / açık nokta |
|---|---|---|
| `GET /health`, `POST /auth/login` | Kamuya açık | Sağlık yanıtı sır içermez; login yalnız iç kullanıcıya JWT verir. |
| `GET /auth/me` | Kimliği doğrulanmış iç kullanıcı | Yalnız JWT sahibinin kullanıcı kaydı döner; parola özeti yanıtlanmaz. |
| `GET /jobs`, `GET /jobs/{job_id}` | Kamuya açık | Yalnız yayımlanmış ilan; kapalı/taslak ilan dışarı çıkmaz. |
| `POST /applications` | Kamuya açık | Yayımlanmış ilana başvuru; durum `Applied`. Yanıt yalnız bir kez başvuruya bağlı, kısa ömürlü upload sırrını verir; sır veritabanında yalnız özet olarak tutulur. |
| `POST /applications/{id}/resume-upload-initiation` | Başvuruya bağlı upload sırrı | Başvuru ID'si tek başına yetmez. Sır bu başvuru ve yalnız upload başlatma işlemi için doğrulanır; geçersiz/süresi dolmuş sırla hedef verilmez. |
| `POST /candidate-access-requests`, `POST /candidate-access-sessions` | Kamuya açık; e-posta kanıtı akışı | Başvuru ID + e-posta isteğine yanıt geneldir; e-postaya tek kullanımlık kod gönderilir. Kod doğrulanınca yalnız ilgili başvuruya kapsamlı, kısa ömürlü okuma belirteci verilir. Kod/belirteç URL, log ve audit'e yazılmaz. |
| `GET /applications/{id}/candidate-view` | Doğrulanmış aday erişim belirteci | Yalnız kendi başvuru durumu ve asgari alanlar; Kaan W2-D04a uyarınca AI assessment ve iç değerlendirme yoktur. |
| `GET /applications`, `GET /applications/{id}` | R; M `Relevant`; I `Assigned`; A auditli operasyonel | Filtrelerden önce kaynak kapsamı uygulanır; adayın ayrı own-view işlemi vardır. |
| `GET /applications/{id}/assessment` | R; M `Relevant`; I `Assigned`; A auditli operasyonel | Belirsizlik/anomali ve advisory etiketi korunur; aday erişimi yoktur (W2-D04a). |
| `GET /applications/{id}/audit-records` | R; M `Relevant`; A | Yanıt ham PDF, prompt, token veya parola içermez; A erişimi auditlidir. |
| `POST /applications/{id}/transitions` | R; M `Relevant` | Kimliği doğrulanmış insan; geçersiz durum `422`. Administrator ve AI/servis hesabına izin yoktur. Oğuzhan'ın kaynak kapsamı incelemesi bekler. |
| `GET/POST /requisitions`, `PATCH /requisitions/{id}`, `POST .../publish`, `POST .../close` | R; A | Yazma işlemleri audit edilir. M için yalnız inceleme hakkı yazılı, ayrı yönetim endpointi yoktur. |
| `GET/POST /users`, `GET /roles`, `PUT /users/{id}/roles` | A | İç kullanıcı/rol yönetimi; yazma işlemleri audit edilir. |
| Scorecard ve interviewer ataması | R/M inceleme ve atama; I `Assigned` gönderim | FR-12–FR-14 için endpoint ve atama sözleşmesi henüz yok; Oğuzhan/Efe tasarımı bekler. |

JWT veya aday erişim belirteci gerektiren işlemlerde kimlik yok/geçersizse
`401`, rol veya kaynak yetkisi yoksa `403`, geçerli aktörün kapsamı dışındaki
kaydın varlığını gizlemek için `404` kullanılabilir. Şema ve iş kuralı hatası
`422`'dir. Upload sırrı yok/geçersizse `401`; geçerli sır yanlış başvuruya
uygulanırsa `404` döner. E-posta erişim isteği kayıt varlığını açığa çıkarmaz.
Atama ve `Relevant` kapsamının kanıtı kaynak düzeyinde
denetlenmelidir; yalnız JWT rol adı yeterli değildir.

## 5. Workflow ve insan karar kontrolü

Durumlar: `Applied`, `Screened`, `Technical Interview`, `Offer`, `Rejected`.
Geçiş isteği kimliği doğrulanmış bir insanın JWT'siyle gelir; servis hesabı/AI
işlemi kabul edilmez. Tüm geçişler ve özellikle `Offer` ile `Rejected` yalnız
`recruiter` veya `hiring_manager` rolündeki yetkili insan tarafından
başlatılabilir; hiring manager için ilgili başvuru kapsamı zorunludur.
Administrator geçiş başlatamaz;
yetkisiz istek `403`, kural dışı geçiş `422` döner. Transition; actor, önceki/
sonraki durum, neden (sağlandığında) ve zamanla audit edilir. Bu kural
[api/openapi.yaml](../api/openapi.yaml)'daki `POST /applications/{application_id}/transitions`
sözleşmesinin ayrılmaz parçasıdır.

## 6. Gereksinim izlenebilirliği

| Gereksinim | Analiz / sözleşme kanıtı |
|---|---|
| FR-01–FR-02 | Varlık tablosu: Job requisition; `POST/PATCH /requisitions`, `POST /requisitions/{id}/publish` |
| FR-03–FR-05 | Varlık tablosu: Application/Resume; `POST /applications`, `POST /applications/{id}/resume-upload-initiation` |
| FR-06–FR-08 | Varlık/akış: AI processing/assessment; `GET /applications/{id}/assessment` |
| FR-09–FR-11 | Bölüm 4–5; `GET /applications`, `POST /applications/{id}/transitions` |
| FR-12–FR-14 | Scorecard varlığı ve RBAC matrisi; Hafta 1 API dışında sonraki sözleşme genişletmesi |
| FR-15 | Notification event varlığı; yayınlanacak transition olayı, ayrıntılı endpoint sonraki sözleşme genişletmesi |
| FR-16–FR-17 | Bölüm 4; `/auth/*`, `/users`, `/roles`, `/users/{id}/roles` |
| FR-18 | Audit record ve bölüm 3; `GET /applications/{id}/audit-records` |
| NFR-01–NFR-05 | FastAPI/Pydantic/JWT/bcrypt sözleşmesi; bölüm 2; OpenAPI hata şemaları |
| NFR-06 | Bölüm 3, AI/parse anomali alanları |
| NFR-07–NFR-09 | Hafta 1 backlog W1-07; test/CI/performans teslim kanıtları sonraki paketlerde |

## 7. Açık teknik parametreler ve risk kaydı

| ID | Parametre / risk | Sahip | Karar zamanı | Azaltım / kabul ölçütü |
|---|---|---|---|---|
| R-01 | PDF üst boyutu ve MIME/doğrulama ayrıntısı açık | Kaan; Efe API incelemesi | Upload uygulaması öncesi | Kaan sayısal sınırları ve doğrulamayı kararlaştırır; MIME, boyut ve checksum sentetik dosyayla test edilir. |
| R-02 | Resume/audit saklama süresi ve silme politikası açık | Efe / Emirhan | Dağıtım tasarımı | Veri sahibi/onay gereksinimiyle süre belirlenir; GCS ve Mongo için doğrulanabilir silme akışı yazılır. |
| R-03 | AI sağlayıcı/model, işleme verisinin saklanması ve maliyet açık | Kaan; Efe veri incelemesi | AI tasarımı | Kaan sağlayıcı, sürüm ve veri minimizasyonu kararını kaydeder; sentetik mock ile doğrular. Audit'e ham prompt/yanıt yazılmaz. |
| R-04 | Notification sağlayıcısı/teslim politikası açık | Oğuzhan / Emirhan | Workflow tasarımı | Event outbox, teslim durumu ve AI içeriği sızdırmayan şablon kabul edilir. |
| R-05 | Sayısal performans hedefleri açık | Umut / Emirhan | Kalite kapısı | Kritik akışlar için k6 eşiği ve ölçüm ortamı belgelenir. |
| R-06 | GCS erişim/bölge ve imzalı yükleme URL'si ayrıntısı açık | Emirhan | Mimari haftası | En az ayrıcalık, kısa ömürlü URL, TLS ve erişim audit'i tasarlanır. |

Hafta 2'de bu risklerin durumu, etkisi, kanıtı ve çelişkili kararlar
[Efe'nin çalışma kaydında](WEEK_02_EFE.md) izlenir. Açık parametreler
onaylanmış değer gibi kullanılmaz.
