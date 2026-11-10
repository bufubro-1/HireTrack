# HireTrack — 4. hafta PM ekip planı

**Dönem:** 26 Ekim–1 Kasım 2026<br/>
**Koordinasyon sahibi:** Efe Emin Uzundemir<br/>
**Baz:** [personel planı](../../PERSONEL_PLAN.md), [3. hafta kapanışı](../closure/WEEK_03_CLOSURE_2026-10-25.md), [karar kuyruğu](../../decisions.md), [PERT](../../CMPE331/pert_chart.plantuml) ve [Gantt](../../CMPE331/gantt_chart.plantuml)<br/>
**Teslim:** Entegrasyon dalında planlandı; **main'e aktarım bekliyor**. Bu plan diğer üyelerin kişisel haftalık raporu veya tamamlanma beyanı değildir.

> **6 Kasım 2026 — tarihli AWS-DOC-01 eki:** Aşağıdaki hedefler, efor ve durumlar
> 26 Ekim–1 Kasım planının tarihsel kaydıdır. Yeni bulut hedefi AWS, servis
> seçimi açıktır. W4-06 / Issue #26 ve DEP-01'in güncel teknik kapıları
> [AWS geçiş kaydında](../../architecture/AWS_TRANSITION.md) izlenir. Eski GCP
> kabul ifadeleri AWS kabulü değildir; efor/takvim etkisi yeniden ölçülecek.
> Bu ek görevleri kapatmaz, geçmiş durumları yeniden yazmaz.

## Haftalık amaç ve teslim kapıları

4. hafta Core ATS'nin auth/RBAC ve ilan temelini başlatır. Önce açık insan kararları, PR #23'ten devreden audit güvenliği ve Project erişimi ele alınır. İlk API sözleşmesi ve yetki retleri netleşmeden canlı frontend/QA kabulü yapılmaz. Staging kabulü aynı commit'in API, Secret Manager/Atlas ve Firebase kanıtına dayanır. 15 Kasım tasarım raporu için mimari, arayüz ve karar kanıtları biriktirilir; PDF dönüşümü ve Learn teslimi insan sahibindedir.

| Sıra / görev | Tek sorumlu ve 1 Kasım çıktısı | Kabul kapısı | Efor tahmini |
|---|---|---|---|
| P0 [W4-01](https://github.com/bufubro-1/HireTrack/issues/31) | **Efe:** JWT/parola hashleme, rol-kaynak denetimi, kullanıcı/ilan API'leri ve PM karar/review koordinasyonu | OpenAPI ile hizalı 401/403/422 ve başarı API testleri; insan incelemesi. W2-D01/R08 kaynak kapsamı kararı kaydedilir. | 18 sa |
| P0 [W4-02](https://github.com/bufubro-1/HireTrack/issues/29) | **Oğuzhan:** altı insan geçişi ile auth/ilan kapsamını uzlaştıran sözleşme; atama ve bildirim karar takibi | Efe/QA incelemesi, ret matrisi ve AI karar sınırı; W2-O02/R-04 açıkken uygulama varsayımı üretilmez. | 15 sa |
| P1 [W4-03](https://github.com/bufubro-1/HireTrack/issues/30) | **Barkın:** giriş, rol ekranları ve ilan oluşturma/yayınlama akışı | Başarı, oturum sonu, yetki reddi, boş/hata ve yayın durumları test edilir; canlı entegrasyon yalnız çalışan W4-01 API ile kabul edilir. | 17 sa |
| P1 [W4-04](https://github.com/bufubro-1/HireTrack/issues/27) | **Kaan:** AI aşama/iş kaydı ve hata durumları | PR #23 entegrasyon temelinde audit serbest metin riskinin giderilmesi; sentetik hata/yeniden deneme, sürüm ve referans audit testleri ile bu işin insan incelemesi. | 15 sa |
| P1 [W4-05](https://github.com/bufubro-1/HireTrack/issues/28) | **Umut:** auth/RBAC ve ilan API kabul testleri, QA-W2-001 yeniden kontrolü | Gerçek endpointte 401/403/422 ve yetkili yanıt; tam pytest/Behave FAIL/PENDING/undefined sayıları açık raporlanır. | 17 sa |
| P0 [W4-06](https://github.com/bufubro-1/HireTrack/issues/26) | **Emirhan:** Cloud Run API, Firebase staging, Atlas secret/Project kanıtı | SHA'lı deploy, sınırlı IAM, bağlantılı `ok/connected` sağlık; Project öğesi veya erişim engeli. | 17 sa |

Bu eforlar test, inceleme ve koordinasyonu içerir; kişi başı 15–20 saat sınırındadır. Net kapasite teyidi gelene kadar 15 saat üzerindeki bölüm riskli tahmindir. Haftanın orta kontrolünde gerçek efor sınırı aşılırsa PM, kapsam/tarih önerisini bağımlılık etkisiyle karara bağlar; temel hedef sessizce düşürülmez.

## Bağımlılık ve iş sırası

1. **26–27 Ekim:** PR #23 `80c040f`, 25 Ekim'de PM'nin bu PR'a özel insan review muafiyetiyle yalnız entegrasyon dalına `751b456` olarak alındı; AI CI geçti. Kalan audit serbest metin bulgusu W4-04'te giderilir ve kendi insan incelemesine sunulur. W2-D01/R08, W2-O02, W2-D02/D03, R-02 ve R-04 karar sahipleri tarihli görüşlerini kaydeder. Project #2 erişimi Emirhan tarafından doğrulanır.
2. **27–29 Ekim:** Efe auth/RBAC–ilan uçlarını OpenAPI ve kaynak kapsamıyla uygular; Oğuzhan geçiş/atama sözleşmesini bu yetki temeline bağlar. Umut çalışan API üzerinde kabul testlerini yürütür. 404 beklenen 401/403 sayılmaz.
3. **29 Ekim–1 Kasım:** Barkın API hazır olan giriş ve ilan akışını bağlar; Kaan sentetik AI iş kaydı/hata işini doğrular; Emirhan aynı commit için Cloud Run/Firebase staging, Secret Manager ve Atlas bağlantısını kanıtlar. Canlı veri veya sırlar repo/rapora girmez.
4. **1 Kasım kontrolü:** PR review, test, karar, Project ve staging kanıtı altı sahip için değerlendirilir. Hazır işler `docs/weekly-pm-control` entegrasyonunda toplanır; son `main` aktarımı PM'nin ayrı açık onayına bağlıdır.

Kritik yol PERT'teki `A → B → C → D → F → H → I` çizgisidir. 2 Kasım AI/PDF çalışmasına geçiş için D paketinin başvuru sözleşmesi ara teslimi kontrol edilir; yoksa bağımlılık ve takvim PM'ye yeniden sunulur. [Backlog](../backlog/WEEK_04_BACKLOG.md) aynı görev ID'lerinin test, devir ve GitHub kayıtlarını taşır.
