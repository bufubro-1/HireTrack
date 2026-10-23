# Kaan — 3. hafta çalışma raporu

**Sahip:** Kaan Efe Taş, AI Pipeline<br/>
**Dönem:** 19–25 Ekim 2026<br/>
**İlk plan tarihi:** 23 Ekim 2026 (rapor haftanın ortasında, 3. hafta planını incelerken oluşturuldu)<br/>
**Son güncelleme:** 23 Ekim 2026<br/>
**Çalışma dalı:** `kaan_feat`

**Hafta başı branch eşitlemesi:** `kaan_feat`, 23 Ekim'de `origin/main`
`06eed58` ucuna hızlı ileri alındı (58 commit geride, kendine özgü commit yoktu;
çakışma olmadı). Eşitleme sonrası `docs/` bağlantı kontrolü kırık bağlantı
bulmadı. Bu kayıt, rapor oluşturulmadan önce tamamlanan eşitlemeye aittir.

Kaynaklar: [3. hafta planı](../weekly_plan/WEEK_03_PLAN.md),
[karar kaydı](WEEK_02_DECISIONS.md), [AI/PDF sınırları](../../ai/AI_PDF_BOUNDARIES.md),
[profil/assessment şeması](../../ai/PROFILE_ASSESSMENT_SCHEMA.md),
[ortak karar kuyruğu](../../decisions.md).

## İşe başlamadan önce: plan

| Görev / gereksinim | Ayrıntılı iş adımları ve beklenen çıktı | Kabul ölçütü | Bağımlılık / ortak karar | Planlanan kontrol |
|---|---|---|---|---|
| Adapter arayüzü (FR-06, FR-07, R-03) | `AiProvider` arayüzü, `allows_real_data` bayrağı, gerçek veride kapalı kalan koruma ve deterministik mock sağlayıcı. Gemini adapter'ı bu hafta yazılmaz. | Mock sağlayıcı gerçek veriye karşı reddedilir; testler hosted modeli çağırmaz. | W2-D08 (Gemini ücretsiz kota, yalnız sentetik) | Pytest |
| PyMuPDF prototipi (FR-04, FR-05, R-01) | Bayt doğrulaması ve metin çıkarımı; şifreli, bozuk, metinsiz, kısa, 10 sayfa üstü ve 30.000 karakter üstü durumları anomali koduna eşlemek. | PDF türü/imza, 5.000.000 bayt, 10 sayfa, ~30.000 karakter için başarı ve hata testleri. | W2-D04b, W2-D04d, W2-D10; Efe'nin completion sözleşmesi | Pytest, sentetik TR/EN PDF |
| Maskeleme (W2-D09) | E-posta, telefon, URL, T.C. kimlik no, IBAN maskeleme; yalnız tür sayıları. | Sağlayıcıya giden metinde bu desenler yok; sayılar `masked_counts` ile uyumlu. | W2-D09a/b | Pytest |
| Skor ve belirsizlik (FR-07, W2-D07) | `score_v1` ve %50 `unknown` kuralı. | Ağırlık, ağırlık aktarımı, `unknown` ve eşik testleri. | W2-D07b/c | Pytest |
| Güvenli audit örneği (FR-18, NFR-06) | Ham içerik taşımayan AI audit kaydı kurucusu. | `service_name`, sürümler, `anomaly_code`, `masked_counts` var; metin, prompt, yanıt yok. | W2-D05, W2-D09b | Pytest |
| W2-D04/D05 üç sözleşme ayrıntısı | 5 MB bayt yorumu, `422`/`uncertain` ayrımı, `service_name` kapsamı için karar. | Tarihli karar kaydı. | Efe API incelemesi | Karar kaydı |
| AI belgelerinin hizalanması | `AI_PDF_BOUNDARIES.md` eski embedding ve `.started` satırlarını karar kaydıyla hizalamak. | Çelişen satır kalmaz. | — | Bağlantı kontrolü |

Bu bölüm planı gösterir; tamamlanma veya kabul kanıtı değildir.

## Tarihli ilerleme ve tamamlanan işler

| Tarih | Görev | Gerçekleşen çıktı | PR / Project / karar bağlantısı | Durum |
|---|---|---|---|---|
| 23 Ekim | W2-D04/D05 üç sözleşme ayrıntısı | W2-D10a: 5 MB = 5.000.000 bayt; W2-D10b: `422` yalnız tür/imza/bayt, sayfa/karakter aşımı `uncertain` + `PDF_TEXT_TRUNCATED`; W2-D10c: `service_name` yalnız servis olaylarında zorunlu. | [Karar kaydı](WEEK_02_DECISIONS.md) | Kaan kararı yazıldı; Efe/Emirhan/Umut incelemesi açık |
| 23 Ekim | AI belgelerinin hizalanması | `AI_PDF_BOUNDARIES.md` güncel kararlara bağlandı. | aynı PR | Tamamlandı (belge) |
| 23 Ekim | Prototip modülleri | `backend/app/ai/`: anomali enum'ları, PDF doğrulama ve çıkarım, maskeleme, şemalar, skor, sağlayıcı arayüzü ve mock, audit kurucusu. | — | Kısmen: Gemini adapter'ı ve hat birleştirmesi yok |
| 23 Ekim | Prototip testleri | `backend/tests/ai/` (aşağıda sonuç). | — | Tamamlandı (modül düzeyi) |

