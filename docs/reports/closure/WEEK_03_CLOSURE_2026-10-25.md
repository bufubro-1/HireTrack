# HireTrack — 3. hafta kapanış kontrolü

**Dönem:** 19–25 Ekim 2026<br/>
**Kontrol tarihi ve sahibi:** 25 Ekim 2026, Efe Emin Uzundemir (PM)<br/>
**Başlangıç `origin/main`:** `fe7a612d48146f4de95c67ea4014db46c581ccf3`<br/>
**Başlangıç `origin/docs/weekly-pm-control`:** `fe7a612d48146f4de95c67ea4014db46c581ccf3`<br/>
**Teslim durumu:** Bu kapanış ve 4. hafta planı entegrasyon dalında hazırlanır; **main'e aktarım bekliyor**. Son entegrasyon head'i ve gerçek `main` merge SHA'sı yalnız gerçekleştiğinde PR ve tarihli ekle kaydedilir.

Kaynaklar: [personel planı](../../PERSONEL_PLAN.md), [3. hafta planı](../weekly_plan/WEEK_03_PLAN.md), [2. hafta kapanışı](WEEK_02_CLOSURE_2026-10-18.md), [ortak kararlar](../../decisions.md), [syllabus](../../CMPE331/syllabus.md). Kabul, dosya/merge veya yeşil temel CI varlığından tek başına çıkarılmaz.

## Altı sahip için hedef ve kanıt

