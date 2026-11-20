# HireTrack — Personel Bazlı Haftalık Hedef Planı

**Plan dönemi:** 5 Ekim 2026 – 30 Kasım 2026  
**Haftalık çalışma kapasitesi:** Her ekip üyesi için 15–20 saat  
**Çalışma ritmi:** İşler pazartesi başlar; hedef, kanıt ve blokajlar pazar günü kontrol edilir.

## Ekip ve sorumluluklar

| Ekip üyesi         | Rol                       | Ana sorumluluk                                                                          |
| --------------------| ---------------------------| -----------------------------------------------------------------------------------------|
| Efe Emin Uzundemir | PM ve Backend/Data        | Proje koordinasyonu, FastAPI API'leri, MongoDB veri modeli ve RBAC      |
| Oğuzhan Yıldırtan  | Workflow Engineer         | Aday iş akışı, pipeline durum geçişleri, scorecard atama kuralları ve bildirim olayları |
| Barkın Yılmaz      | Frontend                  | Aday başvuru portalı, işe alım panosu, değerlendirme arayüzleri ve istemci durumu       |
| Kaan Efe Taş       | AI Pipeline               | PDF işleme, AI destekli değerlendirme, embedding eşleştirme ve audit kayıtları          |
| Umut Ergin Kaya    | QA ve Test Otomasyonu     | Unit/integration/BDD testleri, test kanıtları ve mock altyapısı                         |
| Emirhan Sandal     | DevOps, Cloud ve Security | GitHub Project yönetimi, AWS servis/dağıtım tasarımı, CI/CD, depolama, güvenlik yapılandırması, maliyet önerisi, SonarCloud ve k6 |

## Teknoloji tabanı

| Alan | Seçim |
|---|---|
| Backend | Python, FastAPI, Pydantic |
| Frontend | React, TypeScript, Vite, Tailwind CSS, Zustand, Axios, Lucide Icons, `@hello-pangea/dnd` |
| NoSQL veritabanı | MongoDB Atlas korunur; AWS bölgesine bağlantı/ağ uygunluğu doğrulanacak, cluster taşıma kararı yok |
| Dosya depolama | AWS'de özel nesne depolama; S3 önerisi açık. PDF baytları nesne deposunda, metadata MongoDB'de; mevcut upload taslağı GCS'ye özgü |
| Barındırma | AWS; FastAPI için EC2/ECS Fargate ve frontend servisi henüz seçilmedi |
| Gizli bilgiler | AWS secret yönetimi; Secrets Manager/Parameter Store seçenekleri ve runtime erişimi açık |
| PDF ve asenkron işlem | PyMuPDF ve FastAPI `BackgroundTasks`; işlem durumu, hata ve audit kaydı MongoDB'de |
| AI ve embedding | Sağlayıcı adapter katmanı, ilk geçerli sağlayıcı olarak OpenAI veya Gemini; MongoDB Atlas Vector Search ile semantik eşleştirme |
| Bildirim | SendGrid |
| Kalite ve teslimat | Pytest, Behave, SonarCloud, k6 ve GitHub Actions |

## Haftalık hedefler

**6 Kasım 2026 — AWS-DOC-01:** Aşağıdaki 1–4. hafta satırları özgün tarihsel hedeflerdir; GCP ifadeleri o dönemin bazını gösterir. Güncel yön AWS'dir ve servisler açık karardır. [Geçiş kaydı](architecture/AWS_TRANSITION.md) güncel kabul kapılarını tanımlar; eski hedefler tamamlandı veya AWS'de doğrulandı sayılmaz.

