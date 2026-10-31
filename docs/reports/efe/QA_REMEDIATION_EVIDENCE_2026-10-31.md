# QA remediation — test kanıtı

**Tarih:** 31 Ekim 2026. **Kapsam:** HT-014, HT-021, HT-022; [#28](https://github.com/bufubro-1/HireTrack/issues/28). Bu kayıt sonuçtur, kabul veya insan review'u değildir.

## İncelenen sürümler ve sınırlar

- Yerel çalışma ağacı: `a7c8c88351a3a426e75d160afcb6a1a1c03abf6b` üzerine commitlenmemiş ürün ve AI değişiklikleri. Tam test sonucu bu karma duruma aittir; tek başına `main` veya PR sonucu değildir.
- Ayrı [ürün PR'ı #35](https://github.com/bufubro-1/HireTrack/pull/35): `45c4134` üzerinde seçili backend testleri 117 geçti; Behave 6 geçti, 36 atlandı; frontend 46 geçti, lint/build başarılı. Yerel Python 3.12 ve mevcut frontend bağımlılıkları kullanıldı. Gerçek MongoDB/tarayıcı testleri bu PR head'inde tekrar çalıştırılmadı.
- Tam yerel backend komutu: `/tmp/hiretrack-remediation-py312/bin/python -m pytest -q --tb=no` → **127 geçti, 9 başarısız, 2 atlandı**, bir bağımlılık uyarısı. Test istemcisi sandbox içinde yanıt vermediğinden test dışarıda çalıştırıldı. Geçici ortam yolu makineye özgüdür; yeniden üretim için Python 3.12 ve PR #35'teki kilit gerekir.

## Gereksinim durumu

| Gereksinim | Gerçek test sonucu | Açık iş |
|---|---|---|
| UC-01, NFR-02, NFR-03 | Yerel çalışma ağacında ilgili testler geçti; UC-01 ve NFR-02 güncel oturum ve ilan sözleşmesine göre düzenlendi. | PR review, CI ve kabul bekliyor. |
| UC-02 | 2 başarısız, API 404. | Başvuru/yükleme endpointleri uygulanmadı; GCS bağımlı kısım kullanıcı tarafından kapsam dışında tutuldu. |
| UC-03 | 1 başarısız, API 404. | Assessment endpointi uygulanmadı. |
| UC-04 | 1 başarısız, API 404. | Geçiş endpointi uygulanmadı; bu test AI'ın geçiş yapamadığını henüz kanıtlamaz. |
| UC-05–UC-08 | 4 başarısız, API 404. | Scorecard, filtreleme, rol yönetimi ve bildirim endpointleri uygulanmadı; bazı yollar OpenAPI'de tanımlı değil. |
| NFR-06 | 1 başarısız, API 404. | Testteki processing-status yolu sözleşmede yok; hata dayanıklılığı henüz doğrulanmadı. |

Birçok eski test sabit bearer tokenlar ve hazırlanmış veri bekler; endpointler uygulandığında gerçek sentetik kimlik ve kayıtlarla sözleşmeye uyum ayrıca doğrulanmalıdır. [Personel planı](../../PERSONEL_PLAN.md) bu özelliklerin çoğunu sonraki haftalara koyar; başarısızlıklar otomatik olarak gecikme kanıtı değildir.

## Henüz mevcut olmayan kabul kanıtı

Tam Behave koşusunda geçmişte 111 tanımsız adım raporlandı; `@automated` dışında atlanan senaryolar başarılı değildir. Güncel requirement–test matrisi, performans ölçümü, kapsam yorumu, SonarQube kanıtı ve bağımsız QA incelemesi bekleniyor. GCP/staging sorgulanmadı. [PR #34](https://github.com/bufubro-1/HireTrack/pull/34) AI audit sınırı için ayrı incelemededir; başka metin alanları ve uçtan uca saklama/log güvenliği doğrulanmadı.
