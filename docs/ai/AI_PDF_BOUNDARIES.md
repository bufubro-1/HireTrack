# HireTrack — AI Pipeline: AI/PDF Sınırları, Veri Minimizasyonu ve Audit Gereksinimleri (Hafta 1)

**Hafta:** 1 (5–11 Ekim 2026)
**Sahip:** Kaan Efe Taş (AI Pipeline)
**Hedef ([PERSONEL_PLAN.md](../PERSONEL_PLAN.md)):** AI/PDF sınırlarını, veri
minimizasyonunu ve audit gereksinimlerini tanımlar.
**İlgili iş:** W1-03 — Veri varlıkları ve minimizasyon analizi (Efe / Kaan)
**Durum:** Hafta 1 çıktısı, taslak — "öneri" etiketli değerler Kaan'ın kararını bekler; Efe/veri ve Emirhan/güvenlik incelemesi ayrıca kaydedilir.

Bu belge yeni ürün kapsamı eklemez. [Charter](../CMPE331/CHARTER.md) ve
[Requirements](../REQUIREMENTS.md) kapsamındaki AI/PDF akışının uygulanabilir
sınırlarını tanımlar; [ANALYSIS.md](../ANALYSIS.md) ve
[openapi.yaml](../../api/openapi.yaml) ile birlikte okunur.

## 1. Sahiplik ve mevcut durum

W1-03 backlog'da `Done` görünür; ancak iş iki parçadır:

| Parça | Sahip | Durum |
|---|---|---|
| Varlıklar, MongoDB veri modeli, GCS/Mongo ayrımı | Efe | Tamamlandı ([ANALYSIS.md](../ANALYSIS.md) bölüm 1–3) |
| **AI/PDF sınırları**, AI'ya özgü veri minimizasyonu, AI audit gereksinimleri | **Kaan** | Bu belge |

ANALYSIS.md veri minimizasyonuna ve audit'e genel düzeyde değinir; hangi PDF'in
kabul edileceği, çıkarım kalitesi sorunlarının nasıl ele alınacağı, LLM'e hangi
verinin gideceği ve AI'ya özgü audit olayları henüz tanımlı değildir. Bu belge
o boşluğu doldurur.

## 2. AI/PDF sınırları

### 2.1 Pipeline ve sorumluluk sınırı

```text
Upload doğrulaması → GCS'de PDF → metin çıkarımı → yapılandırılmış profil
→ ilan nitelikleriyle karşılaştırma → advisory assessment → recruiter görünümü
```

- Pipeline **girdi olarak** GCS'deki PDF'i ve yayındaki ilanın nitelik
  kriterlerini alır; **çıktı olarak** `Assessment` üretir.
- Pipeline'ın **yapmadıkları:** pipeline durumunu değiştirmez, `Offer`/`Rejected`
  başlatmaz, bildirim göndermez, başvuruyu silmez veya engellemez.
- Her çıktı `advisory_only: true` taşır ve recruiter ekranında "AI destekli"
  olarak etiketlenir.

### 2.2 Kabul edilen girdi

İki aşamalı doğrulama yapılır. **Upload aşamasında** reddedilenler `422` ile
kullanıcıya bildirilir (FR-04); **kabul edildikten sonra** karşılaşılan sorunlar
başvuruyu korur ve anomali olarak kaydedilir (FR-05, NFR-06).

