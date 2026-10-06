# HireTrack — Gereksinim Mühendisliği Planı

**Sürüm:** 1.0  
**Tarih:** 06 Ekim 2026  
**Kapsam temeli:** [Proje Sözleşmesi](../CHARTER.md) ve [gereksinim tabanı](../REQUIREMENTS.md)

## Amaç

Bu plan, HireTrack MVP'sinin gereksinimlerinin nasıl tanımlanacağını,
doğrulanacağını, izleneceğini ve değiştirileceğini açıklar. AI değerlendirmesi
yalnız karar desteğidir; hiçbir gereksinim AI'ın aday reddi, teklif veya işe alma
kararını tek başına vermesine izin vermez.

## Teslimat yaklaşımı

| Çıktı | Konum | Sorumlu rol | Doğrulama |
|---|---|---|---|
| Proje kapsamı ve üst seviye FR/NFR'ler | `docs/REQUIREMENTS.md` | Product Owner / Backend | Charter kapsamı kontrolü |
| Ayrıntılı use case'ler | `docs/requirements/USE_CASES.md` | Backend, Workflow, QA | Ön koşul, akış ve kabul ölçütü incelemesi |
| Kabul testleri | `backend/tests/requirements/` | QA | Her UC için en az bir otomatik test |
| Gereksinim spesifikasyonu | `docs/reports/REQUIREMENTS_SPECIFICATION.md` | Product Owner / QA | İzlenebilirlik matrisi ve bağlantı kontrolü |

## Çalışma adımları ve kilometre taşları

| Adım | Hedef tarih | Çıktı | Tamamlanma ölçütü |
|---|---:|---|---|
| Kapsam ve paydaş teyidi | 06 Ekim | Charter ve temel gereksinimler | Kapsam dışı maddeler görünürdür |
| Use case ayrıntılandırma | 07–08 Ekim | UC-01…UC-06 | Her kayıtta aktör, ön koşul, ana/alternatif akış ve kabul ölçütü vardır |
| Kabul testi tasarımı | 08–09 Ekim | Beklenen-başarısız testler | Her UC en az bir testle eşlenmiştir |
| Spesifikasyon ve gözden geçirme | 10–11 Ekim | Markdown raporu | FR/UC/test bağlantıları ve açık kararlar kayıtlıdır |

Daha geniş geliştirme takvimi, bağımlılıklar ve kritik yol için
[PERT/Gantt planı](../PERT_GANTT_PLAN.md); ekip bazlı haftalık sahiplik için
[personel planı](../PERSONEL_PLAN.md) kullanılır.

## Roller ve gözden geçirme

| Rol | Sorumluluk |
|---|---|
| Product Owner | İş değeri, kapsam ve öncelik onayı |
| Backend/Data | API sözleşmesi, veri doğrulama ve RBAC uygulanabilirliği |
| Workflow Engineer | Pipeline geçişleri ve insan karar kontrolü |
| AI Pipeline | Advisory çıktı, belirsizlik ve audit sınırları |
| QA | Kabul ölçütleri, negatif senaryolar ve test izlenebilirliği |
| DevOps/Security | Gizli veri, erişim ve dağıtım NFR'leri |

Bir gereksinim, Product Owner ve en az bir teknik/QA gözden geçiricisi tarafından
onaylanmadan `Baseline` kabul edilmez.

## Değişiklik ve izlenebilirlik kontrolü

1. Değişiklik isteği; gerekçe, etkilenen FR/UC/test, sahip ve öncelik ile kayda alınır.
2. Charter kapsamına etkisi ve AI'ın insan denetimi kuralına uyumu değerlendirilir.
3. Kabul edilen değişiklik; use case, test ve spesifikasyon raporunda aynı dalda güncellenir.
4. Pull request, ilgili test sonucunu ve açık karar/riski içerir.

## Riskler ve kalite kapıları

| Risk | Önlem | Kalite kapısı |
|---|---|---|
| AI çıktısının karar gibi algılanması | Her akışta advisory etiketi ve insan aktör zorunluluğu | Offer/Rejected testleri AI kimliğiyle geçemez |
| Aday verisinin gereğinden fazla kaydı | Sentetik test verisi ve veri minimizasyonu | Resume, token ve gerçek aday verisi commit edilmez |
| Yetkisiz erişim | JWT/RBAC kabul senaryoları | 401/403 davranışı test edilir |
| Belirsiz iş akışı | Durum geçiş tablosu ve alternatif akışlar | Geçersiz geçiş 422 ile reddedilir |

## Başarı ölçütü

Teslim paketi, tüm use case'ler için testlenebilir kabul ölçütü ve en az bir
eşlenmiş test içerdiğinde; testlerin mevcut iskelette başarısız olması ise
uygulanacak davranışın henüz geliştirilmediğini görünür kıldığında tamamlanır.
