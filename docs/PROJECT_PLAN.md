# HireTrack — proje planı ve kanonik takvim

**Güncelleme:** 18 Ekim 2026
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

İş paketleri ve sahiplik için [WBS](planning/WBS.md), [personel planı](PERSONEL_PLAN.md) ve [3. hafta planı](WEEK_03_PLAN.md) birlikte okunur. Dersin rapor, diyagram, test ve PR inceleme şartları [syllabusta](CMPE331/syllabus.md) tanımlıdır. Kanonik takvim seçimi, bir kilometre taşının kabul veya dış teslim kanıtı yerine geçmez.