| Hafta | PM + Backend/Data - Efe | Workflow Engineer — Oğuzhan | Frontend — Barkın | AI Pipeline — Kaan | QA — Umut | DevOps & Security — Emirhan |
|---|---|---|---|---|---|---|
| **1 — 5–11 Ekim** | Backlog/GitHub Project'i kurar; gereksinim onayı, veri varlıkları, RBAC ve API taslaklarını tamamlar. | Workflow kapsamını, aday durumlarını ve olay envanterini çıkarır. | Kullanıcı akışları ve ekran envanterini çıkarır. | AI/PDF sınırlarını, veri minimizasyonunu ve audit gereksinimlerini tanımlar. | Kabul kriterleri ve BDD senaryo taslağını hazırlar. | GCP proje erişimi, kalite kontrolleri ve CI planını hazırlar. |
| **2 — 12–18 Ekim** | Risk kaydı, MongoDB koleksiyon/indeks tasarımı ve izin matrisini tamamlar. **1. haftadan:** Gereksinim baz onayı için izlenebilir kanıt kaydeder. | Pipeline durum/geçiş kuralları, scorecard atama kuralları ve bildirim olaylarını netleştirir. **1. haftadan:** Belgelenmiş aday durumları ve insan kontrolünü temel alıp workflow kapsamını ve olay envanterini tamamlar; katkı veya inceleme kanıtını kaydeder. | Aday, recruiter ve interviewer ekran akışlarını tasarıma dönüştürür. **1. haftadan:** Kullanıcı akışları ile aday/recruiter/interviewer ekran envanterini açık bir çıktıda tamamlar. | Profile/assessment şeması ve embedding yaklaşımını belirler. **1. haftadan:** AI/PDF sınırları, veri minimizasyonu ve audit önerilerini Efe'nin onayına sunar; kararları belgeye işler. | Kritik yolculuklar için BDD senaryolarını yazar. **1. haftadan:** Kabul kriterlerine bağlı BDD senaryo taslağını çıkarır; 1. hafta QA raporundaki gözlemlerin sahiplerini kaydeder. | Cloud Run, Firebase, GCS ve Secret Manager mimarisini tasarlar. **1. haftadan:** GitHub Project'i kurup W1-02 backlog'unu aktarır, `BLK-01` erişim blokajını çözer; GCP proje erişimini doğrular, kalite kontrol ve CI planını kanıt bağlantılarıyla belgeler. |
| **3 — 19–25 Ekim** | Sprint kontrolünü yürütür; FastAPI iskeleti, MongoDB bağlantısı ve OpenAPI sözleşmesini oluşturur. | Transition sözleşmesini ve geçiş kabul kriterlerini hazırlar. | Vite iskeleti, ortak bileşenler ve yönlendirmeyi kurar. | Sağlayıcı adapter arayüzü ve PyMuPDF prototipini oluşturur. | Pytest/Behave altyapısı ve sentetik mock veriyi kurar. | GitHub Actions, staging ortamı ve secret yönetimini kurar. |
| **4 — 26 Ekim–1 Kasım** | JWT, parola hashleme, rol yetkileri, kullanıcı ve ilan API'lerini tamamlar. | Workflow kurallarını auth/RBAC ve ilan akışlarıyla uyum açısından doğrular. | Giriş, yetki bazlı ekranlar ve ilan oluşturma/yayınlama akışlarını geliştirir. | AI iş kaydı modeli ve hata durumlarını uygular. | Auth/RBAC ve ilan yönetimi testlerini ekler. | Cloud Run API ve Firebase Hosting staging dağıtımını gerçekleştirir. |
| **5 — 2–8 Kasım** | Başvuru API'lerini, resume metadata ve sağlayıcıdan bağımsız upload doğrulamasını geliştirir; bugün AWS-01 için mevcut API/Atlas sürümünü doğrular, AWS-02 sözleşme ve entegrasyonunu başlatır. | Başvuru başlangıç durumu ve hata akışlarını doğrular; yeni altyapının insan kontrollü geçiş kurallarını değiştirmediğini inceler. | İlan listesi, başvuru formu ve PDF yükleme ekranlarını geliştirir; AWS-01 frontend build/API origin ve SPA rotalarını doğrular, AWS-02 upload istemcisini incelenmiş sözleşmeye bağlar. | PyMuPDF metin çıkarımı ile `BackgroundTasks` durum/hata kaydını uygular; AWS-02 için doğrulanmış nesne okuma ve kesinti toparlanmasını geliştirir. | Yerel/sentetik başvuru ve upload doğrulama başarı-hata/tekrar testlerini ekler; bugün AWS-01 sağlık/erişim kontrolüne katılır. | Sağlayıcıdan bağımsız CI kalite kapılarını uygular; AWS servis/bölge/bütçe kararını Efe ile kaydedip **AWS-01 kurulumunu 6 Kasım bugün bitirmeyi hedefler**: IAM/OIDC, özel depolama, secret/ağ/log ve mevcut API/frontend sürümünün manuel staging dağıtımı. |
| **6 — 9–15 Kasım** | Tasarım raporu teslimini koordine eder; assessment/audit API'leri ve filtrelemeyi geliştirir; AWS-02 upload sözleşmesi/gerçek nesne entegrasyonunu **13 Kasım** ara teslimine bağlar. | İnsan kontrollü pipeline kurallarını ve AI sonucunun görünürlüğünü doğrular; AWS-02 başvuru/hata kapsamını inceler. | Recruiter aday detayı ve AI değerlendirme ekranlarını geliştirir; AWS-02 imzalı upload/completion, CORS ve hata davranışlarını canlı API ile doğrular. | Embedding eşleştirmesi, yapılandırılmış assessment ve anomali kaydını uygular; AWS-02 aynı doğrulanmış nesneden çıkarım, kesinti/hata ve tekrar güvenliğini doğrular. | AI/PDF başarısızlık ve audit testlerini ekler; AWS-02 canlı upload yetki/byte/tekrar testlerini **13 Kasım** staging ara tesliminde doğrular. | AWS izleme, yapılandırma ve staging güvenlik incelemesini tamamlar; AWS-02 nesne/secret/IAM/retention kararlarını ve aynı commit'in deploy kanıtını sağlar; güncel AWS mimari görsellerini **15 Kasım** tasarım teslimine hazırlar. |
| **7 — 16–22 Kasım** | Pipeline, scorecard ve bildirim API'lerini tamamlar; AWS-03 canlı entegrasyon hatalarını giderir. | Pipeline geçişleri, scorecard atama ve bildirim olaylarını uçtan uca kabul eder. | Kanban pipeline, interviewer scorecard ve recruiter inceleme ekranlarını geliştirir; AWS-03 canlı akış testlerine katılır. | AI çıktılarındaki belirsizlik/açıklama kurallarını ve AWS kesinti toparlanmasını doğrular. | **AWS-03 / 16–20 Kasım:** AWS staging üzerinde uçtan uca BDD, entegrasyon, yetki/regresyon testlerini tamamlar; gerçek sonuçlarla test raporunu **22 Kasım** hazırlar. | AWS-03 için SonarCloud, gizli bilgi taraması ve k6 ölçümünü tamamlar; ortam/SHA, izin/log ve ölçüm kanıtını sağlar. |
| **8 — 23–29 Kasım** | Demo, hata önceliklendirme, kritik düzeltmeler ve **27 Kasım code-freeze** kontrolünü yürütür; AWS-04 kabulünü **29 Kasım** değerlendirir. | Workflow uçtan uca kontrolü ve demo senaryosunu tamamlar. | Kullanılabilirlik düzeltmeleri ve demo hazırlığını tamamlar. | AI hata/fallback doğrulaması ve sentetik demo verisini tamamlar. | AWS-04 tam regresyon, kabul testi ve test kanıtlarını tamamlar. | **AWS-04 / 23–27 Kasım:** AWS demo dağıtımı, önceki çalışan uygulama sürümüne geri dönüş yönergesi/provası ve performans kanıtını tamamlar. |
| **9 — 30 Kasım** | **AWS-05:** Kod teslimi, sürüm etiketi ve kapanış kaydını tamamlar; dağıtım/test/karar kanıtlarını son sürüme bağlar. | Workflow/audit kanıtlarını teslim eder. | Son frontend sürümünü doğrular. | AI/audit doğrulama kaydını teslim eder. | Son test özetini teslim eder. | AWS-05 son AWS dağıtım/erişim ve Atlas sağlık doğrulamasını, sürüm/rollback referanslarını tamamlar. |

