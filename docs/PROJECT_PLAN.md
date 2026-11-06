# HireTrack — proje planı ve kanonik takvim

**Güncelleme:** 6 Kasım 2026 (AWS geçiş eki; takvim bazı 18 Ekim)
**Karar sahibi:** Efe Emin Uzundemir

Bu dosyanın önceki v1.0 çizelgesi, [PERT ağı](CMPE331/pert_chart.plantuml), [Gantt çizelgesi](CMPE331/gantt_chart.plantuml) ve [personel planı](PERSONEL_PLAN.md) ile analiz bazı, tasarım başlangıcı ve kritik yol açısından çelişiyordu. Efe, 18 Ekim'deki çalışma konuşmasında **PERT/Gantt takvimini kanonik** olarak onayladı. Önceki sürüm Git geçmişinde korunur; güncel bağımlılık ve kritik yol için PERT ağı, faaliyet tarihleri için Gantt çizelgesi esas alınır.

| Kontrol | Güncel baz |
|---|---|
| Gereksinim tanımı | 5–9 Ekim çalışma; 11 Ekim ders teslimi |
| Analiz ve workflow | 12–16 Ekim çalışma; 18 Ekim 23:59 ders teslimi |
| Mimari, API/UI ve CI temeli | 19–23 Ekim çalışma; 19–25 Ekim 3. hafta kontrolü |
| Tasarım raporu | 15 Kasım 23:59 |
| Test raporu | 22 Kasım 23:59 |
| Kod tabanı | 30 Kasım 23:59 |
| Kritik yol | `A → B → C → D → F → H → I` |

İş paketleri ve sahiplik için [WBS](planning/WBS.md), [personel planı](PERSONEL_PLAN.md) ve tarihsel [4. hafta planı](reports/weekly_plan/WEEK_04_PLAN.md) birlikte okunur. Dersin rapor, diyagram, test ve PR inceleme şartları [syllabusta](CMPE331/syllabus.md) tanımlıdır. Kanonik takvim seçimi, bir kilometre taşının kabul veya dış teslim kanıtı yerine geçmez.

## AWS geçişi — 6 Kasım 2026 / AWS-DOC-01

Güncel bulut hedefi AWS'dir; servis seçimi açık bırakılmıştır. [Geçiş kaydı](architecture/AWS_TRANSITION.md) güncel teknik ve yönetim kaynağıdır. W4-06 / [Issue #26](https://github.com/bufubro-1/HireTrack/issues/26), DEP-01 ve upload/güvenlik bağımlılıkları kapanmış sayılmaz; eski haftalık efor ve GCP kabul kayıtları AWS tahmini veya kanıtı değildir.

Efe belge ve takvim koordinasyonunu; Emirhan hesap/bölge, servis, IAM, ağ ve maliyet önerisini yürütür. Barkın frontend barındırma/entegrasyonunu, Kaan PDF/AI toparlanmasını, Umut kabul ve hata senaryolarını inceler. İlk kapı servis/bütçe/ağ kararlarının kaydı; sonraki kapı ayrı uygulama işiyle aynı commit'in API/frontend, bağlı Atlas sağlık, yetki, upload ve geri dönüş kanıtıdır. Mevcut manuel GCP workflow'u bu belgeyle AWS'ye dönüşmez.

PERT/Gantt süreleri, kritik yol ve ders teslim tarihleri değiştirilmedi. AWS geçişinin efor ve kritik yol etkisi henüz ölçülmedi; Efe, sahiplerin tahminleriyle etkisini değerlendirmeden yeni tarih veya yetişme güvencesi verilmez. Veri taşıma ve GCP kaynaklarını kapatma ayrı envanter, karar ve yetkilendirme gerektirir.
