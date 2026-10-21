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
| Çalışma branch'ini güncel main ile eşitlemek | Yerelde tamamlandı | `origin/main` `ef9fa6c` bu branch'e merge edildi; workflow, AI kararları ve QA senaryoları güncel çalışma ağacında. |
| W1-02: GitHub Project kurulumu ve backlog aktarımı | Tamamlandı | [HireTrack Project #2](https://github.com/users/bufubro-1/projects/2) yönetim erişimiyle doğrulandı. `Week 3 Plan`, `Kanban` ve `Hafta 1` görünümleri; takip alanları; 8 epic taslak kaydı ve W1-01–W1-07 issue'ları aktarıldı. |
| GCP proje erişimini doğrulamak | Temel kurulum tamamlandı | `hiretrack-staging` projesi ve `hiretrack.bilgi@gmail.com` hesabı doğrulandı. Free Trial billing/bütçe alarmı, gerekli API'ler, `europe-west3` Artifact Registry deposu, özel GCS bucket, sınırlı runtime hesabı ve Firebase proje bağlantısı oluşturuldu; secret, Atlas ve Cloud Run servisi bekliyor. |
| Cloud Run / Firebase / GCS / Secret Manager mimarisi | Kısmen uygulandı | [Mimari](EMIRHAN_CLOUD_ARCHITECTURE.md) ve [PlantUML](EMIRHAN_CLOUD_ARCHITECTURE.puml); GCP temel kaynakları tasarıma göre açıldı. Secret değerleri, Atlas erişimi, signed URL/saklama kararları ve Cloud Run canlı servisi bekliyor. |
| Kalite kontrol ve CI planı | Kısmen doğrulandı | [CI planı](EMIRHAN_CI_QUALITY_PLAN.md); frontend test/lint/build geçti, OpenAPI lint geçerli uyarılar döndürdü. Python 3.12 Cloud Run imajında health testleri 2 PASS verdi; workflow kurulumu 3. haftadadır. |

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
