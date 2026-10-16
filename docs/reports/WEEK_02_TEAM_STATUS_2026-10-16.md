# HireTrack — 2. Hafta Ekip Durumu ve Devam Planı

**Değerlendirme tarihi:** 16 Ekim 2026  
**Dönem:** 12–18 Ekim 2026  
**İncelenen kaynaklar:** `origin/main` (`ef9fa6c`), açık feature branch'leri,
[personel planı](../PERSONEL_PLAN.md), kişi bazlı 2. hafta kayıtları ve GCP
kurulum kanıtı.  
**Kapsam sınırı:** Bu kayıt depodaki commit ve belgeler ile doğrulanabilen
çalışmayı özetler. GitHub Project'teki durumlar, dışarıdaki PR incelemeleri ve
henüz çalıştırılmamış testler tamamlanmış sayılmaz.

## Yönetici özeti

- Analiz, workflow, AI kararları ve QA izlenebilirliği için 2. hafta doküman
  çıktıları `main`e alınmıştır. Bunlar uygulama tamamlandı anlamına gelmez.
- Barkın'ın interviewer ve AI değerlendirme ekranlarını içeren mockup paketi
  `origin/barkin_feat` üzerinde hazırdır; `main`e henüz alınmamıştır ve ekip
  incelemesi bekler.
- Backend yalnız sağlık uç noktalarını sunar. QA'nın 40 BDD senaryosu
  uygulama bağımlılığı nedeniyle beklemededir; bu durum hata olarak
  sınıflandırılmadan önce ilgili endpointlerin uygulanması gerekir.
- DevOps temel altyapısı kuruldu: GCP API'leri, Artifact Registry, GCS bucket,
  sınırlı runtime kimliği ve Firebase projesi. Atlas, Secret Manager değerleri,
  Cloud Run servisi ve CI/CD federasyonu henüz kurulmadı.
- Kritik yol hâlâ `A → B → C → D → E → G → H`dir. 3. haftaya geçebilmek için
  kişi bazlı tasarım kararlarının birbirleriyle hizalanması ve uygulama
  sözleşmelerinin sabitlenmesi gerekir.

## Kişi bazında durum

