# HireTrack — 2. hafta kapanış değerlendirmesi

**Dönem:** 12–18 Ekim 2026
**Değerlendirme tarihi:** 18 Ekim 2026
**Koordinasyon sahibi:** Efe Emin Uzundemir
**İncelenen baz:** `origin/main` `6cff3e2`, açık haftalık dallar, [personel planı](../../PERSONEL_PLAN.md), [syllabus](../../CMPE331/syllabus.md), [1. hafta kapanışı](WEEK_01_CLOSURE_REPORT.md)

Bu kayıt dosya ve commit varlığını kabul kanıtı saymaz. GitHub Project #2 ve özel PR durumlarına bu ortamdan erişilemedi; dış inceleme ve ders teslimi ayrıca doğrulanmalıdır.

## Genel durum

- Efe'nin risk, veri/indeks ve RBAC belge çıktıları [kendi kabul kaydında](../efe/WEEK_02_EFE.md) onaylıdır. Diğer sahiplerin çıktılarında ortak inceleme veya Project kabul bağlantısı eksiktir.
- 18 Ekim teslimli analiz raporu, domain ve E-R modelleri ile DFD'ler `origin/docs/requirements-analysis-models` (`2a745c8`) dalındadır; `main`de değildir. Dal raporunda insan incelemesi, PDF dönüşümü ve Learn gönderimi açık gösterilir. [Analiz raporu dalı](https://github.com/bufubro-1/HireTrack/blob/docs/requirements-analysis-models/docs/reports/REQUIREMENTS_ANALYSIS_REPORT.md) ders teslimi tamamlandı kanıtı değildir.
- [Backend](../../../backend/app/main.py) yalnız `/v1/health` ve `/v1` kökünü sunar. OpenAPI'deki auth, ilan, başvuru, assessment ve transition uçları henüz çalışan API değildir. Mevcut [frontend](../../../frontend/README.md) Vite/yönlendirme temeline sahiptir; canlı RBAC ve API entegrasyonu yoktur.
- CI ve OIDC staging iş akışları `main`dedir. Emirhan'ın dal kaydı private Cloud Run revision bildirir; Atlas bağlantılı sağlık ve Project kanıtı bu ortamda yeniden doğrulanamadı.
- Efe'nin isteğiyle önceki bir committe yer almış kök `.env` dosyası, `15de946` ile çalışma dalından kaldırılmıştır. Eski sürümde kullanıcı adı ve parola taşıyan bir Atlas URI'si Git geçmişinde kalır; geçerli olup olmadığı doğrulanmadı. Sır değeri bu rapora alınmadı. Efe/Emirhan mevcut kimliğin durumunu ve gerekiyorsa döndürme/devre dışı bırakma kanıtını özel kanalda kontrol eder.

## Kişi bazında kanıt ve kapanış

| Sahip | 2. hafta ve devir işi | Kanıt | Durum ve devreden iş |
|---|---|---|---|
| **Efe** | Risk, MongoDB tasarımı, izin matrisi, gereksinim baz onayı | [W2-E01–E04](../efe/WEEK_02_EFE.md), [analiz](../../ANALYSIS.md), [OpenAPI](../../../api/openapi.yaml) | **Kişisel belgeler kabul edilmiş.** Atlas uygulaması değil; W2-D01 kaynak kapsamı, W2-D02 aday erişimi, W2-D03 GCS incelemesi ve R-02 saklama kararı açık. |
| **Oğuzhan** | Geçiş, scorecard, bildirim; W1 kapsamı | [Workflow](../oguzhan/WEEK_02_WORKFLOW.md) `main`de; atama/bildirim/puan tercihleri `origin/oguzhan/week-two-closure-decisions` (`58b5d0d`) dalında | **Kısmen doğrulandı.** Geçiş tercihi kayıtlı; ortak ürün/API/QA kabulü, kaynak ilişkisi ve retry/outbox sözleşmesi açık. |
| **Barkın** | Üç persona akışı/envanteri ve ekran tasarımı | [W2 özeti](../barkin/WEEK_02_BARKIN.md), [UI Spec Lite](../../frontend/UI_SPEC_LITE.md), prototip `main`de | **Paket ve frontend sahibinin görsel kabulü var.** Ekip/Project kabulü ve canlı API entegrasyonu doğrulanmadı. |
| **Kaan** | Profil/assessment şeması, embedding ve AI/PDF kararları | [Kararlar](../kaan/WEEK_02_DECISIONS.md), [şema](../../ai/PROFILE_ASSESSMENT_SCHEMA.md) `main`de | **Kararlar belgeli.** Adapter/PyMuPDF uygulaması yok; eski [AI/PDF sınırları](../../ai/AI_PDF_BOUNDARIES.md) ve API ayrıntıları hizalanacak. Gerçek veri kapısı kapalı. |
| **Umut** | BDD taslakları, gözlem sahipleri, sentetik fixture'lar | [QA izlenebilirliği](../umut/WeekTwoTraceability.md), feature/fixture dosyaları `main`de | **Tasarım ve fixture var.** Kayıtlı BDD: 1 PASS, 1 FAIL, 40 PENDING. `QA-W2-001` eksik requisition endpointine bağlıdır. |
| **Emirhan** | Project/W1-02, GCP mimarisi, kalite/CI planı | [W2 kaydı](../emirhan/EMIRHAN_WEEK_02.md), mimari/CI/deploy `main`de; `origin/emirhan_feat` (`48dd477`) ek kapanış kaydı içerir | **Temel kurulum kayıtlı, canlı kabul kısmi.** Atlas URI, secret, authenticated health ve Project bağlantıları açık. |

