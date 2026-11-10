# HireTrack — CI ve kalite kontrol planı

**Sahip:** Emirhan Sandal · **Tarih:** 14 Ekim 2026
**Durum:** CI workflow'u 16 Ekimde eklendi; OIDC/deploy kimliği ve staging dağıtımı sonraki uygulama adımlarındadır.

> **6 Kasım 2026 — AWS-DOC-01:** Aşağıdaki GCP/Artifact Registry/Cloud Run ve
> Firebase teslimat adımları tarihsel plandır. Güncel hedef AWS'dir; servisler
> açıktır. [AWS geçiş kaydı](../../architecture/AWS_TRANSITION.md) gelecekteki
> OIDC/IAM, aynı commit'in API/frontend kanıtı, bağlı health ve geri dönüş
> kapılarını tanımlar. Mevcut staging workflow'u manuel ve GCP'ye özgü kalır;
> bu belge güncellemesi CI, güvenlik kontrolleri veya dağıtım değiştirmez.

Kaynaklar: [Personel planı](../../PERSONEL_PLAN.md),
[gereksinimler NFR-05–NFR-09](../../REQUIREMENTS.md),
[QA kapanışı](../closure/WEEK_01_CLOSURE_REPORT.md) ve
[frontend komutları](../../../frontend/README.md).

## CI tetikleme ve sınırları

`main` hedefli PR'larda ve `main` push'larında kontroller çalışır; manuel
çalıştırma teşhis için eklenir. Feature branch katkıları PR ile incelenir.
PR job'larında `contents: read` yeterlidir; bulut secret'ı ve deploy yetkisi
verilmez. Güvenilmeyen PR kodu ayrıcalıklı `pull_request_target` ile çalıştırılmaz.
Deploy yalnızca incelenmiş `main` revision'ı ve environment onayı sonrasında
yapılır; `id-token: write` sadece federasyon kullanan deploy job'unda tanımlanır.

## Kontroller ve komutlar

| Kontrol | Çalışma dizini / komut | Sonuç ve kanıt |
|---|---|---|
| Backend bağımlılıkları | `backend`: `python -m pip install -r requirements.txt` | İzole ortam; bağımlılık çözümlemesi kaydedilir |
| Backend foundation testleri | `backend`: `python -m pytest tests/test_health.py -q` | Başarısızlık merge engelidir |
| Backend kabul testleri | `backend`: `python -m pytest tests/requirements -q` | Ayrı rapor; henüz uygulanmamış davranışlar görünür |
| Frontend bağımlılıkları | `frontend`: `pnpm install --frozen-lockfile` | Lockfile değişikliği gizlenmez |
| Frontend test | `frontend`: `pnpm test` | Başarısızlık merge engelidir |
| Frontend lint | `frontend`: `pnpm lint` | Başarısızlık merge engelidir |
| Frontend build | `frontend`: `pnpm build` | TypeScript/build hatası merge engelidir |
| Doküman ve API | Repo: göreli link, PlantUML/Mermaid ve OpenAPI validator | Araç sürümü ve çıktısı artifact'e eklenir |
| Secret taraması | PR diff'i ve geçmiş için seçilecek scanner | Bulgu incelemesi; doğrulanmış secret sızıntısı merge engelidir |

Başlangıç önerisi Python 3.12 ve Node 22.12+; Python sürümü testle
doğrulanacaktır. pnpm sürümü frontend sahibiyle sabitlenir; CI ve yerel aynı
sürümü kullanır. Backend requirements aralıkları tam lock değildir; tekrar
üretilebilir bağımlılık sabitlemesi Efe ile ayrı iş olarak takip edilir.

## Başlangıçtaki başarısız kabul testleri

Backend şu anda `/v1` ve `/v1/health` sunuyor; iş, auth ve diğer sözleşme
endpointleri henüz uygulanmadı. `tests/requirements` bir TDD başlangıç
paketidir. Bu paketteki başarısızlıklar ayrı job/artifact olarak görünür kalır;
`PASS` diye kaydedilmez ve feature tamamlanma kanıtı sayılmaz.

QA sahibi Umut, her kabul testinin gereksinimini ve mevcut başarısızlık
nedenini başlangıç raporuna bağlar. Geçiş döneminde bu job bilgilendiricidir;
ilgili özellik tamamlandığında ona ait kabul testi zorunlu kapıya taşınır.
Beklenmeyen kırılmalar bilinen eksik endpointlerle aynı kategoriye alınmaz.
Behave feature dosyaları henüz yok; BDD çalıştı iddiasında bulunulmaz.

## Sonraki kalite kapıları

