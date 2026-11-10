# Emirhan — 2. hafta görev ve kanıt kaydı

**Dönem:** 12–18 Ekim 2026  
**Sahip:** Emirhan Sandal  
**Güncelleme:** 16 Ekim 2026
**Çalışma branch'i:** `emirhan_feat`

Kaynaklar: [Personel planı](../../PERSONEL_PLAN.md),
[W1 backlog](../backlog/WEEK_01_BACKLOG.md),
[W1 kapanışı](../closure/WEEK_01_CLOSURE_REPORT.md),
[ders teslim kuralları](../../CMPE331/syllabus.md).

## Görevler

| İş | Durum | Tamamlanma kanıtı |
|---|---|---|
| Çalışma branch'ini güncel main ile eşitlemek | Tamamlandı | `emirhan_feat` üzerinden açılan PR #18, `fc0865b` merge commit'iyle `main`e alındı; CI ve staging deploy kanıtı bu kayda bağlıdır. |
| W1-02: GitHub Project kurulumu ve backlog aktarımı | Tamamlandı | [HireTrack Project #2](https://github.com/users/bufubro-1/projects/2) yönetim erişimiyle doğrulandı. `Week 3 Plan`, `Kanban` ve `Hafta 1` görünümleri; takip alanları; 8 epic taslak kaydı ve W1-01–W1-07 issue'ları aktarıldı. |
| GCP proje erişimini doğrulamak | Tamamlandı | `hiretrack-staging` projesi ve `hiretrack.bilgi@gmail.com` hesabı doğrulandı. Free Trial billing/bütçe alarmı, gerekli API'ler, `europe-west3` Artifact Registry deposu, özel GCS bucket, sınırlı runtime hesabı ve Firebase proje bağlantısı oluşturuldu. |
| Cloud Run / Firebase / GCS / Secret Manager mimarisi | Bağımsız kapsam tamamlandı | [Mimari](EMIRHAN_CLOUD_ARCHITECTURE.md) ve [PlantUML](EMIRHAN_CLOUD_ARCHITECTURE.puml) ile GCP kaynakları tasarıma göre açıldı. İlk Cloud Run revision'ı deploy edildi. Atlas URI'si olmadan Secret Manager'da gerçek değer oluşturulmadı; signed URL/saklama kararı sahiplerinin girdisini bekler. |
| Kalite kontrol ve CI planı | Tamamlandı | [CI planı](EMIRHAN_CI_QUALITY_PLAN.md), [başarılı PR CI](https://github.com/bufubro-1/HireTrack/actions/runs/38891186277) ve [başarılı staging deploy](https://github.com/bufubro-1/HireTrack/actions/runs/38891469045). Workflow OIDC kullanır; JSON anahtarı yoktur. |

## BLK-01 — Erişim kontrolü (kapatıldı)

- 14 Ekim yeniden doğrulamasında `gh auth status`, aktif `Emoli22` tokenının
  geçersiz olduğunu bildirdi. Project listeleme/oluşturma/aktarma denenmedi;
  geçersiz oturumla dış kayıtta değişiklik yapılmaz.
- GitHub CLI hesabı ağ üzerinden doğrulandı: `Emoli22`.
- İlk Project listeleme denemesi `missing required scopes [read:project]`
  döndü. Kullanıcı cihaz doğrulamasını tamamladı ve CLI `Authentication complete`
  sonucunu verdi; scope engeli giderildi.
- Yetkilendirme sonrası `gh project list --owner bufubro-1 --format json`
  sonucu: `projects: [], totalCount: 0`. Bu, bu hesaba görünür Project
  bulunmadığını gösterir; erişilemeyen özel Project'leri dışlamaz.
- CLI repo erişim doğrulaması: `push: true`, `triage: true`, `admin: false`,
  `maintain: false`. Repo yazma erişimi Project sahibi yetkisi değildir.
- Mevcut repo issue listesi (tüm durumlar, limit 100) boş döndü.
- `gh project create --owner bufubro-1 --title 'HireTrack — MVP Delivery'`
  denemesi `Emoli22 does not have permission to create projects on ownerId`
  hatasıyla reddedildi. Project veya issue oluşturulmadı; BLK-01 açık.
- Sonraki gerekli işlem: `bufubro-1` mevcut Project varsa bağlantısını paylaşır;
  yoksa aşağıdaki yapılandırmayla Project oluşturur ve `Emoli22` hesabını
  Project ayarlarından yönetim (Admin) erişimiyle davet eder. Kullanıcı
  daveti kabul ettikten sonra yönetim erişimi tekrar doğrulanır.
- Bağlı GitHub connector'ı da `Emoli22` hesabında; repo metadata isteği 404
  döndü. Bu sonuç reponun yok olduğunu kanıtlamaz. CLI üzerinden clone başarılı.

## Erişimden sonraki adım

Aktarım kaydı [JSON dosyasında](../../planning/PROJECT_BACKLOG_IMPORT.json) tutulur. Kaynaktaki
8 epic taslak kaydı ve 7 W1 issue metni GitHub Project #2'ye aktarıldı.

Aktarım öncesinde mevcut Project ve repo issue'ları kontrol edildi; aynı isimde
ikinci kayıt oluşturulmadı. W1 backlog'daki alanlar, görünümler, A–H epic'leri
ve W1-01–W1-07 işleri aktarıldı.

16 Ekimde kullanıcı yönetim erişimini doğruladı. Mevcut özel Project #2 bulundu;
alanlar ve görünümler kuruldu, A–H epic'leri ile W1-01–W1-07 issue'ları
bağlandı. Böylece BLK-01 kapandı. Tarihsel `Done` kaynak kayıtları yeni
kabul/onay kanıtı sayılmaz; GCP canlı dağıtım ve CI/CD uygulama işleri ayrı
kalemlerdir.

## 14 Ekim doğrulama özeti

- `frontend`: `pnpm install --frozen-lockfile` sonrası `pnpm test`, `pnpm lint`
  ve `pnpm build` geçti; Vitest sonucu **5 dosya / 24 test başarılı**.
- `api/openapi.yaml`: YAML ayrıştırması ve Redocly doğrulaması geçti. Redocly,
  `info.license` alanı ve `/health` için 4XX response eksikliği hakkında iki
  uyarı verdi; doğrulama hatası yoktur.
- `PROJECT_BACKLOG_IMPORT.json` JSON olarak doğrulandı; 16 Ekimde Project #2'ye aktarıldı.
- Backend bağımlılıkları geçici bir ortamda kuruldu. Python 3.14 ile mevcut
  sürüm aralıklarının çözümünde `tests/test_health.py` içindeki her test,
  TestClient çağrısında 10 saniye içinde tamamlanmadı. Test keşfi iki testi
  buldu; bu sonuç PASS değildir ve Efe ile sürüm sabitleme/uyumluluk incelemesi
  gerektirir.
- Secret desen kontrolünde yalnız `backend/.env.example` içindeki kasıtlı
  yer-tutucu MongoDB URI bulundu; gerçek credential tespit edilmedi.

## 16 Ekim kapanış kanıtı

- PR #18, başarılı backend ve frontend CI kontrollerinin ardından `main`e
  merge edildi: [`fc0865b`](https://github.com/bufubro-1/HireTrack/commit/fc0865bef9e190474eed0beefc1a384a3d6d5c00).
- `Deploy staging` workflow'u GitHub OIDC ile doğrulandı; Artifact Registry'ye
  commit SHA etiketli imaj push edildi ve Cloud Run revision
  `hiretrack-api-staging-00001-9c6` %100 trafiğe alındı.
- Staging servis URL'si
  `https://hiretrack-api-staging-vjw4hizmka-ey.a.run.app` olarak oluştu.
  Servis bilinçli olarak private tutulduğundan anonim `/v1/health` isteği 403
  döner. Bu durum deploy başarısızlığı değildir.
- Atlas URI'si ve ağ erişim kararı Efe'nin veri altyapısı çıktısına bağlıdır.
  Bu karar gelmeden gerçek URI oluşturulmaz veya Secret Manager'a yazılmaz.
  Bu nedenle Emirhan'ın bağımsız haftalık işleri kapanmıştır; DEP-01 ortak
  bağımlılık olarak açık kalır.