## Test ve inceleme kanıtı

| Tarih | Komut veya kontrol | Gerçek sonuç | Sınır / açık risk |
|---|---|---|---|
| 23 Ekim | `backend/.venv/bin/python -m pytest tests/test_health.py tests/test_schema_validation.py tests/test_fixtures.py tests/ai -q` (Python 3.12.1) | **67 PASS**, 8 uyarı | CI iş akışı yalnız ilk üç dosyayı çalıştırıyor; `tests/ai` CI'a eklenmeli (Emirhan/Umut). Atlas'a bağlı test yok. |
| 23 Ekim | `tests/ai/test_schemas_match_openapi.py` | PASS | Pydantic modelleri ve anomali/aşama enum'ları `api/openapi.yaml` ile karşılaştırıldı. |
| 23 Ekim | Docs bağlantı denetimi (`docs/ai`, `docs/reports/kaan`) | Kırık bağlantı yok | Markdown önizlemesi veya lint çalıştırılmadı. |

**Doğrulanmadı / sınırlar:**
- Tüm PDF'ler testte bellekte üretilen **sentetik** dosyalardır; gerçek CV'lerin düzen çeşitliliği (taranmış, çok sütunlu, tablolu) denenmedi. 50/200 karakter eşikleri, 30.000 karakter, %50 belirsizlik ve %70/%30 ağırlıklar hâlâ kalibre edilmemiş varsayımlardır.
- Dil tespiti (`LANGUAGE_UNSUPPORTED`) uygulanmadı.
- Gemini adapter'ı, hız limiti davranışı, embedding ve retry/arka plan işi uygulanmadı; bunlar bu haftanın kapsamı dışındadır ([personel planı](../../PERSONEL_PLAN.md): 4. hafta iş kaydı ve hata durumları, 5. hafta metin çıkarımı ve arka plan kaydı, 6. hafta embedding).
- Maskeleme ad ve adresi yakalamaz (W2-D09a kalan riski). Checksum'ı geçmeyen 11 haneli sayılar telefon olarak maskelenebilir (aşırı maskeleme, güvenli yön).
- Kurulum notu: yerel Python 3.14.5 ile uyumsuzluk riski nedeniyle testler 3.12 sanal ortamında çalıştırıldı (CI de 3.12).

## Devreden işler, blokajlar ve kararlar

| Konu | Sahip | Sonraki adım / hedef tarih | Kaynak veya kanıt |
|---|---|---|---|
| `tests/ai` testlerinin CI iş akışına eklenmesi | Emirhan / Umut | 25 Ekim kontrolü | `.github/workflows` (benim dosyam değil) |
| `pymupdf` bağımlılığının Dockerfile ve CI'da kurulumu | Emirhan | 25 Ekim kontrolü | `backend/requirements.txt` |
| Efe'nin completion sözleşmesi ile bayt doğrulamanın birleştirilmesi | Efe + Kaan | 4–5. hafta | [OpenAPI](../../../api/openapi.yaml), [decisions.md](../../decisions.md) |
| Gemini adapter'ı, hız limitleri ve model adı | Kaan | Hafta 5 (PDF/AI uygulama) | W2-D08 |
| Embedding üretimi ve Atlas Vector Search indeksi | Kaan + Efe | Hafta 6 | W2-D04c, G-12 |
| Dil tespiti, retry ve takılı iş taraması uygulaması | Kaan | Hafta 4–5 | W2-D06 |
| PR #22 AI/PDF kapsam incelemesi sonucu | Kaan | 25 Ekim kontrolü | [decisions.md](../../decisions.md) |

## Hafta sonu PR ve main birleşmesi

**PR:** [#23](https://github.com/bufubro-1/HireTrack/pull/23), `kaan_feat` → `main`<br/>
**İstenen inceleyiciler:** Efe (API/veri), Emirhan (CI/güvenlik), Umut (test); 23 Ekim 2026'da PR'a atandı<br/>
**İnsan incelemesi ve kontroller:** henüz yok; inceleme sonucu PR'a işlenene kadar onaylanmış sayılmaz<br/>
**Main'e alınan commit:** henüz birleşmedi

Ortak onay gerektiren maddeler [decisions.md](../../decisions.md) kuyruğundadır.
Bu rapor başka bir üyenin çalışmasını onun adına tamamlandı olarak kaydetmez.
