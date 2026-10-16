# Emirhan — 2. hafta görev ve kanıt kaydı

**Dönem:** 12–18 Ekim 2026  
**Sahip:** Emirhan Sandal  
**Güncelleme:** 16 Ekim 2026
**Çalışma branch'i:** `emirhan_feat`

Kaynaklar: [Personel planı](../PERSONEL_PLAN.md),
[W1 backlog](../WEEK_01_BACKLOG.md),
[W1 kapanışı](../reports/WEEK_01_CLOSURE_REPORT.md),
[ders teslim kuralları](../CMPE331/syllabus.md).

## Görevler

| İş | Durum | Tamamlanma kanıtı |
|---|---|---|
| Çalışma branch'ini güncel main ile eşitlemek | Yerelde tamamlandı | `origin/main` `ef9fa6c` bu branch'e merge edildi; workflow, AI kararları ve QA senaryoları güncel çalışma ağacında. |
| W1-02: GitHub Project kurulumu ve backlog aktarımı | Blocked — BLK-01 | `Emoli22` hesabı `bufubro-1` altında Project oluşturma yetkisine sahip değil. Mevcut Project URL'si veya yönetici daveti, alanlar/görünümler ve issue bağlantıları bekleniyor. |
| GCP proje erişimini doğrulamak | Temel kurulum tamamlandı | `hiretrack-staging` projesi ve `hiretrack.bilgi@gmail.com` hesabı doğrulandı. Free Trial billing/bütçe alarmı, gerekli API'ler, `europe-west3` Artifact Registry deposu, özel GCS bucket, sınırlı runtime hesabı ve Firebase proje bağlantısı oluşturuldu; secret, Atlas ve Cloud Run servisi bekliyor. |
| Cloud Run / Firebase / GCS / Secret Manager mimarisi | Kısmen uygulandı | [Mimari](EMIRHAN_CLOUD_ARCHITECTURE.md) ve [PlantUML](EMIRHAN_CLOUD_ARCHITECTURE.puml); GCP temel kaynakları tasarıma göre açıldı. Secret değerleri, Atlas erişimi, signed URL/saklama kararları ve Cloud Run canlı servisi bekliyor. |
| Kalite kontrol ve CI planı | Kısmen doğrulandı | [CI planı](EMIRHAN_CI_QUALITY_PLAN.md); frontend test/lint/build geçti, OpenAPI lint geçerli uyarılar döndürdü. Python 3.12 Cloud Run imajında health testleri 2 PASS verdi; workflow kurulumu 3. haftadadır. |

## BLK-01 — Erişim kontrolü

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

Aktarıma hazır [JSON dosyası](PROJECT_BACKLOG_IMPORT.json), kaynak backlog'dan
8 epic ve 7 issue metnini içerir. JSON sayıları doğrulandı; GitHub'a aktarılmadı.
Bu dosya GitHub'ın doğrudan yükleyeceği bir format değil, aktarım girdisidir.

Önce mevcut Project ve repo issue'ları kontrol edilir; aynı isimde yeni Project
veya aynı görev için ikinci issue oluşturulmaz. W1 backlog'daki alanlar,
görünümler, A–H epic'leri, W1-01–W1-07 işleri ve bağımlılıklar aktarılır.
Tarihsel `Done` kayıtları yeni kabul/onay kanıtı sayılmaz. W1-02 ancak ilgili
kurulum ve aktarım kanıtları doğrulandığında tamamlandı olarak kaydedilir.

Bu kayıt hazırlık ve erişim bulgularını belgeler; harici Project güncellemesi,
GCP kurulumu, dağıtım veya tamamlanma onayı yapıldığı anlamına gelmez.

## 14 Ekim doğrulama özeti

- `frontend`: `pnpm install --frozen-lockfile` sonrası `pnpm test`, `pnpm lint`
  ve `pnpm build` geçti; Vitest sonucu **5 dosya / 24 test başarılı**.
- `api/openapi.yaml`: YAML ayrıştırması ve Redocly doğrulaması geçti. Redocly,
  `info.license` alanı ve `/health` için 4XX response eksikliği hakkında iki
  uyarı verdi; doğrulama hatası yoktur.
- `PROJECT_BACKLOG_IMPORT.json` JSON olarak doğrulandı; GitHub'a aktarılmadı.
- Backend bağımlılıkları geçici bir ortamda kuruldu. Python 3.14 ile mevcut
  sürüm aralıklarının çözümünde `tests/test_health.py` içindeki her test,
  TestClient çağrısında 10 saniye içinde tamamlanmadı. Test keşfi iki testi
  buldu; bu sonuç PASS değildir ve Efe ile sürüm sabitleme/uyumluluk incelemesi
  gerektirir.
- Secret desen kontrolünde yalnız `backend/.env.example` içindeki kasıtlı
  yer-tutucu MongoDB URI bulundu; gerçek credential tespit edilmedi.
