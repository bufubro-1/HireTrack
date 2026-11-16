# HireTrack

HireTrack, insan kontrolünü koruyan AI destekli bir applicant tracking system'dir.
AI değerlendirmeleri yalnız tavsiye niteliğindedir; işe alma, ret veya teklif
kararı vermez.

Proje planı, ders çıktıları, haftalık raporlar ve uygulama rehberleri için
[belge dizinine](docs/README.md) bakın.

## Backend'i yerelde çalıştırma

Backend ve CI için Python 3.12 kullanın. `requirements.txt` doğrudan
bağımlılık aralıklarını, `requirements.lock` ise test edilen tam sürümleri ve
hash'leri içerir. Bağımlılıklar değiştirildiğinde kilidi Python 3.12 için
yeniden üretin ve temiz ortamda test edin:

```bash
cd backend
uv pip compile requirements.txt --python-version 3.12 --generate-hashes -o requirements.lock
```

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install --require-hashes -r requirements.lock
cp .env.example .env
uvicorn app.main:app --reload
```

Both backend container stages install `requirements.lock` with hash verification,
matching the CI dependency set. The lock still includes test/development tools;
splitting those dependencies is a separate reviewed change. Record the resolved
image digest, Python version and installed packages for each release.

`backend/.env` içindeki `MONGODB_URI` değerini kendi Atlas URI'nizle yerelde
doldurun. Bu dosya Git'e eklenmez. API başladığında frontend aşağıdaki adresleri
kullanabilir:

- `GET http://localhost:8000/v1/health` — API ve Atlas bağlantı durumu
- `GET http://localhost:8000/v1` — API kök bilgisi
- `http://localhost:8000/docs` — FastAPI'nin yerel interaktif dokümantasyonu

Vite frontend için `VITE_API_BASE_URL=http://localhost:8000/v1` ayarlanır.

Canlı oturum için `JWT_SECRET` ortam değişkenine en az 32 baytlık benzersiz,
rastgele bir gizli değer sağlayın; repo veya rapora yazmayın. Login şimdilik
MongoDB `internal_users` koleksiyonundaki aktif, normalize edilmiş e-postalı ve
bcrypt `password_hash` içeren hesapları okur. Hesap oluşturma ve hız sınırlama
henüz uygulanmadığından akış üretim kabulüne hazır değildir. Live modda
`/staff/jobs` recruiter ve administrator için kayıtlı ilanları gösterir,
taslak oluşturur ve geçerli taslağı yayınlar; diğer yönetim işlevleri henüz
bağlanmamıştır. Oluşturma ve yayınlamanın asgari audit bilgisi ilanla aynı
MongoDB belgesine atomik olarak yazılır;
genel audit API'sinde bu kaydın görüntülenmesi henüz uygulanmadı.

Yerel MongoDB entegrasyon testi isteğe bağlıdır ve yalnız localhost adresini
kabul eder. Örneğin, ayrılmış bir test MongoDB'si hazırken `backend` içinde:

```bash
HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:27017 python -m pytest tests/test_local_mongodb_integration.py -q
```

Test yalnız sentetik kayıt ekler; benzersiz test veritabanını silmez. Gerçek
veri içeren veya paylaşılan bir MongoDB örneği ile çalıştırmayın.

Tarayıcı → API → yerel MongoDB testini tekrarlamak için aynı sanal ortamda
`python -m pip install playwright==1.64.1` ve `python -m playwright install chromium`
çalıştırın; ardından `backend` içinde:

```bash
HIRETRACK_RUN_BROWSER_TEST=1 HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:27017 python -m pytest tests/e2e/test_recruitment_browser.py -q
```

Test geçici localhost portlarında API ve frontend başlatır, yalnız sentetik
verilerle çalışır ve test veritabanını silmez. Bu isteğe bağlı araç CI kilidine
dahil değildir; cihazda Node/pnpm ve Chromium'un sistem bağımlılıkları gerekir.
