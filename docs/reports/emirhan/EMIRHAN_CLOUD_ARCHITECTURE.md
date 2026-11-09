# HireTrack — Bulut mimarisi önerisi

**Sahip:** Emirhan Sandal · **Tarih:** 14 Ekim 2026 · **Hedef:** 2. hafta
**Durum:** 16 Ekimde temel staging kaynakları oluşturuldu; canlı servis ve
secret/Atlas bağımlılıkları bekliyor.

> **6 Kasım 2026 — AWS-DOC-01 güncel yönlendirme:** Bu belge ve bağlı GCP
> diyagramı Ekim ayının tarihsel tasarım/kurulum kaydıdır. Aşağıdaki sağlayıcı
> uyuşmazlığı ve durum ifadeleri o tarihe aittir; güncel cloud hedefi AWS,
> servis seçimi açıktır. Yeni mimari seçenekleri, IAM/ağ/bütçe kararları ve
> kabul kapıları [AWS geçiş kaydındadır](../../architecture/AWS_TRANSITION.md).
> GCP kaynak, billing ve izin kanıtı AWS'ye aktarılmış veya AWS'de doğrulanmış
> sayılmaz. Bu ek önceki raporu ya da GCP kaynaklarını değiştirmez.

## Kaynak ve karar sınırı

[Personel planı](../../PERSONEL_PLAN.md) Cloud Run, Firebase Hosting, GCS ve
Secret Manager tasarımını Emirhan'a atar. [Gereksinimler](../../REQUIREMENTS.md)
NFR-04, NFR-05, NFR-06 ve NFR-09 güvenlik, toparlanabilirlik ve dağıtım sınırıdır.
[Ders yönergesi](../../CMPE331/syllabus.md) mimari diyagram ve inceleme kanıtı ister.

**Karar bekleyen uyuşmazlık:** [Charter bölüm 4](../../CMPE331/CHARTER.md)
S3/R2 ve Render/App Runner yazarken personel planı GCP seçer. Bu belge haftalık
GCP görevini tasarlar; charter değişikliği onaylanmış sayılmaz. Efe'nin sağlayıcı
kararı ve charter güncellemesi dağıtımdan önce kaydedilmelidir.

## Bileşenler ve veri akışı

Kaynak diyagram: [PlantUML mimari şeması](EMIRHAN_CLOUD_ARCHITECTURE.puml).

| Bileşen | Görevi | Sakladığı veri |
|---|---|---|
| Firebase Hosting | React/Vite çıktısını HTTPS ile sunmak; SPA yollarını `index.html`e yönlendirmek | Statik dosyalar; aday verisi ve secret yok |
| Cloud Run | FastAPI `/v1` API'si, JWT/RBAC, yükleme yetkilendirme ve iş durumu | Kalıcı veri yerine MongoDB/GCS referansları |
| MongoDB Atlas | Kullanıcı, ilan, başvuru, assessment, iş durumu ve minimal audit | Yapılandırılmış kayıtlar; PDF'nin kendisi değil |
| GCS | Özel PDF nesneleri | Özgeçmiş dosyaları; public bucket yok |
| Secret Manager | Backend bağlantı ve sağlayıcı sırları | MongoDB URI; auth/AI/email uygulanınca ilgili secret'lar |
| Artifact Registry | Cloud Run container image'ları | Commit ile ilişkilendirilmiş image digest'leri |
| Cloud Logging | Operasyon hataları ve dağıtım izlenebilirliği | Request/iş ID, hata kodu; CV metni, token ve URL imzası yok |

Önerilen akış:

1. Tarayıcı Firebase'den arayüzü yükler ve Cloud Run'a HTTPS isteği yapar.
2. Backend uygulama yetkisini ve girdiyi doğrular. CORS yalnızca ilgili frontend
   origin'lerini kabul eder; CORS bir yetkilendirme mekanizması değildir.
3. Backend başvuruya bağlı, tahmin edilemeyen nesne anahtarı için kısa ömürlü,
   yöntemi ve nesnesi kısıtlı yükleme URL'si üretir. Aday GCS'ye PDF yükler.
4. Finalization API'si nesne sahibini, gerçekten yüklenmiş boyutu, PDF içeriğini
   ve checksum'u doğrular; istemcinin MIME bildirimine tek başına güvenmez.
   Doğrulanmamış dosya AI işlemine alınmaz.
5. PDF/AI işinin durumu ve hataları MongoDB'ye yazılır. Yetkili insan sonuçları
   inceler; `Offer`/`Rejected` kararı AI tarafından verilmez.

