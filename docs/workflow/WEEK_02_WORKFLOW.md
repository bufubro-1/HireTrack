> **Güncelleme — 16 Ekim 2026:** Oğuzhan §3 geçiş kuralını kabul etti; kapsam ve açık ekip incelemeleri §11’dedir. Aşağıdaki 14 Ekim kayıtları bu güncelleme ile birlikte okunmalıdır.

# Oğuzhan — 2. hafta workflow analizi ve inceleme kaydı

**Sahip:** Oğuzhan Yıldırtan — workflow ve kritik yol risk takibi  
**Dönem:** 12–18 Ekim 2026; kayıt tarihi: 14 Ekim 2026  
**Durum:** Ekip incelemesine hazır taslak; uygulama veya haftalık kabul tamamlandı iddiası yok.  
**Hazırlama desteği:** Codex; kullanıcı kararları aşağıda kapsamlarıyla kaydedildi.

## 1. Görev, kaynak ve teslim sınırı

[Personel planının](../PERSONEL_PLAN.md) 2. hafta satırına göre bu çıktı pipeline geçişlerini, scorecard atamasını ve bildirim olaylarını tanımlar. İlk haftadan devreden kapsam, beş durum ve sekiz olay [WEEK_01_SCOPE.md](WEEK_01_SCOPE.md) içindedir. [Tarihsel kapanış raporu](../reports/WEEK_01_CLOSURE_REPORT.md) değiştirilmez.

