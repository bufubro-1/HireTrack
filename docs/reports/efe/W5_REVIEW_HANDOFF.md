# W5-E01–03 — inceleme ve PR paketi

**WF-API-01 güncellemesi:** Kullanıcı, dört eksik acceptance API/testinin
de çözülmesini istedi. Bu genişleme aşağıdaki ilk W5 tesliminin üzerine
eklenir: mevcut assessment/run okuması, yetkili insan geçişleri,
immutable scorecard ve güvenli notification-event okuması.
Son tam backend **283 PASS, 2 SKIP**, BDD **14 PASS, 31 SKIP**.
Önceki dört FAIL kaydı o eski doğrulama anına aittir.
İki puan (1–5), zorunlu feedback/tek gönderim ve başvuruya özel manager
yazma yetkisi kullanıcı tercihi olarak kaydedildi; assignment/delivery
yönetimi ve diğer sahiplerin teknik kabulü açık.
AWS konuları [Emirhan review PR #58'de](https://github.com/bufubro-1/HireTrack/pull/58)
ayrıca ele alınır.

**Hazırlık tarihi:** 8 Kasım 2026<br/>
**Sahip:** Efe Emin Uzundemir<br/>
**Durum:** [Taslak PR #57](https://github.com/bufubro-1/HireTrack/pull/57) açık;
kaynak commit CI'ı başarılı, bağımsız insan review'u açık.<br/>
**Yerel inceleme bazı:** `docs/aws-shared-decisions` / `d2c9705`.<br/>
**Teslim bazı:** Fetch ile doğrulanan `origin/main` `37462eca5b7ab635210ee8a681a473c7ff4fbcd6`;
teslim dalı `feature/w5-application-intake`.
Özgün çalışma ağacı korunur; [ayrı AWS önerisi PR #55](https://github.com/bufubro-1/HireTrack/pull/55)
metni bu teslimin dışında tutulur.

**Kaynak commit:** [`19d3ee7`](https://github.com/bufubro-1/HireTrack/commit/19d3ee73bbcb73e121e59c906a37c22976de216c).<br/>
**Uzak kaynak CI:** [run `42512296202`](https://github.com/bufubro-1/HireTrack/actions/runs/42512296202)
backend ve frontend işleri SUCCESS. Dokümantasyon güncellemeleri
sonrasındaki head kontrolü PR üzerinden ayrıca doğrulanır.

[Haftalık rapor](WEEK_05_REPORT.md) ürün kabul beyanlarını ve önceki
ortam sonuçlarını korur. Bu belge güncel inceleme kapsamını ve önerilen
PR metnini verir. Issue numarası uydurulmadı; takip ID'leri W5-E01–06,
AWS-02; bağlantılı işler #26 ve #46'dır.

## İnceleme kapsamı

- Başvuru oluşturma, personel liste/detay ve iki upload ucu; tek kuruluş
  RBAC, grant özetleri, veri minimizasyonu ve güvenli hata yanıtları.
- Gerçek byte/MIME/imza/SHA-256 doğrulamasından sonra atomik metadata ve
  pending iş; sürüme bağlı çıkarım, worker claim'i ve immutable deneme sonuçları.
- S3 adaptör taslağı ve Barkın'ın önceden alınmış W5 istemcisinden
  uyarlanan request katmanı; dinamik imzalı başlıklar ve retry sözleşmesi.
- İlgili OpenAPI, otomatik BDD/pytest ve CI kapsamı; güncel durum/karar belgeleri.

`HireTrack_CMPE331_REMEDIATION_TODO.md` başlangıçtan beri kullanıcı
tarafından değiştirilmişti; pakete alınmaz. Mevcut dal/commit geçmişi
korunmuştur. Manifest/lockfile değişikliği, veri taşıma veya cloud
dağıtımı yapılmadı. Ayrı görev dalı için öneri:
`feature/w5-application-intake`; kullanıcı branch/fetch/commit/push ve
taslak PR işlemlerini bu görev için ayrıca onayladı.
[AGENTS.md](../../../AGENTS.md) `2'deki diğer yetki sınırları korunur.

## Teknik inceleme sonucu ve reviewer soruları

Agent'ın kendi incelemesinde düzeltilenler:

| Bulgu | Etki | Düzeltme ve kanıt |
|---|---|---|
| R1 — kaybolan PUT yanıtından sonra `412` | Aynı hedefe retry sürekli reddedilerek completion'a ulaşılamıyordu | `412` sonrasında backend byte/sürüm doğrulaması çağrılır; backend reddi başarıya çevrilmez. Başarı ve checksum reddi testleri eklendi. |
| R2 — süresi dolan PUT URL'sinde `403` | İstemci eski hedefi tekrar kullanıyordu | Hedef temizlenir; aynı başvuru ile yeni intent alınır. Retry testi eklendi. |

Bu bulgular yerelde düzeltildi. Agent incelemesi bağımsız insan review'u
değildir. Alan sahipleri şu somut noktaları incelemelidir:

| İnceleyen | Kontrol / beklenen kayıt |
|---|---|
| Oğuzhan | Tek kuruluş manager okuma sınırı ve ObjectId `interviewer_ids` üyeliğinin ilerideki atama sözleşmesiyle uyumu |
| Umut | 401/403/404/422/503, kaynak kapsamı, byte reddi, eşzamanlı completion, DB hatası ve eski worker yazmasının engellenmesi; testlerin gözlenebilir davranışı doğrulaması |
| Kaan | Doğrulanan sürümden çıkarım, parser hata/uncertain durumları, deneme geçmişi ve ham metnin kalıcı tutulmaması |
| Emirhan | Sır/token minimizasyonu, ayarsız ortamda kapalı davranış, indeks izinleri; AWS-SHARED-04/05/06 için signer/bucket/retention/worker kararları |

W5-E01–03 ürün davranışları kullanıcı tarafından sohbet içinde uygun
bulunmuştur. Başka bir ekip üyesinin görüşü veya PR approval'ı varsayılmadı.
Gerçek MongoDB concurrency/indeks davranışı ve gerçek S3 kontrolü bu
pakette yürütülmedi; cloud/runtime kabulü ayrı kapıdır.

## Tekrarlanabilir kontroller

Temiz ortam hazırlığı (depo kökünde):

```sh
uv python install 3.12 --install-dir /tmp/hiretrack-w5-review-python
uv venv --python /tmp/hiretrack-w5-review-python/cpython-3.12.16-linux-x86_64-gnu/bin/python3.12 /tmp/hiretrack-w5-review-venv --cache-dir /tmp/hiretrack-w5-review-cache
uv pip install --python /tmp/hiretrack-w5-review-venv/bin/python --require-hashes -r backend/requirements.lock --cache-dir /tmp/hiretrack-w5-review-cache
```

`backend/` içinde CI'ın uygulanan backend kapsamı:

```sh
/tmp/hiretrack-w5-review-venv/bin/python -m pytest tests/test_health.py tests/test_schema_validation.py tests/test_fixtures.py tests/test_recruitment_read.py tests/requirements/test_uc01_requisitions.py tests/requirements/test_nfr02_input_validation.py tests/requirements/test_nfr03_authentication.py tests/requirements/test_uc07_administration.py tests/requirements/test_uc02_applications.py tests/requirements/test_nfr06_processing_resilience.py tests/requirements/test_uc06_application_filters.py tests/test_resume_storage.py tests/ai -q --tb=short
```

**Gerçek sonuç: 231 PASS, 1 Starlette/httpx deprecation warning.**

Diğer kontroller ve gerçek sonuçlar:

| Komut | Sonuç |
|---|---|
| `/tmp/hiretrack-w5-review-venv/bin/python -m pytest tests -q --tb=short` | 231 PASS, 4 FAIL, 2 SKIP |
| `/tmp/hiretrack-w5-review-venv/bin/python -m behave tests/bdd/features --tags @automated --format progress --no-snippets` | 11 senaryo PASS, 31 SKIP |
| `/tmp/hiretrack-w5-review-venv/bin/python -m ruff check --select E9,F63,F7,F82 app tests` | PASS |
| `pnpm test` (`frontend/`) | 67 PASS |
| `pnpm lint && pnpm build` (`frontend/`) | PASS |
| `git diff --check -- .github/workflows/ci.yml api backend docs frontend` (depo kökü) | PASS |

Tam paketin dört hatası mevcut assessment, pipeline, scorecard ve
notification uçlarının `404` dönmesidir. İki opt-in test gerçek localhost
MongoDB ve browser kurulumu bekler. Beklentiler gevşetilmedi.
Bu sonuçlar GitHub Actions veya canlı staging kanıtı değildir.

## Önerilen PR metni

**Başlık:** Implement scoped applications and verified resume intake

### Problem and change

W5-E01–03 kapsamında eksik başvuru API'lerini ve doğrulanmış resume
akışını ekler. Yayımlanmış ilana başvuru `Applied` durumunda oluşturulur;
personel okumaları sunucuda rol/kaynak kapsamına alınır. PDF doğrulaması
sonrasında resume metadata'sı ve tek mantıksal çıkarım işi atomik kaydedilir.
Tekrarlanan completion, worker kesintisi ve eski worker sonucu güvenli
biçimde ele alınır. Gereksinimler: FR-03–05/16/18, NFR-03–06; AWS-02.

### Validation

Python 3.12.16 ve hash doğrulanmış lockfile ile CI backend kapsamı
231 PASS; BDD 11 PASS/31 SKIP; frontend 67 PASS; lint/build/diff kontrolleri
PASS. Tam pytest 231 PASS/4 FAIL/2 SKIP: sonraki hafta assessment,
pipeline, scorecard ve notification uçları hâlâ eksik.

### Risks and impact

S3 adaptörü ve istemci sözleşmesi yerel kanıt sağlar. Varsayılan uygulama
depo/policy olmadan upload açmaz; SDK/runtime/bucket, süre/retention ve
canlı toparlanma AWS-SHARED-04/05/06 kararlarını bekler. Aday formunun
Barkın W5 dalıyla entegrasyonu ve AWS-01/02 staging kabulü açık.
Metadata/denemeler application belgesinde gömülüdür; ayrı migration yoktur.
Token/ham PDF metni kalıcı tutulmaz; AI pipeline geçişi başlatmaz.

### Evidence

[W5 raporu](WEEK_05_REPORT.md) ve bu inceleme paketi gerçek komutları,
kullanıcının 42 PASS çıktısını ve E01–03 ürün davranışı kabullerini içerir.
[Taslak PR #57](https://github.com/bufubro-1/HireTrack/pull/57) ve
[kaynak CI sonucu](https://github.com/bufubro-1/HireTrack/actions/runs/42512296202)
mevcuttur; bağımsız insan review'u bekleniyor.

### AI-assisted development

Codex kod, sentetik testler, sözleşme ve dokümantasyona yardımcı oldu.
Kullanıcı test grubunu kendi terminalinde çalıştırdı ve E01–03 ürün
davranışlarını uygun buldu. Bağımsız insan teknik review'u bekleniyor.
