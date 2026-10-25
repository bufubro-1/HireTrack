# Efe — 3. hafta çalışma ve karar raporu

**Dönem:** 19–25 Ekim 2026

**Son güncelleme:** 21 Ekim 2026

**Sahip:** Efe Emin Uzundemir, PM ve Backend/Data

**Çalışma dalı:** `efe_feat`
**Kaynaklar:** [Personel planı](../../PERSONEL_PLAN.md), [3. hafta planı](../weekly_plan/WEEK_03_PLAN.md), [2. hafta kapanışı](../closure/WEEK_02_CLOSURE_2026-10-18.md), [syllabus](../../CMPE331/syllabus.md), [charter](../../CMPE331/CHARTER.md)

Bu rapor Efe'nin kendi işini ve koordinasyon bağımlılıklarını izler. Taslak
sözleşme, dosyanın dalda bulunması veya planlı başarısız kabul testi çalışan
özellik ya da ortak onay kanıtı değildir. Diğer üyelerin çıktılarını onların
yerine kabul edilmiş göstermez.

## 1. Başlangıç durumu ve 1–2. hafta devri

21 Ekim başlangıcında `main` temizdi ve `origin/main` ile aynı `b0d550b`
commit'indeydi. Yerel `efe_feat` dalı 40 commit geride, kendine özgü commit
taşımıyordu; `origin/main` ile hızlı ileri alındı. Analiz raporu dalı
`origin/docs/requirements-analysis-models` ve Efe'nin AI/API sözleşme dalı
`origin/docs/efe-ai-contract-alignment` daha önce `main`e alınmamıştı.

