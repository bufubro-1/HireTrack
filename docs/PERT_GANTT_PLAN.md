# HireTrack — PERT ve Gantt Planı

**Plan dönemi:** 5 Ekim 2026 – 30 Kasım 2026  
**Zaman birimi:** İş günü; hafta sonları çalışma paketi süresine dahil değildir.  
**Haftalık kontrol:** Her pazar, o haftanın kabul kanıtları, riskleri ve blokajları gözden geçirilir.

PlantUML kaynakları: [PERT ağı](CMPE331/pert_chart.plantuml) ve [Gantt çizelgesi](CMPE331/gantt_chart.plantuml). Kritik yol faaliyetleri her iki şemada da kırmızıyla işaretlenmiştir.

## PERT faaliyet tablosu

PERT beklenen süresi şu formülle hesaplanır: `TE = (İyimser + 4 × Olası + Kötümser) / 6`.

| ID | Faaliyet | Birincil sahip | Bağımlılık | İyimser | Olası | Kötümser | Beklenen süre | Planlanan tarih |
|---|---|---|---|---:|---:|---:|---:|---|
| A | Gereksinim tanımı, backlog ve kabul kriterleri | Efe, Oğuzhan, QA | — | 4 | 5 | 6 | 5,0 gün | 5–9 Ekim |
| B | Analiz: veri modeli, RBAC, workflow ve BDD analizi | Efe, Oğuzhan, QA | A | 4 | 5 | 6 | 5,0 gün | 12–16 Ekim |
| C | Mimari tasarım ve geliştirme/CI temeli | Efe, Barkın, Kaan, Emirhan | B | 4 | 5 | 6 | 5,0 gün | 19–23 Ekim |
| D | Core ATS: auth, RBAC, ilan ve başvuru temeli | Efe, Barkın, QA | C | 8 | 10 | 12 | 10,0 gün | 26 Ekim–6 Kasım |
| E | PDF, AI değerlendirme, embedding ve audit | Kaan, Efe, QA | C, D'nin başvuru sözleşmesi | 7 | 9 | 12 | 9,2 gün | 2–13 Kasım |
| F | Workflow, pipeline, scorecard ve bildirim | Oğuzhan, Efe, Barkın | D | 8 | 10 | 12 | 10,0 gün | 9–20 Kasım |
| G | Entegrasyon, BDD, güvenlik ve performans kalite kapısı | Umut, Emirhan, tüm ekip | E; F başladıktan 5 iş günü sonra | 4 | 5 | 6 | 5,0 gün | 16–20 Kasım |
| H | Stabilizasyon, demo dağıtımı ve code freeze | Oğuzhan, Efe, tüm ekip | F, G | 4 | 5 | 6 | 5,0 gün | 23–27 Kasım |
| I | Kod tabanı teslimi ve kapanış | Efe, Oğuzhan | H | 1 | 1 | 1 | 1,0 gün | 30 Kasım |

## PERT ağı ve kritik yol

```mermaid
flowchart LR
    A[A — Gereksinimler<br/>5,0 gün] --> B[B — Analiz<br/>5,0 gün]
    B --> C[C — Mimari ve temel<br/>5,0 gün]
    C --> D[D — Core ATS<br/>10,0 gün]
    C --> E[E — PDF, AI, embedding, audit<br/>9,2 gün]
    D --> E
    D --> F[F — Workflow, scorecard, bildirim<br/>10,0 gün]
    E --> G[G — Entegrasyon ve kalite<br/>5,0 gün]
    F -. "başlangıçtan +5 iş günü" .-> G
    F --> H[H — Stabilizasyon ve demo<br/>5,0 gün]
    G --> H
    H --> I[I — Kod teslimi<br/>1,0 gün]

    classDef critical fill:#fee2e2,stroke:#dc2626,color:#7f1d1d;
    class A,B,C,D,F,H,I critical;
```

**Kritik yol:** `A → B → C → D → F → H → I`.

