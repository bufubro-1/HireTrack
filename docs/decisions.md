# HireTrack — ortak karar ve inceleme kuyruğu

**Son yerel tarama:** 25 Ekim 2026<br/>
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
| W3-O01 / W2-D01 | Altı insan geçişi, 19 ret çifti ve geçişin audit/bildirim yan etkisi API kabulüne bağlanacak. | Oğuzhan'ın 25 çiftlik matrisi ve yedi sentetik kabul örneği [3. hafta raporunda](reports/oguzhan/WEEK_03_REPORT.md) inceleme önerisidir; çalışan transition endpointi yok. | Efe ürün/API ve manager kaynak ilişkisi; Oğuzhan workflow; Umut QA. | 3. hafta kontrolü, 25 Ekim | **Açık;** Efe/QA onayı, OpenAPI hizalaması ve API-level test kanıtı bekleniyor. |
| W2-O02 / W2-O-D07 | Interviewer atama yetkisi, scorecard puan şeması ve düzeltme yaşam döngüsü kararlaştırılacak. | Oğuzhan yalnız recruiter ataması ve kriter başına 1–5 tam sayı + boş olmayan yazılı gerekçe tercih etti; [PR #21](https://github.com/bufubro-1/HireTrack/pull/21) kapalı ve birleşmemiş. Kriter adları/sayısı, ayrı gerekçe, düzeltme ve saklama açık. `ANALYSIS.md` manager/administrator atamasına da izin veriyor; UC-05 yalnız recruiter diyor. | Efe ortak ürün/API/veri kararı; Oğuzhan workflow; Barkın UI ve Umut test incelemesi. | 4. hafta sözleşmesinden önce | **Açık;** Oğuzhan tercihi ortak onay veya çalışan özellik değildir. [3. hafta raporu](reports/oguzhan/WEEK_03_REPORT.md). |
| W2-D04/D05 | PDF için 5 MB bayt yorumu, sayfa/karakter aşımında `uncertain` ve `422` ayrımı, audit `service_name` alanı kararlaştırılacak. | Efe'nin 5 MB = 5.000.000 bayt yorumu taslak; Kaan'ın diğer alanları incelemesi açık. | Kaan karar sahibi; Efe API/veri, Emirhan güvenlik, Umut test incelemesi. | 3. hafta kontrolü, 25 Ekim | **Açık;** Efe'nin sözleşme taslağı Kaan/Emirhan incelemesi bekliyor. [Efe kaydı](reports/efe/WEEK_03_REPORT.md), [Kaan kararları](reports/kaan/WEEK_02_DECISIONS.md). |
| R-02 | Özgeçmiş, profil, embedding ve audit verilerinin GCS/Mongo saklama süresi ve silme akışı onaylanacak. | Bu kuyrukta onaylı süre ve silme seçenekleri henüz kayıtlı değil; veri sahipleri seçenekleri netleştirecek. | Efe + Emirhan; Kaan veri/AI alanlarını inceler. | 3. hafta kontrolü, 25 Ekim | **Açık;** onaylı süre ve silme testi yok. [Efe kaydı](reports/efe/WEEK_03_REPORT.md). |
| W2-D02/D03 | Upload/completion sırrının ömrü, yeniden deneme ve kötüye kullanım sınırları, GCS generation ve imzalı URL politikası kararlaştırılacak. | API taslağı mevcut; güvenlik parametreleri ve hata testleri açık. | Emirhan güvenlik incelemesi; Efe API, Kaan PDF, Umut hata testleri. | 3. hafta kontrolü, 25 Ekim | **Açık;** sözleşme taslağı ve güvenlik incelemesi ayrı. [Efe kaydı](reports/efe/WEEK_03_REPORT.md). |
| R-04 | Bildirim sağlayıcısı, retry/outbox ve hata/tekrar davranışı kararlaştırılacak. | Oğuzhan altı izinli geçişin her birinde tek aday durum bildirim olayı tercih etti; [PR #21](https://github.com/bufubro-1/HireTrack/pull/21) birleşmedi. Sağlayıcı, retry/backoff, dedup/outbox ve teslim/saklama politikası ortak karara bağlanmadı. | Oğuzhan + Emirhan; Efe API, Umut test incelemesi. | 3. hafta kontrolü, 25 Ekim | **Açık;** [3. hafta planı](reports/weekly_plan/WEEK_03_PLAN.md), [3. hafta workflow önerisi](reports/oguzhan/WEEK_03_REPORT.md). |
| DEP-01 | Yeni Atlas kimliğinin staging Secret Manager aktarımı, ağ erişimi ve bağlı sağlık kanıtı tamamlanacak; sır bu dosyaya yazılmayacak. | Secret Manager aktarımı ve staging health doğrulaması planlı; canlı kanıt açık. | Efe + Emirhan. | 3. hafta kontrolü, 25 Ekim | **Açık;** gerçek staging `ok/connected` doğrulanmadı. [Efe kaydı](reports/efe/WEEK_03_REPORT.md). |

## Öncelikli PR incelemesi ve erişim işi

| İş | İlgili üyeler | Durum ve kapanış kanıtı |
|---|---|---|
| [PR #22](https://github.com/bufubro-1/HireTrack/pull/22) için kapsam incelemesi | Kaan: AI/PDF; Oğuzhan: workflow; Emirhan: güvenlik/CI/Project; Umut: testler. | 21 Ekim'de kullanıcı talimatıyla `efe_feat` (`05910bf`) yerel `main`e `7f4773a` commit'iyle birleştirilip `origin/main`e gönderildi. Reviewer ataması, insan incelemesi ve PR'ın GitHub durumu bu ortamda doğrulanmadı; bunlar GitHub PR kaydıyla ayrıca takip edilir. [Efe'nin raporu](reports/efe/WEEK_03_REPORT.md). |
| Altı üyenin GitHub hesapları ve reviewer erişimini doğrulama | Efe ve GitHub Project yöneticisi Emirhan. | [Charter](CMPE331/CHARTER.md) hesap eşleşmesini README'de istemektedir. Bu depoda doğrulanmış eşleşme yok; özel depo erişimiyle doğrulanıp [kök README](../README.md) güncellenecek. |
| 3. hafta kişisel başlangıç raporları | Oğuzhan, Barkın, Kaan, Umut ve Emirhan kendi kayıtlarının sahibidir. | `WEEK_03_REPORT.md` şu anda yalnız Efe klasöründe görülüyor. Her üye kendi [şablonunu](reports/WEEKLY_REPORT_TEMPLATE.md) kullanarak gerçek planını ve varsa başlamış işini doğru tarihlerle kaydeder; başkası onların yerine tamamlanmış iş yazmaz. |