İncelenen kaynak sürümü: GitHub `main`, [526ab09](https://github.com/bufubro-1/HireTrack/commit/526ab09cce57e0356d5ff224c9b6bc49fddd5fa9). Çalışma klasörü ZIP kopyasıdır; Git geçmişi yoktur. GitHub karşılaştırmasında `oguzhan_feat`, `15d8cdc` üzerinde ve `main` gerisinde 38 commit olarak görüldü. Bu kayıt bir `git fetch` veya yerel test çalıştırma iddiası değildir.

- Ürün sınırı: [Charter](../CMPE331/CHARTER.md); davranış: [gereksinimler v1.0.1](../REQUIREMENTS.md), [UC-04/05/08](../requirements/USE_CASES.md).
- Yetki ve veri: [ANALYSIS.md §3–5](../ANALYSIS.md), [OpenAPI](../../api/openapi.yaml), [Efe W2-D01–D05](../WEEK_02_EFE.md).
- Ders: [syllabus](../CMPE331/syllabus.md), analiz raporu **18 Ekim 23:59**. Aşağıdaki davranış modeli workflow katkısıdır; takımın domain modeli, E-R diyagramı ve bütünleşik analiz raporunun tamamı değildir. PDF dönüşümü ve Learn teslimi insan sorumludadır.
- Ortak plan: [PERT/Gantt](../PERT_GANTT_PLAN.md) B faaliyetinde Efe/Oğuzhan/QA analizi, pazar günleri Oğuzhan'ın kritik yol risk takibi vardır.

| İş | Bu çıktıda inceleme kanıtı | Kabul için kalan |
|---|---|---|
| W2-O01 — Durum/geçiş kuralları | §3: 25 durum çifti; §4: yetki ve işlem akışı | Oğuzhan/Efe kural kabulü, Umut senaryo incelemesi |
| W2-O02 — Scorecard ataması | §5: roller, kapsam, tekrar/yeniden atama | Administrator yetki çelişkisi ve şema kararları |
| W2-O03 — Bildirim olayları | §6: tetikleyici, alıcı, içerik ve hata akışı | Oğuzhan/Emirhan sağlayıcı ve retry kararı; Efe veri incelemesi |
| W2-O04 — W1 devri ve ortak inceleme | W1 belgesi; §4 W2-D01 kaynak incelemesi | İnsan içerik incelemesi ve PR kanıtı |
| W2-O05 — Risk/takvim ve analiz katkısı | §7–9: davranış modelleri, QA bağlantısı, risk sahipleri | Project bağlantısı, takım raporuna entegrasyon ve pazar kontrolü |

## 2. Kararların kapsamı

**Mevcut baz:** Efe W2-D01 uyarınca recruiter ve ilgili başvuruya yetkili hiring manager insan geçişlerini başlatabilir. Administrator, interviewer, candidate ve AI/servis başlatamaz. AI sonucu ve PDF hatası pipeline durumunu değiştirmez.

**Oğuzhan beyanı, 14 Ekim 2026:** Bu çalışma konuşmasında aşağıdaki ileri yönlü geçiş tablosunun **ekip incelemesine sunulacak öneri olarak** hazırlanmasını uygun buldu. Bu beyan nihai ürün kuralı veya Efe/QA onayı değildir. Oğuzhan ayrıca “PM Efe; bende workflow ve risk takibi var” diye görev paylaşımını teyit etti. Charter §2'nin eski PM satırı için Efe ile belge hizalaması gerekir.

Bu belgedeki **öneri** ifadeleri mevcut API davranışı değildir. Uygulamadan önce kabul edilen kurallar gereksinim/use case, analiz, OpenAPI ve testlere birlikte işlenmelidir. Yeni HTTP alanları/endpointleri bu belgeyle devreye girmez.

## 3. Pipeline geçiş tablosu — öneri

Başlangıç `Applied`; `Offer` ve `Rejected` bu öneride terminaldir. Yeniden açma ve aşama atlama kapsam dışıdır. `Offer`, sözleşme imzalandı veya işe giriş tamamlandı anlamına gelmez.

| Mevcut durum → hedef | Applied | Screened | Technical Interview | Offer | Rejected |
|---|---|---|---|---|---|
| Applied | Ret | İzin | Ret | Ret | İzin |
| Screened | Ret | Ret | İzin | Ret | İzin |
| Technical Interview | Ret | Ret | Ret | İzin | İzin |
| Offer | Ret | Ret | Ret | Ret | Ret |
| Rejected | Ret | Ret | Ret | Ret | Ret |

**İzin:** Kimliği doğrulanmış yetkili insan, kaynak kapsamı doğrulaması ve geçerli güncel durum gerekir. **Ret:** Yetkili kullanıcı için kural hatası `422`; durum/audit başarı kaydı/bildirim yaratılmaz. Yetkisiz kullanıcı önce yetki kontrolünden geçemediği için `403` (kayıt varlığını gizleyen kapsam politikasında `404`) alır; geçiş matrisi bilgi sızdırmak için kullanılmaz.

- `Applied → Screened`: İnsan ön incelemesi; AI değerlendirmesinin tamamlanması veya belli skor zorunluluğu yoktur.
- `Screened → Technical Interview`: İnsan görüşme aşamasını başlatır; görüşmeci ataması bu aşamaya girdikten sonra yapılır. Önceden atama koşulu döngüsel bağımlılık yaratmamalıdır.
- `Technical Interview → Offer`: İnsan kararı; scorecard incelemesi destekleyicidir. Asgari scorecard sayısı/puan eşiği mevcut kaynaklarda yoktur, burada zorunluluk icat edilmez.
- İlk üç aşamadan `Rejected`: İnsan kararı; düşük AI skoru veya parse hatası otomatik tetikleyici değildir.
- Aynı duruma yeni geçiş isteği `422`; istemci tekrar gönderiminin aynı işlem olarak tanınacağı idempotency sözleşmesi ayrı karardır. Yeni geçiş gibi ele alınıp çift bildirim yaratılmamalıdır.
- `reason` mevcut sözleşmede isteğe bağlıdır. Zorunlu ret nedeni veya adayın göreceği serbest metin kuralı eklenmez; iç neden e-postaya kopyalanmaz.

```mermaid
stateDiagram-v2
    [*] --> Applied
    Applied --> Screened: yetkili insan
    Applied --> Rejected: yetkili insan
    Screened --> TechnicalInterview: yetkili insan
    Screened --> Rejected: yetkili insan
    state "Technical Interview" as TechnicalInterview
    TechnicalInterview --> Offer: yetkili insan
    TechnicalInterview --> Rejected: yetkili insan
    Offer --> [*]
    Rejected --> [*]
```

## 4. W2-D01 incelemesi ve kaynak kapsamı

**Kaynak inceleme bulgusu:** Güncel gereksinimler, UC-04, ANALYSIS §4–5 ve OpenAPI transition açıklaması recruiter/ilgili hiring manager kuralında hizalıdır. İlk hafta kopyasındaki administrator geçiş çelişkisi giderilmiştir. Bu teknik belge incelemesi, Oğuzhan'ın bütün çıktı için nihai insan kabulü veya çalışan RBAC testi yerine geçmez.

| Aktör | Transition | Kanıt/kapsam |
|---|---|---|
| Recruiter | İzinli durum çiftlerinde evet | Geçerli insan oturumu; başvuru erişim yetkisi backend tarafından doğrulanır |
| Hiring manager | Yalnız ilgili başvuruda | Sunucu tarafında ilan/başvuru ile yetkili kullanıcı ilişkisinin doğrulanması |
| Administrator | Hayır | Operasyonel okuma veya rol yönetimi geçiş izni vermez |
| Interviewer / candidate | Hayır | Atama veya aday own-read belirteci transition izni vermez |
| AI/PDF/bildirim servisi | Hayır | Servis işlemleri hiçbir pipeline geçişi başlatmaz |

**Kaynak kapsamı önerisi:** Başvurunun `job_id` değeri sunucudan okunur; manager’ın bu ilana atanmış yetkili kullanıcı olduğunu kanıtlayan ilişki sunucudan doğrulanır. İstek gövdesindeki rol, `actor_id` veya istemcinin “atanmış” beyanı kanıt değildir. İlişkinin saklama şeması Efe ile, atama yönetimi Emirhan ile netleştirilmelidir. Filtreleme veya frontend'de buton gizleme backend yetkisi yerine geçmez.

**İşlem tutarlılığı önerisi:** Yetki ve güncel durum doğrulandıktan sonra geçiş, audit ve bildirim olayının kalıcı kaydı birbirinden kopmamalıdır. Eşzamanlı istekler eski durum üzerinden iki kez başarılı olmamalı; Efe koşullu yazma/sürümleme ve outbox stratejisini belirlemelidir. Yarış çatışması ve idempotency için HTTP yanıtı mevcut OpenAPI'de kesinleşmediğinden `409` gibi yeni bir yanıt burada onaylanmış sayılmaz.

```mermaid
flowchart TD
    A[Insan gecis istegi] --> B{Kimlik gecerli mi?}
    B -->|Hayir| C[401; degisiklik yok]
    B -->|Evet| D{Rol ve kaynak yetkili mi?}
    D -->|Hayir| E[403 veya kapsam gizleyen 404; degisiklik yok]
    D -->|Evet| F{Guncel durumdan hedefe izin var mi?}
    F -->|Hayir| G[422; degisiklik yok]
    F -->|Evet| H[Gecis, audit ve bildirim olayini tutarli kaydet]
    H --> I[Insana guncel durumu goster]
    H --> J[Bildirim isleyicisi]
    J --> K{Saglayici sonucu}
    K -->|Basari| L[Teslim durumunu kaydet]
    K -->|Gecici hata| M[Retry planla; pipeline durumunu koru]
    K -->|Kalici hata| N[Basarisizligi gorunur kil; pipeline durumunu koru]
```

Başarısız yazma, kısmi audit/outbox ve yarış senaryoları için kabul testleri §8'de planlanmıştır; diyagram bir veritabanı transaction uygulaması iddiası değildir.

## 5. Görüşmeci ataması ve scorecard

**Baz:** FR-12–14 ve UC-05'e göre `Technical Interview` durumunda bir veya daha fazla görüşmeci atanır. Yalnız atanmış görüşmeci puanlar ve yazılı geri bildirim gönderir; yetkili recruiter ve manager gönderimleri inceler. Eksik puan/geri bildirim `422`, atanmamış görüşmeci `403`, kimliksiz erişim `401`.

**Çözümlenmemiş kaynak farkı — W2-O-D02:** ANALYSIS §4 genel tablosu administrator'a “Interviewer ata; scorecard incele” için evet der; §4.1 R/M atama-inceleme ve I gönderimini yazar; UC-05 atayan aktör olarak recruiter'ı belirtir. Efe/Oğuzhan ilgili satırları kesinleştirmeden administrator veya manager atama yetkisi uygulama kuralı olarak kabul edilmez. Recruiter ataması ortak tanımlı senaryodur; manager'ın inceleme yetkisi FR-14'te açıktır.

Aşağıdaki ayrıntılar **öneridir**:

| İşlem | Önkoşul ve sonuç | Hata/özel durum |
|---|---|---|
| Atama | Başvuru Technical Interview; aktif interviewer hesabı; yetkili atayan; assignment ref, application ref, interviewer ref, atayan ve zaman | Yanlış aşama `422`; yetkisiz aktör `403`; aynı aktif atama ikinci kez yaratılmaz |
| Scorecard gönderimi | Aktif atama + hâlâ Technical Interview; yapılandırılmış puanlar ve boş olmayan feedback; sunucu gönderim zamanı | Kaldırılmış atama `403`; geçersiz alan/aşama `422`; gönderim durum geçişi yaratmaz |
| İnceleme | Yetkili recruiter veya ilgili manager; gönderim zamanı, görüşmeci, puan ve feedback | Candidate ve AI servisine inceleme yetkisi verilmez; interviewer başka görüşmecinin formunu görmez |
| Yeniden atama | Yetkili atayan eski atamayı pasifleştirir, yenisini oluşturur; kim/ne zaman bilgisi audit edilir | Eski görüşmecinin sonraki yazma hakkı kapanır; önceki gönderim sessizce silinmez |
| Tekrar gönderim/düzeltme | Bir aktif atama başına bir gönderim önerilir; düzeltme gerekirse sürümlü revizyon kararı gerekir | Sessiz overwrite yok; nihai tekrar/çatışma HTTP yanıtı API tasarımında belirlenir |

Puan kriterlerinin adları, sayısal ölçeği ve sınırları henüz kararlaştırılmadı. Rastgele 1–5 aralığı veya “ortalama puan ≥ x ise teklif” kuralı eklenmez. Scorecard/assignment endpointleri ve JSON şemaları OpenAPI'de yoktur; Oğuzhan/Efe 3. hafta sözleşmesine aktarır, Barkın formu ve Umut testleri aynı şemaya bağlar. Saklama/silme süresi Efe/Emirhan R-02 kararıdır.

## 6. Bildirim olayları ve teslim politikası

**Baz:** FR-15/18 ve UC-08; insanın yetkili geçişinden sonra alıcı, geçiş referansı, teslim durumu ve zaman kaydedilir. Bildirim hatası tamamlanmış insan kararını geri almaz. AI'nın tavsiyesi tek başına aday kararı bildirimi oluşturmaz.

**Öneri:** §3'teki altı izinli geçişin tümü ilgili değişikliktir. Böylece mevcut BDD'deki `Applied → Screened` bildirimi korunur.

| Olay | Alıcı / adayın göreceği içerik | Sınır |
|---|---|---|
| Applied → Screened | Başvurunun doğrulanmış iletişim kanalındaki aday; ön değerlendirme aşaması bilgisi | Skor, prompt ve iç neden yok |
| Screened → Technical Interview | Aynı aday; görüşme aşamasına geçiş | Toplantı tarihi/linki mevcut değilse uydurulmaz |
| Technical Interview → Offer | Aynı aday; yetkili insanın kaydettiği teklif aşaması | Maaş, sözleşme veya bağlayıcı teklif metni üretilmez |
| İlk üç aşama → Rejected | Aynı aday; insanın kaydettiği süreç sonucu | AI gerekçesi veya scorecard içeriği yok |
| Yetkisiz/geçersiz geçiş | Bildirim yok | Başarı olayı da yok |
| PDF/AI sonucu, atama veya scorecard | Bu kapsamda aday durum bildirimi yok | Ayrı operasyonel bildirim ihtiyacı ayrıca kararlaştırılır |

**Asgari olay kaydı önerisi:** `event_id`, başvuru ve başarılı geçiş referansı, alıcı referansı, şablon sürümü, teslim durumu, oluşma/güncelleme zamanı, deneme sayısı; gerektiğinde güvenli hata sınıfı ve sağlayıcı mesaj referansı. Audit'e alıcı e-postası veya tam mesaj kopyası eklenmez. Bunlar tasarım alanlarıdır; çalışan DB şeması değildir.

**Tekrar ve hata önerisi:** Kalıcı outbox olayı commit sonrası işlenir. Aynı geçiş/alıcı/şablon için tek olay anahtarı kullanılır. Geçici timeout, rate-limit veya servis hatasında kontrollü retry; kalıcı adres/şablon hatasında başarısız durum ve yetkili operasyonel görünürlük gerekir. Azami deneme, backoff süresi, sağlayıcı webhook doğrulaması ve saklama süresini Emirhan ile belirlemeden sayısal değer atanmaz. Sağlayıcının kabulü adayın aldığı/okuduğu anlamına gelmez; `accepted` ile doğrulanmış `delivered` ayrılmalıdır. Yanıt kaybı tekrarında sağlayıcı idempotency desteği değerlendirilir; “exactly once e-posta” garantisi verilmez.

**W2-O-D03 kaynak farkı:** Personel planı SendGrid der; ANALYSIS R-04 ve Efe R-04 sağlayıcı/teslim politikasını açık bırakır. SendGrid planlanan adaydır; ortak karar/altyapı doğrulaması henüz yoktur. Oğuzhan/Emirhan sağlayıcı ve retry kararını, Efe olay saklama yaklaşımını kaydetmelidir.

## 7. Scorecard davranış modeli

```mermaid
flowchart TD
    A[Yetkili recruiter atama ister] --> B{Technical Interview ve uygun interviewer?}
    B -->|Hayir| C[Istegi reddet; atama yaratma]
    B -->|Evet| D[Atamayi ve audit izini kaydet]
    D --> E[Interviewer formu gonderir]
    E --> F{Aktif atama ve uygun asama?}
    F -->|Hayir| G[Yetki veya asama hatasi]
    F -->|Evet| H{Puanlar ve feedback gecerli mi?}
    H -->|Hayir| I[422; form duzeltmesi]
    H -->|Evet| J[Scorecard ve audit kaydi]
    J --> K[Yetkili recruiter veya ilgili manager inceler]
    K --> L[Pipeline ayni kalir; gecis icin ayri insan istegi gerekir]
```

Atama yetkisi genişlemesi W2-O-D02 kararına bağlıdır. Şema doğrulaması da puan alanları kararlaştırıldıktan sonra somutlaştırılır.

## 8. Kabul senaryoları ve QA bağlantısı

Umut'un [WeekTwoTraceability.md](../qa/WeekTwoTraceability.md) kaydındaki UC-04, UC-05 ve UC-08 için **15 senaryo pending** durumundadır; çalışan test değildir. Mevcut [pipeline](../../backend/tests/bdd/features/pipeline.feature), [scorecards](../../backend/tests/bdd/features/scorecards.feature) ve [notifications](../../backend/tests/bdd/features/notifications.feature) dosyaları korunur. Aşağıdaki ilaveler Umut ile uygulama/test sözleşmesine dönüştürülecek kabul örnekleridir; çalıştırıldı veya PASS denmez.

| ID / gereksinim | Sentetik senaryo ve gözlenebilir beklenti | Mevcut kanıt / gereken ek |
|---|---|---|
| WF-A01 / FR-09,10,18 | Yetkili recruiter Applied → Screened: durum değişir; actor, zaman, önceki/sonraki durum audit edilir | pipeline ilk senaryo; pending |
| WF-A02 / FR-09 | §3'teki 25 çiftin altısı izinli, 19'u `422`; ret durumunda state/audit başarı olayı/bildirim değişmez | Matris tabanlı örnekler eklenmeli; mevcut “invalid” soyut |
| WF-A03 / FR-10,16 | Relevant manager izinli geçiş yapar; başka ilana atanmış manager `403` veya kararlaştırılmış gizleyici `404` alır | Kaynak kapsamı fixture ve testleri eklenmeli |
| WF-A04 / FR-10,16 | Administrator, interviewer, candidate ve AI tüm izinli çiftlerde engellenir; Offer ve Rejected özel olarak kapsanır | AI ret ve unauthorized offer var; rol×geçiş matrisi eksik |
| WF-A05 / FR-12,18 | Recruiter Technical Interview için iki farklı interviewer atar; aynı aktif atama çoğalmaz | scorecards ilk senaryoya çoklu/tekrar eklenmeli |
| WF-A06 / FR-13,16 | Atanmamış/ataması kaldırılmış interviewer yazamaz; eksik feedback/puan `422`; geçerli gönderim audit edilir | Temel senaryolar var; kaldırma ve sınır değerler eksik |
| WF-A07 / FR-14,16 | Relevant reviewer gönderimleri görür; ilgisiz manager ve aday göremez; başka interviewer formu sızmaz | Rol/kapsam okuma testleri eklenmeli |
| WF-A08 / FR-15,18 | Her izinli geçiş tek aday bildirim olayı üretir; iç reason, ham prompt, AI rationale ve scorecard içermez | notifications temel senaryoları; altı geçişe genişletilmeli |
| WF-A09 / FR-15 | Sağlayıcı timeout/tekrar teslim: pipeline sabit kalır, olay izlenebilir; provider kabulü delivered diye sunulmaz | Mevcut retry senaryosu; belirsiz sonuç ve dedup eklenmeli |
| WF-A10 / FR-09,18 | Aynı eski durum üzerinden iki yarışan istek en fazla bir başarılı geçiş yaratır; audit/outbox kısmi kaybı tespit edilir | Efe tutarlılık sözleşmesi + Umut hata enjeksiyonu gerekli |
| WF-A11 / NFR-06 | PDF/AI hatası mevcut başvuruyu/insan scorecard'ını korur; otomatik Offer/Rejected yok | AI testleriyle ortak fixture; Kaan/QA incelemesi |

Tüm fixture'lar sentetik olmalı. Gerçek özgeçmiş, aday e-postası, token ve sağlayıcı ham yanıtı kullanılmaz. Performans eşiği bu belgede uydurulmaz; Umut/Emirhan R-05'e bağlıdır.

## 9. Risk, bağımlılık ve karar takibi

| ID | Etki ve kaynak | Sahip / hedef | Kapanış kanıtı |
|---|---|---|---|
| W2-O-D01 | Geçiş matrisi ürün bazına alınmadı; testte “invalid” belirsiz | Oğuzhan + Efe, Umut incelemesi; 18 Ekim analiz tesliminden önce | Kabul edilen matrisin gereksinim/UC/analiz/API/test bağlantıları |
| W2-O-D02 | Administrator/manager atama yetkisi kaynaklar arasında farklı | Efe + Oğuzhan; API uygulamasından önce | ANALYSIS §4/4.1, UC-05, OpenAPI aynı kuralı söyler |
| W2-O-D03 / R-04 | Sağlayıcı ve retry politikası açık; kayıp/çift bildirim | Oğuzhan + Emirhan, Efe veri incelemesi; workflow tasarımı | Sağlayıcı, retry, outbox/dedup ve hata kabul kaydı |
| W2-O-D04 / W2-R08 | Relevant ilişkisinin saklama/denetim şekli açık | Efe + Oğuzhan; transition uygulamasından önce | Yetkili/ilgisiz manager testleri ve kaynak ilişkisi şeması |
| W2-O-D05 / W2-R10 | PROJECT_PLAN ile PERT/Gantt tarih/kritik yol uyumsuzluğu | Efe + Oğuzhan; 18 Ekim pazar kontrolü | Kanonik takvim kararı ve planların aynı tarihleri göstermesi |
| W2-O-D06 | Charter PM satırı güncel görev paylaşımını yansıtmıyor | Efe; Oğuzhan'ın 14 Ekim beyanıyla karşılaştırma | Charter/personel planı hizalaması; kullanıcı beyanı §2 |
| W2-O-D07 | Puan şeması, düzeltme ve atama yaşam döngüsü belirsiz | Oğuzhan + Efe; Barkın/Umut incelemesi; 3. hafta sözleşmesi | Şema, sınır testleri ve UI eşlemesi |
| W2-O-D08 | BDD tanımları var, workflow çalışır kanıtı yok | Efe uygulama, Umut otomasyon; personel planındaki geliştirme/test haftaları | Gerçek endpoint/fixture ve test sonuçları |
| W2-O-D09 | Bu katkı tek başına takım analiz teslimini tamamlamaz | Efe koordinasyon; 18 Ekim | Domain + E-R + anlamlı davranış modelleri + MD rapor + PR/insan inceleme ve insan PDF teslimi |

**Pazar kontrolü — planlanan 18 Ekim:** Oğuzhan B faaliyetinin workflow kararları, Efe API/kapsam bağımlılıkları ve Umut test belirsizliklerini değerlendirir; gecikme riskini Emirhan'ın yönettiği Project'e kabul/kanıt bağlantısıyla taşır. Bu kontrol 14 Ekim itibarıyla gerçekleşmiş sayılmaz. W2-R10 için sorumlu karar olmadan takvimlerden biri sessizce seçilmez.

## 10. Doğrulama ve inceleme teslimi

Bu değişiklik yalnız analiz dokümanıdır; uygulama/API veya mevcut BDD dosyaları değiştirilmez. Testlerin varlığı, commit veya merge kabul kanıtı sayılmaz.

- Kaynak karşılaştırması: 14 Ekim güncel main kaynakları, W2-D01–D05 ve Umut'un üç ilgili BDD dosyası incelendi.
- Yerel kontrol: `python3 output/oguzhan-week2/validate_docs.py`; bağlantı hedefleri güncel main kopyası + bu iki yeni dosya üzerinden, 25 geçiş hücresi (6 izin/19 ret), sekiz W1 olay kimliği, Markdown blokları ve çatışma işaretleri kontrol edilir. 14 Ekim sonucu: PASS, çıkış 0; iki dokümanda 27 göreli bağlantı, 25 hücre, sekiz olay ve üç diyagram kaynak bloğu doğrulandı. Kontrol scripti yerel hazırlık paketindedir; uygulama test paketi değildir.
- Uygulama testleri: çalıştırılmadı; işlevsel başarı iddiası yok. Diyagramların kaynak kontrolü görsel render doğrulaması değildir.
- GitHub Project: iş bağlantısı/erişim henüz doğrulanmadı; Emirhan'a aktarılacak risk/kanıt maddeleri §9'dadır. Project güncellendi veya kişiye mesaj gönderildi iddiası yoktur.
- İnsan kabulü: Oğuzhan yalnız geçiş önerisiyle ilerlemeyi ve görev paylaşımını teyit etti; tüm belgenin son incelemesi, ortak kararlar ve PR incelemesi açık.

Kapanış için Oğuzhan içerik incelemesi, Efe yetki/kapsam incelemesi, Emirhan bildirim politikası, Umut kabul örnekleri ve Project kanıt bağlantısı birlikte izlenmelidir. `oguzhan_feat → main` PR insan incelemesine sunulur; otomatik merge bu çıktının parçası değildir.

## 11. Oğuzhan geçiş kuralı kabulü — 16 Ekim 2026

**Karar sahibi:** Oğuzhan Yıldırtan. **İlgili iş:** W2-O01 / W2-O-D01; FR-09–10 ve UC-04.

Oğuzhan, 16 Ekim 2026 tarihli çalışma konuşmasında §3 geçiş önerisini açıkça kabul etti:

- İleri akış: `Applied → Screened → Technical Interview → Offer`.
- `Applied`, `Screened` ve `Technical Interview` durumlarının her birinden `Rejected` durumuna geçiş izinlidir.
- Geri dönüş, aşama atlama ve `Offer` / `Rejected` sonrasında yeniden açma yoktur. Başlangıç `Applied`; `Offer` ve `Rejected` terminaldir.
- Mevcut yetkili insan karar sınırı korunur; AI hiçbir pipeline geçişi başlatamaz.

**Kabul sınırı:** Bu kayıt yalnız Oğuzhan’ın durum geçişleri tercihinin kabulüdür. Efe’nin ortak ürün/API kabulü, Umut’un QA incelemesi, kaynak kapsamı modeli, HTTP/idempotency ayrıntıları, scorecard atama yetkisi/şeması ve bildirim sağlayıcı/retry politikası için onay vermez. Uygulama veya test başarısı iddiası değildir.

**Güncel takip:** W2-O01 için Oğuzhan’ın geçiş tercihi kaydedildi; Efe kural/kapsam incelemesi, Umut kabul senaryoları ve gereksinim–UC–analiz–OpenAPI–test hizalaması açıktır. W2-O-D01 ve haftalık kabul bütünüyle kapatılmaz. §1, §2 ve §10’daki 14 Ekim kabul bekleme kayıtları bu dar kapsamlı karar açısından bu bölümle güncellenir; diğer açık işler korunur.

**Kaynak ve teslim kontrolü — 16 Ekim:** GitHub karşılaştırmasında `oguzhan_feat` (`02ce3fd`) ile `main` arasında 17 commit / 13 dosya farkı görüldü; `6e78f51` commit’i workflow katkısını zaten `main`e almıştır. Bu dosyanın son içerik commit’i `02ce3fd` olarak doğrulandı. Yeni kayıt güncel `main` üzerinden ayrı feature branch/PR ile incelemeye sunulmalıdır; merge tek başına insan kabulü değildir.

[Analiz raporu PR #5](https://github.com/bufubro-1/HireTrack/pull/5) için davranış modelleri, rapordaki diyagramlar, UI mockup’ları ve MongoDB/E-R uyumu hakkında değişiklik talebi görünmektedir. Ardından `9022603` düzeltme commit’i eklenmiştir; yeniden kabul doğrulanmadı. Bu belgedeki yardımcı akış diyagramları tek başına dersin BPD/DFD teslim şartının karşılandığı anlamına gelmez. Efe ile rapor entegrasyonu ve insan incelemesi takip edilmelidir.

**Doğrulama kapsamı:** Geçiş matrisi değiştirilmedi. Yerel kaynakta Python standart kütüphanesiyle 25 durum çifti, 6 izin ve 19 ret doğrulandı (PASS). Bu değişiklik karar/inceleme kaydıdır; runtime testleri çalıştırılmadı. Project kabul/kanıt bağlantısı henüz güncellenmedi.


## 12. Oğuzhan'ın atama ve bildirim tercihleri — 16 Ekim 2026

**Karar sahibi:** Oğuzhan Yıldırtan. Oğuzhan, 16 Ekim 2026 tarihli çalışma konuşmasında aşağıdaki iki workflow tercihini açıkça kabul etti:

1. **W2-O02 / W2-O-D02 — Görüşmeci ataması:** `Technical Interview` aşamasındaki başvuruya görüşmeciyi yalnız yetkili **recruiter** atayabilir. Hiring manager, administrator, interviewer, candidate ve AI/servis atama başlatamaz. Atanmış interviewer yalnız kendi scorecard'ını gönderir; recruiter ve ilgili hiring manager'ın mevcut inceleme kapsamı korunur. Bu tercih [UC-05](../requirements/USE_CASES.md) ile uyumludur; [ANALYSIS §4 ve §4.1](../ANALYSIS.md) arasındaki administrator/manager atama çelişkisi için Efe'nin ortak ürün/API kabulü hâlâ gereklidir.
2. **W2-O03 / W2-O-D03 — Aday durum bildirimi:** §3'teki **altı izinli insan geçişinin tamamı** tek bir aday durum bildirim olayı üretir: ileri yöndeki üç geçiş ile ilk üç aşamadan `Rejected` geçişleri. Yetkisiz veya kural dışı istek, PDF/AI sonucu, interviewer ataması ve scorecard gönderimi aday durum bildirimi üretmez. Aday mesajına AI skoru, prompt, iç ret gerekçesi veya scorecard içeriği girmez. Emirhan'la sağlayıcı, retry, dedup, şablon ve teslim durumu; Efe'yle olay saklama/outbox kararı hâlâ açıktır.

**Kabul ve uygulama sınırı:** Bu iki kayıt Oğuzhan'ın workflow tercihleridir; Efe'nin yetki/veri/API, Emirhan'ın bildirim altyapısı ve Umut'un kabul testi incelemesi yerine geçmez. Mevcut OpenAPI'de scorecard/assignment endpointi yoktur; backend davranışı veya çalışır test değişmedi. W2-O02 ve W2-O03 tamamlandı diye işaretlenmez. Umut'la recruiter/manager/admin atama retleri ve altı geçişte tek bildirim olayı için sentetik kabul örnekleri hazırlanmalı; Efe kararından sonra gereksinimler, analiz, use case, OpenAPI ve testler aynı kuralı söyleyecek şekilde güncellenmelidir.

**1. hafta devri:** Oğuzhan, [WEEK_01_SCOPE.md §9](WEEK_01_SCOPE.md) içeriğini 16 Ekim'de kabul etti. Bu yalnız kişisel içerik incelemesi açığını kapatır; Project bağlantısı, PR incelemesi ve ortak takım kabulü açık kalır.


## 13. Oğuzhan'ın scorecard puan tercihi — 16 Ekim 2026

**Karar sahibi:** Oğuzhan Yıldırtan. Her tanımlı değerlendirme kriteri için
interviewer **1–5 arası tam sayı** puanı verir; scorecard'da **boş olmayan
yazılı geri bildirim/gerekçe** zorunludur. Eksik kriter puanı, aralık dışı veya
tam sayı olmayan puan ve boş geri bildirim geçersizdir. Puan, AI sonucuyla
birleştirilerek otomatik `Offer` veya `Rejected` kararı üretmez.

Bu tercih yalnız puan biçimi ve yazılı gerekçe zorunluluğunu belirler.
Kriterlerin adları ve sayısı, her kriter için ayrı gerekçe gerekip gerekmediği,
puanların birleştirilmesi, gönderim sonrası düzeltme/sürümleme, atama yaşam
döngüsü ve veri saklama süresi Efe'nin ürün/API/veri incelemesi ile Barkın ve
Umut'un arayüz/test incelemesinde açık kalır. Karar, mevcut
[FR-13–14](../REQUIREMENTS.md) ve [UC-05](../requirements/USE_CASES.md)
için uygulama sözleşmesi önerisidir; OpenAPI veya çalışan backend değişikliği
değildir. Umut, sentetik 1 ve 5 sınır değerlerini ve 0, 6, kesirli, eksik puan
ile boş geri bildirim retlerini kabul testine bağlamalıdır.
