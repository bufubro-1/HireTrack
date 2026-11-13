# HireTrack — AI Pipeline: Hafta 2 Karar Kaydı

**Hafta:** 2 (12–18 Ekim 2026)
**Karar sahibi:** Kaan Efe Taş (AI Pipeline)
**Kaynak:** [AI/PDF sınırları](../../ai/AI_PDF_BOUNDARIES.md), [Efe'nin 2. hafta kaydı](../efe/WEEK_02_EFE.md)
(W2-D04, W2-D05), [personel planı](../../PERSONEL_PLAN.md)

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
| W2-D04d | Anomali kodları | **Onaylı 12 kod ve eşleme** (bölüm 1.1; 15 Ekim'de `PROCESSING_INTERRUPTED` eklendi). Kodlar makinece filtrelenebilir `anomaly_code` olarak tutulur; serbest metin `anomaly` açıklaması kişisel veri içermez. G-09'u kapatır. |
| W2-D04e | AI audit olayları | **Yalnız sonuç olayları yazılır** (`.started` olayı yazılmaz). Devam eden iş `ai_processing.status` ile izlenir. `ai.assessment.viewed` olayı **yazılır** (UC-03 erişim audit'i). Olay listesi bölüm 1.2. |
| W2-D06a | İşlem kaydı modeli (G-06) | **Her aşama denemesi ayrı `ai_processing` kaydıdır:** `application_id`, `run_id`, `stage`, `attempt`, `status`, sürüm alanları, `anomaly_code`, zaman. Terminal durumdaki kayıt değişmez; yeniden deneme yeni kayıt açar. |
| W2-D06b | Retry politikası | Geçici hatalarda (`PROVIDER_TIMEOUT`, `PROVIDER_ERROR`, `EMBEDDING_FAILED`) **en fazla 2 yeniden deneme** (toplam 3 deneme), üstel bekleme (ör. 2 sn, 8 sn). `SCHEMA_MISMATCH` için **1 yeniden deneme**. `PDF_*` kodları ve `LANGUAGE_UNSUPPORTED` deterministik olduğundan **yeniden denenmez**. |
| W2-D06c | Takılı işler (G-08) | Uygulama açılışında **10 dakikadan eski `processing` kayıtları taranır**, `failed` işaretlenir ve retry kurallarına göre yeni `attempt` açılır; anomali kodu `PROCESSING_INTERRUPTED`. Bu, `BackgroundTasks` süreç kayıplarını ek altyapı olmadan kapatır. |
| W2-D07a | Profilde tarih bilgisi | **Deneyim için yıl aralıkları (`start_year`, `end_year`) saklanır.** Mezuniyet yılı, işveren ve kurum adı saklanmaz (dar yorum; farklıysa güncellenir). Yıl bilgisi yaş çıkarımı için kullanılmaz; kalan risk [şema belgesi §2.2](../../ai/PROFILE_ASSESSMENT_SCHEMA.md)'de. |
| W2-D07b | `fit_rating` hesabı | **Kriter sonuçlarından kodla deterministik hesaplanır** (`score_v1`, zorunlu 0,7 / tercih 0,3; `unknown` hesaba katılmaz). LLM doğrudan skor vermez. |
| W2-D07c | Belirsizlik eşiği | **Zorunlu kriterlerin ≥ %50'si `unknown`** ise sonuç `uncertain` ve `LOW_CONFIDENCE`. |
| W2-D08a | R-03 AI sağlayıcısı | **MVP için Gemini API, ücretsiz kota (AI Studio anahtarı).** Model adı Hafta 3 prototipinde sentetik TR/EN CV'lerle seçilir ve kaydedilir. Sağlayıcı adapter arkasındadır; Vertex AI veya OpenAI'a geçiş yapılandırma ve adapter değişikliğidir. |
| W2-D08b | Veri kapsamı | **MVP yalnız sentetik veriyle çalışır; gerçek aday verisi sağlayıcıya gönderilmez.** Ücretsiz kotada girdi/çıktı Google ürün geliştirmede kullanılabilir ve insan inceleyiciler okuyabilir (bkz. gerekçe). Sağlayıcı yapılandırmasında `allows_real_data=false` bulunur; gerçek veriye geçiş için §1.4 kontrol listesi tamamlanır. |
| W2-D09a | Kişisel tanımlayıcı maskeleme | **MVP'de kural tabanlı maskeleme:** e-posta, telefon (+90/05xx biçimleri), URL, T.C. kimlik no (11 hane, algoritma doğrulamasıyla) ve IBAN, LLM'e gitmeden önce `[E-POSTA]`, `[TELEFON]` vb. yer tutucularla değiştirilir. Ad ve adres yakalanmaz; bu **kalan risk** olarak kayıtlıdır ve sentetik veri kapsamı ile sağlayıcı ayarı (W2-D08) bunu tamamlar. NER, gerçek veriye geçişte §1.4 madde 3 kapsamında değerlendirilir. Maskelenmiş metin de kalıcı saklanmaz. |
| W2-D09b | Maskeleme audit'i | **Maskelenen öğelerin yalnız türe göre sayısı** audit'e yazılır (ör. `masked_counts: {email: 1, phone: 2}`); değerler yazılmaz. |
| W2-D10a | 5 MB bayt yorumu (3. hafta) | **5 MB = 5.000.000 bayt** (ondalık), Efe'nin sözleşme somutlaştırması kabul edildi. 23.10.2026. |
| W2-D10b | Sayfa/karakter aşımı davranışı | **`422` yalnız dosya türü, imza veya 5.000.000 bayt aşımı için (upload/completion).** 10 sayfa veya ~30.000 karakter aşımında başvuru korunur, sınır kadarı işlenir, sonuç `uncertain` + `PDF_TEXT_TRUNCATED`. §3'teki "limit aşımı `422`" notu bu karara göre düzeltildi. 23.10.2026. |
| W2-D10c | `service_name` kapsamı | **`service_name` yalnız servis (`actor_type: service`) audit olaylarında zorunludur;** insan `ai.assessment.viewed` olayında actor kimliği yeterlidir. 23.10.2026. |
| W2-D05 | AI audit alanları | **`service_name`** (değer: `ai-pipeline`) ile **ayrı sürüm alanları:** `model_version`, `prompt_version`, `schema_version`; embedding üretildiyse `embedding_model_version`. Ham içerik, prompt, ham sağlayıcı yanıtı ve sır audit'e yazılmaz; girdi/çıktı yalnız referansla tutulur. |

### 1.1 Anomali kodları (W2-D04d)

Aşamalar (`stage`): `text_extraction`, `profile_extraction`, `assessment`,
`embedding`. `failed`: sonuç üretilemedi; `uncertain`: sonuç üretildi ama
güvenilirliği düşük. Her durumda başvuru ve PDF korunur.

| Kod | Aşama | Durum | Koşul |
|---|---|---|---|
| `PDF_NO_TEXT` | text_extraction | `failed` | Metin < 50 karakter (taranmış görüntü); OCR MVP dışı |
| `PDF_ENCRYPTED` | text_extraction | `failed` | Parola korumalı PDF |
| `PDF_CORRUPT` | text_extraction | `failed` | PDF açılamıyor |
| `PDF_LOW_TEXT_QUALITY` | text_extraction | `uncertain` | 50–199 karakter veya bozuk düzen |
| `PDF_TEXT_TRUNCATED` | text_extraction | `uncertain` | 10 sayfa / ~30.000 karakter sınırı aşıldı |
| `LANGUAGE_UNSUPPORTED` | profile_extraction | `uncertain` | Türkçe/İngilizce dışı |
| `SCHEMA_MISMATCH` | profile_extraction, assessment | `failed` | Bir yeniden denemeden sonra da Pydantic şemasına uymadı |
| `LOW_CONFIDENCE` | assessment | `uncertain` | Model düşük güven bildirdi veya zorunlu kriterlerin ≥ %50'si `unknown` (W2-D07c) |
| `PROVIDER_TIMEOUT` | herhangi | `failed` | Sağlayıcı zaman aşımı |
| `PROVIDER_ERROR` | herhangi | `failed` | Sağlayıcı hatası |
| `EMBEDDING_FAILED` | embedding | `failed` | Embedding üretilemedi; assessment yine üretilir, başvuru ve temel sonuç korunur |
| `PROCESSING_INTERRUPTED` | herhangi | `failed` | Süreç yeniden başlayınca 10 dakikadan uzun `processing`'de kalmış kayıt bulundu (W2-D06c); retry kurallarına göre yeni deneme açılır |

### 1.2 Audit olayları (W2-D04e)

| Olay (`action`) | `actor_type` |
|---|---|
| `ai.text_extraction.completed` / `ai.text_extraction.failed` | `service` |
| `ai.profile.generated` / `ai.profile.failed` | `service` |
| `ai.assessment.generated` / `ai.assessment.failed` | `service` |
| `ai.embedding.generated` / `ai.embedding.failed` | `service` |
| `ai.assessment.viewed` (recruiter, ilgili hiring manager, atanmış interviewer veya auditli yönetici okuması) | `human_user` |

Her kayıt `service_name` ve ilgili sürüm alanlarını (W2-D05), varsa
`anomaly_code` ve kişisel veri içermeyen kısa açıklamayı taşır.

### 1.3 İşlem durumu modeli (W2-D06)

Kayıt başına durum: `pending → processing → completed | uncertain | failed`.
Geri dönüş yoktur. Yeniden deneme aynı `run_id` ve `stage` için `attempt + 1`
olan yeni bir kayıttır.

API'deki toplu `processing_status`, bir çalıştırmanın **her aşamasının son
denemesinden** türetilir:

1. Herhangi bir ana aşama (`text_extraction`, `profile_extraction`,
   `assessment`) `failed` ise → `failed`.
2. Aksi halde biri `pending`/`processing` ise → `processing`; hiç aşama
   başlamadıysa → `pending`.
3. Aksi halde biri `uncertain` ise → `uncertain`.
4. Aksi halde → `completed`.

`embedding` aşaması başarısız olsa bile toplu durum değişmez
(`EMBEDDING_FAILED`, W2-D04d).

### 1.4 Gerçek veriye geçiş kontrol listesi (W2-D08b)

Gerçek aday verisi sağlayıcıya gönderilmeden önce aşağıdakilerin tamamı
kanıtlanmalıdır. Bu liste kapı olarak kullanılır; MVP doğrulaması yalnız
sentetik veriyle yapılmıştır ve gerçek veri kalitesi hakkında iddia taşımaz.

| # | Koşul | Sahip (öneri) |
|---|---|---|
| 1 | Sağlayıcı, eğitimde kullanmama ve insan incelemesi olmama garantisi veren **ücretli kapsama** (faturalandırma açık Gemini/Vertex AI veya OpenAI) geçirilmiş; `allows_real_data=true` ayarlanmış. | Kaan / Emirhan |
| 2 | Üretimde `allows_real_data=false` sağlayıcıyla başlatma **reddedilir** (güvenli kapanma); bu davranış otomatik testle kanıtlanmış. | Kaan / Umut |
| 3 | Maskeleme yöntemi gerçek CV'ler için yeterli bulunmuş (gerekirse NER); kalan risk kaydedilmiş. | Kaan |
| 4 | Eşikler (50/200 karakter, 30.000 karakter, 10 sayfa, %70/%30 ağırlık, %50 belirsizlik) gerçek benzeri veriyle yeniden sınanmış. | Kaan / Umut |
| 5 | R-02 saklama ve silme süreleri belirlenmiş; PDF, profil, embedding ve audit referanslarının silinmesi uygulanmış ve test edilmiş. | Efe / Emirhan |
| 6 | GCS erişimi, imzalı URL ömrü, TLS ve loglarda kişisel veri bulunmaması güvenlik incelemesinden geçmiş. | Emirhan |
| 7 | Skorun korunan niteliklerle ilişkisi gerçek dağılımda gözden geçirilmiş. | Kaan |
| 8 | KVKK aydınlatma/açık rıza, sağlayıcıyla veri işleme sözleşmesi ve yurt dışı aktarım için hukuki görüş alınmış. | Ekip / sorumlu kişi |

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
- **Sağlayıcı ve veri kapsamı:** Ücretsiz kota ek maliyet getirmez; MVP yalnız
  sentetik veri kullandığı için ücretsiz kotanın veri kullanımı kabul edilebilir
  ([Gemini API şartları](https://ai.google.dev/gemini-api/terms_preview)). Hız
  limitleri (özellikle embedding) Hafta 3'te AI Studio'dan doğrulanmalı;
  `429` yanıtı W2-D06b retry kuralına girer. Testler ve CI mock sağlayıcı
  kullanır.
- **İşlem kaydı ve retry:** Aşama denemesi başına kayıt mevcut ER modeliyle
  (`Application → AI_PROCESSING`, `stage`, `status`) uyumludur, değişmezliği
  korur ve audit referansını basitleştirir. Retry yalnız geçici hatalarda
  yapılır; deterministik PDF sorunları tekrar denemekle düzelmez.
- **Takılı işler:** `BackgroundTasks` süreç yeniden başlarsa işi kaybeder;
  açılış taraması ek kuyruk altyapısı gerektirmeden bunu telafi eder.
- **Audit alanları:** Sürümlerin ayrı alan olması yeniden üretilebilirliği ve
  filtrelemeyi kolaylaştırır; G-01 ve G-10'u kapatır.

## 2. Henüz karara bağlanmayanlar

[AI_PDF_BOUNDARIES.md](../../ai/AI_PDF_BOUNDARIES.md)'deki aşağıdaki öneriler hâlâ
**öneridir**, onaylanmış karar değildir:

- Sayfa sayısı sınırının uygulama biçimi (2.2). 50/200 karakter eşikleri
  W2-D04d ile kullanılıyor; Hafta 3 prototipinde sentetik PDF'lerle sınanır.
- Gemini model adı ve embedding modeli (Hafta 3 prototipinde seçilir)
- G-07 (assessment sürümleme: yeniden analizde hangi kaydın döneceği)
- Upload sonrası bayt doğrulaması ve çıkarımı tetikleme arayüzü (Efe ile)

## 3. Etkilenen belgeler (başka sahiplerin dosyaları)

Bu kararların tutarlı olması için aşağıdaki değişiklikler gerekir. Dosyalar
Kaan'ın değil; ilgili sahiple birlikte, ayrı PR ile yapılmalıdır.

| Belge | Gereken değişiklik | Sahip |
|---|---|---|
| `docs/REQUIREMENTS.md` (rol-izin tablosu) | Aday için "AI assessment: kendi başvurusu" izni kaldırılır; "Kaan kararı bekliyor" notları temizlenir. | Efe |
| `docs/ANALYSIS.md` (§4, §4.1) | `assessment` satırında aday erişimi yok; `candidate-view` AI içermez ibaresi kesinleşir. | Efe |
| `docs/requirements/USE_CASES.md` (UC-02, UC-03) | "visibility decision is open" ifadeleri kesin karara çevrilir. | Efe / Umut |
| `api/openapi.yaml` | `Assessment`: aşama özeti için `stages` dizisi (`stage`, `status`, `attempt`, `anomaly_code`) ve toplu `processing_status` kuralı (§1.3); ayrıca `service_name`, `model_version`, `prompt_version`, `schema_version`, `anomaly_code` (12 kodluk enum); `AuditRecord`: `service_name`, sürüm alanları, `anomaly_code` ve `masked_counts`; aday rollerine assessment erişimi kapalı. | Efe |
| `docs/reports/efe/WEEK_02_EFE.md` (R-03 satırı) | Durum "Açık" yerine "Karar verildi: Gemini API ücretsiz kota, yalnız sentetik veri (W2-D08); gerçek veri için kapı listesi açık" olarak güncellenir. | Efe |
| `docs/qa` / BDD senaryoları | Aday AI sonucunu göremez senaryosu; 5.000.000 bayt üzeri veya PDF olmayan dosya `422`; 10 sayfa / ~30.000 karakter aşımı `422` değil, `uncertain` + `PDF_TEXT_TRUNCATED` (W2-D10b). | Umut |

## 4. Week 6 additions (11 November 2026)

Written in English under the project language policy; the sections above are
preserved as historical records. Source: the AI sections of the software design
report on `docs/sdd-01-ta-review` (`4dd4c59`), reviewed by Kaan.

Dated note (12 November 2026): the section 2 entries "Gemini model name and
embedding model" and "G-07 (assessment versioning)" are kept above exactly as
written in week 2. They are superseded by W6-D01 and W6-D02 below, decided
on 11 November. Where the two sections differ, this section is current.

| ID | Topic | Decision |
|---|---|---|
| W6-D01 | Gemini model IDs in the software design report | **Accepted as target IDs only, conditional on verification.** `gemini-3.6-flash` and `gemini-embedding-001` are not final model choices until (a) free-quota eligibility for the project account, (b) the current embedding model ID (the Gemini pricing page read on 15 Oct 2026 listed `gemini-embedding-2`, not `-001`) and (c) Turkish/English adequacy on synthetic resumes are verified with a real adapter. W2-D08 (free quota, synthetic data only, `allows_real_data=false`) is unchanged. |
| W6-D02 | Reanalysis versioning (G-07) | **Accepted.** Every reanalysis creates a new `run_id` and a new assessment version; earlier results are preserved. The default display is the last successful assessment with its date and version, plus the separate status of any newer failed or pending run. An old result is never shown as new and no rating is fabricated when evidence is absent. Compatible with `run_assessment_pipeline`, which takes a caller-supplied `run_id`. |

Open items raised by the same review (not decisions):

- The design report says the existing bounded stage-retry rules are preserved.
  That holds for `processing.py`/`runner.py`, not yet for `resume_processing.py`
  (no 2 s / 8 s backoff; one `max_attempts` counter). Reconciliation proposal due
  13 November (see PR #55 response).
- After PR #66 merges, the report's AI module list and section 4.2 should mention
  `run_assessment_pipeline`.
