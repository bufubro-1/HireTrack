# HireTrack — Workflow Kapsamı, Aday Durumları ve Olay Envanteri

**Görev sahibi:** Oğuzhan Yıldırtan  
**İlgili hedef:** 5–11 Ekim 2026, 1. hafta; 2. haftaya devreden çalışma  
**Hazırlanma tarihi:** 14 Ekim 2026  
**Durum:** Taslak — Oğuzhan'ın içerik incelemesi ve ekip değerlendirmesi bekleniyor.  
**Hazırlama desteği:** Codex; insan incelemesi ve onay kaydı henüz eklenmedi.  
**Bağlantılı iş:** W1-04 — RBAC ve pipeline insan kontrolü; workflow kapsamı ve olay envanteri için kişisel katkı çıktısı.

Bu belge [personel planındaki](../PERSONEL_PLAN.md) ve [1. hafta kapanış raporundaki](../reports/WEEK_01_CLOSURE_REPORT.md) açık işi ele alır. Tarihsel kapanış sonucunu değiştirmez; onay, çalışan özellik veya tamamlanmış kişisel katkı kanıtı değildir.

## 1. Amaç ve kaynaklar

Amaç, bir başvurunun işe alım sürecindeki yerini, süreçte gerçekleşen olayları ve ekipler arasındaki sorumluluk sınırlarını tanımlamaktır. AI değerlendirmesi tavsiyedir; durum değişikliği başlatamaz ve işe alma, ret veya teklif kararı veremez.

- Ürün sınırı: [Charter, bölüm 3](../CMPE331/CHARTER.md).
- Davranış: [gereksinimler, FR-03–FR-18 ve bölüm 6–7](../REQUIREMENTS.md); [UC-02–UC-08](../requirements/USE_CASES.md).
- Veri ve yetki sınırı: [analiz, bölüm 1–5](../ANALYSIS.md).
- İstek/yanıt sözleşmesi: [OpenAPI](../../api/openapi.yaml).
- Ders teslimi: [syllabus, Project Deliverables](../CMPE331/syllabus.md). Bu çıktı gereksinim/analiz paketine katkıdır; tam analiz raporu yerine geçmez.

## 2. Workflow kapsamı ve ekip sınırları

| Alan | Workflow katkısı | Birlikte çalışılacak kişi |
|---|---|---|
| Başvurunun kabulü | Başlangıç durumunu ve hata olduğunda korunacak kayıtları tanımlamak | Efe; PDF işleme için Kaan |
| Aday aşamaları | Durumları, insan kontrolünü ve geçiş kuralı ihtiyacını tanımlamak | API/veri için Efe, ekran için Barkın |
| Görüşmeci ve scorecard | Atama sınırını, yalnız atanmış görüşmecinin gönderimini ve yetkili incelemeyi tanımlamak | Efe, Barkın, Umut |
| Bildirim | Tetikleyen olayı, adayın görebileceği içerik sınırını ve teslim hatasının etkisini tanımlamak | Efe, Emirhan |
| Audit ve kabul | İşlemin kim, ne zaman ve hangi başvuru için yapıldığının izlenmesini; başarı/hata senaryolarını tanımlamak | Efe, Umut; AI olaylarında Kaan |

İlan yönetimi ve kimlik doğrulama bu akışın bağımlılıklarıdır. AI modeli, PDF çıkarımı, veritabanı, frontend ve bulut altyapısının uygulama sahipliği personel planındaki ilgili ekip üyesinde kalır. Workflow kurallarının bu bileşenlerle uyumu ortak incelenir.

Canlı video görüşmesi, bordro, işe giriş işlemleri, sözleşme yönetimi, ücretlendirme ve otonom AI kararları Charter kapsamı dışındadır.

## 3. Temel kavramlar ve aday durumları

- **Durum (state):** Başvurunun o andaki işe alım aşaması.
- **Geçiş (transition):** Bir durumdan diğerine yapılan, yetki ve kurala bağlı değişiklik.
- **Olay (event):** Başvuru kabulü veya değerlendirme gönderimi gibi gerçekleşmiş işlem.
- **Audit:** İşlemin aktörünü, zamanını ve ilgili kayıt referanslarını tutan iz.
- **Scorecard:** Görüşmecinin puanları ve yazılı geri bildirimi içeren değerlendirme formu.

