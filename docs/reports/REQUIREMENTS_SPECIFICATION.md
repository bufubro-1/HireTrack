# HireTrack — Gereksinim Spesifikasyonu

**Sürüm:** 1.0  
**Tarih:** 06 Ekim 2026  
**Durum:** Baseline — uygulama öncesi kabul spesifikasyonu

## 1. Amaç ve ürün sınırı

HireTrack; iş ilanlarını, aday başvurularını, görüşme değerlendirmelerini ve
kontrollü işe alım pipeline'ını yöneten AI destekli bir Applicant Tracking
System'dir. Sistem AI ile özgeçmişten yapılandırılmış bilgi ve iş uyumu
değerlendirmesi üretebilir; bu değerlendirme yalnızca recruiter/hiring manager
için karar desteğidir. AI hiçbir koşulda aday reddedemez, teklif veremez veya
işe alma kararı oluşturamaz.

Kapsam, [Project Charter](../CHARTER.md) ile sınırlıdır. Canlı video görüşmesi,
payroll/onboarding, SaaS faturalama ve otonom işe alma kararı kapsam dışıdır.

## 2. Paydaşlar

| Paydaş | Başlıca ihtiyaç |
|---|---|
| Candidate | Yayımlanmış ilana güvenli başvuru ve anlaşılır durum bilgisi |
| Recruiter | İlan, aday, pipeline ve AI-assisted değerlendirme yönetimi |
| Hiring Manager | Yetki kapsamındaki aday/scorecard kanıtlarını inceleme |
| Interviewer | Yalnız atandığı adaylar için yapılandırılmış değerlendirme |
| Administrator | Kullanıcı/rol yönetimi ve auditli operasyonel erişim |
| QA ve geliştirme ekibi | Testlenebilir, izlenebilir kabul ölçütleri |

## 3. Fonksiyonel gereksinim özeti

| Alan | Gereksinimler | Davranış özeti |
|---|---|---|
| İlan yönetimi | FR-01, FR-02 | Recruiter ilanı oluşturur, günceller, yayımlar ve kapatır; nitelikler korunur. |
| Başvuru/resume | FR-03–FR-05 | Candidate yayımlanmış ilana başvurur; yalnız doğrulanmış PDF kabul edilir; işlem hatası başvuruyu silmez. |
| AI değerlendirme | FR-06–FR-08 | Yapılandırılmış profil, job-fit, gap ve belirsizlik üretilir; sonuç advisory olarak etiketlenir. |
| Pipeline | FR-09–FR-11 | İnsan aktör izinli durum geçişi başlatır; listeleme yetki ve filtre kapsamına uyar. |
| Görüşme | FR-12–FR-14 | Atanmış interviewer scorecard gönderir; yetkililer inceler. |
| Bildirim/audit | FR-15, FR-18 | Geçiş bildirim olayı ve insan/AI işlem izleri kaydedilir. |
| Kimlik ve yetki | FR-16, FR-17 | JWT ve RBAC, korunan işlemleri 401/403 ile sınırlar. |

Gereksinimlerin ayrıntılı ve numaralı baseline'ı
[Requirements Definition Report](../REQUIREMENTS.md) içindedir.

## 4. İş kuralları ve kalite nitelikleri

1. Başvuru başarıyla oluşturulduğunda başlangıç durumu `Applied` olur.
2. Geçersiz pipeline geçişi `422` ile reddedilir; `Offer` ve `Rejected` için
   yetkili insan kimliği gerekir.
3. PDF/AI işleme hatası, başvuruyu veya önceki insan değerlendirmesini silmez;
   hata/belirsizlik görünür ve audit edilebilir kalır.
4. Aday verisi, resume, parola, JWT, sağlayıcı anahtarı veya ham AI promptu
   kaynak depoya konmaz. Test verisi sentetiktir.
5. Korunan API girdileri doğrulanır; kimliksizlik `401`, yetki eksikliği `403`
   ile sonuçlanır.
6. AI çıktısı advisory etiketi ve belirsizlik/anomali bilgisi taşır.

