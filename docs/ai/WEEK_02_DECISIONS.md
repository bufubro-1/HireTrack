# HireTrack — AI Pipeline: Hafta 2 Karar Kaydı

**Hafta:** 2 (12–18 Ekim 2026)
**Karar sahibi:** Kaan Efe Taş (AI Pipeline)
**Kaynak:** [AI/PDF sınırları](AI_PDF_BOUNDARIES.md), [Efe'nin 2. hafta kaydı](../WEEK_02_EFE.md)
(W2-D04, W2-D05), [personel planı](../PERSONEL_PLAN.md)

Bu kayıt, AI/PDF kararlarının sahibi olarak Kaan'ın verdiği kararları tarihli
biçimde tutar. Efe API/veri entegrasyonu, Emirhan güvenlik ve saklama sınırları
açısından inceleme yapar; bu kayıt onların onayı anlamına gelmez. Kararlar
henüz `openapi.yaml`, `REQUIREMENTS.md`, `ANALYSIS.md` ve use case'lere
işlenmemiştir; gereken değişiklikler "Etkilenen belgeler" bölümünde listelenir.

## 1. Alınan kararlar (14 Ekim 2026)

| ID | Konu | Karar |
|---|---|---|
| W2-D04a | Aday AI görünürlüğü | **Aday AI assessment sonucunu görmez.** Aday yalnız kendi başvuru durumunu görür; skor, gap, belirsizlik, anomali ve profil adaya açılmaz. |
| W2-D04b | R-01 PDF sayısal sınırları | **En fazla 5 MB, 10 sayfa, LLM'e giden en fazla ~30.000 karakter.** MIME `application/pdf` ve `%PDF-` imzası zorunlu. Değerler Hafta 3 PyMuPDF prototipinde sentetik PDF'lerle doğrulanır; veriye göre değiştirilirse bu kayda tarihli düzeltme eklenir. |
| W2-D04c | Embedding | **MVP'de kullanılır; ham resume metninden değil, çıkarılmış yapılandırılmış profilden üretilir.** Saklama Atlas Vector Search ile yapılır. Saklama süresi R-02 kapsamında belirlenene kadar embedding, başvuru silindiğinde birlikte silinir. |
| W2-D05 | AI audit alanları | **`service_name`** (değer: `ai-pipeline`) ile **ayrı sürüm alanları:** `model_version`, `prompt_version`, `schema_version`; embedding üretildiyse `embedding_model_version`. Ham içerik, prompt, ham sağlayıcı yanıtı ve sır audit'e yazılmaz; girdi/çıktı yalnız referansla tutulur. |

### Gerekçeler

- **Aday görünürlüğü:** İş kuralı 7 aday bildirimlerinde AI içsel gerekçesinin
  açılmasını yasaklar; ANALYSIS'teki `candidate-view` ve UC-02 zaten AI
  assessment'ı içermez. Gösterme kararı skor sızıntısı ve itiraz yönetimi
  yükü getirirdi.
- **PDF limitleri:** Tipik bir özgeçmişi karşılar, LLM maliyetini ve kötüye
  kullanım yüzeyini sınırlar.
- **Embedding:** PERSONEL_PLAN/PERT Hafta 6'da embedding eşleştirmeyi içerir.
  Yapılandırılmış profilden üretmek, ham metin ve tanımlayıcı veri taşıma
  yüzeyini küçültür.
- **Audit alanları:** Sürümlerin ayrı alan olması yeniden üretilebilirliği ve
  filtrelemeyi kolaylaştırır; G-01 ve G-10'u kapatır.

## 2. Henüz karara bağlanmayanlar

[AI_PDF_BOUNDARIES.md](AI_PDF_BOUNDARIES.md)'deki aşağıdaki öneriler hâlâ
**öneridir**, onaylanmış karar değildir:

- Sayfa sayısı sınırının uygulama biçimi ve 50/200 karakter eşikleri (2.2–2.3)
- Anomali kodları ve audit olay adları (4.1, 4.4)
- LLM'e giden veriden kişisel tanımlayıcıları maskeleme yöntemi (3)
- R-03: AI sağlayıcısı (OpenAI veya Gemini), sağlayıcı veri kullanımı ve maliyet
- G-06 (aşama bazlı durum ve retry), G-07 (assessment sürümleme), G-08
  (`BackgroundTasks` dayanıklılığı)
- Upload sonrası bayt doğrulaması ve çıkarımı tetikleme arayüzü (Efe ile)

## 3. Etkilenen belgeler (başka sahiplerin dosyaları)

Bu kararların tutarlı olması için aşağıdaki değişiklikler gerekir. Dosyalar
Kaan'ın değil; ilgili sahiple birlikte, ayrı PR ile yapılmalıdır.

| Belge | Gereken değişiklik | Sahip |
|---|---|---|
| `docs/REQUIREMENTS.md` (rol-izin tablosu) | Aday için "AI assessment: kendi başvurusu" izni kaldırılır; "Kaan kararı bekliyor" notları temizlenir. | Efe |
| `docs/ANALYSIS.md` (§4, §4.1) | `assessment` satırında aday erişimi yok; `candidate-view` AI içermez ibaresi kesinleşir. | Efe |
| `docs/requirements/USE_CASES.md` (UC-02, UC-03) | "visibility decision is open" ifadeleri kesin karara çevrilir. | Efe / Umut |
| `api/openapi.yaml` | `Assessment`: `service_name`, `model_version`, `prompt_version`, `schema_version`; `AuditRecord`: `service_name` ve sürüm alanları; aday rollerine assessment erişimi kapalı. | Efe |
| `docs/qa` / BDD senaryoları | Aday AI sonucunu göremez senaryosu; limit aşımı `422`. | Umut |
