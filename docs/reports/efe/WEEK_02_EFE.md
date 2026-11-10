# Efe — 2. hafta çalışma ve karar kaydı

**Dönem:** 12–18 Ekim 2026

**Sahip:** Efe Emin Uzundemir (PM + Backend/Data)

**Kaynak:** [personel planı](../../PERSONEL_PLAN.md), [1. hafta kapanışı](../closure/WEEK_01_CLOSURE_REPORT.md), [gereksinimler](../../REQUIREMENTS.md)

**Durum (16 Ekim):** Efe, risk kaydı, veri/indeks tasarımı ve izin matrisini kabul etti; gereksinim bazına önceki onayı kayıtlı. W2-D01–D03 için Efe kararı yazıldı. Kaan'ın W2-D04/D05 kararları PR #7'de kayıtlı; Efe API/veri entegrasyonunu bu dalda hazırladı, Emirhan güvenlik ve saklama incelemesi ile uygulama/test kanıtı açık.

Bu kayıt Efe'nin haftalık işlerini izler. Dersin analiz raporunu veya başka
ekip üyelerinin haftalık teslimlerini üstlenmez. Kod veya Atlas değişikliği
iddia etmez.

## Haftalık işler ve kabul kanıtı

| İş | Kabul ölçütü | Bu daldaki kanıt | Durum |
|---|---|---|---|
| W2-E01 — Risk kaydı | R-01–R-06 ve devreden gözlemler için etki, olasılık, sahip, azaltım, hedef ve kanıt görünür; kararlar ile riskler ayrılır. | Bu dosyadaki risk tablosu ve karar kaydı; [Efe kabulü](#efe-haftalık-kabulü) | Efe kabul etti; ortak risk sahiplerinin geri bildirimi açık |
| W2-E02 — MongoDB koleksiyon ve indeks tasarımı | Varlıkların saklama sınırı ve asgari alanları açık; dört mevcut indeks ile yalnız önerilen indeksler ayrıdır. | [ANALYSIS.md §3.1–3.3](../../ANALYSIS.md); [Efe kabulü](#efe-haftalık-kabulü) | Efe kabul etti; uygulama/Atlas değişikliği yapılmadı |
| W2-E03 — İzin matrisi | Rol, API işlemi, kayıt kapsamı ve 401/403/404/422 ayrımı görünür; kaynak çelişkileri saklanmaz. | [ANALYSIS.md §4–4.1](../../ANALYSIS.md), [OpenAPI](../../../api/openapi.yaml); [Efe kabulü](#efe-haftalık-kabulü) | Efe kabul etti; Oğuzhan kaynak kapsamı ve Emirhan aday erişimi incelemesi açık |
| W2-E04 — Gereksinim baz onayı (1. haftadan) | İncelenen sürüm, tarih, yetkili Efe kararı ve kanıt bağlantısı kaydedilir. | [Baz inceleme kaydı](#gereksinim-baz-incelemesi), [tarihli depo kaydı](https://github.com/bufubro-1/HireTrack/commit/4cf17a79b5b52062e5cdf71678e48f503f506417) | Efe onayladı; depo kaydı mevcut |

## Efe haftalık kabulü

**14 Ekim 2026:** Efe Emin Uzundemir, bu görev konuşmasında W2-E01 risk
kaydını, W2-E02 MongoDB koleksiyon/indeks tasarımını ve W2-E03 izin matrisini
birlikte hazırladığımızı belirterek açıkça kabul etti. İncelenen dal sürümü
`efe_feat` commit `72c48e3` idi. Bu beyan Efe'nin kendi haftalık çıktı
kabulüdür; Oğuzhan'ın workflow/kapsam, Emirhan'ın erişim/GCS güvenliği veya
Kaan'ın AI/PDF kararları için onay sayılmaz. Ayrı bir sohbet kalıcı bağlantısı
henüz sağlanmadı; bu kayıt beyanı ve incelenen sürümü izlenebilir tutar.

GitHub Project yönetimi ve `BLK-01` artık [personel planına](../../PERSONEL_PLAN.md)
göre Emirhan'ın sorumluluğudur. Bu satırın Efe'ye geri devri yapılmaz; erişim
engeli sürerse Efe'nin haftalık kanıtı bu dalda tutulur; Project maddesi
güncellendiği iddia edilmez. Erişim açıldığında bağlantıları Emirhan ekler.

## Risk kaydı

Etki/olasılık bu haftanın ön değerlendirmesidir: **Yüksek** kritik güvenlik,
kişisel veri veya insan kararı kuralını; **Orta** teslim veya entegrasyon
aksamasını; **Düşük** sınırlı belge kusurunu ifade eder. Olasılık testle
ölçülmüş bir sayı değildir. `Açık` kararın/verinin henüz doğrulanmadığı
anlamına gelir.

| ID | Risk ve etki / olasılık | Sorumlu; hedef | Azaltım ve kapanış kanıtı | Durum / kaynak |
|---|---|---|---|---|
| R-01 | PDF sınırları kararlaştırıldı; gerçek GCS baytı doğrulanmazsa geçersiz/büyük dosya işlenebilir. **Orta / Orta** | Kaan; upload uygulaması öncesi, Efe API entegrasyon incelemesi | Kaan W2-D04b: 5 MB, 10 sayfa, ~30.000 karakter. Efe upload tamamlama sözleşmesinde gerçek MIME/imza/boyut/SHA-256 doğrulamasını ve tekrar güvenliğini tanımladı; sentetik uygulama testleri gerekir. | Karar/sözleşme yazıldı; uygulama/test ve Emirhan token incelemesi açık — [Kaan PR #7](https://github.com/bufubro-1/HireTrack/pull/7) |
| R-02 | Resume/audit saklama ve silme süresi belirsiz; gereksiz kişisel veri tutulabilir. **Yüksek / Orta** | Efe + Emirhan; dağıtım tasarımı | Veri sahibi, süre, GCS/Mongo silme veya anonimleştirme akışı ve doğrulama kanıtını kaydet. | Açık — [ANALYSIS.md §2](../../ANALYSIS.md) |
| R-03 | Gemini API ücretsiz kotası yalnız sentetik MVP verisi için seçildi; gerçek aday verisinin yanlışlıkla gönderilmesi riski. **Yüksek / Orta** | Kaan + Efe; AI tasarımı, Emirhan güvenlik incelemesi | Kaan W2-D08: `allows_real_data=false`; gerçek veri geçiş kapıları tamamlanmadan gönderim yok. Model adı, maskeleme yeterliliği, saklama/silme ve fail-closed uygulama/test kanıtı açık. | Sağlayıcı/veri kapsamı kararı verildi; gerçek veri kapısı açık — [Kaan PR #7](https://github.com/bufubro-1/HireTrack/pull/7) |
| R-04 | Bildirim sağlayıcısı ve tekrar politikası belirsiz; kayıp/çift veya gizli içerikli e-posta. **Orta / Orta** | Oğuzhan + Emirhan; workflow tasarımı | Event kaydı, teslim durumu ve aday güvenli şablon için sözleşme ve hata senaryosu belirle. | Açık — [ANALYSIS.md §7](../../ANALYSIS.md) |
| R-05 | k6 eşiği ve ortamı tanımsız; performans kapısı ölçülemez. **Orta / Orta** | Umut + Emirhan; kalite kapısı öncesi | Kritik akış, yük, eşik ve ölçüm ortamını belgeleyip sonuç bağlantısını ekle. | Açık — [ANALYSIS.md §7](../../ANALYSIS.md) |
| R-06 | Nesne deposu bölgesi, erişim ve imzalı URL sınırları belirsiz; yetkisiz PDF erişimi. **Yüksek / Orta** | Emirhan; mimari tasarım | En az ayrıcalık, kısa URL ömrü, TLS ve erişim audit tasarımını doğrula; W2-D03 sağlayıcı kararına bağla. | Açık — [ANALYSIS.md §7](../../ANALYSIS.md) |
| W2-R07 | Sahiplik kanıtı uygulamada zorunlu tutulmazsa aday başka başvuru için upload başlatabilir. **Yüksek / Yüksek** | Efe; upload uygulaması öncesi | W2-D02 sözleşmesindeki başvuruya bağlı sırrı doğrula; eksik/yanlış/süresi dolmuş sır testlerini ekle. | Sözleşme azaltımı kaydedildi; uygulama/test ve Emirhan incelemesi açık — [OpenAPI upload](../../../api/openapi.yaml) |
| W2-R08 | Yönetici veya ilgisiz hiring manager geçiş başlatırsa yetkisiz insan kararı alınabilir. **Yüksek / Orta** | Efe + Oğuzhan; pipeline uygulaması öncesi | W2-D01'e göre gereksinim, analiz ve OpenAPI uyumlu; kaynak kapsamı ve ret testlerini Oğuzhan ile doğrula. | Sözleşme azaltımı kaydedildi; Oğuzhan incelemesi ve uygulama/test açık — [REQUIREMENTS.md §6–7](../../REQUIREMENTS.md) |
| W2-R09 | GCS bölge/erişim yapılandırması belirsiz kalırsa yanlış veya açık depolama kurulabilir. **Orta / Yüksek** | Efe + Emirhan; mimari tasarım | Charter, analiz ve OpenAPI GCS ile hizalandı; bölge, erişim ve imzalı URL politikasını Emirhan doğrular. | Sağlayıcı çelişkisi giderildi; Emirhan altyapı incelemesi açık — [Charter §4](../../CMPE331/CHARTER.md) |
| W2-R10 | İki plan belgesinin tarih/kritik yolu farklı; bağımlılık ve teslim takibi şaşabilir. **Orta / Yüksek** | Efe + Oğuzhan; haftalık plan kontrolü | Kanonik takvimi sahiplerle seçip iki planı hizala; PR/karar bağlantısını ekle. | Açık — [QA OBS-02](../umut/WeekOneReport.md), [PERT/Gantt](../../CMPE331/pert_chart.plantuml), [Project Plan](../../PROJECT_PLAN.md) |
| W2-R11 | Geliştirme health `degraded`; Atlas entegrasyon kanıtı yok. **Orta / Orta** | Efe + Emirhan; entegrasyon kontrolü | Gizli URI'yi kaydetmeden Atlas erişimi ve `/v1/health` durumunu yeniden doğrula; yapılandırma yoksa sebebi ve sahibi yaz. | Açık — [QA OBS-03](../umut/WeekOneReport.md), [backend sağlık testi](../../../backend/tests/test_health.py) |

## Karar ve onay kaydı

Bu maddelerde farklı kaynaklar farklı kural söylüyor veya sözleşme eksik.
Gereksinim bazının onayı bu ayrı tasarım seçimlerini otomatik olarak
onaylamaz. Sahip kararı gelmeden yalnız mevcut taslak korunur; kabul edilmemiş
seçenek OpenAPI'de uygulanmış davranış olarak gösterilmez.

| ID | Karar gerektiren konu ve kaynaklar | Karar sahibi / gerekli kayıt | Durum |
|---|---|---|---|
| W2-D01 | Pipeline geçiş yetkisi ve ilgili başvuru kapsamı | **Efe kararı, 14.10.2026:** Recruiter ve ilgili başvuruya yetkili hiring manager tüm insan geçişlerini başlatabilir; administrator ve AI/servis başlatamaz. Gereksinim, analiz, OpenAPI hizalandı. **Oğuzhan'ın workflow/kapsam incelemesi gerekli**; kayıt henüz yok. | Efe kararı yazıldı; ortak inceleme açık |
| W2-D02 | Aday sahiplik kanıtı, upload ve kendi başvurusunu okuma | **Efe kararı, 14.10.2026:** Başvuru oluşturma yanıtında yalnız bir kez verilen başvuruya bağlı sır upload başlatır. Sonraki own-read, kayıtlı e-postaya gönderilen tek kullanımlık kod ve ilgili başvuruya kapsamlı kısa ömürlü belirteç ister. Başvuru ID'si kanıt değildir. **Emirhan'ın sır ömrü, retry, e-posta ve kötüye kullanım incelemesi gerekli**. Kaan'ın sonraki W2-D04a kararıyla aday AI assessment'ı görmez. | Efe kararı/sözleşme yazıldı; güvenlik incelemesi açık |
| W2-D03 | Nesne deposu sağlayıcısı | **Efe kararı, 14.10.2026:** GCS. Charter, analiz ve OpenAPI hizalandı. **Emirhan'ın bölge, erişim ve imzalı URL altyapı incelemesi gerekli**; kayıt henüz yok. | Sağlayıcı seçildi; altyapı incelemesi açık |
| W2-D04 | [AI/PDF taslağındaki](../../ai/AI_PDF_BOUNDARIES.md) PDF sayısal limitleri, AI veri minimizasyonu, anomali ve audit olayları, embedding ve aday assessment görünürlüğü | **Kaan kararı, PR #7:** Aday AI sonucunu görmez; 5 MB / 10 sayfa / ~30.000 karakter, yapılandırılmış profilden embedding, 12 anomali kodu, yalnız sonuç audit olayları. Efe API/veri entegrasyonunu bu dalda hazırladı; Emirhan güvenlik incelemesi ayrı. | Kaan kararı yazıldı; entegrasyon incelemesi ve test açık |
| W2-D05 | AI audit kaydında `actor_type: service` var, hangi servisin çalıştığı yok (G-10). | **Kaan kararı, PR #7:** `service_name=ai-pipeline`, ayrı model/prompt/schema/embedding sürümleri, `masked_counts` yalnız tür sayıları ve referanslar. Efe `AuditRecord` taslağına işledi; ham içerik ve sır saklanmaz. | Kaan kararı yazıldı; uygulama/test açık |

### 16 Ekim — Efe API/veri entegrasyon kararları

Kaan'ın [PR #7](https://github.com/bufubro-1/HireTrack/pull/7) karar kaydı
ve profil/assessment şeması incelendi. Bu görev konuşmasında Efe, MVP için
`CandidateProfile`'ın aynı `run_id`'li `ai_assessments` belgesinde gömülü
saklanmasını ve doğrudan GCS yüklemesinden sonra istemcinin bir tamamlama
endpoint'i çağırmasını seçti. Ayrı `candidate_profiles` koleksiyonu açılmaz.

Upload başlatma yalnız GCS hedefi ile başvuru/nesneye bağlı kısa ömürlü
completion token verir. Tamamlama gerçek GCS nesnesinin MIME, bayt sınırı,
`%PDF-` imzası ve SHA-256 değerini doğrular; başarısızsa PDF başvuruya
bağlanmaz veya AI çıkarımı başlamaz. Aynı doğrulanmış nesne için yinelenen
çağrı ikinci run yaratmaz. Efe'nin OpenAPI taslağında 5 MB **5.000.000 bayt**
olarak somutlaştırıldı; Kaan'ın prototip doğrulaması ve Emirhan'ın token
süresi, [GCS generation-match=0](https://docs.cloud.google.com/storage/docs/request-preconditions)
ile create-only yükleme ve kötüye kullanım incelemesi hâlâ gerekir.

Bu iki seçim yalnız tasarım/sözleşme kararıdır. Çalışan upload veya AI hattı,
Atlas indeksi, gerçek veri izni, Kaan'ın PR #7'si için insan onayı ya da GitHub
Project güncellemesi iddia edilmez. Uygulama testleri Umut'un FR-04–FR-08,
FR-18 ve NFR-06 senaryolarıyla eşleştirilmelidir.

**Kaan incelemesine açık üç sözleşme ayrıntısı:** (1) Efe'nin 5 MB'ı ondalık
5.000.000 bayt olarak somutlaştırması; (2) Kaan'ın karar kaydı §1.1'deki 10
sayfa/~30.000 karakter aşımının `PDF_TEXT_TRUNCATED` + `uncertain` olması ile
§3'teki genel “limit aşımı 422” test notunun ayrımı (Efe taslağında `422`
yalnız upload türü/baytı için); (3) `service_name`'in yalnız servis audit
olaylarında zorunlu olup insan `ai.assessment.viewed` olayında bulunmaması.
Kaan'ın Hafta 1 [AI/PDF belgesindeki](../../ai/AI_PDF_BOUNDARIES.md) eski öneri,
embedding ve `.started` olay satırları da PR #7 kararlarıyla hizalanmalıdır.
Bu başlıklar onay verilmiş veya kişiye bildirilmiş sayılmaz.

**16 Ekim doğrulama:** `git diff --check` geçti. `python3 -c 'import yaml;
d=yaml.safe_load(open("api/openapi.yaml")); print(d["openapi"],
len(d["paths"]), len(d["components"]["schemas"]["AiAnomalyCode"]["enum"]))'`
çıktısı `3.1.0 22 12` oldu. Ek salt okunur PyYAML kontrolü 160 yerel
`$ref` hedefini, 25 tekil `operationId` değerini, aday yanıtında AI alanı
bulunmadığını, upload doğrulama sınırını ve değişen belgelerdeki 49 yerel
Markdown bağlantısını doğruladı. `openapi_spec_validator` bu ortamda kurulu
değil; tam OpenAPI lint'i çalıştırılamadı. Backend/GCS/Atlas uygulama testleri
bu belge değişikliğinde çalıştırılmadı; çalışan özellik kanıtı yoktur.

GitHub Project V2 salt okunur sorgusu `INSUFFICIENT_SCOPES` döndü (`read:project`
eksik). Project maddesine kanıt bağlanmadı; personel planına göre bu erişim
blokajının ve bağlantının sahibi Emirhan'dır. Bu oturumda Emirhan'a mesaj
gönderilmedi.

API/veri sözleşmesi değişiklikleri 16 Ekim'de
[taslak PR #8](https://github.com/bufubro-1/HireTrack/pull/8) ile insan
incelemesine açıldı. PR #7'deki Kaan kararlarına bağlıdır; iki PR'ın da
onaylandığı veya `main` ile birleştiği iddia edilmez.

## Gereksinim baz incelemesi

**17 Ekim sonraki kaynak uyumu:** Kaan'ın [hafta 2 karar kaydı](../kaan/WEEK_02_DECISIONS.md)
W2-D04/D05 için aday AI görünürlüğü, 5 MB PDF sınırı, Gemini/sentetik veri
kapsamı, maskeleme, aşama/deneme durumu, anomali ve audit alanlarını
belirlemiştir. Yukarıdaki 14 Ekim risk/karar satırları tarihsel durum
kayıtlarıdır; bunların `Açık` ifadesi artık Kaan kararı verilmediği anlamına
gelmez. Efe'nin API/veri entegrasyonu, Emirhan'ın güvenlik/retention incelemesi
ve uygulama testleri ayrıca açık kalır. R-01'in 5 MB değerinin tam bayt
yorumunun API sözleşmesinde netleştirilmesi gerekir; gerçek aday verisi
MVP'deki ücretsiz sağlayıcıya gönderilmez.

Onaylanan baz `REQUIREMENTS.md` v1.0, 1 Ekim 2026 (`3ca0ed0` commit'i);
güncel [v1.0.2 açıklaması](../../REQUIREMENTS.md) 14 Ekim Efe ve 16 Ekim Kaan
kararlarının API/veri entegrasyonunu kaydeder;
[requirements specification v1.1](../../planning/REQUIREMENTS_SPECIFICATION.md) kabul
senaryolarını ve bilinçli başarısız testleri izler. Charter kapsamı ve AI'nın
karar vermeme kuralı bazda görünür. FR-01–FR-18 ve NFR-01–NFR-09 numaraları
bulunur; W2-D01/D02/D03 için 14 Ekim kararları ve açık incelemeler yukarıda
ayrıca kaydedilmiştir. v1.1 için ayrı sahip onayı bu kayıtta iddia
edilmez.

| Alan | Kayıt |
|---|---|
| İncelenen sürüm | `REQUIREMENTS.md` v1.0 (`3ca0ed0`, 01.10.2026), `REQUIREMENTS_SPECIFICATION.md` v1.1 (10.10.2026); v1.0.1, 14 Ekim tasarım açıklamasıdır |
| İnceleme tarihi | 13.10.2026 — kaynak ve çelişki kontrolü |
| Yetkili karar | **Onaylandı:** Efe Emin Uzundemir, 13.10.2026 tarihli görev konuşmasında kendisinin Efe olduğunu ve gereksinim bazına onayı bulunduğunu açıkça bildirdi. Onay `REQUIREMENTS.md` v1.0 (`3ca0ed0`) içindir; 14 Ekim W2-D01/D02/D03 tasarım kararları v1.0.1'de ayrı kaydedildi ve ortak incelemeleri açıktır. |
| Onay kanıtı | Bu görev konuşmasındaki Efe beyanı ve [13 Ekim tarihli depo kaydı](https://github.com/bufubro-1/HireTrack/commit/4cf17a79b5b52062e5cdf71678e48f503f506417). Depo kaydı beyanın yazılı takibidir; doğrudan sohbet permalink'i mevcut değildir. |
| Sonraki kayıt | Açık tasarım kararları sahipleriyle sonuçlandırılır; W1-02 Project işinin sahibi Emirhan olarak kalır. |

## Kontrol kaydı

**13 Ekim 2026:** `git diff --check` geçti; bu değişiklikte eklenen göreli
Markdown bağlantıları yerel dosyalara karşı kontrol edildi ve eksik hedef
bulunmadı. `frontend/node_modules/.bin/vitest run` 5 dosyada 24 testi geçirdi;
`frontend/node_modules/.bin/eslint .` geçti. `backend` içinden
`timeout 15s .venv/bin/python -m pytest tests/test_health.py -vv -s` iki testi
topladı, ancak ilk testte yanıt üretmeden süre sınırına ulaştı (`124`); sağlık
testi bu ortamda doğrulanmış sayılmaz. Bu çalışmada API davranışı veya Atlas
verisi değiştirilmedi. Gereksinim testlerinin planlı başarısızlığı özelliklerin
çalıştığına kanıt sayılmaz.

**14 Ekim 2026:** `origin` fetch edildi; `efe_feat`, `origin/main` önündeki iki
belge commit'iyle temiz başlangıç yaptı. Efe'nin W2-D01–D03 kararları
gereksinim, use case, analiz, Charter ve OpenAPI taslağına işlendi. Kaan'ın
kararları öneri/açık olarak korundu. `git diff --check` geçti; değişen sekiz
Markdown dosyasındaki göreli bağlantı hedefleri bulundu. OpenAPI YAML ayrıştı;
24 işlem kimliği tekil, 143 yerel referans geçerli ve yeni güvenlik şemaları
tanımlı. Bu doğrulamalar çalışma zamanı API'sinin, Atlas'ın veya GCS'nin
çalıştığını kanıtlamaz. Oğuzhan ve Emirhan inceleme bağlantıları ile Efe'nin
W2-E01–E03 kabul kaydı henüz yoktur; bu nedenle `main` birleşme kapısı açık
değildir. GitHub Project erişim/iş bağlantısı bu oturumda doğrulanamadı;
Emirhan'ın W1-02/`BLK-01` takibine bağlanmalıdır.

**14 Ekim 2026, sonraki kullanıcı beyanı:** Efe, W2-E01–E03 çıktılarının
kabulünü açıkça bildirdi; kabulün kapsamı ve incelenen commit yukarıdaki
[haftalık kabul kaydına](#efe-haftalık-kabulü) işlendi. Oğuzhan/Emirhan
inceleme kanıtı hâlâ mevcut değildir; `main` birleşme kapısı bu nedenle açık
değildir.

**14 Ekim 2026, birleşme talimatı:** Efe, Oğuzhan ve Emirhan'ın güncel kodu
`main` dalından çekerek kendi görevlerine devam etmesi için `efe_feat` dalının
inceleme kayıtları beklenmeden doğrudan `main` ile birleştirilmesini açıkça
istedi. Bu talimat, açık incelemeleri yapılmış veya tasarım kararları ortak
onaylanmış saymaz. Oğuzhan W2-D01'in workflow ve kaynak kapsamını; Emirhan
W2-D02/D03'ün aday erişimi, GCS bölgesi ve erişim sınırlarını kendi çalışmasında
gözden geçirip karar/kanıt bağlantılarını eklemelidir. Kaan'ın W2-D04/D05
kararları da açık kalır. PR açılmayacak; öğretim üyesinin ders teslimi ve
inceleme adımları ayrı izlenir.
