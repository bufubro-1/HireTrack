# HireTrack — 4. hafta backlog'u

**Dönem / sahip:** 26 Ekim–1 Kasım 2026; Efe Emin Uzundemir (PM)<br/>
**Baz:** [4. hafta ekip planı](../weekly_plan/WEEK_04_PLAN.md), [3. hafta kapanışı](../closure/WEEK_03_CLOSURE_2026-10-25.md), [personel planı](../../PERSONEL_PLAN.md), [karar kuyruğu](../../decisions.md).<br/>
**Durum:** [PR #32](https://github.com/bufubro-1/HireTrack/pull/32) ile `main` merge commit `9aa5c14` içinde; 4. hafta işlerinin kabulü bekliyor. Issue'lar açıldı; Project #2 alanlarına bu ortamdan erişilip güncelleme yapılmadı.

## 1. Haftanın görev listesi

| Görev ID / başlık | Gereksinim / UC | PERT | Sorumlu | Katkı / inceleme | Öncelik | Tahmini efor | Hedef | Bağımlılık / karar | Durum | Issue / Project |
|---|---|---|---|---|---|---:|---|---|---|---|
| W4-01 Auth/RBAC ve ilan API | FR-01–03, NFR-03 / UC-01 | D | Efe | Oğuzhan, Umut, Emirhan | P0 | 18 sa | 1 Kasım | W2-D01/R08; W4-05 | Backlog | [#31](https://github.com/bufubro-1/HireTrack/issues/31); Project erişimi bekliyor |
| W4-02 Workflow–auth/ilan uyumu | FR-09–16/18 / UC-04/05/08 | D/F | Oğuzhan | Efe, Umut, Barkın, Emirhan | P0 | 15 sa | 29 Ekim | W2-D01/R08, W2-O02, R-04 | Backlog | [#29](https://github.com/bufubro-1/HireTrack/issues/29); Project erişimi bekliyor |
| W4-03 Giriş/rol/ilan UI | FR-01–03 / UC-01 | D | Barkın | Efe, Umut | P1 | 17 sa | 1 Kasım | W4-01 API | Backlog | [#30](https://github.com/bufubro-1/HireTrack/issues/30); Project erişimi bekliyor |
| W4-04 AI iş kaydı/hata | FR-05–08/18, NFR-06 | E hazırlığı | Kaan | Efe, Emirhan, Umut | P1 | 15 sa | 1 Kasım | PR #23 prototipi `main`de; W3-K01 audit riski | Backlog | [#27](https://github.com/bufubro-1/HireTrack/issues/27); Project erişimi bekliyor |
| W4-05 Auth/RBAC/ilan testleri | FR-01–03, NFR-03 / UC-01 | D | Umut | Efe, Oğuzhan | P1 | 17 sa | 1 Kasım | W4-01; QA-W2-001 | Backlog | [#28](https://github.com/bufubro-1/HireTrack/issues/28); Project erişimi bekliyor |
| W4-06 Staging ve Project kanıtı | DEP-01, W1-02 | D | Emirhan | Efe, Barkın, Umut | P0 | 17 sa | 1 Kasım | Atlas secret/ağ; W4-01/03 | Backlog | [#26](https://github.com/bufubro-1/HireTrack/issues/26); Project erişimi bekliyor |

Eforlar tahmindir; test, review ve koordinasyon dahildir. Yeni işler `Backlog` ile açıldı. Önkoşullar ve kararlar kanıtlandığında `Ready`, çalışma başlayınca `In Progress`, review/main beklerken `In Review`, engelde `Blocked`, tüm kabul kanıtı tamamlandığında `Done` kullanılır. Merge veya fixture PASS tek başına `Done` değildir.

## 2. Görev kartları

### W4-01 — Auth/RBAC ve ilan API

**Çıktı:** JWT doğrulama, parola hashleme, rol ve ilan/başvuru kaynak denetimi, kullanıcı ve ilan oluşturma/yayınlama API'leri; ilgili OpenAPI hizalaması. **Sahip:** Efe; Oğuzhan/Umut/Emirhan incelemesi. **Başlama koşulu:** W2-D01/R08 manager kapsamı ürün/API kararı; secret değeri depoya girmez.

**Kabul:** Eksik/geçersiz token `401`, yetkisiz rol/kapsam `403` (onaylı gizleme politikası varsa `404`), bozuk girdi `422`; yetkili ilan oluşturma/yayınlama çalışır ve audit kuralına uyar. Human-only `Offer`/`Rejected` sınırı korunur. İncelenmiş PR, OpenAPI ve sentetik API testleri gerekir.

| Kontrol | Ortam | Beklenen sonuç | Gerçek sonuç / sınır |
|---|---|---|---|
| Python 3.12 `pytest tests/requirements/test_nfr03_authentication.py tests/requirements/test_uc01_requisitions.py tests/requirements/test_nfr02_input_validation.py -q` | Çalışan W4-01 API, sentetik kimlikler | 401/201/422 ve yetki retleri PASS | Plan; 25 Ekim bazında bu uçlar `404`, PASS değildir |
| `pytest tests/test_health.py tests/test_schema_validation.py tests/test_fixtures.py -q` ve PR CI | Aynı head | Regresyon yok | Plan; 25 Ekim baz 63 PASS |

**PR/main/Project:** PR ve review bağlantısı bekliyor; main teslimi bekliyor; [issue #31](https://github.com/bufubro-1/HireTrack/issues/31), Project erişimi Emirhan ile takipte. **Kabul:** bekliyor.

### W4-02 — Workflow–auth/ilan sözleşmesi

**Çıktı:** Altı insan geçişi, 19 ret çifti ve manager–ilan kaynak kapsamı auth API ile hizalanır; interviewer atama/scorecard ve R-04 bildirim seçenekleri ortak karara sunulur. **Sahip:** Oğuzhan; Efe/QA/Barkın/Emirhan etkilenen alanı inceler. **Başlama koşulu:** W2-D01/R08 için ortak ürün/API kararı.

**Kabul:** Yetkili insan ve ilgisiz manager/AI ret örnekleri sözleşme ve sentetik kabulde açık; bildirim içeriğinde AI skor veya iç neden yok. Karar kuyruğunda öneri/onay ayrımı, tarih ve ilgili sahip kanıtı bulunur. Çalışan transition endpointi bu belge görevinin sonucu gibi gösterilmez.

| Kontrol | Ortam | Beklenen sonuç | Gerçek sonuç / sınır |
|---|---|---|---|
| 25 çift / 8 aktör fixture ve gereksinim–UC–OpenAPI karşılaştırması | Python 3.12, sentetik veri | Matris ve yetki sınırı uyumlu | Plan; fixture API RBAC kanıtı değildir |
| Efe/QA ve ilgili karar sahiplerinin PR incelemesi | Güncel head | Tarihli karar ve açık review yok | Bekliyor |

**PR/main/Project:** PR ve review bekliyor; main teslimi bekliyor; [issue #29](https://github.com/bufubro-1/HireTrack/issues/29), Project erişimi takipte. **Kabul:** bekliyor.

### W4-03 — Giriş, rol ekranları ve ilan yayınlama

**Çıktı:** Var olan React/Vite temelinde giriş, oturum bitişi, rol bazlı gezinme ve ilan oluşturma/yayınlama arayüzü. **Sahip:** Barkın; Efe API, Umut test incelemesi. **Başlama koşulu:** W4-01'in incelenmiş auth/ilan yanıt sözleşmesi.

**Kabul:** Yükleme, boş, hata, yetki reddi ve yayın durumları görünür; aday AI sonucunu görmez. UI rol gizleme sunucu RBAC kanıtı sayılmaz. Canlı API bağlantısı aynı commit ve gerçek endpoint ile doğrulanır.

| Kontrol | Ortam | Beklenen sonuç | Gerçek sonuç / sınır |
|---|---|---|---|
| `pnpm test`, `pnpm lint`, `pnpm build` | Node 22/pnpm CI ile aynı | Persona regresyonu ve yeni auth/ilan senaryoları PASS | Plan; 25 Ekim bazında 44 test/lint/build PASS |
| Rol/oturum/403 ve ilan yayın akışı | Sentetik API, sonra staging | UI ve API durumları hizalı | Bekliyor; mock canlı kanıt değildir |

**PR/main/Project:** PR ve review bekliyor; main teslimi bekliyor; [issue #30](https://github.com/bufubro-1/HireTrack/issues/30), Project erişimi takipte. **Kabul:** bekliyor.

### W4-04 — AI iş kaydı ve hata durumları

**Çıktı:** PDF/AI aşama, durum, deneme, anomali ve güvenli referans kayıtları; sağlayıcı hata/timeout ve yeniden deneme örnekleri. **Sahip:** Kaan; Efe API, Emirhan güvenlik, Umut test incelemesi. **Başlama koşulu:** [PR #23](https://github.com/bufubro-1/HireTrack/pull/23) `751b456` ile entegrasyona alındı ve AI CI geçti; audit serbest metin riski W3-K01 açık olduğundan güvenli alan sınırı bu işin kabul koşuludur. İnsan review'u yalnız PR #23 için PM kararıyla atlandı; W4-04'ün kendi incelemesi açık.

**Kabul:** Ham CV/prompt/sağlayıcı yanıtı ve sır audit/loga girmez; anomali ve belirsizlik kullanıcıya görünür. Sentetik hata/yeniden deneme aynı işi çoğaltmaz; gerçek aday verisi ücretsiz sağlayıcıya gönderilmez. OpenAPI ve testler hizalıdır.

| Kontrol | Ortam | Beklenen sonuç | Gerçek sonuç / sınır |
|---|---|---|---|
| Python 3.12 `pytest tests/ai -q` ve ilgili yeni iş durumu testleri | Sentetik PDF/mock sağlayıcı | Güvenli audit ve hata senaryoları PASS | Plan; PR #23'ün 67 toplam testi prototip düzeyindedir |
| CI AI adımı ve Docker bağımlılığı | Güncel PR/head | Aynı committe test/build sonucu | Bekliyor |

**PR/main/Project:** [PR #23](https://github.com/bufubro-1/HireTrack/pull/23) prototipi [PR #32](https://github.com/bufubro-1/HireTrack/pull/32) ile `main` merge `9aa5c14` içine alındı; W4-04 düzeltmesi için yeni PR, kendi insan incelemesi ve `main` teslimi bekliyor; [issue #27](https://github.com/bufubro-1/HireTrack/issues/27), Project erişimi takipte. **Kabul:** bekliyor.

### W4-05 — Auth/RBAC ve ilan kabul testleri

**Çıktı:** W4-01 için başarı ve 401/403/422 API testleri; QA-W2-001 requisition kontrolü; pytest/Behave gerçek sonuç raporu. **Sahip:** Umut; Efe ve Oğuzhan sözleşme incelemesi. **Başlama koşulu:** W4-01 çalışan uçlar ve W2-D01/R08 kaynak kararı.

**Kabul:** Yetkisiz aktör veya yanlış kaynak yan etkisiz reddedilir; ilan akışı için gerçek başarı/retler ölçülür. Bilinen başarısız senaryolar yeni regresyondan ayrılır; eksik step/PENDING saklanmaz.

| Kontrol | Ortam | Beklenen sonuç | Gerçek sonuç / sınır |
|---|---|---|---|
| `pytest tests/ -q`; `behave tests/bdd/features --format progress` | Python 3.12, API/BDD step'leri | İlgili auth/ilan kabulü PASS; kalanlar sayılır | Plan; 25 Ekim bazında pytest 63 PASS/12 FAIL, Behave 1 PASS/1 FAIL/40 ERROR |
| QA-W2-001 | Gerçek requisition endpoint | Token yokken 401 | Bekliyor; baz yanıtı 404 |

**PR/main/Project:** PR ve review bekliyor; main teslimi bekliyor; [issue #28](https://github.com/bufubro-1/HireTrack/issues/28), Project erişimi takipte. **Kabul:** bekliyor.

### W4-06 — Staging ve Project kanıtı

**Çıktı:** SHA etiketli Cloud Run API/Firebase Hosting staging, Secret Manager/Atlas bağlantısı ve Project #2 kanıtları. **Sahip:** Emirhan; Efe backend/secret, Barkın frontend, Umut QA incelemesi. **Başlama koşulu:** DEP-01 için yeni kimlik ve ağ/secret aktarımı yetkili ortamda doğrulanır; W4-01/03 dağıtılabilir çıktı gerekir.

**Kabul:** Sınırlı IAM ile deploy ve aynı commit kaynakları; bağlantılı `/v1/health` `ok/connected`, frontend rota/API yanıtı, deploy run URL'si ve erişim kanıtı. Sır veya tam URI rapora/issue'ya girmez. Project güncellenemiyorsa erişim engeli ve aktarılacak öğeler kaydedilir.

| Kontrol | Ortam | Beklenen sonuç | Gerçek sonuç / sınır |
|---|---|---|---|
| CI/deploy run, yetkili staging health, Firebase rota | GCP/Atlas/Firebase, sentetik veri | SHA ile eşleşen başarılı deploy ve `ok/connected` | Plan; 25 Ekim canlı bağlı health kanıtı yok |
| Project #2 öğeleri #26–#31 ve devreden işler | Emirhan yönetim erişimi | Görev ve kanıt bağlantıları güncel | Bu ortamda Project yönetim aracı yok; güncellendi iddia edilmez |

**PR/main/Project:** PR/review ve main teslimi bekliyor; [issue #26](https://github.com/bufubro-1/HireTrack/issues/26), Project aktarımı Emirhan'da. **Kabul:** bekliyor.

## 3. Devreden ve ertelenen işler

| Özgün görev / kaynak | Geldiği hafta | Devir nedeni | Sorumlu | Kalan çıktı / hedef |
|---|---|---|---|---|
| [PR #23](https://github.com/bufubro-1/HireTrack/pull/23), Kaan prototipi | 3 | Entegrasyon `751b456`, `main` teslimi PR #32/`9aa5c14` ile oldu; audit güvenliği açık | Kaan | W4-04'te güvenli alan sınırı; 27 Ekim inceleme |
| W2-D01/R08, W2-O02, R-04 | 2–3 | Ortak ürün/API/QA kararı yok | Efe ve ilgili karar sahipleri | W4-01/02; 27 Ekim karar kaydı |
| QA-W2-001 | 2–3 | Requisition endpointi `404` | Umut | W4-05 gerçek 401 testi; 1 Kasım |
| DEP-01, R-02, W2-D02/D03 | 2–3 | Atlas/secret, saklama ve upload güvenliği açık | Efe/Emirhan | W4-06 bağlantı; ilgili karar kuyruğu, 29 Ekim |
| W1-02 Project kanıt bağlantısı | 1–3 | Proje erişimi ve öğe eşleştirme doğrulanmadı | Emirhan | #26–#31 ve eski işler; 1 Kasım |

PR #21 kapalı ve birleşmemiştir; ürün tercihleri ortak onay gibi uygulanmaz. Canlı başvuru/upload, Gemini/embedding, gerçek scorecard ve bildirim sağlayıcı entegrasyonu personel planındaki sonraki haftalar veya açık kararlar kapsamındadır; 4. hafta başarısı olarak önceden sayılmaz.

## 4. Blokaj ve ortak kararlar

| ID | Soru / öneri | Etkilenen görev | Çözüm ve gerekli onay | Hedef / durum |
|---|---|---|---|---|
| W2-D01/R08 | İlgili manager ve kaynak yetkisi | W4-01/02/05 | Efe + Oğuzhan; Umut test | 27 Ekim, açık |
| W2-O02 | Atama, puan ve düzeltme yaşam döngüsü | W4-02/03 | Efe + Oğuzhan; Barkın/Umut | 27 Ekim, açık |
| R-04 | Bildirim retry/outbox ve güvenli içerik | W4-02 | Oğuzhan + Emirhan; Efe/Umut | 29 Ekim, açık |
| W2-D04/D05, PR #23 | PDF/API ve audit serbest metin güvenliği | W4-04 | Kaan karar; Efe/Emirhan/Umut inceleme | 27 Ekim, açık |
| W2-D02/D03, R-02, DEP-01 | Upload secret, saklama ve Atlas/staging | W4-01/06 | Efe + Emirhan; Kaan/Umut etki inceleme | 29 Ekim, açık |

Ana kayıt [ortak karar kuyruğudur](../../decisions.md). Öneriler onay değildir; onay kanıtı gelmeden API veya güvenlik kuralı kesinleştirilmez.

## 5. Kişi bazlı kapasite

| Üye | Sınır | Görev | Tahmini toplam | Karar |
|---|---:|---|---:|---|
| Efe | 15–20 sa | W4-01 | 18 sa | PM/review dahil; 15 sa üstü bölüm teyit riski |
| Oğuzhan | 15–20 sa | W4-02 | 15 sa | Karar ve inceleme dahil |
| Barkın | 15–20 sa | W4-03 | 17 sa | API bekleme riski; 15 sa üstü teyit riski |
| Kaan | 15–20 sa | W4-04 | 15 sa | Açık audit riskini giderme ve W4-04 review'u dahil |
| Umut | 15–20 sa | W4-05 | 17 sa | Test ve review dahil; 15 sa üstü teyit riski |
| Emirhan | 15–20 sa | W4-06 | 17 sa | Staging/Project ve review dahil; 15 sa üstü teyit riski |

## 6. 25 Ekim GitHub takip kaydı

| Görev / PR | İşlem ve doğrulanan sonuç | Reviewer / Project | Sonraki adım |
|---|---|---|---|
| W4-01–06 | Mevcut issue aramasında W4 eşleşmesi yoktu; [#31](https://github.com/bufubro-1/HireTrack/issues/31), [#29](https://github.com/bufubro-1/HireTrack/issues/29), [#30](https://github.com/bufubro-1/HireTrack/issues/30), [#27](https://github.com/bufubro-1/HireTrack/issues/27), [#28](https://github.com/bufubro-1/HireTrack/issues/28), [#26](https://github.com/bufubro-1/HireTrack/issues/26) açık `Backlog` başlangıcıyla oluşturuldu | Başka kişi adına review/onay yazılmadı; Project güncellenmedi | Emirhan Project #2 eşlemesini yapar veya erişim engelini kaydeder |
| [PR #23](https://github.com/bufubro-1/HireTrack/pull/23) | Özgün `main` hedefi ve diff kaydedilip aynı PR entegrasyon dalına yeniden hedeflendi; kaynak `80c040f`, hedef `fe7a612` | Efe, Emirhan, Umut istekleri zaten vardı; tamamlanmış review yok | Audit güvenliği, AI CI ve güncel head review'u sonrası PR bazlı PM kararı |
| [Entegrasyon PR #32](https://github.com/bufubro-1/HireTrack/pull/32) | `ee79a1a` belge/CI commit'i uzak entegrasyon dalına gönderildi; [CI run 40212602477](https://github.com/bufubro-1/HireTrack/actions/runs/40212602477) PASS, AI adımı kaynak bazda SKIPPED | Kaan, Oğuzhan, Barkın, Umut ve Emirhan'dan review istendi; sonuç bekliyor; Project güncellenmedi | Güncel PR head CI ve son PM onayı; main'e aktarım bekliyor |
| [PR #23](https://github.com/bufubro-1/HireTrack/pull/23) birleşme eki | PM sohbetinde `80c040f` için kabul ve yalnız bu PR'da insan review muafiyeti; GitHub merge `751b456`; [CI run 40213163912](https://github.com/bufubro-1/HireTrack/actions/runs/40213163912) AI dahil PASS | GitHub insan review'u oluşmadı; Project güncellenmedi | Audit W3-K01 ve W4-04 açık; PR #32 son `main` incelemesi/onayı ayrı |
| [PR #32](https://github.com/bufubro-1/HireTrack/pull/32) son kapı | `0ec779d` için [CI run 40213447741](https://github.com/bufubro-1/HireTrack/actions/runs/40213447741) AI dâhil PASS; PM bu konuşmada **review bekle, main'e alma** dedi | Beş reviewer isteği açık; insan review'u yok; Project güncellenmedi | Review sonrası güncel head/hedef ve ayrı PM son onayı; issue'lar açık kalır |
| [PR #32](https://github.com/bufubro-1/HireTrack/pull/32) 25 Ekim teslim eki | PM `6dafd2a` → `fe7a612` için şimdi merge ve yalnız bu PR'da insan review muafiyeti verdi; [son head CI](https://github.com/bufubro-1/HireTrack/actions/runs/40213821451) PASS; [main merge `9aa5c14`](https://github.com/bufubro-1/HireTrack/commit/9aa5c1472ed572e4445066cf098fc1f4a8a6c629) doğrulandı | GitHub insan review'u yok; Project güncellenmedi; gerçek main commitinde yerel backend 100, frontend 44 PASS, lint/build PASS; push CI bu bağlayıcıyla okunamadı | W3-K01/W4-04 audit güvenliği, eski 12 eksik endpoint ve diğer kabul/Project kanıtları açık; sırf merge için issue kapanmadı |

Gerçek PR/merge, CI, Project ve kabul kanıtları geldikçe bu dosyaya önceki kayıt silinmeden tarihli satır eklenir. Main teslimi gereken issue'lar son entegrasyon PR'ı birleşmeden kapatılmaz.