- SonarCloud: proje erişimi, analiz kapsamı ve coverage artifact'i ayarlanır.
  Coverage üretimi için gereken bağımlılıklar henüz kurulmuş sayılmaz;
  eşik Efe/Umut ile kararlaştırılır. Mevcut şartname herhangi bir sayı vermez.
- k6: staging üzerinde sentetik ilan/başvuru akışları ölçülür. Umut/Emirhan
  kullanıcı yükü, süre, hata oranı ve p95 eşiğini R-05 kapsamında onaylar.
  Health endpoint ölçümü ATS yolculuklarının performans kanıtı değildir.
- Güvenlik: NFR-02–NFR-05 kapsamında 401/403/422, rol ayrımı, CORS,
  yükleme doğrulaması ve log redaksiyonu ilgili özellikler uygulandıkça test edilir.

## Staging dağıtımı ve geri dönüş

Backend: başarılı kontroller → image build → Artifact Registry → Cloud Run
revision → `/v1/health` JSON kontrolü. HTTP 200 tek başına yeterli değildir;
staging DB kabulü `ok/connected` gerektirir.

Frontend: aynı commit'ten build → Firebase staging/preview → SPA rota ve API
erişim kontrolü. [Firebase PR preview](https://firebase.google.com/docs/hosting/github-integration)
opsiyonu erişim ve güven sınırlarıyla değerlendirilir. Mevcut mock demo ile
canlı entegrasyon kanıtı ayrı kaydedilir.

Başarısız doğrulamada release başarılı ilan edilmez. Önceki backend revision
ve frontend release geri dönüş için kaydedilir. Veri migrasyonu varsa eski
sürüm uyumu Efe ile değerlendirilir.

Her çalışma için commit SHA, job sonucu, test özeti, araç sürümleri, açık
bulgular ve artifact bağlantıları tutulur; Project erişimi açılınca bağlanır.

## Bu çalışmanın doğrulama kaydı

14 Ekim 2026'da komutlar mevcut `package.json`, backend test yolları ve README
ile karşılaştırıldı.

| Kontrol | Sonuç | Kanıt / takip |
|---|---|---|
| Frontend bağımlılıkları | PASS | `pnpm install --frozen-lockfile` kilit dosyasını değiştirmeden tamamlandı. |
| Frontend test | PASS | `pnpm test`: 5 test dosyası, 24 test başarılı. |
| Frontend lint ve build | PASS | `pnpm lint` ve `pnpm build` başarılı. |
| OpenAPI | PASS, 2 uyarı | Redocly sözleşmeyi geçerli buldu; `info.license` ve `/health` 4XX response uyarıları QA'daki OBS-01 ile uyumlu takip edilir. |
| Back-end bağımlılıkları | PASS | Geçici Python 3.14 ortamında `requirements.txt` çözüldü. |
| Back-end health testleri | BLOCKED | `tests/test_health.py` keşfi iki test buldu, ancak her biri TestClient çağrısında 10 saniye içinde tamamlanmadı. Başarı olarak raporlanmaz; Efe sürüm aralıklarını/uyumluluğu inceler. |
| Back-end kabul testleri | NOT RUN | Health test bloğu çözülmeden koşulmadı; mevcut endpoint eksiklikleri ayrıca bilgilendirici kabul testi olarak kalır. |
| PlantUML render | NOT RUN | CLI bulunmadı; render kanıtı inceleme öncesi üretilmelidir. |

Workflow, SonarCloud, k6 veya gerçek deploy başarılı olarak raporlanmaz.

### 16 Ekim GitHub Actions başlangıcı

[`.github/workflows/ci.yml`](../../../.github/workflows/ci.yml), `main` hedefli
PR'larda, `main` push'larında ve elle çalıştırmada iki zorunlu job tanımlar:
Python 3.12 ile backend health testleri; Node 22.13 ile frontend test, lint ve
build. Workflow `contents: read` ile sınırlıdır; secret, deploy ya da
`id-token: write` izni içermez. [PR #18 CI çalışması](https://github.com/bufubro-1/HireTrack/actions/runs/38887695199)
backend health ile frontend test/lint/build job'larını başarılı tamamladı.

### 16 Ekim container tabanlı yeniden doğrulama

`backend/Dockerfile` ile oluşturulan Python 3.12 imajında
`PYTHONPATH=/app pytest -p no:cacheprovider -q tests/test_health.py` çalıştı:
**2 test PASS** (0.39 sn). FastAPI/TestClient bağımlılığından bir deprecation
uyarısı çıktı; test başarısını etkilemedi. Bu sonuç, 14 Ekimde Python 3.14
ortamındaki zaman aşımının uygulama davranışı yerine sürüm/ortam uyumluluğu
olabileceğini gösterir. Backend kabul testleri, BDD senaryoları, CI workflow'u
ve staging kabulü hâlâ tamamlanmış değildir.