| Devreden konu | Önceki kabul / kanıt | 21 Ekim durumu ve sonraki kapı |
|---|---|---|
| W1 gereksinim baz onayı; W2 risk, MongoDB koleksiyon/indeks tasarımı ve izin matrisi | [W2-E01–E04 kabul kaydı](WEEK_02_EFE.md) | Efe'nin belge çıktıları kabul edilmiş. Çalışan Atlas/API veya diğer sahiplerin incelemesi bu kabulün parçası değildir. |
| W1-02 GitHub Project kurulumu | [Emirhan'ın 2. hafta kaydı](../emirhan/EMIRHAN_WEEK_02.md) | Efe'den Emirhan'a devredilmiş ve Project #2 kurulumu kaydedilmiş. Efe'nin 3. hafta test/PR bağlantılarının Project'e eklenmesi Emirhan'ın takibindedir. |
| 18 Ekim analiz raporu | [2. hafta kapanışı](../closure/WEEK_02_CLOSURE_2026-10-18.md) ve [analiz raporu](../../CMPE331/REQUIREMENTS_ANALYSIS_REPORT.md) | Efe insan incelemesi ve PDF/Learn teslimini bildirdi; makbuz bu ortamda görülmedi. Dal `efe_feat` içine alındı; yeni PR incelemesi ve `main` birleşmesi ayrı kanıt gerektirir. |
| AI/PDF kararlarının API/veri sözleşmesine aktarılması | [Kaan kararları](../kaan/WEEK_02_DECISIONS.md), [Efe W2 kararları](WEEK_02_EFE.md) | Efe taslak dalı `efe_feat` içine alındı. Kaan'ın üç sözleşme ayrıntısı ve Emirhan güvenlik incelemesi açık; çalışan upload/AI hattı yok. |
| W2-D01 geçiş yetkisi ve kaynak kapsamı | [Workflow kabulünün sınırı](../oguzhan/WEEK_02_WORKFLOW.md) | Oğuzhan altı geçişlik tercihi kabul etmiş; Efe/QA ortak kabulü, manager–ilan ilişki kanıtı ve runtime ret testleri açık. |
| W2-D02/D03 aday erişimi ve GCS | [Efe karar kaydı](WEEK_02_EFE.md) | Sağlayıcı ve erişim şekli taslakta. Emirhan'ın sır ömrü, kötüye kullanım, bölge, erişim ve imzalı URL incelemesi açık. |

## 2. Bu hafta yapılan değişiklikler ve kabul sınırı

| İş | Gerçekleşen çıktı | Durum / kanıt |
|---|---|---|
| Dalı güncelleme | `efe_feat`, `origin/main` `b0d550b` ucuna hızlı ileri alındı ve 21 Ekim'de `origin/efe_feat` dalına gönderildi. | Uzak dal `f6d6b25` commit'ine ulaştı; PR ve `main` birleşmesi ayrı takip edilir. |
| Analiz çıktısı | Analiz raporu, domain/E-R/DFD kaynakları ve görseller `d1ec600` birleştirme commit'iyle eklendi. | Depoda mevcut; PR/Project ve dış teslim makbuzu ayrı. Eğitmen UI rehberindeki satır sonu boşlukları 21 Ekim kalite kontrolünde giderildi. |
| AI/API taslağı | Post-GCS upload completion, asgari AI profil/audit sözleşmesi, aday AI erişim yasağı ve ilgili gereksinim/use case metinleri `b9aa50f` birleştirme commit'iyle hizalandı. | Sözleşme taslağı; Kaan/Emirhan ortak incelemesi ve uygulama testleri açık. Analiz raporunun 17 Ekim anlık görüntüsü v1.0.3 taslağını anlatır; güncel gereksinim entegrasyon taslağı v1.0.4'tür. |
| FastAPI/MongoDB temeli | İstemci ve veritabanı nesnesi yaşam döngüsüne bağlandı; sonraki haftaların yolları için `get_database` bağımlılığı eklendi. Sağlık yanıtı yapılandırılmamış, erişilemez ve bağlı durumları ayırır; istemci kapanışı `finally` ile korunur. | `d22d15d`; sentetik testlerde doğrulandı. Gerçek Atlas bağlantısı ve staging `ok/connected` kanıtı yok. Auth ve ilan API'leri 4. hafta kapsamındadır. |
| Ekip raporlama | Kök `AGENTS.md` kişi klasörü/haftalık rapor kuralıyla, `docs/README.md` bu kayda bağlantıyla güncellendi. | `d22d15d`; Efe raporu mevcut. Diğer üyeler kendi gerçek çalışmalarını kendi haftalık dosyalarında kaydedecek. |
| 21 Ekim ara kalite kontrolü | Eğitmen UI rehberindeki Markdown satır sonları aynı görünür kırılmayı veren `<br/>` biçimine çevrildi. Backend CI işi sağlık, OpenAPI şeması ve sentetik fixture testlerini birlikte çalıştıracak şekilde genişletildi. | Tüm dalda `git diff --check origin/main` geçti; Python 3.12'de 30 odaklı test geçti. `d80adbf` için [GitHub Actions CI](https://github.com/bufubro-1/HireTrack/actions/runs/39639567985) backend ve frontend işleri başarılı; Emirhan incelemesi henüz yok. |
| 21 Ekim belge düzeni ve çalışma kuralları | Kişisel raporlar sahip klasörlerine, frontend belgeleri `docs/frontend/` altına, backlog ve kapanış kayıtları ayrı rapor klasörlerine taşındı. `AGENTS.md` içine PM plan sahipliği, kişisel rapor, ortak karar/PR önceliği ve haftalık branch eşitleme/birleşme kuralları eklendi. | Yerel Markdown bağlantı taramasında 492 bağlantı kontrol edildi, eksik yol yok. `docs/decisions.md` açık kararları onaylanmış saymadan izler; diğer üyelerin 3. hafta raporları ve PR reviewer kayıtları hâlâ açık. |
| 21 Ekim main birleşmesi | Belge düzeni ve kurallar `05910bf` ile `efe_feat` dalında commit edilip gönderildi. Kullanıcı talimatıyla `efe_feat`, `main`e `git merge --no-ff` ile alındı ve `origin/main`e gönderildi. | `main` birleşme commit'i `7f4773a`. Yerel `git diff --check origin/main HEAD` ve 492 yerel bağlantı taraması birleşme öncesinde geçti. GitHub reviewer/insan incelemesi ve PR kapanış durumu bu ortamda doğrulanmadı; açık kararlar onaylanmış sayılmaz. |

## 3. Ortak kararlar ve blokajlar

| ID / öncelik | Açık karar veya bağımlılık | Sorumlu ve kapanış kanıtı |
|---|---|---|
| SEC-01 — **kanıt bekliyor** | Başlangıçta Git geçmişindeki Atlas kimliği geçerliydi. 21 Ekim'de Efe, döndürme/devre dışı bırakma ve erişim incelemesinin tamamlandığını bildirdi; kanıtını paylaşacağını söyledi. Sır, URI ve token bu rapora yazılmaz. | Efe + Emirhan; özel kanaldaki işlem ve erişim incelemesinin sır içermeyen kanıt bağlantısı bekleniyor. Bu ortamdan Atlas yönetiminde bağımsız doğrulama yapılmadı. |
| DEP-01 / W2-R11 | Yeni Atlas URI'si, ağ erişimi ve Secret Manager aktarımı bu ortamda doğrulanmadı; bağlı sağlık sonucu gerçek ortamda gösterilmedi. | Efe + Emirhan; yeni kimlikle gizli değeri kaydetmeden staging `/v1/health` `ok/connected` ve CI/deploy run bağlantısı. |
| R-02 | Özgeçmiş, profil/embedding, audit ve GCS/Mongo kayıtları için onaylı saklama/silme politikası yok. | Efe + Emirhan ve veri sahibi incelemesi; süre, kapsam, silme akışı ve test kabulü tarihli karara bağlanır. O zamana kadar keyfî TTL veya otomatik silme eklenmez. |
| W2-D04/D05 | Efe taslağındaki 5 MB = 5.000.000 bayt yorumu, sayfa/karakter aşımının `PDF_TEXT_TRUNCATED`/`uncertain` davranışı ve insan audit olayında `service_name` alanı Kaan incelemesi bekliyor. | Kaan karar/inceleme kaydı; Efe API/veri, Emirhan güvenlik incelemesi. Mevcut OpenAPI bu alanlarda uygulama kanıtı değil, inceleme taslağıdır. |
| W2-D02/D03 | Upload/completion token süreleri, retry/kötüye kullanım, GCS generation ve imzalı URL politikası açık. | Emirhan güvenlik incelemesi; Efe/Kaan ile API ve sentetik hata testleri. |
| W2-D01 / W2-R08 | `Relevant` manager ilişkisinin saklama ve yetki kanıtı, transition/atama API sınırı açık. | Efe + Oğuzhan; Umut yetkili/ilgisiz manager ve AI/administrator ret testleri. AI hiçbir `Offer` veya `Rejected` geçişi başlatamaz. |
| Project / PR | `d80adbf` dal ucuyla [PR #22](https://github.com/bufubro-1/HireTrack/pull/22) açıldı; 21 Ekim'de `05910bf` commit'i eklenip `main`e `7f4773a` ile doğrudan birleştirildi. Reviewer/insan incelemesi ve PR'ın GitHub durumu doğrulanmadı. Project #2 API sorgusu `read:project` kapsamı eksikliğinden reddedildi. | Emirhan Project #2'ye PR, test ve karar bağlantılarını yetkili erişimle ekler; erişim blokajını kendi kaydında izler. Bu ortamdan Project öğesinin güncellendiği iddia edilmez. |

## 4. Doğrulama kaydı

| Komut / ortam | Sonuç | Sınır |
|---|---|---|
| `cd backend && .venv/bin/python -m pytest tests/test_schema_validation.py -q` — yerel Python 3.14 | **8 PASS**, 1 Starlette uyarısı | OpenAPI sentetik şema kontrolü; çalışan uygulama uçları değil. |
| `cd backend && timeout 20s .venv/bin/python -m pytest tests/test_health.py -q` — yerel Python 3.14, sandbox | **TIMEOUT 124** | İlk `TestClient` sırasında yanıt yok; PASS sayılmaz. |
| `cd backend && timeout 30s /tmp/hiretrack-py312/bin/python -m pytest tests/test_health.py -vv -s` — Python 3.12, sandbox dışı | **6 PASS**, 1 Starlette uyarısı | Sadece sentetik MongoDB istemcisi; gerçek Atlas erişimi yok. Sandbox içinde aynı test ilk `TestClient` sırasında zaman aşımına uğradı. |
| `cd backend && /tmp/hiretrack-py312/bin/python -m pytest tests/test_health.py tests/test_schema_validation.py tests/test_fixtures.py -q` — Python 3.12, sandbox dışı | **30 PASS**, 1 Starlette uyarısı | Sağlık, OpenAPI şeması ve sentetik fixture kontrolü; gerçek Atlas, GCS veya çalışan auth/ilan API kanıtı değildir. |
| `git diff --check` — AI/API çakışmaları çözüldükten sonra | **PASS** | Bu sonuç ayrı analiz dalından gelen eğitmen UI rehberinin tarihsel boşluklarını kapsayan tüm dal karşılaştırmasının temiz olduğunu göstermez. |
| `git diff --check origin/main` — ilk tüm dal kontrolü | **FAIL** | Tek kaynak, analiz dalından alınan eğitmen `UI_Spec_Lite_Guide(2).md` dosyasındaki Markdown satır sonu boşluklarıydı; ilk kontrolde dosyaya dokunulmamıştı. |
| `git diff --check origin/main` — 21 Ekim düzenlemesi sonrası tüm dal farkı | **PASS** | Eğitmen rehberinin satır sonları açık `<br/>` ile korundu; tarihsel ilk hata satırı yukarıda bırakıldı. |
| Python 3.12 ile güncellenen CI test komutu — 21 Ekim yerel çalıştırma | **30 PASS**, 1 Starlette uyarısı | Yerel sonuçtur; aşağıdaki GitHub Actions çalışması ayrı kanıttır. |
| [PR #22 CI çalışması](https://github.com/bufubro-1/HireTrack/actions/runs/39639567985) — `d80adbf` | **Backend foundation tests: PASS; Frontend test, lint and build: PASS** | Bu run gerçek Atlas/staging veya insan incelemesi kanıtı değildir. |
| 21 Ekim belge taşıma sonrası yerel bağlantı taraması | **492 bağlantı kontrol edildi, 0 eksik yol** | Markdown ve görsel dosyalarının yerel yolları kontrol edildi; harici bağlantıların erişilebilirliği bu taramanın kapsamı değildir. |
| 21 Ekim main birleşmesi sonrası `git diff --check origin/main HEAD` ve yerel bağlantı taraması | **PASS; 492 bağlantıda 0 eksik yol** | Kontroller `7f4773a` birleşmesi yerelde oluşturulduktan, uzak dala gönderilmeden önce çalıştırıldı. GitHub incelemesi veya yeni CI çalışması kanıtı değildir. |

PR #22 için son dal ucu CI sonucu, Project bağlantısı ve insan inceleme kararı
tarihli olarak izlenir. `main` birleşmesi bu kayıtların doğrulandığı anlamına
gelmez. Planlı başarısız gereksinim senaryoları çalışan özellik kanıtı değildir.

## 5. PR inceleme özeti

**Hedef ve gerçekleşen:** [PR #22](https://github.com/bufubro-1/HireTrack/pull/22),
`efe_feat` → `main`; kullanıcı talimatıyla `7f4773a` doğrudan birleşmesi ve
uzak `main` gönderimi yapıldı. İnsan incelemesi ve açık kararların onayı
doğrulanmadı; bunlar ayrı takip edilir.

- **Kapsam:** 1–2. haftadan devreden analiz ve AI/API taslaklarının entegrasyonu;
  3. hafta FastAPI/MongoDB yaşam döngüsü, sağlık durumu, sentetik testler,
  CI kapsamı ve kişi bazlı rapor kuralı.
- **Gereksinim ve kaynaklar:** [3. hafta planı](../weekly_plan/WEEK_03_PLAN.md),
  [gereksinimler](../../REQUIREMENTS.md), [OpenAPI](../../../api/openapi.yaml),
  [AI/PDF sınırları](../../ai/AI_PDF_BOUNDARIES.md) ve bu raporun §3 karar kaydı.
- **Yerel kanıt:** Python 3.12 ile 30 odaklı test PASS; tüm dal farkında
  `git diff --check origin/main` PASS. Gerçek Atlas veya staging bağlantısı
  henüz doğrulanmadı.
- **İnceleme sahipleri:** Kaan PDF/AI alanları; Oğuzhan workflow ve manager
  kapsamı; Emirhan secret, GCS, CI ve Project bağlantısı; Umut ilgili kabul
  testleri. Tarihli inceleme veya Project/CI bağlantısı olmadan ortak karar
  kabul edilmiş sayılmaz.
- **Dağıtım etkisi:** MongoDB bağlantısı için yeni çalışma zamanı secret ve
  ağ erişimi gerekir. Yapılandırılmamış ortam sağlık yanıtında ayrı gösterilir;
  canlı dağıtım ve veri geçişi bu dalda doğrulanmadı.

## 6. Sonraki iş sırası

1. Efe–Emirhan SEC-01 beyanına ait sır içermeyen kanıtı bağlar; ardından yeni secret ile Atlas/staging bağlantısı doğrulanır.
2. Kaan, Oğuzhan ve Emirhan kendi açık sözleşme/güvenlik maddelerine tarihli inceleme sonucu verir. Efe kabul edilen kuralları OpenAPI, analiz ve testlerle hizalar.
3. Efe, PR #22'nin GitHub durumunu, son dal ucu CI sonucunu ve eksik insan incelemesini izler; Emirhan Project #2 kanıt bağlantılarını ekler. `main`e alınmış olmak açık kararları veya kabul ölçütlerini kapatmaz.

## 7. 25 Ekim — haftalık PM kontrol akışı hazırlığı

**Sahip:** Efe Emin Uzundemir (PM). **Dal:** `docs/weekly-pm-control`.
`git fetch origin` sonrası başlangıç `origin/main` ve dal tabanı aynı
`5c7c244` commit'idir; karşılaştırma 0 ileri / 0 geri döndü. Bu kayıt
`efe_feat` için yeni bir hafta başı eşitlemesi veya haftalık ekip kapanışı değildir.

**Plan ve kabul:** Tek komutla çağrılan pazar kontrol talimatı, haftalık backlog
şablonu ve belge indeksindeki kullanım bağlantıları hazırlanır. Kişi PR/dalları
önce entegrasyon dalında toplanır; `main` teslimi ayrı PM onayına bağlanır.
Şablon mevcut Project durumlarını, görev kimliğini, kapasiteyi ve kabul kanıtını
korur. Entegrasyon hedefli PR/push için CI çalışır; ürün API'si değişmez.
Kaynaklar: [personel planı](../../PERSONEL_PLAN.md),
[syllabus](../../CMPE331/syllabus.md), [charter](../../CMPE331/CHARTER.md),
[ortak kararlar](../../decisions.md) ve PM'nin bu çalışma konuşmasındaki talimatları.

**Hazırlanan çıktı:** [KONTROL.md](../../../KONTROL.md),
[backlog şablonu](../WEEKLY_BACKLOG_TEMPLATE.md), belge indeksi ve CI hedef
filtreleri. Issue/Project güncellemeleri ve ekip içi reviewer istekleri akışa
dahildir. PM, 25 Ekim'deki çalışma konuşmasında bu hazırlık değişikliklerinin
`main`e aktarılmasını açıkça istedi. Bu talimat diğer kişilerin işlerine ürün
kabulü veya GitHub'da verilmiş bir insan review'u değildir.

| Kontrol | Gerçek sonuç | Sınır |
|---|---|---|
| Python ile yeni belgeler ve indeksin eklenen bölümünde yerel bağlantı, tablo, fence ve boşluk kontrolü | PASS; 17 bağlantıda eksik yok | Harici bağlantı erişimi veya tüm tarihsel belgelerin kabulü değil |
| Ruby YAML ayrıştırma ve CI yapılandırmasını başlangıç commit'iyle karşılaştırma | PASS; yalnız PR/push hedeflerine entegrasyon dalı eklendi | Job, action ve izinler korunuyor; GitHub CI çalışması ayrıca izlenecek |
| `git diff --check` | PASS | Commit öncesi çalışma farkı |
| Çalışma ağacında önceden bulunan ekip raporu taşımasının içerik karşılaştırması | İçerik başlangıç commit'iyle aynı; bu işin commit kapsamı dışında korunuyor | Başkasının dosya taşıması tamamlanmış veya bu PR'da teslim edilmiş sayılmaz |

**İnceleme ve teslim:** Teknik incelemede bu kapsam için engelleyici bulgu
tespit edilmedi. PR, güncel head için CI, reviewer isteği ve gerçek `main`
birleşme kanıtı teslim sırasında bu kayda veya bağlantılı PR'a eklenecek.
GitHub insan review'u, Project güncellemesi, gerçek staging/Atlas doğrulaması
ve diğer üyelerin haftalık kabulü bu hazırlık kontrolleriyle sağlanmış sayılmaz.

### 25 Ekim — doğrudan main aktarımı

PM bu kayıttan sonra aynı çalışma konuşmasında **PR açılmasına gerek
olmadığını** belirtti ve doğrudan birleşmeyi istedi. Bu aktarım normal PR
kuralına açık PM istisnasıyla yapıldı; GitHub review'u veya reviewer isteği
oluşturulmadı. Bu karar gelecekteki haftalık kontrollerin genel PR/onay
kuralını değiştirmez.

- Hazırlık commit'i: `0c3634ae89afd7027752502316a1e844d8190f0d`.
  `origin/main` (`5c7c244`) entegrasyon dalında zaten mevcut olduğundan
  `git merge --no-edit origin/main` sonucu **Already up to date** oldu.
- Yerel `main` önce `5966676` → `5c7c244` hızlı ileri alındı; ardından
  `docs/weekly-pm-control`, **çakışmasız** merge commit
  [`ef42322`](https://github.com/bufubro-1/HireTrack/commit/ef423223715428725d3078b46eb1c23a7401b1c1)
  ile `main`e alındı. `git diff --check 5c7c244 HEAD` **PASS**.
- Önceki 17 bağlantı ve YAML kontrolleri bu belgeler/CI değişikliği için
  geçerlidir. Yerel backend/frontend test bağımlılıkları kurulu olmadığından
  uygulama testleri bu oturumda yeniden çalıştırılmadı. GitHub Actions sonucu
  ayrıca doğrulanmadan PASS iddia edilmeyecek.
- Uzak `main`e normal push ve entegrasyon dalını yeni `main`e eşitleme bu
  kanıt commit'iyle tamamlanacak; son uzak SHA'lar ayrıca doğrulanır.
  Önceden var olan ekip raporu taşıması commit kapsamına alınmadı ve korunuyor.

## 8. 25 Ekim — pazar kontrolü ve 4. hafta hazırlığı

**Başlangıç bazları:** `origin/main` ve `origin/docs/weekly-pm-control`
`fe7a612d48146f4de95c67ea4014db46c581ccf3`; temiz ayrı worktree.
`origin` fetch başarılı oldu. Diğer kişilerin dosyaları değiştirilmedi.

- [PR #23](https://github.com/bufubro-1/HireTrack/pull/23) özgün `main`
  hedefindeki 18 dosyalık diff ve `80c040f` head kaydedildikten sonra aynı PR
  `docs/weekly-pm-control` hedefine çevrildi. Efe, Emirhan ve Umut istekleri
  zaten vardı; insan review'u yok. AI testleri Python 3.12.15'te **67 PASS**
  (1 uyarı). Audit kurucusundaki sınırsız `anomaly` metni kişisel/ham içerik
  riskini açık bırakır; güvenli değer sınırı ve güncel hedef CI kanıtı gelene
  kadar merge önerilmez. PR bazlı PM kararı verilmedi.
- `fe7a612` bazında Python 3.12.15 temel testleri **63 PASS**; tam pytest
  **63 PASS/12 FAIL** (eksik endpointlerin `404` yanıtları). Behave **1 PASS,
  1 FAIL, 40 ERROR; 128 undefined step**. Frontend **44 PASS**, lint ve build
  **PASS**. İlk sandbox backend testi `TIMEOUT 124` olduğundan aynı geçici
  Python ortamında izinli yürütmeyle yeniden doğrulandı. Atlas/staging veya
  RBAC kabulü bu sonuçlardan çıkarılmaz.
- [3. hafta kapanışı](../closure/WEEK_03_CLOSURE_2026-10-25.md),
  [4. hafta ekip planı](../weekly_plan/WEEK_04_PLAN.md) ve
  [backlog](../backlog/WEEK_04_BACKLOG.md) hazırlandı. W4-01–06 için mevcut
  issue aramasından sonra [#31](https://github.com/bufubro-1/HireTrack/issues/31),
  [#29](https://github.com/bufubro-1/HireTrack/issues/29),
  [#30](https://github.com/bufubro-1/HireTrack/issues/30),
  [#27](https://github.com/bufubro-1/HireTrack/issues/27),
  [#28](https://github.com/bufubro-1/HireTrack/issues/28) ve
  [#26](https://github.com/bufubro-1/HireTrack/issues/26) açıldı.
  Project #2 alanları bu ortamdan güncellenemedi; Emirhan eşlemesi bekliyor.
- Entegrasyon CI'sında AI testleri bulunduğunda ayrı koşacak adım hazırlandı.
  Belge bağlantıları ve diff kontrolü doğrulanacak; commit, push ve son PR
  kanıtı gerçekleşene kadar `main` aktarımı bekliyor.

**25 Ekim teslim eki:** PM/CI belgeleri yalnız bu akışa ait yedi dosyayla
`ee79a1a` commit'ine alındı; `origin/docs/weekly-pm-control` aynı SHA'ya
normal push ile ulaştı. Değişen altı belgede göreli bağlantılar için **0 kırık**,
`git diff --check fe7a612 HEAD` **PASS**, CI YAML ayrıştırması **PASS**.
[Entegrasyon PR #32](https://github.com/bufubro-1/HireTrack/pull/32) açıldı;
Kaan, Oğuzhan, Barkın, Umut ve Emirhan'dan review istendi, henüz review sonucu
yok. [CI run 40212602477](https://github.com/bufubro-1/HireTrack/actions/runs/40212602477)
`ee79a1a` için başarılı; backend temel ve frontend test/lint/build geçti,
`tests/ai` entegrasyon bazında bulunmadığından AI adımı **SKIPPED**. Bu PR
`main`e alınmadı; ayrı son PM onayı ve güncel head CI/review kapısı açık.

**25 Ekim PR #23 PM kararı ve entegrasyon:** PM bu çalışma konuşmasında
PR #23'ün kaynak `80c040f` commit'ini kabul edip bu kişi PR'ı için insan
review'unu atlayacağını açıkça bildirdi. Bu sohbet izni GitHub review kaydı
değildir; PR #32 için son `main` onayı da değildir. Entegrasyon baz `62493d4`
ile birleşik içerikte Python 3.12 **100 PASS**, tam pytest **100 PASS/12 FAIL**
(önceden bulunan eksik endpointler), frontend **44 PASS**, lint/build **PASS**
elde edildi. [PR #23](https://github.com/bufubro-1/HireTrack/pull/23) GitHub
üzerinden yalnız entegrasyon dalına merge commit
[`751b456`](https://github.com/bufubro-1/HireTrack/commit/751b456c4c0fe80168662380c59074c9cfc67d79)
ile alındı; `main` `fe7a612` kaldı. Merge commitinde yerel 100 backend testi,
44 frontend testi, lint ve build geçti. [CI run 40213163912](https://github.com/bufubro-1/HireTrack/actions/runs/40213163912)
backend temel, **AI/PDF** ve frontend işlerinde başarılıdır. Audit serbest
metin riski açık bırakıldı; [W4-04](https://github.com/bufubro-1/HireTrack/issues/27)
ve ortak karar kuyruğunda takip edilir. GitHub Project güncellemesi yoktur.

**25 Ekim PR #32 son kapı kararı:** Entegrasyon `0ec779d` için
[CI run 40213447741](https://github.com/bufubro-1/HireTrack/actions/runs/40213447741)
backend temel, AI/PDF ve frontend işlerinde başarılıdır. PM, bu çalışma
konuşmasında **review bekle; main'e alma** kararını verdi. Beş ekip üyesinden
istenen [PR #32](https://github.com/bufubro-1/HireTrack/pull/32) review'ları
henüz tamamlanmadı. Bu karar PR #23'e özel insan review muafiyetini PR #32'ye
genişletmez ve son main merge onayı değildir. `origin/main` `fe7a612` kaldı.

**25 Ekim PR #32 main teslim eki:** PM, önceki bekleme kararını değiştirerek
PR #32'nin `6dafd2a3e90a27d157461fed4af4abd1d6905f4f` head'inin
`main` `fe7a612d48146f4de95c67ea4014db46c581ccf3` üzerine şimdi
birleştirilmesini ve bu PR için insan review'unun atlanmasını açıkça onayladı.
GitHub'da beş istek bulunmasına rağmen insan review'u yoktur; sohbet kararı
review gibi gösterilmez. Güncel head [CI run 40213821451](https://github.com/bufubro-1/HireTrack/actions/runs/40213821451)
backend temel, AI/PDF ve frontend işlerinde PASS idi. [PR #32](https://github.com/bufubro-1/HireTrack/pull/32)
GitHub merge commit [`9aa5c14`](https://github.com/bufubro-1/HireTrack/commit/9aa5c1472ed572e4445066cf098fc1f4a8a6c629)
ile `main`e alındı; `origin/main` ve yerel `main` bu SHA'da doğrulandı,
entegrasyon dalı korundu. Gerçek merge commitinde Python 3.12 temel+AI
**100 PASS** (1 uyarı), frontend **44 PASS**, lint/build **PASS** yerelde
tekrarlandı. İlk sandbox backend denemesi takıldı ve durduruldu; izinli
ortamda aynı komut geçti. Merge commitinin push CI sonucu mevcut bağlayıcıyla
okunamadı. 12 eski eksik endpoint FAIL'i, audit W3-K01, gerçek servis/RBAC
kabulü ve Project #2 eşlemesi açık; ilgili işler yalnız merge ile kapanmaz.
Bu tarihli merge kanıtı ayrı belge PR'ında incelemeye sunulacaktır.
