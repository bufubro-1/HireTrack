# HireTrack — proje planı ve kanonik takvim

**Güncelleme:** 6 Kasım 2026 (AWS-PLAN-02; bugün kurulum ve 5–9. hafta teslimleri)
**Karar sahibi:** Efe Emin Uzundemir

Bu dosyanın önceki v1.0 çizelgesi, [PERT ağı](CMPE331/pert_chart.plantuml), [Gantt çizelgesi](CMPE331/gantt_chart.plantuml) ve [personel planı](PERSONEL_PLAN.md) ile analiz bazı, tasarım başlangıcı ve kritik yol açısından çelişiyordu. Efe, 18 Ekim'deki çalışma konuşmasında **PERT/Gantt takvimini kanonik** olarak onayladı. Önceki sürüm Git geçmişinde korunur; güncel bağımlılık ve kritik yol için PERT ağı, faaliyet tarihleri için Gantt çizelgesi esas alınır.

| Kontrol | Güncel baz |
|---|---|
| Gereksinim tanımı | 5–9 Ekim çalışma; 11 Ekim ders teslimi |
| Analiz ve workflow | 12–16 Ekim çalışma; 18 Ekim 23:59 ders teslimi |
| Mimari, API/UI ve CI temeli | 19–23 Ekim çalışma; 19–25 Ekim 3. hafta kontrolü |
| AWS-01 kurulum ve çalışan sürümün staging doğrulaması | **6 Kasım, bugün tamamlanma hedefi**; tamamlanma kanıtı bekleniyor |
| AWS-02 upload sözleşmesi ve canlı entegrasyon | 6–13 Kasım; sağlayıcıdan bağımsız geliştirme/test paralel devam eder |
| Tasarım raporu | 15 Kasım 23:59 |
| Test raporu | 29 Kasım 23:59 (updated 19 November 2026 from 22 Kasım 23:59) |
| Kod tabanı | 30 Kasım 23:59 |
| Baz kritik yol | `A → B → C → D → F → H → I`; AWS-01/02, G canlı entegrasyon kapısının ek önkoşullarıdır |

İş paketleri ve sahiplik için aşağıdaki güncel AWS görev tablosu, [WBS](planning/WBS.md) ve [personel planı](PERSONEL_PLAN.md) birlikte okunur; [4. hafta planı](reports/weekly_plan/WEEK_04_PLAN.md) tarihsel kayıttır. Dersin rapor, diyagram, test ve PR inceleme şartları [syllabusta](CMPE331/syllabus.md) tanımlıdır. Kanonik takvim seçimi, bir kilometre taşının kabul veya dış teslim kanıtı yerine geçmez.

## AWS geçişi — 6 Kasım 2026 / AWS-DOC-01

Güncel bulut hedefi AWS'dir; servis seçimi açık bırakılmıştır. [Geçiş kaydı](architecture/AWS_TRANSITION.md) güncel teknik ve yönetim kaynağıdır. W4-06 / [Issue #26](https://github.com/bufubro-1/HireTrack/issues/26), DEP-01 ve upload/güvenlik bağımlılıkları kapanmış sayılmaz; eski haftalık efor ve GCP kabul kayıtları AWS tahmini veya kanıtı değildir.

**6 Kasım uygulama yönlendirmesi — AWS-PLAN-02:** Kullanıcı AWS kurulumunu bugün bitireceklerini ve implementasyonun sürdüğünü bildirdi. AWS-01'in hedefi bu nedenle **6 Kasım gün sonudur**; bu hedef gerçekleşmiş kurulum/dağıtım kanıtı değildir. Efe ve Emirhan servis/bölge/bütçe kararını kurulumdan önce aynı gün kaydeder. Hizmet seçimi, kaynak kimliği, URL veya test sonucu bu plan tarafından uydurulmaz. Bu belge işi yalnız planları günceller; ekibin uygulaması ve canlı kanıtı ayrı izlenir.

## AWS görevleri ve sonraki haftalar

Bu tablo 5–9. haftaların AWS görev kaydıdır; yeni haftalık plan/backlog açıldığında aynı görev ID'leri kullanılır. Personel planındaki tüm ürün/API/UI/workflow/AI/QA teslimleri devam eder. Tarih aralıkları hedef takvim penceresidir, kişi-gün efor tahmini değildir; kişi başı 15–20 saatlik haftalık kapasite ve gerçek efor sahiplerce kontrol edilir.

