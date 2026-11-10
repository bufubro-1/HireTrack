# HireTrack — AI Pipeline: Aday Profili ve Assessment Şeması (Hafta 2)

**Hafta:** 2 (12–18 Ekim 2026)
**Sahip:** Kaan Efe Taş (AI Pipeline)
**Hedef ([PERSONEL_PLAN.md](../PERSONEL_PLAN.md)):** Profile/assessment şeması ve
embedding yaklaşımını belirler.
**Durum:** Taslak, 15 Ekim 2026. Kaan'ın [karar kaydındaki](../reports/kaan/WEEK_02_DECISIONS.md)
W2-D07 kararlarına dayanır; Efe'nin API/veri incelemesi ve OpenAPI'ye işlenmesi
bekliyor.

Bu belge, [AI/PDF sınırları](AI_PDF_BOUNDARIES.md) ve
[`api/openapi.yaml`](../../api/openapi.yaml) ile birlikte okunur. OpenAPI'de ilan
nitelikleri `QualificationSet` altında **serbest metin listeleri** (`required`,
`preferred`; her biri en çok 30 öğe, öğe başına en çok 200 karakter) olduğu için
assessment her niteliği tek tek değerlendirir.

## 1. Tasarım ilkeleri

- Çıktı yalnız **tavsiyedir** (`advisory_only: true`); karar veya geçiş üretmez.
- Profil **asgari** veri taşır. Ad, e-posta, telefon, adres, fotoğraf ve özel
  nitelikli veri profilde **bulunmaz** (bkz. AI/PDF sınırları 2.5).
- Delil, ham metin alıntısı değil, **profil öğesine referanstır**.
- `fit_rating`, LLM'in verdiği tek bir sayı değil, kriter sonuçlarından **kodla
  hesaplanan** açıklanabilir bir değerdir.

## 2. CandidateProfile

LLM yanıtından Pydantic ile doğrulanır; şemaya uymazsa `SCHEMA_MISMATCH` kuralı
(1 yeniden deneme) geçerlidir.

| Alan | Tür / sınır | Not |
|---|---|---|
| `skills` | `list[str]`, en çok 50 öğe, öğe ≤ 80 karakter | Beceri/teknoloji adları |
| `experience` | `list[Experience]`, en çok 20 öğe | Aşağıda |
| `education` | `list[Education]`, en çok 10 öğe | Aşağıda |
| `total_experience_years` | `number`, ≥ 0 | **Türetilir**; çakışan yıllar tek sayılır |

**Experience**

| Alan | Tür / sınır | Not |
|---|---|---|
| `title` | `str`, ≤ 120 | Pozisyon unvanı |
| `start_year` | `int`, 1970 … içinde bulunulan yıl | Yalnız yıl; ay/gün yok |
| `end_year` | `int` veya `null` | `null` = hâlâ devam ediyor |
| `skills_used` | `list[str]`, en çok 15, öğe ≤ 80 | |
| `summary` | `str`, ≤ 300 | Kişisel tanımlayıcı ve ham alıntı içermez |

**Education**

| Alan | Tür / sınır | Not |
|---|---|---|
| `degree_level` | enum: `high_school`, `associate`, `bachelor`, `master`, `doctorate`, `other` | |
| `field_of_study` | `str`, ≤ 120 | |

### 2.1 Bilinçli olarak profilde olmayanlar

Ad, e-posta, telefon, adres, doğum tarihi/yaşı, cinsiyet, medeni durum, uyruk,
fotoğraf, din, sağlık/engellilik, sendika, cinsel yönelim; ayrıca işveren
adı, kurum adı ve **mezuniyet yılı**. İşveren ve kurum adı eşleştirme için
gerekli olmadığından minimizasyon gereği tutulmaz; recruiter gerektiğinde
özel nesne deposundaki PDF'i yetkili erişimle açabilir. AWS depolama servisi
henüz seçilmedi; mevcut API'nin GCS upload sözleşmesi ayrı uyarlama bekler
([AWS-DOC-01](../architecture/AWS_TRANSITION.md)). Profil/assessment şeması ve
AI sağlayıcı kararı bu bulut geçişiyle değişmez.

### 2.2 Yıl bilgisi ve yaş çıkarımı riski

Karar (W2-D07a) deneyim için yıl aralıklarının saklanmasıdır. Yıl aralıkları
dolaylı olarak yaş çıkarımına izin verebilir. Bu nedenle:

- Yıl bilgisi **yalnız deneyim süresi ve güncellik** için kullanılır; skor
  yaşa veya kıdem yılına bağlı bir ceza/ödül içermez.
- Mezuniyet yılı ve eğitim tarihleri saklanmaz (bu, Kaan'ın kararının dar bir
  yorumudur; farklı isteniyorsa kayıt güncellenir).
- Prompt yaş/kuşak çıkarımı yapmamayı ve bunları dikkate almamayı belirtir.
- **Kalan risk:** Veri tabanında yıl aralıkları durduğu sürece dolaylı çıkarım
  teknik olarak mümkündür; erişim RBAC ve audit ile sınırlanır.

## 3. Assessment

`Assessment`, bir çalıştırmanın aşama özetinden ve kriter sonuçlarından oluşur.

