# Oğuzhan Yıldırtan — 3. hafta çalışma raporu

**Sahip:** Oğuzhan Yıldırtan — Workflow Engineer  
**Dönem:** 19–25 Ekim 2026  
**İlk plan tarihi:** 25 Ekim 2026 (gecikmiş başlangıç kaydı)  
**Son güncelleme:** 25 Ekim 2026  
**Durum:** Transition sözleşmesi ve kabul ölçütleri [PR #25](https://github.com/bufubro-1/HireTrack/pull/25) ile `main`e alındı; ortak ürün/API/QA kabulü ve çalışan uç nokta açık.

**Hafta başı branch eşitlemesi:** 25 Ekim'de GitHub karşılaştırmasında `oguzhan_feat` (`02ce3fd`) güncel `main` (`89c3175`) gerisinde 66 commit, ilerisinde 0 commit idi. `main` bu dalın doğrudan devamı olduğundan `oguzhan_feat` çatışmasız fast-forward ile `89c3175` commitine taşındı. Ardından `main...oguzhan_feat` karşılaştırması identical / 0 ahead / 0 behind döndü. ZIP klasöründe `.git` yoktur; yerel `git fetch` veya merge yapıldığı iddia edilmez. Eşitleme belge hazırlanmadan önce GitHub'da yapıldı.

## İşe başlamadan önce: plan

| Görev / gereksinim | Ayrıntılı iş adımları ve beklenen çıktı | Kabul ölçütü | Bağımlılık / ortak karar | Planlanan kontrol |
|---|---|---|---|---|
| W3-O01 / FR-09–11, FR-16, FR-18; UC-04 | Mevcut `POST /applications/{application_id}/transitions` taslağını beş durum, altı izinli geçiş, rol/kaynak ve hata sözleşmesine açmak | 25 durum çiftinin tamamı, 6 izin/19 ret; insan ve kaynak kapsamı; audit ve yan etki kuralları; belirsiz kararlar açık | Efe W2-D01 ve manager–ilan ilişkisinin kanıtı; Efe ürün/API incelemesi | Gereksinim–UC–analiz–OpenAPI satır karşılaştırması; Umut fixture ve API kabul örnekleri |
| W3-O02 / FR-12–15; UC-05/08 | Önceki hafta atama/scorecard/bildirim tercihlerinin durumunu ve devreden kararları kaydetmek | Yalnız kayıtlı Oğuzhan tercihi ile ortak onay ayrımı; Efe/Emirhan/Barkın/Umut bağımlılıkları | [PR #21](https://github.com/bufubro-1/HireTrack/pull/21) kapalı, birleşmemiş; R-04 ve atama yetki çelişkisi açık | [Ortak karar kuyruğu](../../decisions.md) ve kaynak belgelerle tutarlılık |
| W3-O03 / ders ve teslim | Kişisel haftalık kanıtı PR incelemesine sunmak | Gerçek kontrol sonucu, PR ve Project durumu kayıtlı; çalışan özellik iddiası yok | İnsan incelemesi ve Project erişimi | PR diff, bağlantılar ve CI sonucu |

Bu plan 25 Ekim'de yazılmıştır; 19–24 Ekim için geriye dönük tamamlanma iddiası değildir.

## Transition sözleşmesi — inceleme önerisi

**Kaynak baz:** [FR-09–11/16/18](../../REQUIREMENTS.md), [UC-04](../../requirements/USE_CASES.md), [ANALYSIS §4–5](../../ANALYSIS.md), [OpenAPI taslağı](../../../api/openapi.yaml) ve [2. hafta workflow kaydı](WEEK_02_WORKFLOW.md). Oğuzhan altı ileri geçişi 16 Ekim'de kendi workflow tercihi olarak kabul etti; [PR #21](https://github.com/bufubro-1/HireTrack/pull/21) bu ve atama/bildirim/puan tercihlerini kaydetti ancak **birleşmeden kapandı**. Efe'nin ortak ürün/API kararı ve Umut'un QA incelemesi bu kayıtlarla varsayılmaz. Aşağıdaki sınırlar uygulama önerisidir; mevcut backend yalnız sağlık ve kök uçlarını sunar.

**İstek/yanıt:** `POST /applications/{application_id}/transitions` dahili insan JWT'si ister. Gövde, OpenAPI'deki `target_state` (zorunlu, `PipelineState`) ve `reason` (isteğe bağlı, verilirse 1–2000 karakter) alanlarından oluşur. `actor_id`, rol veya kaynak yetkisi istemciden alınmaz. Başarılı yanıt mevcut OpenAPI'deki `200` `Application` şemasıdır. Geçiş sonrasındaki durum sunucudan okunur; başlangıç `Applied`tir. Bu belge yeni alan veya uç nokta eklemez.

| Mevcut durum → hedef | Applied | Screened | Technical Interview | Offer | Rejected |
|---|---|---|---|---|---|
| Applied | 422 | **200** | 422 | 422 | **200** |
| Screened | 422 | 422 | **200** | 422 | **200** |
| Technical Interview | 422 | 422 | 422 | **200** | **200** |
| Offer | 422 | 422 | 422 | 422 | 422 |
| Rejected | 422 | 422 | 422 | 422 | 422 |

Bu tablo yalnız **kimliği ve kaynak yetkisi doğrulanmış aktörün** iş kuralı sonucudur: altı izinli, 19 yasak çift. Aynı duruma istek, geri dönüş, aşama atlama veya terminalden yeniden açma yoktur. `Offer` ve `Rejected` kararını AI puanı, PDF sonucu, servis hesabı veya scorecard otomatik başlatamaz. `Technical Interview → Offer` için kaynaklarda asgari scorecard sayısı ya da puan eşiği onaylanmadığından burada icat edilmez.

**Yetki sırası:** (1) Dahili JWT yok/geçersizse `401`. (2) JWT'deki sunucu doğrulamalı rol recruiter veya ilgili başvurunun hiring manager'ı değilse `403`; kaynak varlığını saklama politikası uygulanırsa kapsam dışı kayıt için `404`. Administrator, interviewer, candidate token ve AI/servis kimliği reddedilir. (3) Sunucu başvurunun ilanını ve manager–ilan/başvuru yetki ilişkisini doğrular. Başvuru ID'si veya istekteki rol beyanı tek başına erişim kanıtı değildir. (4) Yalnız yetkili aktöre 25 çiftlik kural uygulanır; geçersiz çift `422`. Yetki reddi durum matrisini açığa çıkarmaz. Efe'nin `Relevant` ilişkisinin saklanması ve 403/404 gizleme seçimi için ortak karar gerekir.

**Başarılı geçişin gözlenebilir sonucu:** Başvuru durumu bir kez değişir; audit kaydı aktör referansı, önceki/yeni durum, zaman ve verilmişse iç `reason` ile ilişkilendirilir. Oğuzhan'ın [PR #21](https://github.com/bufubro-1/HireTrack/pull/21) tercihi, altı geçişin her biri için **bir** aday durum bildirim olayıdır. Aday mesajına iç neden, AI skoru/rationale, ham prompt veya scorecard girmez. Kalıcı audit/bildirim olayı ile durum yazımının birlikte korunması, tekrar isteğinin aynı olayı çoğaltmaması ve eşzamanlı eski-durum isteklerinden en fazla birinin başarıya ulaşması uygulama kabulünde ölçülmelidir. Transaction/outbox tasarımı, idempotency anahtarı ve yarış için yeni HTTP yanıtı Efe/Emirhan kararı olmadan burada kesinleşmez. Sağlayıcı teslim hatası başarılı insan geçişini geri almaz; olayın teslim durumu ayrıca görünür olmalıdır.

**Başarısız isteğin gözlenebilir sonucu:** `401`, `403`/`404` ve `422` durum değiştirmez; başarılı geçiş audit'i veya aday durum bildirim olayı oluşturmaz. Güvenlik amaçlı reddedilen isteklerin ayrı audit politikası Efe'nin kararıdır. Eksik/uygunsuz gövde mevcut OpenAPI `422` doğrulama yanıtına gider. Bu belge hata gövdesi veya henüz tanımlanmamış `409` sözleşmesi uydurmaz.

## Umut ile kabul örnekleri

| ID | Sentetik tetikleyici | Beklenen kanıt | Durum |
|---|---|---|---|
| WF-W3-01 | Her durumdan her hedefe yetkili recruiter ile istek | 25 çift: 6 başarı, 19 `422`; yasak çiftte state/audit başarı olayı/bildirim değişmez | QA fixture var; API testi bekliyor |
| WF-W3-02 | İlgili manager altı izinli çiftten birini başlatır; ilgisiz manager aynı isteği yapar | İlki başarı; ikincisi `403` veya kararlaştırılmış `404`; ilgisiz yöneticiye durum sızmaz | Kaynak ilişkisi/API bekliyor |
| WF-W3-03 | Administrator, interviewer, candidate token veya AI/servis `Offer`/`Rejected` ister | Rol/kimlik reddi; hiçbir durum/audit başarı olayı/bildirim yok | API/RBAC bekliyor |
| WF-W3-04 | Kimliksiz istek, eksik `target_state`, bilinmeyen durum veya geçersiz `reason` | Sırasıyla `401` veya şema `422`; yan etki yok | API bekliyor |
| WF-W3-05 | Aynı kaynak durumdan iki eşzamanlı geçerli istek | En fazla bir başarılı geçiş, tek audit başarı kaydı ve tek aday bildirim olayı; yarış hata kodu Efe ile kararlaştırılacak | Transaction/idempotency kararı bekliyor |
| WF-W3-06 | Başarılı geçiş sonrası sağlayıcı timeout'u ve istemci tekrarı | Pipeline geri dönmez; olay tekil/izlenebilir; `accepted` ile `delivered` karıştırılmaz | Emirhan/Efe R-04 kararı bekliyor |
| WF-W3-07 | Düşük AI puanı, parse/PDF hatası veya scorecard gönderimi | Kendiliğinden `Offer`, `Rejected` veya aday durum bildirimi yok | API olay sınırı bekliyor |

[Umut'un 3. hafta raporu](../umut/WeekThreeQAReport.md), 25 matris ve sekiz aktör/kaynak **sentetik fixture** örneği ile 49 fixture testinin geçtiğini; tüm pytest paketinde 63 PASS/12 FAIL, Behave'de 1 PASS/1 FAIL/40 ERROR bulunduğunu kaydeder. Bu sayılar Umut'un ortamındaki rapor kanıtıdır, bu çalışma tarafından yeniden çalıştırılmış sonuç değildir. Çalışan transition API'si ve gerçek RBAC doğrulaması yoktur; fixture PASS özelliğin kabulü sayılmaz.

## Tarihli ilerleme ve tamamlanan işler

| Tarih | Görev | Gerçekleşen çıktı | PR / Project / karar bağlantısı | Durum |
|---|---|---|---|---|
| 25 Ekim | Dal eşitleme | `oguzhan_feat` fast-forward ile `89c3175`; karşılaştırma identical | [main commit](https://github.com/bufubro-1/HireTrack/commit/89c3175b6745dd0d0e741d78a720d4f8bcffb3c9) | Tamamlandı |
| 25 Ekim | W3-O01 | Yukarıdaki sözleşme ve yedi kabul örneği `main`e alındı | [PR #25](https://github.com/bufubro-1/HireTrack/pull/25), [merge `8e478a2`](https://github.com/bufubro-1/HireTrack/commit/8e478a2d43f377ad241eed0657dd4b18e18ac335) | Belge teslimi tamamlandı; ürün/API/QA kabulü açık |

## Test ve inceleme kanıtı

| Tarih | Komut veya kontrol | Gerçek sonuç | Sınır / açık risk |
|---|---|---|---|
| 25 Ekim | GitHub `main...oguzhan_feat` karşılaştırması | `identical`, 0 ahead / 0 behind, eşitleme sonrası | Yerel ZIP Git deposu değildir |
| 25 Ekim | Mevcut OpenAPI/FR/UC/ANALYSIS ve Umut fixture satır karşılaştırması | Beş durum ve altı izinli çift uyumlu; OpenAPI yalnız rol sınırını ve genel `422`yi söylüyor | Matris ve tek bildirim olayı OpenAPI'de kesin sözleşme değil |
| 25 Ekim | Python standart kütüphanesiyle `make_pipeline_transition_cases()` / `make_pipeline_actor_cases()` ve rapor tablosu/link/fence kontrolü | PASS: 25 çift (6 izin/19 ret), 8 aktör örneği (2 izin), rapor tablosu ve göreli bağlantılar | Sentetik veri ve belge tutarlılığı; çalışan API testi değildir |
| 25 Ekim | GitHub PR #25 CI, head `2a20623` | [Backend foundation](https://github.com/bufubro-1/HireTrack/actions/runs/40191950803/job/121164619079) ve [frontend test/lint/build](https://github.com/bufubro-1/HireTrack/actions/runs/40191950803/job/121164619228): 2/2 başarılı | Workflow API kabul testi değildir |

## Devreden işler, blokajlar ve kararlar

| Konu | Sahip | Sonraki adım / hedef | Kaynak veya kanıt |
|---|---|---|---|
| W2-D01 / W2-R08 | Efe + Oğuzhan; Umut incelemesi | `Relevant` manager ilişkisinin DB/authorize denetimini, kapsam gizleme ve geçiş kuralını ortak onaylamak | [Karar kuyruğu](../../decisions.md), [Efe raporu](../efe/WEEK_03_REPORT.md) |
| Atama ve scorecard | Efe + Oğuzhan; Barkın/Umut | Oğuzhan'ın yalnız recruiter ataması ve kriter başına 1–5 + yazılı gerekçe tercihlerini, güncel ANALYSIS R/M/A atama tablosuyla uzlaştırmak; kriter listesi ve düzeltmeyi kararlaştırmak | [Kapalı, birleşmemiş PR #21](https://github.com/bufubro-1/HireTrack/pull/21), [UC-05](../../requirements/USE_CASES.md) |
| R-04 bildirim | Oğuzhan + Emirhan; Efe/Umut | Sağlayıcı, retry/backoff, dedup/outbox ve saklama politikasını kararlaştırmak | [Karar kuyruğu](../../decisions.md) |
| PR/Project kanıtı | Oğuzhan + Emirhan | PR ve CI/inceleme kanıtını Project maddesine bağlamak; 25 Ekim Safari kontrolünde `users/bufubro-1/projects/2` 404 döndü, depo Projects listesi 0 açık/0 kapalı gösterdi. Project maddesi güncellenmedi; Emirhan erişimi/bağlantıyı doğrulamalı. | [PR #25](https://github.com/bufubro-1/HireTrack/pull/25), [3. hafta planı](../weekly_plan/WEEK_03_PLAN.md) |

## Hafta sonu PR ve main birleşmesi

**PR:** [#25 — Week 3 transition contract](https://github.com/bufubro-1/HireTrack/pull/25), 25 Ekim'de kullanıcı talimatıyla birleştirildi; iki Markdown dosyası değişti.  
**İnsan incelemesi ve kontroller:** PR'da insan review kaydı yoktu; Efe'nin ürün/API ve Umut'un kabul örneği incelemesi açık. Head `2a20623` için backend ve frontend CI 2/2 başarılı.  
**Main'e alınan commit:** [8e478a2](https://github.com/bufubro-1/HireTrack/commit/8e478a2d43f377ad241eed0657dd4b18e18ac335). Bu birleşme çalışan workflow veya ortak ürün/API/QA kabulü değildir.