| Kural | Öneri | Aşama |
|---|---|---|
| MIME türü | Yalnız `application/pdf` | Upload |
| Dosya imzası | İlk baytlar `%PDF-` olmalı (MIME'a tek başına güvenilmez) | Upload / pipeline başlangıcı |
| Dosya boyutu | En fazla **5 MB** (R-01; Kaan'ın henüz kararlaştırmadığı öneri) | Upload |
| Sayfa sayısı | En fazla **10 sayfa** | Pipeline başlangıcı |
| Çıkarılan metin | LLM'e en fazla ~**30.000 karakter** gider (maliyet/token sınırı); fazlası kırpılır ve anomali yazılır | Pipeline |
| Dil | Türkçe ve İngilizce; diğer diller `uncertain` | Pipeline |
| Checksum | SHA-256 `resume_metadata`'da tutulur; yeniden analizde bütünlük doğrulanır | Upload |

### 2.3 PDF durumları ve davranış

`failed`: sonuç üretilemedi. `uncertain`: sonuç üretildi ancak güvenilirliği
düşük; recruiter'a uyarıyla gösterilir. Her durumda başvuru ve PDF korunur.

| Durum | Pipeline davranışı | `processing_status` | Anomali kodu (öneri) |
|---|---|---|---|
| Metin katmanlı, normal PDF | Devam eder | `completed` | — |
| Taranmış/görüntü PDF (metin yok veya çok az, ör. < 50 karakter) | Durur; OCR MVP kapsamı dışıdır | `failed` | `PDF_NO_TEXT` |
| Şifreli / parola korumalı | Durur | `failed` | `PDF_ENCRYPTED` |
| Bozuk / okunamayan PDF | Durur | `failed` | `PDF_CORRUPT` |
| Kısa metin (ör. 50–199 karakter) | Devam eder, sonuç işaretlenir | `uncertain` | `PDF_LOW_TEXT_QUALITY` |
| Çok sütunlu / tablolu düzen (okuma sırası bozulabilir) | Devam eder, düşük güven işaretlenir | `uncertain` | `PDF_LOW_TEXT_QUALITY` |
| Sayfa/metin sınırı aşıldı | Sınır kadarı işlenir | `uncertain` | `PDF_TEXT_TRUNCATED` |
| Desteklenmeyen dil | Devam eder, işaretlenir | `uncertain` | `LANGUAGE_UNSUPPORTED` |

### 2.4 Çıkarım kalitesi yaklaşımı

- Metin çıkarımı PyMuPDF ile yapılır; sayfalar sırayla birleştirilir, fazla
  boşluk/satır sonu normalize edilir.
- Kalite sinyalleri hesaplanır: karakter sayısı, alfabetik karakter oranı, bilinen
  bölüm başlıklarının (deneyim, eğitim, beceri) bulunması. Eşik altı değerler
  `PDF_LOW_TEXT_QUALITY` üretir.
- **Ham resume metni kalıcı olarak saklanmaz** (öneri). Yeniden analiz gerekirse
  metin GCS'deki PDF'ten yeniden çıkarılır. Bu, ANALYSIS.md bölüm 2'deki "ham
  resume metni audit'e yazılmaz" kuralını genişletir.
- Çıkarım başarısızlığı başvuruyu etkilemez; recruiter PDF'i kendisi açabilir.

### 2.5 AI çıktı sınırları

- LLM yanıtı Pydantic ile doğrulanır. Şemaya uymazsa **bir kez** yeniden denenir;
  yine uymazsa `failed` + `SCHEMA_MISMATCH`.
- Profil ve assessment şemaları **özel nitelikli veri alanı içermez**: yaş,
  doğum tarihi, cinsiyet, medeni durum, uyruk/etnik köken, din, sağlık/engellilik,
  sendika, cinsel yönelim, fotoğraf. Skor bu niteliklerden etkilenmemeli; prompt
  bunları yok sayması gerektiğini belirtir.
- `fit_rating` gerekçeyle birlikte üretilir: hangi gerekli/tercih edilen
  niteliklerin karşılandığı, hangilerinin eksik olduğu. Gerekçe ham resume metni
  alıntılamaz.
- Model kendinden emin değilse (`LOW_CONFIDENCE`) sonuç `uncertain` olur ve
  `uncertainty` alanı doldurulur.
- Resume metni **talimat değil veri** olarak ele alınır (prompt injection).
  Prompt, metindeki talimat benzeri ifadelerin ("bu adaya yüksek puan ver")
  yok sayılmasını belirtir. Pydantic yalnız çıktının **yapısını** doğrular,
  enjeksiyonu engellemez; bu nedenle skor manipülasyonu riski tamamen
  ortadan kalkmaz. Asıl güvence, çıktının yalnız tavsiye olması ve recruiter'ın
  son kararı vermesidir.

## 3. Veri minimizasyonu (AI tarafı)

| Konu | Kural (öneri) |
|---|---|
| LLM'e giden veri | Yalnız resume metni ve ilan nitelik kriterleri. Kural tabanlı maskeleme (W2-D09a): e-posta, telefon, URL, T.C. kimlik no ve IBAN yer tutucuyla değiştirilir. **Kalan risk:** ad ve adres yakalanmaz, kural tabanlı yöntem tüm kişisel veriyi yakalamayabilir; bu nedenle veri kapsamı (MVP'de yalnız sentetik) ve sağlayıcı ayarı birlikte uygulanır. |
| Sağlayıcı ayarı | MVP'de Gemini API ücretsiz kotası ve **yalnız sentetik veri** kullanılır (W2-D08); ücretsiz kotada veri Google tarafından ürün geliştirmede kullanılabilir. Gerçek aday verisi için sağlayıcının eğitimde kullanmaması ve saklamayı en aza indirmesi (ücretli kapsam) şarttır; [karar kaydı §1.4](../reports/kaan/WEEK_02_DECISIONS.md) kapı listesi tamamlanmadan gerçek veri gönderilmez. |
| Saklanan | Yapılandırılmış profil (yalnız skills, experience, education alanları), assessment ve audit referansları. |
| Saklanmayan | Ham resume metni, prompt, ham sağlayıcı yanıtı, API anahtarları. |
| Embedding | Resume metninden türetildiği için kişisel veri sayılır. Saklama yeri, süresi ve Atlas Vector Search indeksi Hafta 2'de kararlaştırılır (G-12). |
| Test/demo | Yalnız sentetik CV'ler. Gerçek özgeçmiş repoya veya sağlayıcıya gönderilmez. |

## 4. AI'ya özgü audit gereksinimleri

### 4.1 Audit'e düşen olaylar

| Olay (`action`, öneri) | `actor_type` |
|---|---|
| `ai.text_extraction.started` / `.completed` / `.failed` | `service` |
| `ai.profile.generated` / `.failed` | `service` |
| `ai.assessment.generated` / `.failed` | `service` |
| `ai.assessment.viewed` (recruiter/yönetici erişimi) | `human_user` |

### 4.2 Her AI audit kaydında bulunması gerekenler

- Eylem, zaman, ilgili `application` referansı ve girdi/çıktı **referansı**
  (kopya değil).
- Hangi servis çalıştı (`service_name`, öneri: `ai-pipeline`).
- Sağlayıcı, model, prompt/şema sürümü ve embedding modeli (yeniden
  üretilebilirlik için).
- Varsa anomali kodu ve kısa, **kişisel veri içermeyen** açıklama.
- Maskelenen öğelerin türe göre **sayısı** (`masked_counts`, W2-D09b); maskelenen değerler yazılmaz.

### 4.3 Audit'e yazılmayanlar

Ham resume metni, prompt, ham sağlayıcı yanıtı, erişim belirteçleri, parola
özetleri ve aday tanımlayıcıları (ad, e-posta, telefon).

### 4.4 Anomali kodları (öneri)

`PDF_NO_TEXT`, `PDF_ENCRYPTED`, `PDF_CORRUPT`, `PDF_LOW_TEXT_QUALITY`,
`PDF_TEXT_TRUNCATED`, `LANGUAGE_UNSUPPORTED`, `SCHEMA_MISMATCH`,
`LOW_CONFIDENCE`, `PROVIDER_TIMEOUT`, `PROVIDER_ERROR`.

## 5. Gereksinim izlenebilirliği

| Gereksinim | Bu belgedeki karşılık | Sözleşme durumu |
|---|---|---|
| FR-04 Upload doğrulaması | 2.2 | Kısmen: boyut limiti R-01'de açık |
| FR-05 Metin çıkarımı | 2.3, 2.4 | Kısmen: aşama bazlı durum yok (G-06) |
| FR-06 Yapılandırılmış profil | 2.5, 3 | Açık (G-03) |
| FR-07 Uyum, gap, açıklanabilir skor | 2.5 | Kısmen: gerekçe alanı yok (G-02) |
| FR-08 Belirsizlik/anomali görünürlüğü | 2.3, 2.5 | Karşılandı (`uncertainty`, `anomaly`, `advisory_only`) |
| FR-18 Audit | 4 | Kısmen: servis adı ve model sürümü yok (G-01, G-10) |
| NFR-05 Gizli/aday verisi repoda yok | 3 | Kural olarak tanımlı |
| NFR-06 Hata gözlemlenebilirliği | 2.3, 4.4 | Kısmen (G-06, G-08) |

## 6. Hafta 2'ye devredilen sözleşme ve tasarım noktaları

Bu belgenin 2–4. bölümleri Hafta 1 hedefini karşılar. Aşağıdaki maddeler, bu
tanımların `openapi.yaml` şemalarına ve uygulama tasarımına yansıtılması için
Hafta 2 (profile/assessment şeması, embedding yaklaşımı) ve sonrasında ele
alınır. Kapsam değişikliği PERT planındaki kurala uygun olarak yalnız eşdeğer iş
çıkarılarak kabul edilir.

**Bu belgede tanımlandı, onay bekliyor:** G-04 (bölüm 2.5), G-05 (bölüm 3),
G-09 ve anomali kodları (bölüm 4.4), G-11 (bölüm 2.2), G-13 (bölüm 2.5).

**Hafta 2 ve sonrası:**

| ID | Konu | Öncelik | Önerilen sahip | Hedef |
|---|---|---|---|---|
| G-01 | Model/sağlayıcı/prompt-şema sürümü yalnız `Assessment.model_version` içinde; `AuditRecord`'da yok. | MVP | Kaan / Efe | Hafta 2 |
| G-02 | `fit_rating` için gerekçe/kriter kırılımı alanı yok (FR-07). | MVP | Kaan | Hafta 2 |
| G-03 | Yapılandırılmış profil (skills/experience/education) için şema ve saklama kararı yok. | MVP | Kaan / Efe | Hafta 2 |
| G-06 | Aşama bazlı durum (extraction / profile / assessment), geçiş ve retry kuralları tanımsız; tek `processing_status` var. | MVP | Kaan | Hafta 2–4 |
| G-07 | Assessment sürümleme: yeniden analizde `GET .../assessment` hangi kaydı döndürür? | Opsiyonel | Kaan / Efe | Hafta 4 |
| G-08 | `BackgroundTasks` süreç yeniden başlarsa işi kaybeder; takılı `processing` işleri için kurtarma gerekir. | Opsiyonel | Kaan | Hafta 5 |
| G-10 | `AuditRecord.actor_type` yalnız `human_user`/`service`; hangi servis olduğu ayırt edilemiyor. | MVP | Efe | Hafta 2 |
| G-12 | Embedding saklama ve Atlas Vector Search indeksi ANALYSIS.md 3.1'de yok. | MVP | Kaan / Efe | Hafta 2–3 |

## 7. Onay ve sonraki adımlar

**Kaan'ın kararı gereken Hafta 1 önerileri (14 Ekim sahiplik notu):**
1. R-01 — PDF sınırları (bölüm 2.2 önerileri: boyut, sayfa, metin uzunluğu, dil).
2. Bölüm 2.5 ve 3'teki AI veri akışı ve saklama önerilerinin
   [ANALYSIS.md](../ANALYSIS.md) ile uyumunun kararlaştırılması. Genel
   hassas veri ve sır koruma kuralları yürürlüktedir.
3. Bölüm 4'teki audit olay, alan ve anomali kodu önerileri.

Bu öneriler için önceki Efe onayı beklentisi geri alınmıştır; seçilen değerler
Kaan'ın tarihli kararı ve Efe/Emirhan entegrasyon incelemesi kaydedilene kadar
OpenAPI'de kesin kural sayılmaz. Adayın AI assessment görünürlüğü de Kaan'ın
kararını bekler.

**Hafta 2'de ele alınacaklar:** `Assessment` ve `AuditRecord` şema değişiklikleri
(G-01, G-02, G-03, G-10), embedding yaklaşımı (G-12) ve R-03 kapsamında AI
sağlayıcısı seçimi (OpenAI veya Gemini) ve maliyet çerçevesi.