| Alan | Tür / sınır | Not |
|---|---|---|
| `application_id` | `EntityId` | |
| `processing_status` | `pending \| processing \| completed \| failed \| uncertain` | [Karar kaydı §1.3](../reports/kaan/WEEK_02_DECISIONS.md) kuralıyla türetilir |
| `advisory_only` | `true` (sabit) | |
| `profile_summary` | `str`, ≤ 5000 | Kişisel tanımlayıcı içermez |
| `criteria` | `list[CriterionResult]`, en çok 60 | Aşağıda |
| `qualification_gaps` | `list[str]`, en çok 30 | `criteria` içinden **türetilir** (`not_met`, `partially_met`) |
| `fit_rating` | `number` 0–100 veya yok | §4'teki formülle hesaplanır; tüm kriterler `unknown` ise **yoktur** |
| `rating_basis` | `str`, ör. `score_v1` | Formül sürümü |
| `uncertainty` | `str`, ≤ 2000 | |
| `anomaly_code` | 12 kodluk enum veya yok | |
| `anomaly` | `str`, ≤ 2000 | Kişisel veri içermez |
| `stages` | `list[StageSummary]` | `stage`, `status`, `attempt`, `anomaly_code` |
| `service_name`, `model_version`, `prompt_version`, `schema_version` | `str` | W2-D05 |
| `created_at` | `date-time` | |

**CriterionResult**

| Alan | Tür / sınır | Not |
|---|---|---|
| `criterion` | `str`, ≤ 200 | İlandaki niteliğin aynısı |
| `type` | `required \| preferred` | |
| `result` | `met \| partially_met \| not_met \| unknown` | `unknown`: yeterli kanıt yok |
| `evidence_refs` | `list[str]`, en çok 5 | Desen: `^(skills\|experience\|education)\[\d+\]$`; ham alıntı değil |
| `note` | `str`, ≤ 300 | Kısa gerekçe; alıntı veya tanımlayıcı içermez |

## 4. fit_rating hesabı (`score_v1`)

LLM yalnız her kriter için `result` ve `evidence_refs` üretir; skoru **kod**
hesaplar.

1. Puan eşlemesi: `met = 1`, `partially_met = 0.5`, `not_met = 0`.
2. `unknown` kriterler skor hesabına **katılmaz**.
3. `required_score` = bilinen zorunlu kriterlerin ortalaması; `preferred_score`
   = bilinen tercih edilen kriterlerin ortalaması.
4. `fit_rating = round(100 × (0,7 × required_score + 0,3 × preferred_score))`.
   Bir türde bilinen kriter yoksa ağırlık diğer türe aktarılır; hiç bilinen
   kriter yoksa `fit_rating` üretilmez.
5. Skorun nasıl çıktığı `criteria` listesinden izlenebilir; bu, FR-07'nin
   "açıklanabilir skor" ölçütünü karşılar.

Ağırlıklar (0,7 / 0,3) ve eşlemeler Hafta 3 prototipinde sentetik CV'lerle
sınanır; değişirse `rating_basis` sürümü artar.

## 5. Belirsizlik kuralı

Zorunlu kriterlerin **en az %50'si `unknown`** ise sonuç `uncertain` olur,
`anomaly_code = LOW_CONFIDENCE` yazılır ve `uncertainty` alanı hangi kriterlerin
kanıtsız kaldığını belirtir. İlanda zorunlu kriter yoksa eşik tüm kriterlere
uygulanır. Skor yine üretilebilir ama recruiter'a uyarıyla gösterilir.

## 6. Embedding (W2-D04c)

- Embedding **CandidateProfile'dan** üretilir (ham resume metninden değil); girdi
  yalnız `skills`, `experience.title/skills_used/summary` ve `education`.
- İlan tarafı, `QualificationSet` metinlerinden ayrıca üretilir.
- Embedding'ler Atlas Vector Search'te saklanır; model sürümü
  `embedding_model_version` olarak kaydedilir. Başvuru silinince embedding de
  silinir (R-02 süresi belirlenene kadar).
- Embedding yalnız **eşleştirmeyi iyileştirir** (ör. bir kriterin profil
  öğeleriyle ön eşleşmesi); nihai `result` kriter bazlı değerlendirmeden gelir.
  `EMBEDDING_FAILED` assessment'ı bozmaz.

## 7. Efe'ye aktarılacaklar (OpenAPI / veri)

- `Assessment` şemasının §3'e göre güncellenmesi (`criteria`, `stages`,
  `rating_basis`, `anomaly_code`, sürüm alanları).
- CandidateProfile için ayrı koleksiyon (`candidate_profiles`, `processing_id`
  ile bağlı) veya `ai_assessments` içinde gömülü saklama kararı (Efe/veri).
- Atlas Vector Search indeksi ve `application_id` odaklı sorgu indeksleri.

## 8. Açık noktalar

- Profil için ayrı koleksiyon mu, gömülü mü (Efe).
- Ağırlıkların (0,7 / 0,3) ve %50 eşiğinin sentetik veriyle sınanması (Hafta 3).
- Dil tespiti yöntemi (`LANGUAGE_UNSUPPORTED`).
- Çok kısa/uzun ilan niteliklerinde kriter sayısı üst sınırı (60) yeterli mi?
