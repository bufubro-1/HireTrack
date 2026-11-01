# Kaan — 4. hafta çalışma raporu

**Sahip:** Kaan Efe Taş, AI Pipeline<br/>
**Dönem:** 26 Ekim–1 Kasım 2026<br/>
**İlk plan tarihi:** 1 Kasım 2026 (rapor haftanın son gününde, işe başlarken oluşturuldu)<br/>
**Son güncelleme:** 1 Kasım 2026<br/>
**Çalışma dalı:** `feature/27-ai-job-record` (GitHub Flow; kişisel `kaan_feat` dalında çalışılmadı)

**Hafta başı dal durumu:** `feature/27-ai-job-record`, `origin/main`
`57c334d` ucundan açıldı (`git fetch` bu oturumda çalıştırıldı; ekibin 1 Kasım'da
duyurduğu "main'den yeni feature dalı aç" kuralı izlendi). `kaan_feat` dalında
`main`de olmayan commit yoktu, silinmedi. Efe'nin `fix/27-ai-audit-boundary`
dalındaki `1668065` commit'i Efe'nin yazarlığıyla cherry-pick edildi (yerel
`006a983`).

Kaynaklar: [4. hafta planı](../weekly_plan/WEEK_04_PLAN.md),
[backlog W4-04](../backlog/WEEK_04_BACKLOG.md), [issue #27](https://github.com/bufubro-1/HireTrack/issues/27),
[karar kuyruğu](../../decisions.md), [karar kaydı](WEEK_02_DECISIONS.md),
[3. hafta raporu](WEEK_03_REPORT.md).

## İşe başlamadan önce: plan

| Görev / gereksinim | Ayrıntılı iş adımları ve beklenen çıktı | Kabul ölçütü | Bağımlılık / ortak karar | Planlanan kontrol |
|---|---|---|---|---|
| Audit sınırı (W3-K01, FR-18) | Serbest `anomaly` metnini reddet; `action` yalnız servis listesinden; kalan serbest string alanları (kimlik, referans, sürüm) token benzeri desenle sınırla; hata metninde reddedilen değeri tekrarlama. | Sentetik e-posta/cümle/CV metni bu alanlarda reddedilir ve hata metninde görünmez. | Efe düzeltmesi kabulü (karar kuyruğu) | Pytest negatif testleri |
| Aşama/deneme kaydı (FR-05–08, NFR-06, W2-D06a) | Aşama denemesi başına değişmez kayıt modeli; geçerli durum geçişleri. | Terminal kayıt değişmez, yanlış geçiş reddedilir. | W2-D06 | Pytest |
| Retry politikası (W2-D06b) | Geçici hata 2 retry (2 sn, 8 sn), şema hatası 1 retry, `PDF_*`/dil retry yok. | Politika tablosu ve çalıştırıcı davranışı testlerle doğrulanır. | W2-D06 | Pytest, sahte `sleep` |
| Toplu durum ve takılı iş (W2-D06c) | Son denemelerden `processing_status` türetme; 10 dk üzeri `processing` kaydını `PROCESSING_INTERRUPTED` ile kapat ve yeni deneme aç. | Karar kaydı §1.3 kurallarıyla birebir testler. | W2-D06 | Pytest |
| Hata durumları ve güvenli audit (NFR-06) | Aşama çalıştırıcısı: sağlayıcı hata/timeout/şema hatasını koda çevirir, istisna metnini kaydetmez, her deneme için sonuç olayı üretir. | İstisna metni deneme ve audit kayıtlarında yok. | — | Pytest |
| Güvenlik ve insan incelemesi | PR aç, Efe/Emirhan/Umut'tan review iste. | Review PR'da kayıtlı. | AGENTS.md teslim kuralları | PR |

Bu bölüm planı gösterir; tamamlanma veya kabul kanıtı değildir.

## Tarihli ilerleme ve tamamlanan işler

| Tarih | Görev | Gerçekleşen çıktı | PR / Project / karar bağlantısı | Durum |
|---|---|---|---|---|
| 1 Kasım | Audit sınırı kararı | Kaan, Efe'nin düzeltme yaklaşımını kabul etti ve sınırın kalan serbest alanlara genişletilmesini istedi. | [decisions.md](../../decisions.md) W3-K01 | Karar yazıldı; review açık |
| 1 Kasım | Efe düzeltmesinin alınması | `1668065` (Efe) cherry-pick: serbest `anomaly` reddi, `action` servis listesi, `masked_counts` doğrulaması. | yerel `006a983` | Tamamlandı (dalda) |
| 1 Kasım | Kalan serbest alan sınırları | `entity_id`, `input_reference`, `output_reference` ve dört sürüm alanı için token benzeri desen ve uzunluk sınırı. | `backend/app/ai/audit.py` | Tamamlandı (dalda) |
| 1 Kasım | Aşama/deneme kaydı ve retry | `backend/app/ai/processing.py`: değişmez deneme kaydı, geçiş kuralları, retry politikası, toplu durum, takılı iş taraması. | issue #27 | Tamamlandı (modül düzeyi) |
| 1 Kasım | Aşama çalıştırıcısı | `backend/app/ai/runner.py`: hata sınıflandırma, retry döngüsü, deneme başına güvenli audit olayı. | issue #27 | Tamamlandı (modül düzeyi) |

## Test ve inceleme kanıtı

| Tarih | Komut veya kontrol | Gerçek sonuç | Sınır / açık risk |
|---|---|---|---|
| 1 Kasım | `backend/.venv/bin/python -m pytest tests/ai -q` (Python 3.12.1) | **110 PASS**, 8 uyarı | Atlas, GCS, gerçek sağlayıcı ve çalışan API yok. |
| 1 Kasım | `python -m pytest tests/test_health.py tests/test_schema_validation.py tests/test_fixtures.py tests/ai -q` (CI ile aynı kapsam) | **173 PASS**, 8 uyarı | Tam `pytest tests/` ve Behave çalıştırılmadı; başkalarının bekleyen uç nokta testleri ayrı. |
| 1 Kasım | `git diff --check` | Temiz | Markdown önizlemesi/lint çalıştırılmadı. |

**Doğrulanmadı / sınırlar:**
- Kayıt modeli ve çalıştırıcı **saf alan nesneleridir**; MongoDB'ye yazma, `BackgroundTasks` ile bağlama, açılışta takılı iş taraması ve gerçek zamanlı sayaç henüz yok.
- Gerçek Gemini adapter'ı, embedding aşaması kodu, dil tespiti ve hız limiti davranışı yok.
- Token deseni cümle, e-posta ve yapıştırılmış CV metnini engeller; **tek bir düz kelimeyi engelleyemez**. Kimlik ve sürüm değerlerini yalnız sistemin üretmesi çağıranın sorumluluğundadır.
- Tüm testler sentetik veridir; gerçek veri veya sağlayıcı çağrısı yoktur.

## Devreden işler, blokajlar ve kararlar

| Konu | Sahip | Sonraki adım / hedef tarih | Kaynak veya kanıt |
|---|---|---|---|
| Efe/Emirhan/Umut review'u ve main birleşmesi ([PR #50](https://github.com/bufubro-1/HireTrack/pull/50)) | Kaan + inceleyiciler | Review sonrası | issue #27 |
| Deneme kayıtlarının MongoDB'ye yazılması ve `BackgroundTasks` bağlanması | Kaan + Efe | 5. hafta | W2-D06, [OpenAPI](../../../api/openapi.yaml) |
| Gemini adapter'ı, model adı, hız limiti doğrulaması | Kaan | 5. hafta | W2-D08 |
| Embedding aşaması ve Atlas Vector Search | Kaan + Efe | 6. hafta | W2-D04c, G-12 |
| Dal kuralı: ekip GitHub Flow'a geçti mi, haftalık dal kuralı geçerli mi (HT-003-A) | Efe | Efe kararı | [decisions.md](../../decisions.md) |
| Umut'un Türkçe karakter testi notu (QA raporu) | Kaan → Umut | Bilgilendirme | [Umut raporu](../umut/WeekFourAIQAReport.md) |

## Hafta sonu PR ve main birleşmesi

**PR:** [#50](https://github.com/bufubro-1/HireTrack/pull/50), `feature/27-ai-job-record` → `main`<br/>
**İstenecek inceleyiciler:** Efe (API/veri), Emirhan (güvenlik), Umut (test)<br/>
**İnsan incelemesi ve kontroller:** henüz yok<br/>
**Main'e alınan commit:** henüz birleşmedi

Ortak onay gerektiren maddeler [decisions.md](../../decisions.md) kuyruğundadır.
Bu rapor başka bir üyenin çalışmasını onun adına tamamlandı olarak kaydetmez.
