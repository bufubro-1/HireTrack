# HireTrack — ortak karar ve inceleme kuyruğu

**Son yerel tarama:** 21 Ekim 2026<br/>
**Durum:** Aşağıdaki maddeler kaynak belgelerde açık olarak kayıtlıdır. Bu liste
hiçbir önerinin ortak onaylandığı veya bir PR reviewer'ının GitHub'da atandığı
anlamına gelmez.

Ortak kararlar ve bekleyen insan incelemeleri, bunlara bağlı uygulama işlerinden
önce ele alınır. PM haftalık kontrolünde önceliği ve hedef tarihi netleştirir.
Bir madde ancak tarihli karar/inceleme bağlantısı, etkilenen sözleşme veya test
güncellemesi ve ilgili sahiplerin onayı kaydedildiğinde kapatılır.

## Açık ortak kararlar

| ID | Karar / yapılacak iş | Mevcut öneri veya açık seçenek | Sorumlu ve gerekli katılım | Hedef | Durum ve kaynak |
|---|---|---|---|---|---|
| W2-D01 / W2-R08 | İnsan geçişleri, ilgili hiring manager'ın ilan/başvuru kapsamı ve atama API sınırı birlikte kararlaştırılacak; AI `Offer` veya `Rejected` başlatamaz. | Oğuzhan'ın altı ileri geçiş önerisi kayıtlı; manager kapsamı ve ortak API kabulü açık. | Efe + Oğuzhan; Umut yetki/ret testlerini inceler. | 3. hafta kontrolü, 25 Ekim | **Açık;** ortak kabul ve kaynak kapsamı kanıtı yok. [Efe'nin açık iş kaydı](reports/efe/WEEK_03_REPORT.md), [workflow kaydı](reports/oguzhan/WEEK_02_WORKFLOW.md). |
| W2-D04/D05 | PDF için 5 MB bayt yorumu, sayfa/karakter aşımında `uncertain` ve `422` ayrımı, audit `service_name` alanı kararlaştırılacak. | Efe'nin 5 MB = 5.000.000 bayt yorumu taslak; Kaan'ın diğer alanları incelemesi açık. | Kaan karar sahibi; Efe API/veri, Emirhan güvenlik, Umut test incelemesi. | 3. hafta kontrolü, 25 Ekim | **Açık;** Efe'nin sözleşme taslağı Kaan/Emirhan incelemesi bekliyor. [Efe kaydı](reports/efe/WEEK_03_REPORT.md), [Kaan kararları](reports/kaan/WEEK_02_DECISIONS.md). |
| R-02 | Özgeçmiş, profil, embedding ve audit verilerinin GCS/Mongo saklama süresi ve silme akışı onaylanacak. | Bu kuyrukta onaylı süre ve silme seçenekleri henüz kayıtlı değil; veri sahipleri seçenekleri netleştirecek. | Efe + Emirhan; Kaan veri/AI alanlarını inceler. | 3. hafta kontrolü, 25 Ekim | **Açık;** onaylı süre ve silme testi yok. [Efe kaydı](reports/efe/WEEK_03_REPORT.md). |
| W2-D02/D03 | Upload/completion sırrının ömrü, yeniden deneme ve kötüye kullanım sınırları, GCS generation ve imzalı URL politikası kararlaştırılacak. | API taslağı mevcut; güvenlik parametreleri ve hata testleri açık. | Emirhan güvenlik incelemesi; Efe API, Kaan PDF, Umut hata testleri. | 3. hafta kontrolü, 25 Ekim | **Açık;** sözleşme taslağı ve güvenlik incelemesi ayrı. [Efe kaydı](reports/efe/WEEK_03_REPORT.md). |
| R-04 | Bildirim sağlayıcısı, retry/outbox ve hata/tekrar davranışı kararlaştırılacak. | Sağlayıcı ve retry/outbox seçeneği henüz ortak karara bağlanmadı. | Oğuzhan + Emirhan; Efe API, Umut test incelemesi. | 3. hafta kontrolü, 25 Ekim | **Açık;** [3. hafta planı](WEEK_03_PLAN.md), [2. hafta kapanışı](reports/closure/WEEK_02_CLOSURE_2026-10-18.md). |
| DEP-01 | Yeni Atlas kimliğinin staging Secret Manager aktarımı, ağ erişimi ve bağlı sağlık kanıtı tamamlanacak; sır bu dosyaya yazılmayacak. | Secret Manager aktarımı ve staging health doğrulaması planlı; canlı kanıt açık. | Efe + Emirhan. | 3. hafta kontrolü, 25 Ekim | **Açık;** gerçek staging `ok/connected` doğrulanmadı. [Efe kaydı](reports/efe/WEEK_03_REPORT.md). |

## Öncelikli PR incelemesi ve erişim işi

| İş | İlgili üyeler | Durum ve kapanış kanıtı |
|---|---|---|
| [PR #22](https://github.com/bufubro-1/HireTrack/pull/22) için kapsam incelemesi | Kaan: AI/PDF; Oğuzhan: workflow; Emirhan: güvenlik/CI/Project; Umut: testler. | 21 Ekim'de kullanıcı talimatıyla `efe_feat` (`05910bf`) yerel `main`e `7f4773a` commit'iyle birleştirilip `origin/main`e gönderildi. Reviewer ataması, insan incelemesi ve PR'ın GitHub durumu bu ortamda doğrulanmadı; bunlar GitHub PR kaydıyla ayrıca takip edilir. [Efe'nin raporu](reports/efe/WEEK_03_REPORT.md). |
| Altı üyenin GitHub hesapları ve reviewer erişimini doğrulama | Efe ve GitHub Project yöneticisi Emirhan. | [Charter](CMPE331/CHARTER.md) hesap eşleşmesini README'de istemektedir. Bu depoda doğrulanmış eşleşme yok; özel depo erişimiyle doğrulanıp [kök README](../README.md) güncellenecek. |
| 3. hafta kişisel başlangıç raporları | Oğuzhan, Barkın, Kaan, Umut ve Emirhan kendi kayıtlarının sahibidir. | `WEEK_03_REPORT.md` şu anda yalnız Efe klasöründe görülüyor. Her üye kendi [şablonunu](reports/WEEKLY_REPORT_TEMPLATE.md) kullanarak gerçek planını ve varsa başlamış işini doğru tarihlerle kaydeder; başkası onların yerine tamamlanmış iş yazmaz. |