[GCS signed URL](https://cloud.google.com/storage/docs/access-control/signed-urls)
URL'yi bilen kişiye süre boyunca erişim verdiği için tam URL loglanmaz.
URL ömrü ve PDF üst boyutu henüz onaylanmamıştır; değerler R-01/R-06 kararına bağlıdır.

## Ortam ve erişim tasarımı

- Geliştirme: yerel backend/frontend, sentetik veri ve mocks.
- Staging: ayrı bucket, secret, Atlas veritabanı ve runtime hesabı. Demo ortamı
  ayrımı dağıtım haftasında kesinleştirilir; production aday verisi kullanılmaz.
- Cloud Run bölgesi, GCS konumu ve Atlas bölgesi birlikte seçilir; veri konumu,
  erişim, hizmet kullanılabilirliği ve bütçe doğrulanmadan bölge sabitlenmez.
- Runtime hesabı yalnızca kendi ortam bucket'ındaki gereken nesne işlemlerine
  ve gereken secret'lara erişir. Project-wide Owner/Editor yetkisi verilmez.
- Signed URL üretiminde anahtar dosyası yerine servis hesabı imzalama yetkisi
  değerlendirilir; imzalayan hesabın nesne erişimi ve `signBlob` yetkisi ayrıca
  doğrulanır. Silme yetkisi ancak onaylanmış silme akışı gerektiriyorsa verilir.
- Deployment hesabı runtime hesabından ayrıdır. GitHub Actions için
  [Workload Identity Federation](https://cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines)
  önerilir; güven repo ve deployment branch/environment ile sınırlandırılır.
- Atlas erişimi TLS ve sınırlı DB kullanıcısıyla sağlanır. Cloud Run çıkışının
  Atlas allowlist'ine nasıl alınacağı açık karardır; `0.0.0.0/0` varsayılan çözüm değildir.

## Secret ve frontend yapılandırması

Mevcut backend alanları `MONGODB_URI`, `MONGODB_DATABASE`, `CORS_ORIGINS`.
`MONGODB_URI` Secret Manager'dan runtime'a verilir; diğerleri ortam ayarıdır.
[Cloud Run secret dokümanı](https://cloud.google.com/run/docs/configuring/services/secrets)
uyarınca environment olarak kullanılan secret sürümü belirli versiyona sabitlenir.
Yeni JWT/AI/email ayarları ilgili kod eklendiğinde sözleşmeyle tanımlanır.

Frontend `VITE_API_BASE_URL` ve `VITE_USE_MOCKS` build sırasında belirlenir.
`VITE_*` içine secret konmaz. Mevcut backend iş/auth endpointlerini henüz
uygulamadığı için mock kapalı bir arayüz tam ürün olarak sunulamaz.

## İş sürekliliği, izleme ve geri dönüş

Personel planındaki `BackgroundTasks` kalıcı kuyruk değildir. Cloud Run
[autoscaling](https://cloud.google.com/run/docs/about-instance-autoscaling)
nedeniyle instance yaşam döngüsü arka plan işini kesebilir. Efe/Kaan ile
kalıcı iş durumu, timeout, tekrar deneme ve idempotency tasarımı kararlaştırılır;
minimum instance seçmek tek başına iş kaybını çözmez. Kabul testi: instance
kesintisinde başvuru korunmalı ve iş tekrar işlenebilir/hata görünür olmalıdır.

Staging doğrulaması yalnız HTTP 200'e bakmaz: mevcut `/v1/health` endpoint'i
veritabanı yokken 200 ve `degraded` döner. DB bağlı kabulü `status=ok` ve
`database.status=connected` gerektirir. Loglarda secret/adayı tanımlayan içerik
olmaması ayrıca doğrulanır. Önceki Cloud Run revision ve frontend sürümü geri
dönüş için kaydedilir; veri migrasyonu ayrı değerlendirilir.

## Açık kararlar ve kabul

| Konu | Sahip | Gerekli kayıt |
|---|---|---|
| GCP ile charter uyumu | Efe / Emirhan | Sağlayıcı kararı ve belge güncellemesi |
| GCP erişimi, proje ID, billing ve bütçe | Emirhan | `hiretrack-staging`, Free Trial billing ve ₺500 aylık budget alert doğrulandı |
| Bölge, GCS IAM, signed URL süresi (R-06) | Emirhan | Bölge ve izin matrisi; yükleme erişim testi |
| PDF boyutu ve doğrulama (R-01) | Efe / Kaan | Backend sınırları ve testleri |
| Saklama/silme (R-02) | Efe / Emirhan | GCS+MongoDB silme ve audit politikası |
| Arka plan işi ve Atlas ağ erişimi | Efe / Kaan / Emirhan | Kesinti toparlanma ve bağlantı kanıtı |

2. hafta tasarımının kabulü: bileşen/akış diyagramı, ortam ve izin sınırları,
secret planı, açık karar sahipleri ve insan inceleme kaydı. GCP erişimi ve
gerçek dağıtım ayrıca kanıtlanır; bu belge onları tamamlandı yapmaz.