Bu kurallar NFR-02–NFR-07 ile birlikte veri doğrulama, RBAC, veri minimizasyonu,
hata gözlemlenebilirliği ve otomatik test hedeflerini karşılar.

## 5. Ayrıntılı use case artefaktı

[Use Case Tanımları](../requirements/USE_CASES.md), bu raporun davranış
spesifikasyonudur. Her UC; aktör, ön koşul, tetikleyici, ana akış, alternatif
akış ve kabul ölçütü içerir.

| UC | Başlık | Öncelikli değer |
|---|---|---|
| UC-01 | İş ilanı oluşturma ve yayınlama | Doğru ve yayımlanabilir iş ihtiyacı kaydı |
| UC-02 | Aday başvurusu ve PDF resume kabulü | Güvenli aday giriş noktası |
| UC-03 | AI-assisted değerlendirme görüntüleme | Açıklanabilir karar desteği |
| UC-04 | İnsan kontrollü pipeline geçişi | İnsan kontrolünün korunması |
| UC-05 | Görüşmeci atama ve scorecard gönderme | Yapılandırılmış görüşme kanıtı |
| UC-06 | Yetkili başvuru filtreleme | Rol kapsamına uygun aday görünürlüğü |

## 6. Gereksinim–test izlenebilirliği

| UC | FR/NFR | Otomatik kabul testi | Mevcut beklenen sonuç |
|---|---|---|---|
| UC-01 | FR-01, FR-02, FR-16, FR-18 | [`test_uc01_requisitions.py`](../../backend/tests/requirements/test_uc01_requisitions.py) | Başarısız — requisition endpointi henüz yok |
| UC-02 | FR-03–FR-05, FR-18 | [`test_uc02_applications.py`](../../backend/tests/requirements/test_uc02_applications.py) | Başarısız — application/upload endpointi henüz yok |
| UC-03 | FR-06–FR-08, FR-18, NFR-06 | [`test_uc03_assessments.py`](../../backend/tests/requirements/test_uc03_assessments.py) | Başarısız — assessment endpointi henüz yok |
| UC-04 | FR-09, FR-10, FR-15, FR-18 | [`test_uc04_pipeline.py`](../../backend/tests/requirements/test_uc04_pipeline.py) | Başarısız — workflow/RBAC henüz yok |
| UC-05 | FR-12–FR-14, FR-16 | [`test_uc05_scorecards.py`](../../backend/tests/requirements/test_uc05_scorecards.py) | Başarısız — assignment/scorecard endpointi henüz yok |
| UC-06 | FR-11, FR-16, NFR-02 | [`test_uc06_application_filters.py`](../../backend/tests/requirements/test_uc06_application_filters.py) | Başarısız — application list/RBAC henüz yok |

Bu testlerin ilk durumda başarısız olması bilinçlidir: henüz geliştirilmemiş
davranış için yürütülebilir kabul ölçütü (test-first) görevi görür. Mevcut health
endpoint testleri regresyon güvenliği için ayrı tutulur.

## 7. Açık kararlar ve kabul varsayımları

| Konu | Karar durumu | Sahip |
|---|---|---|
| PDF boyut limiti ve saklama süresi | Tasarım aşamasında belirlenecek | Backend/AI/DevOps |
| AI sağlayıcısı/modeli ve sayısal fit skoru | Adapter ile değiştirilebilir olacak | AI Pipeline |
| Bildirim sağlayıcısı ve teslim tekrar politikası | Workflow tasarımında belirlenecek | Workflow/DevOps |
| Sayısal performans eşiği | k6 kalite kapısından önce belirlenecek | QA/DevOps |

Bu açık kararlar, insan kontrolü, RBAC, auditability ve veri minimizasyonu
kurallarını zayıflatmayacak şekilde sonuçlandırılmalıdır.

## 8. Onay kriteri

Bu spesifikasyon, (a) her use case için yürütülebilir bir test bulunduğunda,
(b) testlerin gereksinimlere bağlandığında ve (c) uygulama değiştikçe aynı pull
request'te use case, test ve bu rapor güncellendiğinde kabul edilmiş sayılır.
