# HireTrack — MVP Delivery: Hafta 1 Backlog'u

Bu dosya, GitHub Project erişimi kurulana kadar kanonik ve içe aktarılabilir
backlog kaynağıdır. Project oluşturulduğunda aşağıdaki issue alanları, metni ve
bağımlılıkları aynen taşınır. GitHub CLI kurulumu, oturum açma ve `project`
yetkisi bu doküman değişikliğinin kapsamı dışındadır; erişim sağlanana kadar
blokaj `BLK-01` olarak kayda alınır.

## Project yapılandırması

- **Ad:** `HireTrack — MVP Delivery`
- **Alanlar:** `Status` (`Backlog`, `Ready`, `In Progress`, `In Review`,
  `Blocked`, `Done`), `Owner`, `Week`, `Work Package`, `Priority`,
  `Evidence/PR`, `Blocker`.
- **Görünümler:** Status'a göre Kanban; `Week = 1` filtreli tablo; yalnız
  kritik-yol paketlerini gösteren görünüm (`A`, `B`, `C`, `D`, `F`, `H`, `I`).
- **Başlangıç blokajı:** `BLK-01 — GitHub Project yönetici erişimi / CLI
  project kapsamı doğrulaması bekleniyor.` Sahip: Emirhan (11 Ekim'de Efe'den devraldı). Kanıt: proje URL'si ve
  Project ayarları ekranı. Durum: `Blocked` yalnızca Project kurulumu işi için.

## Epic'ler (PERT A–H)

| Epic | İş paketi | Sahip | Bağımlılık | Öncelik | Hafta |
|---|---|---|---|---|---|
| A | Gereksinim tanımı, backlog ve kabul kriterleri | Efe / Oğuzhan / Umut | — | P0 | 1 |
| B | Veri modeli, RBAC, workflow ve BDD analizi | Efe / Oğuzhan / Umut | A | P0 | 2 |
| C | Mimari tasarım ve geliştirme/CI temeli | Efe / Barkın / Kaan / Emirhan | B | P0 | 3 |
| D | Core ATS: auth, RBAC, ilan ve başvuru | Efe / Barkın / Umut | C | P0 | 4–5 |
| E | PDF, AI değerlendirme, embedding ve audit | Kaan / Efe / Umut | C; D başvuru sözleşmesi | P0 | 5–6 |
| F | Workflow, pipeline, scorecard ve bildirim | Oğuzhan / Efe / Barkın | D | P0 | 6–7 |
| G | Entegrasyon, BDD, güvenlik ve performans | Umut / Emirhan / ekip | E; F başlangıcından +5 iş günü | P0 | 7 |
| H | Stabilizasyon, demo dağıtımı ve code freeze | Oğuzhan / Efe / ekip | F, G | P0 | 8 |

> PERT kapanış faaliyeti `I` ayrıca kilometre taşı olarak takip edilir; epic
> değildir. Kritik yol için [PERT ağına](../../CMPE331/pert_chart.plantuml), tarihler
> için [Gantt çizelgesine](../../CMPE331/gantt_chart.plantuml) bakın.

## Hafta 1 alt issue'ları

| ID / Başlık | Epic | Sahip | Bağımlılık | Kabul kriteri | Kanıt alanı | İlk durum |
|---|---|---|---|---|---|---|
| W1-01 — Baseline gereksinim ve kapsam teyidi | A | Efe | — | `REQUIREMENTS.md` v1.0 baz kabul edilir; Charter dışı kapsam eklenmez; insan karar kuralı görünürdür. | Baseline bağlantısı, inceleme notu/PR | Done |
| W1-02 — Project backlog yapılandırması | A | Emirhan (Efe'den devraldı) | W1-01 | Project adı, yedi alan ve üç görünüm tanımlanır; A–H epic'leri ve alt issue'lar bağlanır. | Project URL'si, ekran görüntüsü veya bu dosya; `BLK-01` | Blocked |
| W1-03 — Veri varlıkları ve minimizasyon analizi | B | Efe / Kaan | W1-01 | Dokuz çekirdek varlık, ilişkiler, GCS/Mongo ayrımı, saklanmayacak veri ve audit ilkeleri belgelenir. | `ANALYSIS.md` bölüm 1–3, PR | Done |
| W1-04 — RBAC ve pipeline insan kontrolü | B | Efe / Oğuzhan | W1-01 | Beş rolün izin matrisi, atama kısıtları ve Offer/Rejected için yetkili insan kuralı belgelenir. | `ANALYSIS.md` bölüm 4–5, PR | Done |
| W1-05 — OpenAPI sözleşmesi taslağı | C | Efe | W1-03, W1-04 | OpenAPI 3.x belgesi JWT, 401/403/422, şemalar ve belirtilen endpointleri içerir; AI karar endpointi yoktur. | `api/openapi.yaml`, validator çıktısı/PR | Done |
| W1-06 — İzlenebilirlik ve risk kaydı | A / B | Efe / Umut / Emirhan | W1-01 | Her FR/NFR için analiz veya sözleşme referansı; açık parametreler için sahip, karar tarihi ve azaltım kaydı vardır. | `ANALYSIS.md` bölüm 6–7, PR | Done |
| W1-07 — Hafta 1 kalite kontrolü | A | Umut | W1-03–W1-06 | Markdown bağlantıları, Mermaid ve OpenAPI doğrulanır; issue satırlarında sahip/kabul/kanıt alanları bulunur. | Doğrulama komut çıktısı/PR | Ready |

## İçe aktarma ve işletim notu

Her satır GitHub issue'ya aktarılır; `Work Package` alanı epic harfi, `Week`
alanı hedef hafta, `Evidence/PR` alanı yukarıdaki kanıtla doldurulur. Pazartesi
günleri uygun işler `Ready`'ye, aktif işler `In Progress`'e alınır. Her pazar
kabul kanıtı ve `Blocker` gözden geçirilir. `BLK-01` çözüldüğünde W1-02'nin
durumu `Ready` olur; bu dosya Project ile eşitlenir.
