# HireTrack — 2. Hafta Ekip Durumu ve Devam Planı

**Değerlendirme tarihi:** 16 Ekim 2026  
**Dönem:** 12–18 Ekim 2026  
**İncelenen kaynaklar:** `origin/main` (`fc0865b`), açık feature branch'leri,
[personel planı](../../PERSONEL_PLAN.md), kişi bazlı 2. hafta kayıtları ve GCP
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
- DevOps staging temeli tamamlandı: GCP API'leri, Artifact Registry, özel GCS
  bucket, sınırlı runtime kimliği, Firebase bağlantısı, GitHub OIDC federasyonu,
  CI/CD ve ilk Cloud Run revision'ı doğrulandı. Atlas URI'si ve Secret Manager
  değerleri ekip bağımlılığı olarak açıktır.
- Kritik yol hâlâ `A → B → C → D → E → G → H`dir. 3. haftaya geçebilmek için
  kişi bazlı tasarım kararlarının birbirleriyle hizalanması ve uygulama
  sözleşmelerinin sabitlenmesi gerekir.

## Kişi bazında durum

| Sahip | Bu haftanın hedefi | Görülen kanıt | Durum | Sonraki somut iş |
|---|---|---|---|---|
| **Efe** | Risk kaydı, MongoDB tasarımı, izin matrisi ve gereksinim baz onayı | [WEEK_02_EFE.md](../efe/WEEK_02_EFE.md), `888a6ea`, `4cf17a7`, `72c48e3`, `996d3fc`; analiz/OpenAPI güncellemeleri `main`de | **Belge/karar çıktısı kabul edilmiş.** Atlas veya backend uygulaması yapılmış değil. | 3. haftada FastAPI iskeletini MongoDB sözleşmesiyle ilerletmek; W2-D01/D02/D03'ün ortak inceleme notlarını bağlamak. |
| **Oğuzhan** | Pipeline geçişleri, scorecard ataması ve bildirim olayları | [WEEK_02_WORKFLOW.md](../oguzhan/WEEK_02_WORKFLOW.md), [WEEK_01_SCOPE.md](../oguzhan/WEEK_01_SCOPE.md), `02ce3fd` | **İncelemeye hazır taslak.** Belgenin kendi kabul tablosu Efe/QA incelemesi, sağlayıcı/retry kararı ve Project bağlantısını açık gösteriyor. | Efe ile W2-D01 kapsamını, Umut ile BDD senaryolarını ve Emirhan ile bildirim retry/saklama sınırlarını incelemek. |
| **Barkın** | Aday, recruiter ve interviewer ekran akışlarını tasarıma dönüştürmek | `main`de [FRONTEND_USER_FLOWS.md](../../frontend/FRONTEND_USER_FLOWS.md); `origin/barkin_feat`te `140a802`, `97d7fe4` ve `docs/analysis/frontend/MOCKUP_BRIEF.md` | **Mockup paketi hazır, merge/inceleme bekliyor.** 13 Ekimdeki branch kanıtı test/lint/build PASS bildiriyor; bu rapor yeniden çalıştırma kanıtı değildir. | Mockup PR'ını ekip incelemesine sunmak; Oğuzhan/Efe kararlarından sonra scorecard, geçiş ve upload ekranlarını sözleşmeye bağlamak. |
| **Kaan** | Profil/assessment şeması, embedding yaklaşımı ve AI kararları | [WEEK_02_DECISIONS.md](../kaan/WEEK_02_DECISIONS.md), [PROFILE_ASSESSMENT_SCHEMA.md](../../ai/PROFILE_ASSESSMENT_SCHEMA.md), `315343f`–`1ff0389` | **Kararlar `main`de kayıtlı.** PyMuPDF, adapter, maskeleme ve retry uygulaması henüz yok. MVP yalnız sentetik veriyle Gemini ücretsiz kotası için tasarlanmış. | 3. haftada sağlayıcı adapter/PyMuPDF prototipini sentetik TR/EN CV'lerle kurmak; gerçek veri kapısını kapalı tutmak. |
| **Umut** | Kritik yolculuklar için BDD senaryoları ve izlenebilirlik | [WeekTwoTraceability.md](../umut/WeekTwoTraceability.md), BDD feature dosyaları, `4455f14` | **Senaryolar ve izlenebilirlik mevcut.** 1 sağlık senaryosu PASS, yetkisiz requisition senaryosu endpoint eksikliğiyle FAIL, 40 senaryo PENDING. | Endpointler geldikçe step definition/fixture eklemek; bilinen eksik endpoint ile gerçek regresyonu ayrı raporlamak. |
| **Emirhan** | GCP mimarisi, Project/backlog, güvenlik ve kalite planı | [OIDC kaydı](../emirhan/EMIRHAN_OIDC_RUNBOOK.md), [Emirhan çalışma kaydı](../emirhan/EMIRHAN_WEEK_02.md), [Project #2](https://github.com/users/bufubro-1/projects/2), [CI](https://github.com/bufubro-1/HireTrack/actions/runs/38891186277), [staging deploy](https://github.com/bufubro-1/HireTrack/actions/runs/38891469045) | **Bağımsız DevOps işleri tamam.** OIDC ile anahtarsız deploy, SHA imajı ve ilk Cloud Run revision'ı kanıtlandı. | Efe Atlas URI'si/erişim sözleşmesini sağladığında Secret Manager'a secret eklemek ve runtime hesabına yalnız o secret için erişim vermek. |

## DevOps ve GCP kanıtı

Kurulum, **HireTrack Staging** projesinde (`hiretrack-staging`) ve
`hiretrack.bilgi@gmail.com` hesabında yapıldı. Aşağıdaki kaynaklar mevcut ve
bu raporun tarihindeki yapılandırmayı temsil eder:

| Alan | Doğrulanan durum | Bilinçli olarak yapılmayan / açık iş |
|---|---|---|
| Maliyet | Free Trial billing bağlı; aylık ₺500 bütçe alarmı yalnız staging projesini izliyor. | Kredi bittiğinde hizmetlerin durdurulması otomatik değildir; bütçe alarmı maliyet limiti değildir. |
| API'ler | Cloud Run Admin, Artifact Registry, Cloud Build, Secret Manager, Cloud Storage ve IAM Service Account Credentials API etkin. | Gerekli oldukça ek API'ler ayrı değerlendirilir. |
| Container kayıt deposu | `europe-west3` / Docker / Standard Artifact Registry deposu: `hiretrack`; SHA etiketiyle ilk image push edildi. | Image digest: `sha256:5277df91eea0463658bc266fc993cb38b8652cf305f766fa66d169df948738dc`. |
| Dosya deposu | Frankfurt bölgesinde özel resume bucket oluşturuldu; Uniform erişim ve Public Access Prevention etkin. | Bucket adı, retention/silme süresi ve signed URL ömrü R-02/R-06 kararıyla kayda alınacak. |
| Runtime kimliği | `hiretrack-api-staging@hiretrack-staging.iam.gserviceaccount.com`; bucket üzerinde yalnız `Storage Object User`. | Project-wide Owner/Editor ve service-account JSON anahtarı verilmedi. |
| Frontend barındırma | Firebase, mevcut `hiretrack-staging` GCP projesine bağlandı; Analytics kapalı. | Firebase Hosting deploy'u, web uygulaması kaydı ve Firebase veri ürünleri başlatılmadı. |
| CI/CD kimliği | GitHub OIDC Workload Identity Pool/provider, deploy service account ve sınırlı Artifact Registry/Cloud Run/runtime izinleri kuruldu. Service-account JSON anahtarı kullanılmadı. | PR CI bulut yetkisi almaz; yalnız `main` push'u staging deploy job'ını çalıştırır. |
| Cloud Run | `hiretrack-api-staging-00001-9c6` revision'ı `europe-west3`te %100 trafiğe alındı. | Servis private'tır; anonim `/v1/health` isteği 403 verir. Atlas/Secret Manager bağlı olmadığı için uygulama health kabulü henüz `ok/connected` değildir. |

## Açık bağımlılıklar ve blokajlar

| ID | Etki | Sahipler | Kapanış ölçütü |
|---|---|---|---|
| DEP-01 | Cloud Run'da Atlas bağlı health kabulü yapılamıyor. | Efe, Emirhan | Atlas URI/database kararı, ağ erişim yöntemi, `MONGODB_URI` secretı ve `/v1/health = ok/connected` kanıtı. |
| DEP-02 | Canlı upload akışı kapalı. | Efe, Kaan, Emirhan | R-01 PDF sınırı, R-02 saklama/silme, imzalı URL süresi ve finalization sözleşmesi/testi. |
| DEP-03 | Frontend canlı entegrasyonu kapalı. | Efe, Barkın, Emirhan | Auth, requisition/application endpointleri ve Firebase Hosting deploy yapılandırması. |
| DEP-04 | Uygulama kapsamı genişledikçe BDD/CI kalite kapıları genişletilmeli. | Umut, Efe, Emirhan | Uygulanan endpointler, deterministik test fixture'ları ve ilgili testlerin CI workflow'una eklenmesi. |

## Sürecin devamı

1. **Bu hafta sonu:** Barkın mockup'ı, Oğuzhan workflow taslağı ve Kaan AI
   kararları ekipçe incelenir. Kabul edilen kararlar gereksinim, OpenAPI ve
   BDD izlenebilirliğine bağlanır; kabul edilmeyen taslaklar uygulanmaz.
2. **3. hafta:** Efe FastAPI/Mongo temelini; Barkın ortak Vite bileşenlerini;
   Kaan adapter ve PDF prototipini; Umut çalıştırılabilir test fixture'larını
   geliştirir. Emirhan'ın OIDC/CI/CD ve ilk staging deploy kanıtı tamamdır;
   Atlas sözleşmesi gelince secret bazlı runtime bağlama yapılır.
3. **Sözleşme kapısı:** Auth, application/upload, AI işlem ve workflow
   endpointleri için her değişiklik OpenAPI, BDD ve frontend bağımlılığıyla
   birlikte gözden geçirilir. AI yalnız tavsiye verir; Offer/Rejected geçişini
   yetkili insan başlatır.
4. **Staging kapısı:** MongoDB Atlas ve secretlar hazır olduğunda runtime
   revision'ına secret referansı eklenir ve `/v1/health`in `ok/connected` sonucu
   doğrulanır. Firebase Hosting aynı committen frontend preview/deploy eder;
   mock modun canlı ürün kanıtı olmadığı açıkça belirtilir.
5. **Hafta 7–8:** Uygulanan uçtan uca akışlarda BDD, güvenlik kontrolleri,
   SonarCloud ve k6 çalıştırılır. Önceki Cloud Run revision ve Firebase release
   geri dönüş kaydı olarak korunur.

## Bu raporla yapılan bağımsız işlem

`emirhan_feat`, rapor hazırlanmadan önce `origin/main`in 17 commit gerisindeydi.
`origin/main` (`ef9fa6c`) bu dala merge edilerek ekip sözleşmeleri, AI kararları,
workflow belgeleri ve QA senaryoları DevOps çalışmasıyla hizalandı. Bu merge,
başka kişinin inceleme/teslim durumunu değiştirmez.

## 16 Ekim DevOps kapanış eki

PR #18 [`fc0865b`](https://github.com/bufubro-1/HireTrack/commit/fc0865bef9e190474eed0beefc1a384a3d6d5c00)
ile `main`e merge edildi. Başarılı [CI](https://github.com/bufubro-1/HireTrack/actions/runs/38891186277)
sonrasında [staging deploy](https://github.com/bufubro-1/HireTrack/actions/runs/38891469045)
GitHub OIDC federasyonuyla çalıştı; service-account JSON anahtarı kullanılmadı.
Cloud Run `hiretrack-api-staging-00001-9c6` revision'ı %100 trafiğe alındı.

Bu kanıt Emirhan'ın bağımsız GCP, CI/CD ve staging deploy görevlerini kapatır.
Atlas bağlantısı, `MONGODB_URI` secretı, frontend canlı API erişimi ve ürün
özelliklerinin kabulü diğer sahiplerin çıktısına bağlıdır; bunlar tamamlanmış
olarak işaretlenmez.
