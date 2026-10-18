# HireTrack

HireTrack, insan kontrolünü koruyan AI destekli bir applicant tracking system'dir.
AI değerlendirmeleri yalnız tavsiye niteliğindedir; işe alma, ret veya teklif
kararı vermez.

Proje planı, ders çıktıları, haftalık raporlar ve uygulama rehberleri için
[belge dizinine](docs/README.md) bakın.

## Backend'i yerelde çalıştırma

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

`backend/.env` içindeki `MONGODB_URI` değerini kendi Atlas URI'nizle yerelde
doldurun. Bu dosya Git'e eklenmez. API başladığında frontend aşağıdaki adresleri
kullanabilir:

- `GET http://localhost:8000/v1/health` — API ve Atlas bağlantı durumu
- `GET http://localhost:8000/v1` — API kök bilgisi
- `http://localhost:8000/docs` — FastAPI'nin yerel interaktif dokümantasyonu

Vite frontend için `VITE_API_BASE_URL=http://localhost:8000/v1` ayarlanır.