**6 Kasım 2026 — PR #52 P2 review düzeltmesi:** [Review bulgusu](https://github.com/bufubro-1/HireTrack/pull/52#discussion_r4491494918) doğrultusunda 5. haftanın sağlayıcıdan bağımsız teslimleri korunur: Efe başvuru API'leri/metadata/doğrulama geliştirmesini, Umut yerel/sentetik başvuru ve upload doğrulama testlerini, Emirhan CI kalite kapılarını AWS servis seçimini beklemeden ilerletir. Bunlar ertelenmiş veya tamamlanmış sayılmaz; PR/test ve kabul kanıtları ilgili sahibin aynı haftalık raporunda izlenir. Yerel veya mock sonuçlar canlı upload/staging kabulü değildir; AWS'ye özgü upload sözleşmesi, gerçek nesne doğrulaması ve staging dağıtımı [geçiş kaydındaki](architecture/AWS_TRANSITION.md) ayrı karar/uygulama/kabul kapılarını bekler.

**AWS-PLAN-02 — bugün kurulum ve haftalar arası takip:** Kullanıcı kurulumun **6 Kasım bugün** tamamlanmasını hedeflediklerini, implementasyonun sürdüğünü bildirdi. AWS-01–05 görevlerinin tek sorumlusu, önkoşulu, tarihi ve kabul kanıtı [güncel proje planındadır](PROJECT_PLAN.md). Hafta 5'in API geliştirme, yerel/sentetik test ve CI teslimleri korunur; AWS'ye özgü canlı upload entegrasyonu AWS-02 ile 6–13 Kasım, tüm ürünün canlı kalite kabulü AWS-03 ile 16–20 Kasım izlenir. Hedefler tamamlanma beyanı değildir; kurulum/13 Kasım ara teslimi kaçarsa Emirhan/Efe aynı gün blokaj ve sonraki haftaya etkiyi kaydeder.