| Sahip | Bu haftanın hedefi | Görülen kanıt | Durum | Sonraki somut iş |
|---|---|---|---|---|
| **Efe** | Risk kaydı, MongoDB tasarımı, izin matrisi ve gereksinim baz onayı | [WEEK_02_EFE.md](../WEEK_02_EFE.md), `888a6ea`, `4cf17a7`, `72c48e3`, `996d3fc`; analiz/OpenAPI güncellemeleri `main`de | **Belge/karar çıktısı kabul edilmiş.** Atlas veya backend uygulaması yapılmış değil. | 3. haftada FastAPI iskeletini MongoDB sözleşmesiyle ilerletmek; W2-D01/D02/D03'ün ortak inceleme notlarını bağlamak. |
| **Oğuzhan** | Pipeline geçişleri, scorecard ataması ve bildirim olayları | [WEEK_02_WORKFLOW.md](../workflow/WEEK_02_WORKFLOW.md), [WEEK_01_SCOPE.md](../workflow/WEEK_01_SCOPE.md), `02ce3fd` | **İncelemeye hazır taslak.** Belgenin kendi kabul tablosu Efe/QA incelemesi, sağlayıcı/retry kararı ve Project bağlantısını açık gösteriyor. | Efe ile W2-D01 kapsamını, Umut ile BDD senaryolarını ve Emirhan ile bildirim retry/saklama sınırlarını incelemek. |
| **Barkın** | Aday, recruiter ve interviewer ekran akışlarını tasarıma dönüştürmek | `main`de [FRONTEND_USER_FLOWS.md](../FRONTEND_USER_FLOWS.md); `origin/barkin_feat`te `140a802`, `97d7fe4` ve `docs/analysis/frontend/MOCKUP_BRIEF.md` | **Mockup paketi hazır, merge/inceleme bekliyor.** 13 Ekimdeki branch kanıtı test/lint/build PASS bildiriyor; bu rapor yeniden çalıştırma kanıtı değildir. | Mockup PR'ını ekip incelemesine sunmak; Oğuzhan/Efe kararlarından sonra scorecard, geçiş ve upload ekranlarını sözleşmeye bağlamak. |
| **Kaan** | Profil/assessment şeması, embedding yaklaşımı ve AI kararları | [WEEK_02_DECISIONS.md](../ai/WEEK_02_DECISIONS.md), [PROFILE_ASSESSMENT_SCHEMA.md](../ai/PROFILE_ASSESSMENT_SCHEMA.md), `315343f`–`1ff0389` | **Kararlar `main`de kayıtlı.** PyMuPDF, adapter, maskeleme ve retry uygulaması henüz yok. MVP yalnız sentetik veriyle Gemini ücretsiz kotası için tasarlanmış. | 3. haftada sağlayıcı adapter/PyMuPDF prototipini sentetik TR/EN CV'lerle kurmak; gerçek veri kapısını kapalı tutmak. |
| **Umut** | Kritik yolculuklar için BDD senaryoları ve izlenebilirlik | [WeekTwoTraceability.md](../qa/WeekTwoTraceability.md), BDD feature dosyaları, `4455f14` | **Senaryolar ve izlenebilirlik mevcut.** 1 sağlık senaryosu PASS, yetkisiz requisition senaryosu endpoint eksikliğiyle FAIL, 40 senaryo PENDING. | Endpointler geldikçe step definition/fixture eklemek; bilinen eksik endpoint ile gerçek regresyonu ayrı raporlamak. |
| **Emirhan** | GCP mimarisi, Project/backlog, güvenlik ve kalite planı | [EMIRHAN_CLOUD_ARCHITECTURE.md](../planning/EMIRHAN_CLOUD_ARCHITECTURE.md), [EMIRHAN_CI_QUALITY_PLAN.md](../planning/EMIRHAN_CI_QUALITY_PLAN.md), [EMIRHAN_WEEK_02.md](../planning/EMIRHAN_WEEK_02.md), `c99de40`, `8e74b3f` | **GCP temel kaynakları tamam; Project/backlog erişimi açık blokaj.** Cloud Run servisi, secret değerleri, Atlas ve CI deploy kimliği bekliyor. | Secret/Atlas sözleşmesi hazır olduğunda Secret Manager erişimini secret bazında eklemek; 3. haftada OIDC ve GitHub Actions kurmak. |

## DevOps ve GCP kanıtı

Kurulum, **HireTrack Staging** projesinde (`hiretrack-staging`) ve
`hiretrack.bilgi@gmail.com` hesabında yapıldı. Aşağıdaki kaynaklar mevcut ve
bu raporun tarihindeki yapılandırmayı temsil eder:

| Alan | Doğrulanan durum | Bilinçli olarak yapılmayan / açık iş |
|---|---|---|
| Maliyet | Free Trial billing bağlı; aylık ₺500 bütçe alarmı yalnız staging projesini izliyor. | Kredi bittiğinde hizmetlerin durdurulması otomatik değildir; bütçe alarmı maliyet limiti değildir. |
| API'ler | Cloud Run Admin, Artifact Registry, Cloud Build, Secret Manager, Cloud Storage ve IAM Service Account Credentials API etkin. | Gerekli oldukça ek API'ler ayrı değerlendirilir. |
| Container kayıt deposu | `europe-west3` / Docker / Standard Artifact Registry deposu: `hiretrack`. | Henüz image push edilmedi. |
| Dosya deposu | Frankfurt bölgesinde özel resume bucket oluşturuldu; Uniform erişim ve Public Access Prevention etkin. | Bucket adı, retention/silme süresi ve signed URL ömrü R-02/R-06 kararıyla kayda alınacak. |
| Runtime kimliği | `hiretrack-api-staging@hiretrack-staging.iam.gserviceaccount.com`; bucket üzerinde yalnız `Storage Object User`. | Project-wide Owner/Editor ve service-account JSON anahtarı verilmedi. |
| Frontend barındırma | Firebase, mevcut `hiretrack-staging` GCP projesine bağlandı; Analytics kapalı. | Firebase Hosting deploy'u, web uygulaması kaydı ve Firebase veri ürünleri başlatılmadı. |
| Cloud Run hazırlığı | [backend/Dockerfile](../../backend/Dockerfile) non-root Python 3.12 imajı ve `PORT` sözleşmesini içerir; yerel `/v1/health` kontrolü ile `tests/test_health.py` **2 PASS** verdi. | Cloud Run servisi, Secret Manager versiyonları, Atlas erişimi ve canlı health kabulü bekliyor. |