| Durum | Bu envanterdeki anlamı | Kesin sınır |
|---|---|---|
| `Applied` | Başvuru başarıyla alınmış | Başlangıç durumudur; AI işleminin bitmesi beklenmez. |
| `Screened` | Ön değerlendirme aşaması | AI skoru bu duruma otomatik geçiş başlatamaz. Ayrıntılı giriş koşulu 2. hafta kararıdır. |
| `Technical Interview` | Teknik görüşme aşaması | FR-12 ve UC-05 görüşmeci atamasını bu aşamayla ilişkilendirir. |
| `Offer` | Yetkili insanın teklif kararını kaydettiği aşama | AI başlatamaz; sözleşme veya işe giriş yönetimi anlamına gelmez. |
| `Rejected` | Yetkili insanın ret kararını kaydettiği aşama | Düşük AI skoru veya PDF hatası otomatik ret nedeni olamaz. |

Tablonun sırası geçiş izni tanımlamaz. Aşama atlama, geri dönüş ve `Offer`/`Rejected` sonrasında yeniden açma kuralları mevcut kaynaklarda tam belirlenmemiştir; 2. haftada kararlaştırılacaktır.

`Application.state` ile `Assessment.processing_status` farklı alanlardır. Örneğin sentetik bir başvuru `Applied` durumundayken PDF işlemi `failed` olabilir. İşlem hatası görünür ve audit edilebilir olmalı; başvuru ve mevcut insan değerlendirmesi korunmalıdır (FR-05, NFR-06).

## 4. Aktörler ve insan kontrolü

| Aktör | Workflow açısından sınır |
|---|---|
| Candidate | Başvuru gönderir; işe alım aşamasını değiştirmez. Kendi başvurusuna erişimi W2-D02’deki e-posta kanıtı ve başvuruya kapsamlı belirteçle sınırlıdır; Emirhan güvenlik incelemesi açıktır. |
| Recruiter | Yetki kapsamındaki başvurular için insan geçişi başlatır, görüşmeci atar ve değerlendirmeleri inceler. |
| Hiring Manager | İlgili başvurularda tüm insan geçişlerini başlatabilir (Efe W2-D01); kaynak kapsamı incelemesi 2. hafta çıktısındadır. |
| Interviewer | Yalnız kendisine atanmış başvurunun scorecard'ına erişir ve geri bildirim gönderir; pipeline geçişi başlatmaz. |
| Administrator | Kullanıcı/rol yönetir; aday verisine operasyonel erişim sınırı ve audit uygulanır. Efe W2-D01 kararına göre hiçbir pipeline geçişini başlatamaz; atama yetkisindeki ayrı belirsizlik 2. hafta kaydındadır. |
| AI/PDF servisi | İşlem sonucu, tavsiye ve anomali üretir; hiçbir işe alım durumu geçişini başlatmaz. |

Eksik/geçersiz kimlik bilgisi `401`, kimliği doğrulanmış fakat yetkisiz aktör `403`, kural dışı geçiş `422` ile karşılanır. Geçerli bir insan işlemi aktör, önceki/sonraki durum, zaman ve sağlanmışsa neden ile izlenir. İnsan/servis ayrımının doğrulanması backend sorumluluğudur.

## 5. Olay envanteri

`WF-E01` gibi numaralar yalnız bu analizdeki izleme kimlikleridir; uygulama olay adı veya yeni API sözleşmesi değildir. Olayın varlığı her durumda e-posta gönderileceği anlamına gelmez.

| Kimlik / olay | Başlatan veya üreten | Beklenen sonuç ve sınır | Kaynak |
|---|---|---|---|
| WF-E01 — Başvuru kabul edildi | Aday isteğini doğrulayan backend | Yayındaki ilana başvuru `Applied` başlar; başvuru/ilan referansı ve zaman izlenir. Başvuru alındı e-postası bu kaynaklarda zorunlu kılınmamıştır. | FR-03, FR-18; UC-02 |
| WF-E02 — PDF işleme sonucu oluştu | PDF servisi | Başarı veya görünür hata/anomali kaydedilir. Başvuru ve önceki insan değerlendirmesi korunur; işe alım durumu otomatik değişmez. | FR-05, FR-18, NFR-06 |
| WF-E03 — AI değerlendirme sonucu oluştu | AI servisi | Tavsiye, belirsizlik veya başarısızlık gösterilir ve audit edilir. İşe alım geçişi veya aday karar bildirimi başlatmaz. Ayrıntılı AI olayları Kaan'ın alanıdır. | FR-06–FR-08, FR-18; UC-03 |
| WF-E04 — İnsan geçişi tamamlandı | Yetkili insan isteğini kabul eden backend | Önceki/sonraki durum, aktör, zaman ve sağlanmış neden audit edilir. İlgili geçiş için bildirim olayı oluşturulur; hangi geçişlerin ilgili olduğu K-03'te açıktır. | FR-09–FR-10, FR-15, FR-18; UC-04 |
| WF-E05 — Görüşmeci atandı | Yetkili insan | `Technical Interview` aşamasındaki başvuruya bir veya daha fazla görüşmeci atanır; erişim atama kapsamına bağlanır. Atama bir işe alım kararı değildir. | FR-12, FR-18; UC-05 |
| WF-E06 — Scorecard gönderildi | Atanmış görüşmeci | Zorunlu puan ve geri bildirim doğrulanır; görüşmeci/başvuru referansı ve gönderim zamanı kaydedilir. Yetkili recruiter/manager inceleyebilir; otomatik karar verilmez. | FR-13–FR-14, FR-18; UC-05 |
| WF-E07 — Durum bildirimi oluşturuldu | Başarılı insan geçişini işleyen sistem | Alıcı, tetikleyen geçiş, teslim durumu ve zaman izlenir. Adaya ham AI çıktısı, prompt veya iç değerlendirme gerekçesi gönderilmez. | FR-15, FR-18; UC-08 |
| WF-E08 — Bildirim teslim sonucu oluştu | Bildirim sağlayıcısı ile çalışan sistem | Başarılı/başarısız teslim kaydedilir. Sağlayıcı hatası tamamlanmış geçişi geri almaz. Yeniden deneme koşulları K-03'te açıktır. | FR-15, FR-18; UC-08 |

