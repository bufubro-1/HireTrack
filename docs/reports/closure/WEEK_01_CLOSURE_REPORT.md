# HireTrack — 1. Hafta Kapanış Raporu

**Dönem:** 5–11 Ekim 2026
**Değerlendirme tarihi:** 11 Ekim 2026
**Kaynak:** [Personel planı](../../PERSONEL_PLAN.md), birleşmiş `main` geçmişi ve depodaki çıktılar

## Değerlendirme ölçütü

Her kişinin [1. hafta hedefi](../../PERSONEL_PLAN.md) somut çıktılarla karşılaştırıldı. Plandaki haftalık tamamlanma ölçütleri ayrıca Project işi/kabul kriteri, PR veya belge onayı, ilgili test ya da karar kanıtı ve blokaj kaydını gerektirir. **Kısmen tamamlandı**, hedefin bir bölümüne dair çıktı bulunup kalan bölümün açık olmasıdır. **Kanıtla doğrulanamadı**, bu depoda kişiye ait hedef çıktısının bulunmamasıdır; kişinin hiç çalışmadığı anlamına gelmez.

GitHub Project kayıtları ve belge onayları bu çalışma kopyasından doğrulanamadı; depo adresinin web görünümü erişime açık değildi. Branchin `main`e alınması tek başına PR incelemesi, Project güncellemesi veya belge onayı kanıtı sayılmadı. Açık kalanlar [personel planının 2. haftasına](../../PERSONEL_PLAN.md) aktarıldı.

## Kişi bazında gerçekleşme