## Açık bağımlılıklar ve blokajlar

| ID | Etki | Sahipler | Kapanış ölçütü |
|---|---|---|---|
| BLK-01 | GitHub Project'e backlog/kanıt bağlanamıyor. | Emirhan; Project sahibi | Project URL'si, alanlar/görünümler, aktarılan işler ve yönetim erişimi doğrulaması. |
| DEP-01 | Cloud Run canlı servis kurulamıyor. | Efe, Emirhan | Atlas URI/database kararı, ağ erişim yöntemi, `MONGODB_URI` secretı ve `/v1/health = ok/connected` kanıtı. |
| DEP-02 | Canlı upload akışı kapalı. | Efe, Kaan, Emirhan | R-01 PDF sınırı, R-02 saklama/silme, imzalı URL süresi ve finalization sözleşmesi/testi. |
| DEP-03 | Frontend canlı entegrasyonu kapalı. | Efe, Barkın, Emirhan | Auth, requisition/application endpointleri ve Firebase Hosting deploy yapılandırması. |
| DEP-04 | BDD/CI kapıları henüz zorunlu değil. | Umut, Efe, Emirhan | Uygulanan endpointler, deterministik test fixture'ları, Python sürüm sabitlemesi ve GitHub Actions workflow'u. |

## Sürecin devamı

1. **Bu hafta sonu:** Barkın mockup'ı, Oğuzhan workflow taslağı ve Kaan AI
   kararları ekipçe incelenir. Kabul edilen kararlar gereksinim, OpenAPI ve
   BDD izlenebilirliğine bağlanır; kabul edilmeyen taslaklar uygulanmaz.
2. **3. hafta:** Efe FastAPI/Mongo temelini; Barkın ortak Vite bileşenlerini;
   Kaan adapter ve PDF prototipini; Umut çalıştırılabilir test fixture'larını;
   Emirhan GitHub Actions, OIDC ve staging secret tasarımını kendi branch'lerinde
   geliştirir.
3. **Sözleşme kapısı:** Auth, application/upload, AI işlem ve workflow
   endpointleri için her değişiklik OpenAPI, BDD ve frontend bağımlılığıyla
   birlikte gözden geçirilir. AI yalnız tavsiye verir; Offer/Rejected geçişini
   yetkili insan başlatır.
4. **Staging kapısı:** MongoDB Atlas ve secretlar hazır olduğunda image Artifact
   Registry'ye gönderilir, Cloud Run revision oluşturulur ve `/v1/health`in
   `ok/connected` sonucu doğrulanır. Firebase Hosting aynı committen frontend
   preview/deploy eder; mock modun canlı ürün kanıtı olmadığı açıkça belirtilir.
5. **Hafta 7–8:** Uygulanan uçtan uca akışlarda BDD, güvenlik kontrolleri,
   SonarCloud ve k6 çalıştırılır. Önceki Cloud Run revision ve Firebase release
   geri dönüş kaydı olarak korunur.

## Bu raporla yapılan bağımsız işlem

`emirhan_feat`, rapor hazırlanmadan önce `origin/main`in 17 commit gerisindeydi.
`origin/main` (`ef9fa6c`) bu dala merge edilerek ekip sözleşmeleri, AI kararları,
workflow belgeleri ve QA senaryoları DevOps çalışmasıyla hizalandı. Bu merge,
başka kişinin inceleme/teslim durumunu değiştirmez.