Ortak izleme bilgisi ilgili varlık referansı, aktör/servis, eylem ve zamandır; olaya göre girdi/çıktı referansı veya anomali eklenir. Alıcı iletişim bilgisi yalnız gerekli bildirim bağlamında kullanılır; audit'e gereksiz aday verisi kopyalanmaz. Gerçek aday verisi, özgeçmiş, parola, token, ham prompt ve sağlayıcı yanıtı depoya eklenmez.

## 6. Karar bekleyen noktalar ve 2. haftaya geçiş

Aşağıdaki karar talepleri hazırlanmıştır; sorumlulara gönderildiği veya onaylandığı iddia edilmez.

| ID | Açık konu / kaynak farkı | İstenen karar | Karar/çalışma sahibi | Durum |
|---|---|---|---|---|
| K-01 | Önceki kopyadaki administrator geçiş çelişkisi, 14 Ekim Efe W2-D01 kararıyla giderildi. | Recruiter ve ilgili hiring manager geçiş yapar; administrator ve servis yapamaz. Oğuzhan kaynak kapsamı incelemesi ayrıca gerekir. | Efe; Oğuzhan ve Umut incelemesi | Kaynaklar hizalı; ortak inceleme açık |
| K-02 | Durumlar mevcut; tüm izinli/yasak geçiş çiftleri, geri dönüş, yeniden açma ve aynı duruma tekrar istek tanımlı değil. | Her durum çifti için izin, insan rolü, önkoşul ve hata davranışını belirlemek. | Oğuzhan / Efe; Umut ile kabul senaryoları | 2. hafta çalışması |
| K-03 | FR-15 yalnız ilgili durum değişikliklerini belirtir. Personel planı SendGrid der; `ANALYSIS.md` R-04 ve gereksinim raporu sağlayıcı/teslim politikasını açık bırakır. | Bildirim üreten geçişleri, aday güvenli mesajları, sağlayıcı kararını, tekrar gönderim ve hata politikasını kaydetmek. | Oğuzhan / Emirhan; Efe ile entegrasyon | Karar bekliyor |
| K-04 | UC-05 var; scorecard/atama endpointleri ve ayrıntılı şemalar mevcut OpenAPI'de yok. | Atayan roller, erişim, yeniden atama ve puan alanlarını 2. haftada; API sözleşmesini ilgili tasarım işinde netleştirmek. | Oğuzhan / Efe; Barkın ve Umut | Açık bağımlılık |
| K-05 | Charter bölüm 2 ile personel planındaki PM sahipliği farklı. | Oğuzhan 14 Ekim bu çalışma konuşmasında PM’nin Efe, kendisinin workflow ve risk takibinden sorumlu olduğunu teyit etti. Charter güncellemesi Efe ile izlenmeli. | Efe / Oğuzhan | Kullanıcı teyidi var; kaynak hizalaması açık |

AI/PDF tarafındaki teknik öneriler [AI/PDF sınırları](../ai/AI_PDF_BOUNDARIES.md) belgesinde tutulur; bu envanter o önerilere onay vermez. Ayrıntılı geçiş tablosu, bildirim politikası ve API uygulaması bu 1. hafta çıktısıyla tamamlanmış sayılmaz.

## 7. Gereksinim ve kabul bağlantıları