| Kişi | 1. hafta hedefi | Görülen kanıt | Sonuç ve açık kalan iş |
|---|---|---|---|
| **Efe Emin Uzundemir** | Backlog/GitHub Project, gereksinim onayı, veri varlıkları, RBAC ve API taslakları | [W1 backlog](../backlog/WEEK_01_BACKLOG.md), [gereksinimler](../../REQUIREMENTS.md), [analiz](../../ANALYSIS.md), [OpenAPI](../../../api/openapi.yaml) ve [gereksinim paketi](../../planning/REQUIREMENTS_SPECIFICATION.md); `8333a04`, `70697ed` | **Kısmen tamamlandı.** Veri, RBAC, API ve belge bazlı backlog çıktıları var. W1-02 Project kurulumu `BLK-01` nedeniyle `Blocked`; Project URL'si ve gereksinim baz onayı kanıtı yok. |
| **Oğuzhan Yıldırtan** | Workflow kapsamı, aday durumları ve olay envanteri | [Gereksinimler](../../REQUIREMENTS.md) ile [analiz](../../ANALYSIS.md) aday durumlarını, insan kontrolünü ve bildirim olayının temel alanlarını içeriyor. [W1-04](../backlog/WEEK_01_BACKLOG.md) ortak sahipli ve `Done` olarak işaretli. Bu dosyaları ekleyen `8333a04` commitinin yazarı Efe; `oguzhan_feat` ucunda başlangıç commitinden başka çıktı yok. | **Ekip çıktısı kısmen tamamlandı; kişisel katkı doğrulanamadı.** Durumlar ve temel kurallar var. Oğuzhan'a ait workflow kapsamı/olay envanteri ve inceleme kanıtı görünmüyor. |
| **Barkın Yılmaz** | Kullanıcı akışları ve ekran envanteri | `425041e`, `d7a133a`, `f72ac21`; [frontend açıklaması](../../../frontend/README.md) ve aday/recruiter arayüzü ile testleri | **Kısmen tamamlandı.** Aday ve recruiter akışları uygulamada gösteriliyor. Ayrı kullanıcı akışı/ekran envanteri ve interviewer ekranlarının kapsam kaydı görünmüyor; canlı entegrasyon da açıklamada beklemede. |
| **Kaan Efe Taş** | AI/PDF sınırları, veri minimizasyonu ve audit gereksinimleri | `410e3db`; [AI/PDF sınırları](../../ai/AI_PDF_BOUNDARIES.md) üç konuyu ayrıntılı tanımlıyor | **Kısmen tamamlandı.** 1. hafta tanım çıktısı var; belge açıkça taslak ve Efe onayı bekleyen kararlar içeriyor. Onay/karar kanıtı görünmüyor. |
| **Umut Ergin Kaya** | Kabul kriterleri ve BDD senaryo taslağı | `89cdcee`; [1. hafta QA raporu](../umut/WeekOneReport.md) W1-07 kontrolünü `PASS` gösteriyor; [backlog](../backlog/WEEK_01_BACKLOG.md) ve [use case'ler](../../requirements/USE_CASES.md) kabul kriterleri içeriyor | **Kısmen tamamlandı.** Kabul kriteri ve QA kanıtı var; Umut'a ait BDD senaryo taslağı görünmüyor. QA raporundaki plan tutarsızlığı ve diğer gözlemler takip gerektiriyor. |
| **Emirhan Sandal** | GCP proje erişimi, kalite kontrolleri ve CI planı | [Analiz risk kaydı](../../ANALYSIS.md) GCS erişimi, bildirim ve performans risklerinde Emirhan'ı sahip gösteriyor; [W1-06](../backlog/WEEK_01_BACKLOG.md) ortak sahipli ve `Done`. Bu kaydı ekleyen `8333a04` commitinin yazarı Efe; `emirhan_feat` ucunda başlangıç commitinden başka çıktı yok. Depoda `.github/workflows/` veya 1. hafta DevOps planı bulunmuyor. | **Kanıtla doğrulanamadı.** Ortak risk kaydı mevcut, ancak GCP erişimi, kalite kontrol ve CI planı için Emirhan'a ait çıktı/inceleme kanıtı yok; harici erişim durumu da bilinmiyor. |

## 2. haftaya aktarılan işler

- **Efe:** Gereksinim baz onayını belgelemek.
- **Oğuzhan:** Mevcut aday durumları ve insan kontrolü kurallarını temel alarak workflow kapsamını ve olay envanterini tamamlamak; katkı veya inceleme kanıtını kaydetmek.
- **Barkın:** Aday, recruiter ve interviewer kullanıcı akışları ile ekran envanterini açıkça listelemek.
- **Kaan:** AI/PDF, veri minimizasyonu ve audit önerilerine ilişkin Efe kararını almak ve taslağı güncellemek.
- **Umut:** Kabul kriterlerinden BDD senaryo taslağı üretmek; [QA gözlemlerini](../umut/WeekOneReport.md) sahiplerine bağlamak.
- **Emirhan:** Efe'den devraldığı W1-02 GitHub Project kurulumunu ve `BLK-01` erişim blokajını çözmek, backlog'u Project'e aktarmak; GCP proje erişim kanıtını, kalite kontrol yaklaşımını ve CI planını kaydetmek.

**Kapanış sonrası sahiplik kararı (11 Ekim 2026):** Yukarıdaki kişi bazındaki 1. hafta değerlendirmesi özgün plana göredir. Açık GitHub Project işi W1-02 ve erişim blokajı `BLK-01` artık Emirhan'ın sorumluluğundadır; Efe gereksinim içeriği ve baz onayından sorumludur.

## Açık doğrulama ve riskler

- GitHub Project ve PR/onay kayıtları erişilebilir olduğunda kişi bazındaki durumlar bu kanıtlarla yeniden kontrol edilmelidir. Özellikle W1-02'nin `Blocked` kaydı ile [QA raporundaki](../umut/WeekOneReport.md) `PASS`, farklı işleri ölçer.
- QA raporu [PERT/Gantt planı](../../CMPE331/pert_chart.plantuml) ile [Project Plan](../../PROJECT_PLAN.md) arasında takvim/kritik yol tutarsızlığı ve geliştirme veritabanında `degraded` health gözlemi bildiriyor. Bunlar 1. hafta çıktılarının tamamlandığına dair kanıt sayılmadı.
- [Gereksinim paketi](../../planning/REQUIREMENTS_SPECIFICATION.md) içindeki başarısız kabul testleri sonraki uygulama işleri için bilinçli başlangıç durumudur; 1. hafta QA `PASS` sonucuyla karıştırılmamalıdır.
