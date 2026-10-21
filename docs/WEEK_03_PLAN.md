# HireTrack — 3. hafta işe başlama planı

**Dönem:** 19–25 Ekim 2026
**Koordinasyon sahibi:** Efe Emin Uzundemir
**Baz:** [personel planı](PERSONEL_PLAN.md), [2. hafta kapanışı](reports/closure/WEEK_02_CLOSURE_2026-10-18.md), [PERT ağı](CMPE331/pert_chart.plantuml), [Gantt çizelgesi](CMPE331/gantt_chart.plantuml)

Efe'nin bu haftaki gerçekleşen işleri, açık kararları ve test kanıtı
[kişi bazlı 3. hafta raporunda](reports/efe/WEEK_03_REPORT.md) izlenir.

Mevcut Vite yönlendirmesi, sentetik QA fixture'ları, CI ve OIDC deploy iş akışları yeniden başlangıç işi sayılmaz. Her sahip PR, test/karar kanıtı ve blokajı Emirhan'ın yönettiği Project #2 maddesine bağlar; erişim yoksa bunu açık kaydeder.

## Sahip, çıktı ve kabul

| Sahip | 25 Ekim'e kadar çıktı | Kabul kanıtı | Önkoşul / sınır |
|---|---|---|---|
| **Efe — PM, Backend/Data** | Sprint kontrolü; mevcut FastAPI sağlık temelinden MongoDB bağlantı yaşam döngüsü ve OpenAPI uygulama sınırına ilerleme | Python 3.12 üzerinde bağlantısız/erişilemez/bağlı sağlık testleri; gizli URI'nin yanıt/logda olmaması; değişen sözleşme için PR/OpenAPI incelemesi | Atlas URI, ağ erişimi ve secret aktarımı `DEP-01` olarak Emirhan ile kararlaştırılmadan canlı `ok/connected` iddia edilmez. Auth/ilan API'leri 4. hafta işidir. |
| **Oğuzhan — Workflow** | Altı insan geçişi ve rol/kaynak sınırını sözleşmeye dönüştürme; atama, scorecard ve bildirim kararlarını kapatma | 25 çiftlik matris, yetkili/ilgisiz manager ve AI ret örnekleri; Efe ile gereksinim–UC–analiz–OpenAPI uyumu; Umut QA incelemesi | `origin/oguzhan/week-two-closure-decisions` tercihleri ortak kabul ve PR incelemesine bağlanır. Kriter adları, atama yaşam döngüsü ve retry/outbox kararı açık. |
| **Barkın — Frontend** | Var olan Vite/yönlendirme tabanında ortak bileşenleri ve persona ekran durumlarını onaylı tasarıma bağlama | Aday/recruiter/interviewer için bileşen/rota incelemesi, mevcut 36 testin regresyonu ve yeni davranış testleri, boş/hata/belirsizlik halleri | Canlı auth, başvuru ve scorecard entegrasyonu backend endpointlerine bağlı; mockup backend RBAC kanıtı değildir. Aday AI skoru görmez. |
| **Kaan — AI Pipeline** | Adapter arayüzü ve PyMuPDF prototipi; yalnız sentetik TR/EN PDF ve mock sağlayıcı | PDF türü/imza, 5 MB, 10 sayfa, yaklaşık 30.000 karakter sınırı için başarı/hata testleri; anomali, belirsizlik ve güvenli audit örneği | Gemini ücretsiz kota `allows_real_data=false`; gerçek aday verisi aktarılmaz. Bayt yorumu ve truncation/`422` ayrımı Efe API incelemesinde kesinleşir. |
| **Umut — QA** | Mevcut Pytest/Behave tabanını yetki/bağımlılık örnekleriyle genişletme; çalışır ve bekleyen senaryoları ayırma | Python 3.12 komut/CI sonucu, sentetik auth/rol fixture'ları, endpoint geldiğinde `QA-W2-001` tekrar kontrolü, gereksinim–UC–test izlenebilirliği | Başlangıç BDD kaydı 1 PASS, 1 FAIL, 40 PENDING; eksik endpointteki 404, beklenen 401 başarısı değildir. |
| **Emirhan — DevOps/Security** | Mevcut CI/OIDC dağıtımını doğrulama; Efe ile staging secret/Atlas tasarımı ve Project kanıtları | Commit SHA'lı CI/deploy run, kimliği doğrulanmış staging health, Secret Manager yetki incelemesi; Project bağlantısı veya erişim blokajı | Workflow dosyası/private revision canlı Atlas kabulü değildir. Secret, `.env`, gerçek PDF ve token depoya girmez. |