## Dal ve sözleşme kontrolü

Yerel `main` temiz ağaçtan `origin/main` `6cff3e2` ucuna fast-forward edildi. `main`e alınmamış haftalık işler: analiz dalı 7 benzersiz commit; Oğuzhan karar dalı 3; Efe AI/API dalı 2 benzersiz commit ve güncel `main`den 37 commit geride; Emirhan kapanış dalı 1 benzersiz commit ve 13 commit geride. Barkın ve Umut katkıları `main` geçmişindedir. Başka sahiplerin dalları doğrudan değiştirilmez; açık işler PR incelemesi ve çakışma kontrolü ister.

Öncelikli sözleşme boşlukları: scorecard/assignment endpoint ve kriter şeması, upload sonrası GCS doğrulaması, manager–ilan ilişkisinin saklanması, bildirim sağlayıcısı/retry ve R-02 saklama süresi. Aday ID'si erişim kanıtı değildir; AI assessment adaya açılmaz ve AI `Offer`/`Rejected` başlatamaz. Kaynaklar: [Efe kararları](../efe/WEEK_02_EFE.md), [AI kararları](../kaan/WEEK_02_DECISIONS.md), [workflow](../oguzhan/WEEK_02_WORKFLOW.md).

## 18 Ekim doğrulaması ve açık kapılar

| Kontrol | Sonuç | Kanıt sınırı |
|---|---|---|
| `frontend: pnpm test` | **36 PASS / 6 dosya** | Prototip ve demo istemci; canlı backend değil. |
| `frontend: pnpm lint` ve `pnpm build` | **PASS** | TypeScript/Vite derlemesi; staging kabulü değil. |
| `backend: timeout 45s .venv/bin/python -m pytest -q tests/test_health.py tests/test_fixtures.py tests/test_schema_validation.py` | **TIMEOUT 124**, çıktı yok | Yerel Python 3.14.7; PASS sayılmaz. Python 3.12 CI sağlık sonucu [Emirhan'ın kayıtlı kanıtında](../emirhan/EMIRHAN_CI_QUALITY_PLAN.md) ayrıdır. |
| GitHub PR/Project okuması | **Doğrulanamadı** | `gh` yok; anonim API özel repo için 404 verdi. Bu, kayıtların yokluğunu kanıtlamaz. |

Analiz dalında raporun 31 SVG referansının 31'i dal ağacında bulundu. `git diff --check origin/main..origin/docs/requirements-analysis-models` ise dalın eklediği `docs/UI_Spec_Lite_Guide(2).md` içindeki satır sonu boşluklarını işaretledi. Bu dosya eğitmen rehberi olduğundan içerik değişikliği inceleme sahibine bırakılır; PR kontrolünün temiz olduğu iddia edilmez. Görsellerin varlığı görsel/PDF kabulünün yerine geçmez.

**Ders teslim kapısı:** Efe analiz dalındaki modelleri/görselleri insan incelemesine sunar; ilgili PR sonucu, PDF görsel kontrolü ve Learn gönderimi yetkili insan tarafından kaydedilir. 18 Ekim 23:59 analiz teslimi ve 20 Ekim peer değerlendirmesi [syllabusta](../../CMPE331/syllabus.md) kayıtlıdır. Gerçekleşmeyen adım tamamlanmış gösterilmez.

**Project takibi:** Emirhan, Project #2'ye kabul/test bağlantılarını ekler veya erişim blokajını kaydeder. Bu ortamdan Project güncellenmedi ve kimseye mesaj gönderilmedi. Devreden işler [3. hafta planında](../../WEEK_03_PLAN.md) izlenir.

## Sonraki sahip beyanı — 18 Ekim 2026

Efe Emin Uzundemir, bu değerlendirmeden sonra analiz raporunun insan incelemesini ve PDF/Learn teslimini **tamamladığını** çalışma konuşmasında bildirdi. Bu, teslimin sahibinden gelen kabul/sonuç kanıtıdır; Learn makbuzu veya özel PR inceleme ekranı bu ortamda bağımsız olarak görülmedi. Raporun domain, E-R ve DFD kaynakları ile 31 SVG referansı analiz dalında mevcuttur. Analiz dalının `main`e alınması ve GitHub Project bağlantısı ayrı takip edilir; yukarıdaki ilk değerlendirme tarihsel anlık görüntü olarak korunur.
