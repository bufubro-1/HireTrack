# HireTrack — Analiz ve Sözleşme Tabanı

**Baz:** [REQUIREMENTS.md](REQUIREMENTS.md) v1.0 (01 Ekim 2026). Bu analiz yeni
ürün kapsamı eklemez; uygulanacak tasarım kararlarını, sınırları ve açık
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

## 4. RBAC izin matrisi

`Own` adayın kendi başvurusu; `Assigned` atanmış görüşmecinin başvurusu;
`Relevant` işe alım yöneticisinin ilgili/kısa listedeki başvurusu demektir.
Yönetici erişimi operasyonel destekle sınırlı ve audit altındadır; aday verisini
gereksiz görüntülemek yetki değildir.

| Yetenek | Candidate | Recruiter | Hiring Manager | Interviewer | Administrator |
|---|---:|---:|---:|---:|---:|
| Yayındaki ilanları listele/detay gör | Evet | Evet | Evet | Evet | Evet |
| Başvuru oluştur / kendi başvurusunu oku | Evet / Own | — | — | — | — |
| İlan oluştur, düzenle, yayınla, kapat | — | Evet | İncele | — | Evet |
| Başvuru/AI assessment oku | Own | Evet | Relevant | Assigned | Auditli operasyonel |
| Başvuruları ilan/durumla listele | — | Evet | Relevant | Assigned | Auditli operasyonel |
| Pipeline geçişi başlat | — | Evet | Yetkili karar durumları | — | — |
| Interviewer ata; scorecard incele | — | Evet | Evet | Kendi gönderimi | Evet |
| Scorecard gönder | — | — | — | Assigned | — |
| Kullanıcı, rol ve atama yönet | — | — | — | — | Evet |

## 5. Workflow ve insan karar kontrolü

Durumlar: `Applied`, `Screened`, `Technical Interview`, `Offer`, `Rejected`.
Geçiş isteği kimliği doğrulanmış bir insanın JWT'siyle gelir; servis hesabı/AI
işlemi kabul edilmez. Tüm geçişler, `Offer` ve `Rejected` dahil, yalnız
`recruiter` veya `hiring_manager` rolündeki yetkili insan tarafından başlatılabilir;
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
| R-01 | PDF üst boyutu ve MIME/doğrulama ayrıntısı açık | Efe / Kaan | Mimari haftası | Uygulama öncesi limit belirlenir; sadece `application/pdf`, boyut limiti ve checksum test edilir. |
| R-02 | Resume/audit saklama süresi ve silme politikası açık | Efe / Emirhan | Dağıtım tasarımı | Veri sahibi/onay gereksinimiyle süre belirlenir; GCS ve Mongo için doğrulanabilir silme akışı yazılır. |
| R-03 | AI sağlayıcı/model, prompt saklama ve maliyet açık | Kaan / Efe | AI tasarımı | Adapter, sürüm kaydı, sentetik mock ve ham prompt/yanıtı saklamama uygulanır. |
| R-04 | Notification sağlayıcısı/teslim politikası açık | Oğuzhan / Emirhan | Workflow tasarımı | Event outbox, teslim durumu ve AI içeriği sızdırmayan şablon kabul edilir. |
| R-05 | Sayısal performans hedefleri açık | Umut / Emirhan | Kalite kapısı | Kritik akışlar için k6 eşiği ve ölçüm ortamı belgelenir. |
| R-06 | GCS erişim/bölge ve imzalı yükleme URL'si ayrıntısı açık | Emirhan | Mimari haftası | En az ayrıcalık, kısa ömürlü URL, TLS ve erişim audit'i tasarlanır. |