## Kontrol ve teslim kuralları

**AWS geçiş sorumlulukları (6 Kasım):** Efe servis kararları ve takvim etkisini koordine eder; Emirhan bulut/güvenlik kurulumunu, Barkın frontend/API origin ve SPA yönlendirmesini, Kaan PDF/AI sürekliliğini, Umut yerel ve canlı kabul testlerini yürütür. Servis/bölge/bütçe ve erişim kararları bugün AWS-01 kurulumu öncesinde kaydedilir. Veri taşıma ihtiyacı ve GCP kaynaklarının geleceği ayrı karar/yetkilendirme konusudur. Gerçek durum ve efor raporlanmadan hedefler tamamlandı veya kapasite doğrulandı sayılmaz.

Efe'nin 2. hafta görevleri, riskleri, karar bekleyen konuları ve kabul kanıtı
[2. hafta çalışma kaydında](reports/efe/WEEK_02_EFE.md) izlenir.

- Her pazartesi PM haftanın iş paketlerini belirler; Emirhan bunları GitHub Project'te `Ready` durumuna taşır. Her pazar ilgili PR, test sonucu, kabul kanıtı ve blokaj kaydı kontrol edilir.

**Sahiplik değişikliği (11 Ekim 2026):** GitHub Project kurulumu ve yönetimi Efe'den Emirhan'a devredildi. Yukarıdaki 1. hafta satırı kapanışta değerlendirilen özgün hedefi gösterir; açık W1-02 işi ve `BLK-01` blokajının güncel sahibi Emirhan'dır.

**AI/PDF karar sahipliği (14 Ekim 2026):** Yukarıdaki 2. hafta satırındaki “Efe'nin onayına sunar” ifadesi ilk planın kaydıdır. PDF sayısal sınırları, AI veri minimizasyonunun uygulama ayrıntıları, AI audit alan/olayları ve embedding kararı Kaan'a aittir; henüz onaylanmış sayılmaz. Efe API/veri entegrasyonu, Emirhan güvenlik ve saklama sınırları açısından inceleme yapar. Açık kararlar [Efe 2. hafta kaydında](reports/efe/WEEK_02_EFE.md) izlenir.
- Her geliştirme işi feature branch üzerinde yürütülür. Kod, inceleme ve ilgili otomatik testler olmadan `main` dalına alınmaz.
- Resmî teslim tarihleri: Gereksinim Tanımı **11 Ekim**, Analiz Raporu **18 Ekim**, Tasarım Raporu **15 Kasım**, Test Raporu **29 Kasım** *(updated 19 November 2026 from 22 Kasım)*, kod tabanı **30 Kasım**.
- AI değerlendirmeleri yalnızca karar desteğidir. `Offer` ve `Rejected` geçişleri sadece yetkili insan kullanıcı tarafından yapılabilir.
- Gerçek aday verisi, özgeçmiş, erişim anahtarı, token veya `.env` dosyası kaynak depoya eklenmez. Demo ve testlerde sentetik veri kullanılır.

## Haftalık tamamlanma ölçütü

Bir hedef ancak aşağıdaki koşullar sağlandığında tamamlanmış kabul edilir:

1. İlgili GitHub Project işi ve kabul kriteri güncellenmiştir.
2. Gerekli kod PR üzerinden incelenmiş ve `main` dalına alınmıştır veya doküman çıktısı onaylanmıştır.
3. İlgili otomatik testler başarılıdır; test uygulanamayan tasarım işlerinde karar/kanıt dokümante edilmiştir.
4. Bilinen risk, bağımlılık veya blokaj proje kaydında görünür durumdadır.

## PERT ve Gantt bağlantısı

Bu dosyadaki haftalık iş paketlerinin beklenen süreleri, bağımlılıkları ve
kritik yolu [PERT ağında](CMPE331/pert_chart.plantuml); tarihleri ve kilometre
taşları [Gantt çizelgesinde](CMPE331/gantt_chart.plantuml) gösterilir. Kritik
yoldaki kapsam değişikliği, aynı süre içinde eşdeğer bir iş çıkarılarak PM
tarafından değerlendirilir.