Bu kritik yol 41 iş günü sürer ve 5 Ekim–30 Kasım aralığındaki kullanılabilir iş günlerinin tamamını kullanır. Bu nedenle kritik yol üzerindeki bir işin bir iş günü gecikmesi, teslim tarihini doğrudan geciktirir. E faaliyeti, F tamamlanana kadar sınırlı esnekliğe sahiptir; G ise F sürerken kademeli test başlatarak 20 Kasım'a kadar tamamlanır.

## Gantt faaliyet tablosu

| Faaliyet | Başlangıç | Bitiş | Sorumlu | Çıktı / kilometre taşı |
|---|---:|---:|---|---|
| Gereksinim tanımı ve backlog | 5 Ekim | 9 Ekim | Efe, Oğuzhan, Umut | 11 Ekim gereksinim raporu teslimi |
| Analiz ve workflow kuralları | 12 Ekim | 16 Ekim | Efe, Oğuzhan, ekip | 18 Ekim analiz raporu teslimi |
| Mimari, API/UI tasarımı, CI temeli | 19 Ekim | 23 Ekim | Efe, Barkın, Kaan, Emirhan | Uygulama iskeleti ve teknik tasarım tabanı |
| Core ATS | 26 Ekim | 6 Kasım | Efe, Barkın, Umut | Auth/RBAC, ilan ve başvuru akışı |
| AI/PDF/audit | 2 Kasım | 13 Kasım | Kaan, Efe, Umut | AI değerlendirme ve audit akışı; 15 Kasım tasarım raporu |
| Workflow/scorecard/notification | 9 Kasım | 20 Kasım | Oğuzhan, Efe, Barkın | Pipeline, scorecard ve bildirim akışı |
| Entegrasyon ve kalite kapısı | 16 Kasım | 20 Kasım | Umut, Emirhan, ekip | 22 Kasım test raporu teslimi |
| Stabilizasyon ve demo dağıtımı | 23 Kasım | 27 Kasım | Tüm ekip | Code freeze ve demo-ready MVP |
| Kod tabanı teslimi | 30 Kasım | 30 Kasım | Efe, Oğuzhan | Nihai teslim |

```mermaid
gantt
    title HireTrack — Gantt Çizelgesi
    dateFormat  YYYY-MM-DD
    axisFormat  %d %b
    excludes    weekends

    section Analiz ve Tasarım
    Gereksinimler ve backlog                         :crit, a, 2026-10-05, 5d
    Gereksinim raporu                                :milestone, 2026-10-11, 0d
    Analiz ve workflow kuralları                     :crit, b, 2026-10-12, 5d
    Analiz raporu                                    :milestone, 2026-10-18, 0d
    Mimari, API/UI ve CI temeli                      :crit, c, 2026-10-19, 5d

    section Geliştirme
    Core ATS                                         :crit, d, 2026-10-26, 10d
    PDF, AI, embedding ve audit                      :e, 2026-11-02, 10d
    Tasarım raporu                                   :milestone, 2026-11-15, 0d
    Workflow, scorecard ve bildirim                  :crit, f, 2026-11-09, 10d

    section Kalite ve Teslim
    Entegrasyon, BDD, security ve k6                 :g, 2026-11-16, 5d
    Test raporu                                      :milestone, 2026-11-22, 0d
    Stabilizasyon, demo ve code freeze               :crit, h, 2026-11-23, 5d
    Kod tabanı teslimi                               :crit, milestone, 2026-11-30, 0d
```

## Kritik yol yönetimi

- Oğuzhan, her pazar kritik yol faaliyetlerindeki gecikme riskini GitHub Project üzerinde görünür kılar; blokaj aynı gün sahibine atanır.
- Efe, kritik yoldaki API/veri modeli değişikliklerini kontrol eder; kapsam değişikliği yalnızca aynı süre içinde eşdeğer bir iş çıkarılarak kabul edilir.
- Umut ve Emirhan, test ve dağıtım kontrollerini geliştirme bitimini beklemeden ilgili özellikler tamamlandıkça başlatır.
- PDF/AI sağlayıcı problemi, embedding sorgusu veya Cloud dağıtım sorunu iki iş gününü aşarsa sentetik veri ve mock sağlayıcı ile demo akışı korunur; insan kontrollü işe alım kararı kuralı değiştirilemez.