| İlk hafta çıktısı | Belgedeki karşılığı | İnceleme ölçütü |
|---|---|---|
| Workflow kapsamı | Bölüm 2 | Süreç sınırı, bağımlılıklar, birlikte çalışılacak kişiler ve kapsam dışı işler görünür. |
| Aday durumları | Bölüm 3 | Beş durum tanımlı; başlangıç `Applied`; işe alım durumu ile AI işlem durumu ayrı. |
| RBAC ve insan kontrolü — W1-04 | Bölüm 4 ve K-01 | Beş kullanıcı rolü ve servis sınırı belgeli; administrator için Efe W2-D01 kararı ve açık ortak inceleme kayıtlı. |
| Olay envanteri | Bölüm 5 | Sekiz olayın tetikleyicisi, beklenen sonucu ve FR/UC bağlantısı var. |
| Açık kararlar ve devreden iş | Bölüm 6 | Karar taleplerinin sorumluları ve 2. hafta bağımlılıkları belirtilmiş. |

[Gereksinim raporundaki](../reports/REQUIREMENTS_SPECIFICATION.md) mevcut test bağlantıları korunur: UC-04 geçiş/insan kontrolü, UC-05 scorecard, UC-08 bildirim, NFR-06 işlem hatasında başvurunun korunması. Bu testlerin varlığı başarılı uygulama kanıtı değildir. Bu değişiklik dokümantasyondur; uygulama davranışı, API şeması veya test kodu değiştirilmemiştir.

## 8. İnceleme ve kanıt kaydı — 14 Ekim 2026

| Kontrol | Durum |
|---|---|
| Doküman çıktısı | Kapsam, durumlar, aktörler, olaylar ve açık kararlar hazır. İçerik incelemesi bekleniyor. |
| Kaynak ve biçim doğrulaması | 14 Ekim: `python3 -` ile standart kütüphane kontrolü; 11 yerel bağlantı, başlık tekrarı, boşluk/tab ve çatışma işaretleri, beş durum adı ve sekiz olay kimliği doğrulandı. PASS, çıkış kodu 0. Bu kontrol ekip onayı veya uygulama testi yerine geçmez. |
| Uygulama testleri | Bu doküman değişikliği için çalıştırılmadı; başarılı workflow uygulaması iddia edilmiyor. |
| Güncel depo karşılaştırması | 14 Ekim: GitHub `main` (`526ab09`) ve indirilen güncel kaynaklar incelendi; `oguzhan_feat` başlangıçta `15d8cdc`, 38 commit geride. Güncel kararlar bu taslağa işlendi. |
| PR ve belge onayı | Bağlantı ve inceleyen kişinin kararı bekleniyor. |
| GitHub Project | Kanıt bağlantısı henüz eklenmedi; Emirhan ile W1-04 ve devreden iş kaydı üzerinden takip edilecek. Tarihsel `BLK-01` durumunun güncelliği doğrulanmadı. |

Kapanış için beklenen kanıtlar:

- [ ] Oğuzhan'ın içerik incelemesi ve varsa düzeltmeleri.
- [ ] Efe/ilgili sorumluların kaynak çelişkileri ve devreden işler için karar veya takip kaydı.
- [ ] `oguzhan_feat` → `main` PR bağlantısı ve insan incelemesi.
- [ ] Emirhan ile Project işine eklenen kabul/kanıt bağlantısı.

Bu kanıtlar [personel planındaki tamamlanma ölçütüne](../PERSONEL_PLAN.md) göre değerlendirilene kadar ilk hafta hedefi tamamlanmış olarak işaretlenmez. 11 Ekim tarihli kapanış raporu tarihsel kayıt olarak korunur.

İkinci hafta ayrıntıları ve güncel karar/kanıt kaydı: [WEEK_02_WORKFLOW.md](WEEK_02_WORKFLOW.md).


## 9. Oğuzhan'ın içerik kabulü — 16 Ekim 2026

**Karar sahibi:** Oğuzhan Yıldırtan. Oğuzhan, 16 Ekim 2026 tarihli çalışma konuşmasında bu belgedeki beş aday durumu, sekiz olay, insan karar yetkisi ve açık kararların kapsamını içerik olarak kabul etti. Bu kayıt, §8'deki "Oğuzhan'ın içerik incelemesi" maddesini karşılar; 11 Ekim tarihli tarihsel kapanış raporunu geriye dönük değiştirmez.

**Kabul sınırı:** Efe'nin kaynak/API ve yetki incelemesi, Umut'un test incelemesi, GitHub Project kanıt bağlantısı, PR'daki insan incelemesi ve takım analiz teslimi ayrı işlerdir. Bu kabul, çalışan workflow veya tamamlanmış 1. hafta takım kabulü iddiası değildir. 2. hafta için görüşmeci ataması ve bildirim tercihleri [güncel karar kaydında](WEEK_02_WORKFLOW.md) tutulur.