## Ortak karar ve teslim sırası

1. **18–19 Ekim:** Efe, analiz raporunun insan incelemesini ve PDF/Learn teslimini tamamladığını bildirdi; bu [kapanış ekinde](reports/closure/WEEK_02_CLOSURE_2026-10-18.md) kayıtlıdır. Learn makbuzu bu ortamda görülmedi. Analiz dalının `main`e alınması ve Project kanıt bağlantısı ayrı takip edilir.
2. **19–20 Ekim:** Efe/Emirhan Git geçmişinde kalan Atlas kimliğinin geçerliliğini özel kanalda doğrular; gerekiyorsa parolayı döndürür veya kullanıcıyı devre dışı bırakır ve erişim kayıtlarını inceler. Sır ve tam URI hiçbir rapora veya Project maddesine yazılmaz. Efe/Oğuzhan W2-D01 ve atama yetkisini; Efe/Emirhan W2-D02/D03 ile R-02 saklamayı; Kaan/Efe PDF/API ayrıntılarını uzlaştırır. Umut ve Barkın etkilenen test/UI sözleşmesini inceler.
3. **20–23 Ekim:** Sahipler bağımsız çıktıları kendi dallarında PR'a hazırlar. Efe OpenAPI çakışmalarını koordine eder; kabul edilmemiş öneriler uygulama varsayımı yapılmaz.
4. **23–25 Ekim:** Emirhan Project bağlantılarını ve CI/staging sonuçlarını toplar. Efe pazar kontrolünde PR, test, karar ve blokaj kanıtını değerlendirir.

## Takvim kararı ve açık riskler

**18 Ekim 2026 — Efe Emin Uzundemir kararı:** Efe bu çalışma konuşmasında PERT/Gantt takvimini kanonik olarak onayladı. Güncel kaynaklar [PERT ağı](CMPE331/pert_chart.plantuml) ve [Gantt çizelgesidir](CMPE331/gantt_chart.plantuml). 18 Ekim analiz teslimi, 19–25 Ekim 3. hafta ve `A → B → C → D → F → H → I` kritik yolu esas alınır. [Project Plan](PROJECT_PLAN.md) içindeki 19 Ekim analiz bazı, 26 Ekim tasarım bazı ve farklı kritik yol güncel yönetim takvimi değildir. Bu karar analiz raporunun teslim veya PR'ların kabul edildiği anlamına gelmez.

**18 Ekim 2026 — barındırma kararı:** Efe, [Charter §4](CMPE331/CHARTER.md) içindeki eski Render/AWS App Runner seçimini Cloud Run olarak hizalamayı onayladı. Bu, mevcut personel planı ve staging iş akışıyla uyumludur; Atlas bağlantısı ve canlı kabul ayrı kanıttır.

**Takvim bağımlılığı:** PERT'te E (AI/PDF) 2 Kasım'da başlar, D (core ATS) ise 6 Kasım'da biter. Bu örtüşme yalnız D'nin başvuru sözleşmesi E başlamadan teslim edilirse mümkündür; 2 Kasım'da bu ara teslim yoksa E/G ve kritik yol yeniden hesaplanır. Tam D bitişi E'nin başlangıç kapısı olarak yorumlanmaz.

**Devreden riskler:** Git geçmişindeki Atlas kimliğinin geçerliliği (Efe/Emirhan), R-02 saklama/silme, R-04 bildirim retry, W2-R07 upload sahipliği, W2-R08 geçiş kaynak yetkisi, W2-R11 Atlas sağlığı ve QA-W2-001 requisition endpointi. Sahip ve azaltımlar [Efe kaydında](reports/efe/WEEK_02_EFE.md), [workflow kaydında](reports/oguzhan/WEEK_02_WORKFLOW.md) ve [kapanış raporunda](reports/closure/WEEK_02_CLOSURE_2026-10-18.md) bulunur.