| Görev / dönem | Tek sorumlu; katkı ve inceleme | Teslim | Önkoşul | Kabul / kanıt |
|---|---|---|---|---|
| **AWS-01 — 6 Kasım / hafta 5** | **Emirhan**; Efe API/Atlas, Barkın frontend, Umut kontrol | Servis/bölge/bütçe kaydı; hesap ve en az yetkili deploy/runtime IAM/OIDC, özel nesne deposu, secret, ağ ve log yapılandırması; manuel AWS dağıtım yolu ve mevcut çalışan API/frontend sürümünün staging dağıtımı | Efe/Emirhan servis kararı ve yetkili erişim; dağıtılabilir mevcut kaynak commit'i | Karar/CI-deploy run ve SHA; TLS, Atlas `ok/connected`, SPA rota ve CORS; sırlar frontend/logda yok. Henüz geliştirilmemiş upload/AI özellikleri kabul edilmiş sayılmaz |
| **AWS-02 — 6–13 Kasım / hafta 5–6** | **Efe**; Emirhan güvenlik/deploy, Barkın istemci, Kaan PDF/AI, Umut test | Mevcut API/UI/AI implementasyonuyla AWS nesne deposu ve upload sözleşmesini uyumlandırma; erişim/retention kararları, sürüm bağlama, kesinti toparlanması; güncel AWS mimari görselleri ve 15 Kasım tasarım raporu girdisi | Yerel/sentetik geliştirme mevcut sözleşmeyle paralel; canlı kontrol için AWS-01 ve incelenmiş AWS upload sözleşmesi | Başvuru → yetkili upload → gerçek bayt/MIME/imza/SHA-256 → aynı doğrulanmış nesnenin çıkarımı; idempotent tekrar ve hata testleri. Kaan başarısızlıkta başvurunun korunmasını, Barkın tüm gerekli imzalı başlıkları, Emirhan özel erişim/secret/log sınırlarını doğrular |
| **AWS-03 — 16–20 Kasım; rapor 22 Kasım / hafta 7** | **Umut**; Emirhan güvenlik/SonarCloud/k6, tüm ürün sahipleri entegrasyon | Çalışan AWS staging üzerinde uçtan uca BDD, RBAC/regresyon, upload/AI kesinti ve performans/güvenlik testleri; test raporu | AWS-02'nin **13 Kasım** staging ara teslimi ve ilgili çalışan workflow/scorecard/bildirim API/UI'leri; hazır parçalar üzerinde test paralel yürür | Ortam/SHA, gerçek PASS/FAIL/PENDING ve ölçümler; 401/403/kaynak kapsamı, upload ret/tekrar, AI insan karar sınırı, sanitizasyon ve toparlanma kanıtları |
| **AWS-04 — 23–27 Kasım; kabul 29 Kasım / hafta 8** | **Emirhan**; Efe freeze/demo koordinasyonu, Barkın/Kaan/Oğuzhan demo, Umut regresyon | AWS demo sürümü, önceki çalışan uygulama sürümüne geri dönüş yönergesi ve provası; kritik düzeltmeler, **27 Kasım code freeze**, hafta sonu kabul/rapor | AWS-03 sonuçlarının değerlendirilmesi ve açık kritik hataların giderilmesi | Aynı sürümün API/frontend demo ve rollback kayıtları; sentetik demo, regresyon ve performans kanıtı; açık risklerin görünür kaydı |
| **AWS-05 — 30 Kasım / hafta 9** | **Efe**; Emirhan dağıtım/erişim, diğer sahipler kendi teslim kanıtı | Son kod ve sürüm kaydı, AWS erişim/sağlık doğrulaması, test ve mimari kanıtlarının kapanışa bağlanması | AWS-04 kabulü ve gerekli insan incelemeleri | Sürüm/commit/PR, son sağlık/erişim, test raporu ve kapanış bağlantıları; dış ders teslimi yetkili insan sorumluluğunda |

AWS-01 bugün tamamlanamazsa Emirhan aynı gün kalan işi ve blokajı kaydeder; Efe AWS-02 ve canlı kabul kapılarının etkisini günceller. AWS-02 13 Kasım ara teslimi kaçarsa 16 Kasım canlı test başlangıcı ve 15/22 Kasım rapor etkisi açıkça yeniden değerlendirilir. Yerel/sentetik API/UI/AI/test ve sağlayıcıdan bağımsız CI bu nedenle durmaz; başarısız veya eksik canlı kanıt başarılı gösterilmez.

PERT/Gantt artık AWS-01/02 faaliyetlerini ve G kalite kapısına bağımlılıklarını açık gösterir; eski A–I faaliyet süreleri ve ders teslim tarihleri korunur. Baz kritik yol aynı kayıtta tutulur; yeni AWS işlerindeki gerçekleşen efor/gecikme ölçülmeden yeniden hesaplanmış kritik yol veya ek kapasite güvencesi verilmez. Veri taşıma ihtiyacı ve GCP kaynak envanteri Efe/Emirhan tarafından değerlendirilir; taşıma, trafik değişimi ve GCP kapatma ayrı açık karar/yetkilendirme gerektirir. AWS-01–05 plan hedefleridir; gerçek durum ve kanıt ilgili sahibin aynı haftalık raporuna, ortak kararlar [karar kuyruğuna](decisions.md), yetki verildiğinde ilgili Issue/Project'e kaydedilir.

## AWS-PLAN-02 belge doğrulaması — 6 Kasım

- `python3 /tmp/hiretrack-check-aws-plan.py`: yerel geçici kontrol geçti; görev ID'leri, hafta 1–4 tarihsel satırları, hafta 5 API/test/CI teslimleri, bağlantılar, PERT döngüsüzlüğü ve Gantt iş günü/tarih eşleşmeleri doğrulandı.
- `git diff --check -- docs`: geçti. Uygulama kodu, API/CI ve mevcut remediation değişiklikleri korundu.
- `java -Djava.awt.headless=true -jar /tmp/hiretrack-aws-plan-plantuml.jar -checkonly docs/CMPE331/pert_chart.plantuml docs/CMPE331/gantt_chart.plantuml`: geçti. Resmî PlantUML v1.2025.10 indirmesinin SHA-256 özeti doğrulandı; araç repo bağımlılığına eklenmedi.
- Aynı kaynaklar `-tsvg` ve `-tpng -o /tmp/hiretrack-aws-plan-diagrams` seçenekleriyle render edildi; iki PNG görsel olarak kontrol edildi. Çıktılar yalnız geçici dizindedir; tarihsel analiz SVG/PDF'leri değiştirilmedi.
- Bunlar belge/takvim kontrolleridir; gerçek AWS kurulum, canlı test veya ürün kabulü değildir. Bu değişiklik için uygulama testleri yeniden çalıştırılmadı. Servis kararları ve canlı kabul kanıtları ilgili sahiplerden beklenir.