| Sahip / görev | Planlanan hedef | Gerçek çıktı | Kanıt ve commit | Kabul durumu | Eksik / blokaj | Sonraki adım |
|---|---|---|---|---|---|---|
| Efe — sprint, FastAPI/MongoDB ve OpenAPI | Sağlık yaşam döngüsü, sözleşme, sprint kontrolü | Mongo istemcisi/sağlık temeli ve API taslağı `main`de; pazar kontrol akışı hazırlandı | [Efe raporu](../efe/WEEK_03_REPORT.md), [PR #22](https://github.com/bufubro-1/HireTrack/pull/22), `7f4773a`, `fe7a612`; aşağıdaki 63 temel test | **kısmi** | Atlas `ok/connected`, Project bağlantısı, ilgili insan incelemesi ve açık API/güvenlik kararları yok | DEP-01 ve W2-D01/D02/D03/R-02'yi 4. hafta başında çöz; [W4-01](https://github.com/bufubro-1/HireTrack/issues/31) |
| Oğuzhan — transition sözleşmesi | Altı insan geçişi, ret ve kabul örnekleri | 25 çiftlik matris ve yedi sentetik örnek `main`de | [PR #25](https://github.com/bufubro-1/HireTrack/pull/25), merge `8e478a2`, [rapor](../oguzhan/WEEK_03_REPORT.md) | **kısmi** | Efe/QA ürün/API kabulü, atama ve bildirim kararları, çalışan endpoint yok | W2-D01/R08, W2-O02 ve R-04; [W4-02](https://github.com/bufubro-1/HireTrack/issues/29) |
| Barkın — ortak bileşen/persona ekranları | Aday, recruiter ve interviewer durumları | Ortak UI ve demo persona ekranları `main`de; 44 frontend testi geçti | [PR #24](https://github.com/bufubro-1/HireTrack/pull/24), merge `89c3175`, [rapor](../barkin/WEEK_03_REPORT.md) | **kısmi** | İnsan/Project kabulü, canlı auth ve RBAC entegrasyonu yok | [W4-03](https://github.com/bufubro-1/HireTrack/issues/30); demo davranışını canlı kabul sayma |
| Kaan — adapter/PDF prototipi | Sentetik TR/EN PDF, mask, skor ve audit | [PR #23](https://github.com/bufubro-1/HireTrack/pull/23) head `80c040f` entegrasyon dalına yeniden hedeflendi; 67 odaklı test geçti | [Kaan dal raporu](https://github.com/bufubro-1/HireTrack/blob/kaan_feat/docs/reports/kaan/WEEK_03_REPORT.md), 25 Ekim Python 3.12 çalışması | **kısmi** | PR henüz birleşmedi; insan review'u yok. Audit `anomaly` serbest metni ham içerik sızmasına izin verebilir; AI testleri mevcut CI işinde yok | Audit alanını güvenli sabit/şablonla sınırla, CI ve review'u doğrula, PR bazlı PM kararı al; [W4-04](https://github.com/bufubro-1/HireTrack/issues/27) |
| Umut — Pytest/Behave ve fixture | Sentetik geçiş/rol örnekleri, çalışan/eksik ayrımı | 25 çift ve 8 aktör fixture'ı `main`de; 63 temel test geçti | `5966676`, [QA raporu](../umut/WeekThreeQAReport.md), aşağıdaki tam paket | **kısmi** | 12 eksik endpoint kabul testi FAIL; Behave 1 FAIL/40 ERROR; API/RBAC kabulü yok | QA-W2-001 ve auth/requisition testlerini [W4-05](https://github.com/bufubro-1/HireTrack/issues/28) altında sürdür |
| Emirhan — CI/staging/secret/Project | Staging Atlas sağlık ve Project/CI kanıtı | Önceki CI/OIDC ve private staging temeli mevcut; 3. haftaya ait yeni kişi raporu veya bağlı Atlas sağlık kanıtı bulunamadı | [2. hafta kaydı](../emirhan/EMIRHAN_WEEK_02.md), [OIDC yönergesi](../emirhan/EMIRHAN_OIDC_RUNBOOK.md) | **doğrulanamadı** | Canlı `ok/connected`, Secret Manager/Atlas ve Project öğe bağlantıları doğrulanamadı | Emirhan kanıtı/erişim engelini kaydeder; [W4-06](https://github.com/bufubro-1/HireTrack/issues/26) |

## Entegrasyon, review ve test kaydı

- 25 Ekim: [PR #23](https://github.com/bufubro-1/HireTrack/pull/23) özgün `main` hedefi ve 18 dosyalık diff kaydedildi; aynı PR `docs/weekly-pm-control` hedefli yapıldı. Kaynak `80c040f`, hedef `fe7a612`. Efe, Emirhan ve Umut review isteği PR'da mevcut; tamamlanmış insan review'u ve açık tartışma yok. **Merge önerisi: audit bulgusu, CI kapsamı ve PM'nin o head'e açık kararı çözülene kadar beklet.** #21 kapalı ve birleşmemiştir; yeniden alınmadı. Diğer beş kişi dalı mevcut entegrasyon bazının gerisindedir. Emirhan dalındaki tek benzersiz eski rapor commit'i büyük geçmiş farkı taşıdığından doğrudan merge için hazır sayılmadı.
- Python 3.12.15, sentetik veri, `fe7a612`: `pytest tests/test_health.py tests/test_schema_validation.py tests/test_fixtures.py -q` **63 PASS**, 1 uyarı. Tam `pytest tests/ -q` **63 PASS/12 FAIL**; tüm FAIL'ler henüz kayıtlı olmayan uçların `404` yanıtlarıdır. `404`, beklenen `401/403/422` başarısı değildir.
- Python 3.12.15, `fe7a612`: `behave tests/bdd/features --format progress` **1 senaryo PASS, 1 FAIL, 40 ERROR**; 128 step tanımsız. Requisition isteğinde `404` beklenen `401` değildir.
- Python 3.12.15, PR #23 `80c040f`: sağlık/şema/fixture/AI testleri **67 PASS**, 1 uyarı. İlk sandbox çalışması `TIMEOUT 124`; aynı geçici ortamda izinli yürütme sonucu PASS. Bu modül testleri gerçek CV, sağlayıcı, GCS, Atlas veya çalışan API kanıtı değildir.
- `fe7a612` frontend: `pnpm test` **44 PASS**, `pnpm lint` **PASS**, `pnpm build` **PASS**. Bu sonuçlar demo UI'ı doğrular; sunucu RBAC'ini değil. Bağımlılıklar yerel kurulu ortamda çalıştı.
- CI akışı entegrasyon hedefine tetiklenir, ancak başlangıç halinde `tests/ai` çalıştırmaz. AI işi için ayrı CI adımı entegrasyon değişikliğinde hazırlanmıştır; yeni head CI sonucu ayrı doğrulanacaktır. Başka committeki yeşil CI bu değişikliğin kanıtı değildir.

## Açık kararlar ve teslim

W2-D01/R08, W2-O02, W2-D02/D03, W2-D04/D05, R-02, R-04 ve DEP-01 [karar kuyruğunda](../../decisions.md) açık kalır. Kaan'ın W2-D10 sahibi kararı, Efe/Emirhan/Umut entegrasyon kabulü değildir. Efe'nin 18 Ekim analiz PDF/Learn teslim beyanı [önceki kapanışta](WEEK_02_CLOSURE_2026-10-18.md) korunur; bağımsız makbuz burada görülmedi. 15 Kasım tasarım raporu sonraki ders kapısıdır; bu haftanın yeni dış teslimi yoktur.

4. hafta önceliği: açık ürün/güvenlik kararları ve review, auth/RBAC–ilan API'si, buna bağlı UI/QA, AI iş kaydı ve Atlas/Firebase staging kanıtı. [Ekip planı](../weekly_plan/WEEK_04_PLAN.md) ile [backlog](../backlog/WEEK_04_BACKLOG.md) ortak W4 ID'leri kullanır. GitHub issue'ları #26–#31 açıldı; Project alanlarına bu ortamdan erişim aracı olmadığından güncelleme iddia edilmez. Emirhan'ın Project #2 erişimiyle öğeleri bağlaması gerekir. Main'e aktarım gereken işler son entegrasyon PR'ı birleşene kadar açık kalır.
