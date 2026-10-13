# Efe — 2. hafta çalışma ve karar kaydı

**Dönem:** 12–18 Ekim 2026

**Sahip:** Efe Emin Uzundemir (PM + Backend/Data)

**Kaynak:** [personel planı](PERSONEL_PLAN.md), [1. hafta kapanışı](reports/WEEK_01_CLOSURE_REPORT.md), [gereksinimler](REQUIREMENTS.md)

**Durum (13 Ekim):** Veri, indeks, RBAC ve risk taslağı incelemeye hazır; gereksinim bazına Efe onayı alındı. Aşağıdaki ayrı tasarım kararları açık.

Bu kayıt Efe'nin haftalık işlerini izler. Dersin analiz raporunu veya başka
ekip üyelerinin haftalık teslimlerini üstlenmez. Kod veya Atlas değişikliği
iddia etmez.

## Haftalık işler ve kabul kanıtı

| İş | Kabul ölçütü | Bu daldaki kanıt | Durum |
|---|---|---|---|
| W2-E01 — Risk kaydı | R-01–R-06 ve devreden gözlemler için etki, olasılık, sahip, azaltım, hedef ve kanıt görünür; kararlar ile riskler ayrılır. | Bu dosyadaki risk tablosu ve karar kaydı | İnceleme bekliyor |
| W2-E02 — MongoDB koleksiyon ve indeks tasarımı | Varlıkların saklama sınırı ve asgari alanları açık; dört mevcut indeks ile yalnız önerilen indeksler ayrıdır. | [ANALYSIS.md §3.1–3.3](ANALYSIS.md) | Taslak hazır |
| W2-E03 — İzin matrisi | Rol, API işlemi, kayıt kapsamı ve 401/403/404/422 ayrımı görünür; kaynak çelişkileri saklanmaz. | [ANALYSIS.md §4–4.1](ANALYSIS.md) | Taslak hazır; W2-D01/D02 bekliyor |
| W2-E04 — Gereksinim baz onayı (1. haftadan) | İncelenen sürüm, tarih, yetkili Efe kararı ve kanıt bağlantısı kaydedilir. | [Baz inceleme kaydı](#gereksinim-baz-incelemesi) | Efe onayladı; kalıcı kanıt bağlantısı bekliyor |

GitHub Project yönetimi ve `BLK-01` artık [personel planına](PERSONEL_PLAN.md)
göre Emirhan'ın sorumluluğudur. Bu satırın Efe'ye geri devri yapılmaz; erişim
engeli sürerse Efe'nin haftalık kanıtı bu dal/PR içinde tutulur ve Emirhan'a
iletilir.

## Risk kaydı

Etki/olasılık bu haftanın ön değerlendirmesidir: **Yüksek** kritik güvenlik,
kişisel veri veya insan kararı kuralını; **Orta** teslim veya entegrasyon
aksamasını; **Düşük** sınırlı belge kusurunu ifade eder. Olasılık testle
ölçülmüş bir sayı değildir. `Açık` kararın/verinin henüz doğrulanmadığı
anlamına gelir.

| ID | Risk ve etki / olasılık | Sorumlu; hedef | Azaltım ve kapanış kanıtı | Durum / kaynak |
|---|---|---|---|---|
| R-01 | PDF sınırları kararsız; geçersiz/büyük dosya kabulü. **Orta / Orta** | Efe + Kaan; upload tasarımı öncesi | MIME, imza, boyut ve checksum kuralını birlikte onayla; sentetik geçersiz dosya testleriyle kanıtla. Kaan'ın 5 MB önerisi onay değildir. | Açık — [AI/PDF §2.2](ai/AI_PDF_BOUNDARIES.md) |
| R-02 | Resume/audit saklama ve silme süresi belirsiz; gereksiz kişisel veri tutulabilir. **Yüksek / Orta** | Efe + Emirhan; dağıtım tasarımı | Veri sahibi, süre, GCS/Mongo silme veya anonimleştirme akışı ve doğrulama kanıtını kaydet. | Açık — [ANALYSIS.md §2](ANALYSIS.md) |
| R-03 | AI sağlayıcı, model ve maliyet/mahremiyet kararı açık; sağlayıcıya gereksiz veri aktarımı. **Yüksek / Orta** | Kaan + Efe; AI tasarımı | Adapter, model/şema sürümü, kişisel veri minimizasyonu ve sağlayıcı veri kullanımı kararını kaydet; sentetik mock ile doğrula. | Açık — [AI/PDF §3](ai/AI_PDF_BOUNDARIES.md) |
| R-04 | Bildirim sağlayıcısı ve tekrar politikası belirsiz; kayıp/çift veya gizli içerikli e-posta. **Orta / Orta** | Oğuzhan + Emirhan; workflow tasarımı | Event kaydı, teslim durumu ve aday güvenli şablon için sözleşme ve hata senaryosu belirle. | Açık — [ANALYSIS.md §7](ANALYSIS.md) |
| R-05 | k6 eşiği ve ortamı tanımsız; performans kapısı ölçülemez. **Orta / Orta** | Umut + Emirhan; kalite kapısı öncesi | Kritik akış, yük, eşik ve ölçüm ortamını belgeleyip sonuç bağlantısını ekle. | Açık — [ANALYSIS.md §7](ANALYSIS.md) |
| R-06 | Nesne deposu bölgesi, erişim ve imzalı URL sınırları belirsiz; yetkisiz PDF erişimi. **Yüksek / Orta** | Emirhan; mimari tasarım | En az ayrıcalık, kısa URL ömrü, TLS ve erişim audit tasarımını doğrula; W2-D03 sağlayıcı kararına bağla. | Açık — [ANALYSIS.md §7](ANALYSIS.md) |
| W2-R07 | Mevcut taslak uygulanırsa aday yalnız başvuru ID'siyle herkese açık upload başlatabilir; başka adayın başvurusu hedeflenebilir. **Yüksek / Yüksek** | Efe; upload uygulaması öncesi | W2-D02 ile sahiplik kanıtı seç, sözleşmeyi güncelle, yetkisiz istek testini ekle. | Açık — [OpenAPI upload](../api/openapi.yaml), [ANALYSIS.md §4.1](ANALYSIS.md) |
| W2-R08 | Yönetici geçiş yetkisi kaynaklarda farklı; yetkisiz insan kararı alınabilir. **Yüksek / Orta** | Efe + Oğuzhan; pipeline uygulaması öncesi | W2-D01 onayı sonrası gereksinim, analiz, OpenAPI ve testleri aynı kurala getir. | Açık — [REQUIREMENTS.md §6–7](REQUIREMENTS.md), [OpenAPI transition](../api/openapi.yaml) |
| W2-R09 | Charter S3/R2, mevcut sözleşme GCS diyor; depolama entegrasyonu yanlış sağlayıcıya bağlanabilir. **Orta / Yüksek** | Efe + Emirhan; mimari tasarım | W2-D03'te onaylı sağlayıcıyı belirle ve ilgili belgeleri birlikte güncelle. | Açık — [Charter §4](CMPE331/CHARTER.md), [ANALYSIS.md §2](ANALYSIS.md) |
| W2-R10 | İki plan belgesinin tarih/kritik yolu farklı; bağımlılık ve teslim takibi şaşabilir. **Orta / Yüksek** | Efe + Oğuzhan; haftalık plan kontrolü | Kanonik takvimi sahiplerle seçip iki planı hizala; PR/karar bağlantısını ekle. | Açık — [QA OBS-02](qa/WeekOneReport.md), [PERT/Gantt](PERT_GANTT_PLAN.md), [Project Plan](PROJECT_PLAN.md) |
| W2-R11 | Geliştirme health `degraded`; Atlas entegrasyon kanıtı yok. **Orta / Orta** | Efe + Emirhan; entegrasyon kontrolü | Gizli URI'yi kaydetmeden Atlas erişimi ve `/v1/health` durumunu yeniden doğrula; yapılandırma yoksa sebebi ve sahibi yaz. | Açık — [QA OBS-03](qa/WeekOneReport.md), [backend sağlık testi](../backend/tests/test_health.py) |

## Karar ve onay kaydı

Bu maddelerde farklı kaynaklar farklı kural söylüyor veya sözleşme eksik.
Gereksinim bazının onayı bu ayrı tasarım seçimlerini otomatik olarak
onaylamaz. Sahip kararı gelmeden yalnız mevcut taslak korunur; kabul edilmemiş
seçenek OpenAPI'de uygulanmış davranış olarak gösterilmez.

| ID | Karar gerektiren konu ve kaynaklar | Karar sahibi / gerekli kayıt | Durum |
|---|---|---|---|
| W2-D01 | `REQUIREMENTS.md` §6 recruiter/hiring manager der; §7, `ANALYSIS.md` §4–5 ve OpenAPI administrator geçişine de izin verir. Hiring manager için hangi durum ve başvuru kapsamının yetkili olduğu da net değildir. | Efe + Oğuzhan: administrator'ın geçiş başlatma yetkisi ve hiring manager'ın durum/kayıt kapsamı; tarihli onay. AI/servis her durumda yasak. | Açık |
| W2-D02 | `REQUIREMENTS.md` §7 adaya `Own` görünürlüğü verir; OpenAPI'de aday kimliği veya own-read endpointi yoktur. Upload başlatma yalnız başvuru ID'siyle kamuya açıktır. | Efe: aday sahiplik kanıtı, upload ve kendi kaydını okuma sözleşmesi; Kaan/Emirhan güvenlik incelemesi. | Açık; upload uygulaması için engel |
| W2-D03 | Charter nesne deposu S3/R2; personel planı, analiz ve OpenAPI GCS kullanır. | Efe + Emirhan: onaylı sağlayıcı, bölge ve erişim sınırı; kaynak belgelerde tutarlı değişiklik. | Açık |
| W2-D04 | [Kaan'ın AI/PDF taslağı](ai/AI_PDF_BOUNDARIES.md) PDF limitleri, veri minimizasyonu ve audit olayları için Efe onayı ister. | Efe + Kaan: her öneri için kabul/değişiklik/erteleme kararı ve sürüm bağlantısı. | Açık; öneriler baz kuralı değildir |
| W2-D05 | AI audit kaydında `actor_type: service` var, hangi servisin çalıştığı yok (G-10). | Efe + Kaan: `service_name` ve model/şema sürümü için asgari referans alanlarını belirle; ham içerik saklama. | Açık |

## Gereksinim baz incelemesi

Onaylanan baz [REQUIREMENTS.md v1.0, 1 Ekim 2026](REQUIREMENTS.md);
[requirements specification v1.1](reports/REQUIREMENTS_SPECIFICATION.md) kabul
senaryolarını ve bilinçli başarısız testleri izler. Charter kapsamı ve AI'nın
karar vermeme kuralı bazda görünür. FR-01–FR-18 ve NFR-01–NFR-09 numaraları
bulunur; ancak W2-D01/D02/D03 kaynak çelişkileri ve açık teknik parametreler
onay notunda belirtilmelidir. v1.1 için ayrı sahip onayı bu kayıtta iddia
edilmez.

| Alan | Kayıt |
|---|---|
| İncelenen sürüm | `REQUIREMENTS.md` v1.0 (01.10.2026), `REQUIREMENTS_SPECIFICATION.md` v1.1 (10.10.2026) |
| İnceleme tarihi | 13.10.2026 — kaynak ve çelişki kontrolü |
| Yetkili karar | **Onaylandı:** Efe Emin Uzundemir, 13.10.2026 tarihli bu görev konuşmasında kendisinin Efe olduğunu ve gereksinim bazına onayı bulunduğunu açıkça bildirdi. Onay `REQUIREMENTS.md` v1.0 içindir; W2-D01/D02/D03 ayrı açık kararlardır. |
| Onay kanıtı | Bu görev konuşmasındaki Efe beyanı. İncelenebilir kalıcı sohbet/PR bağlantısı sağlandığında buraya eklenir; henüz dış bağlantı yoktur. |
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
