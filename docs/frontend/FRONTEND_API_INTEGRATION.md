# Frontend — FastAPI Entegrasyon Rehberi

Bu rehber, React/Vite istemcisinin HireTrack FastAPI backend'ine güvenli ve
tutarlı biçimde bağlanması içindir. Frontend **MongoDB Atlas'a doğrudan
bağlanmaz**; tüm veri erişimi FastAPI endpoint'leri üzerinden yapılır.

**6 Kasım 2026 — AWS-DOC-01:** Güncel bulut hedefi AWS; frontend/API
barındırma servisleri ve origin'leri henüz seçilmedi. [Geçiş kaydı](../architecture/AWS_TRANSITION.md)
ana kaynaktır. Gelecekte HTTPS, SPA deep-link yönlendirmesi ve açık CORS
origin'leri aynı kaynak commit'iyle doğrulanacak. `VITE_API_BASE_URL` build
ayarına seçilmiş API adresi girilir; `VITE_*` alanlarına AWS anahtarı veya
sunucu sırrı konmaz. Yerel çalışma adımları değişmez; canlı AWS kabulü yoktur.

```text
React / Vite → Axios → FastAPI (http://localhost:8000/v1) → MongoDB Atlas
```

## 1. Backend'i başlatma

Backend sahibi, Atlas URI'si bulunan yerel `backend/.env` dosyasıyla şu komutu
çalıştırır:

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload
```

Başarılı bağlantıyı doğrulamak için:

```bash
curl http://localhost:8000/v1/health
```

Beklenen cevap:

```json
{
  "status": "ok",
  "database": {
    "status": "connected"
  }
}
```

`degraded` durumu backend'in erişilebilir olduğunu ancak Atlas URI'sinin eksik
olduğunu veya veritabanına ulaşılamadığını gösterir. URI, parola ve Atlas
bağlantı ayrıntıları frontend'e verilmez.

## 2. Vite ortam değişkeni

Frontend projesinde `.env.local` oluşturun:

```env
VITE_API_BASE_URL=http://localhost:8000/v1
```

Vite yalnız `VITE_` ile başlayan değişkenleri istemciye aktarır. Bu nedenle bu
dosyaya MongoDB URI'si, Atlas database user parolası, JWT imzalama anahtarı
veya başka bir gizli değer koymayın. `.env.local` kaynak kontrolüne eklenmez.

## 3. Axios istemcisi

Önerilen dosya: `src/lib/api.ts`.

```ts
import axios from "axios";
import { useAuth } from "../auth";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const session = useAuth.getState().session;

  if (session?.token && !session.demo && Date.now() < session.expiresAt) {
    config.headers.Authorization = `Bearer ${session.token}`;
  }

  return config;
});
```

JWT yalnız `/auth/login` başarılı olduğunda bellek içi oturuma alınır; token
yoksa `Authorization` başlığı gönderilmez. Token'ı kalıcı tarayıcı depolamasına,
loga veya hata mesajına koymayın. Aday erişimi ve upload token'ları bu iç
kullanıcı JWT interceptor'ından ayrı tutulur.

## 4. İlk bağlantı testi

Örnek React bileşeni:

```tsx
import { useEffect, useState } from "react";
import { api } from "./lib/api";

type Health = {
  status: "ok" | "degraded";
  database: { status: "connected" | "not_configured" | "unavailable" };
};

export function ApiStatus() {
  const [health, setHealth] = useState<Health | null>(null);

  useEffect(() => {
    api.get<Health>("/health")
      .then(({ data }) => setHealth(data))
      .catch(() => setHealth({ status: "degraded", database: { status: "unavailable" } }));
  }, []);

  return <p>API: {health?.status ?? "kontrol ediliyor"}</p>;
}
```

Tarayıcı ağ sekmesinde istek adresinin
`http://localhost:8000/v1/health`, yanıtın da `200` ve `status: "ok"` olduğunu
doğrulayın.

## 5. CORS

Backend varsayılan olarak Vite geliştirme sunucusuna izin verir:

```text
http://localhost:5173
```

Frontend başka bir portta çalışıyorsa backend'in `backend/.env` dosyasındaki
`CORS_ORIGINS` değerine, virgülle ayrılmış biçimde eklenmelidir:

```env
CORS_ORIGINS=http://localhost:5173,http://localhost:4173
```

Backend yeniden başlatılmadan CORS değişikliği uygulanmaz. Geliştirme için
`*` kullanmayın; özellikle JWT kullanılan isteklerde yalnız güvenilen origin'ler
tanımlanır.

## 6. Sözleşme ve hata davranışı

Makinece okunabilir API sözleşmesi [api/openapi.yaml](../../api/openapi.yaml)
dosyasındadır. Frontend endpoint, istek gövdesi ve yanıt tiplerini bu dosyadan
uygulamalıdır.

| HTTP kodu | Frontend davranışı |
|---|---|
| `200` / `201` | Başarılı sonucu ekranda göster. |
| `202` | Upload doğrulandı ve işlem kabul edildi; AI sonucunun hazır olduğunu varsayma. |
| `401` | Oturum geçersizdir; token'ı temizle ve giriş ekranına yönlendir. |
| `403` | Yetki yoktur; erişim reddedildi mesajı göster. |
| `404` | Kaynak bulunamadı mesajı göster. |
| `422` | Kullanıcının düzeltebileceği alan doğrulama hatalarını göster. |
| `5xx` / ağ hatası | Genel hata ve yeniden deneme seçeneği göster; gizli teknik ayrıntıları gösterme. |

Canlı PDF yükleme akışında istemci dosyanın SHA-256 değerini hesaplar, 5 MB
(API taslağında 5.000.000 bayt) sınırını kontrol eder ve upload başlatma
yanıtındaki imzalı URL ile **tüm** `upload_headers` değerlerini nesne deposuna PUT isteğine
gönderir. Ardından `X-Upload-Completion-Token` ile tamamlama endpoint'ini
çağırır. Backend gerçek nesne sürümünün baytlarını doğrulamadan çıkarım başlamaz;
istemciye gelen `202` yalnız kabul edilen işlem durumudur. Upload sırrı,
completion token ve imzalı URL kalıcı depolamaya veya loga yazılmaz.
`candidate-view` yalnız başvuru durumunu gösterir; AI assessment yetkili iç
kullanıcı ekranına aittir.

**8 Kasım 2026 — W5-E01–04:** Yerel API ve AWS-02 S3 adaptör taslağı eklendi.
S3 taslağı `Content-Type`, `If-None-Match: *` ve Base64
`x-amz-checksum-sha256` başlıklarını imzalar. İstemci bunları değiştirmeden
iletir; checksum girişindeki hex SHA-256 ile imzalı başlıktaki Base64 değeri
aynı kodlama değildir. API CORS her iki upload credential başlığına izin verir;
S3 bucket CORS ve API Gateway ayarları ayrıca doğrulanacaktır.

Completion `202` yanıtının `processing_status` alanı tekrar çağrıda
`completed`, `uncertain` veya `failed` de olabilir; aynı işlem tekrar
başlatılmaz. Upload hatasında mevcut başvuru korunur; `401` veya `422`
sonrasında yeni upload intent alınır. `409` kabul edilmiş resume/eşzamanlı
değişim, `429` yapılandırılmış deneme sınırıdır. Başvuru tekrar oluşturulmaz.
İmzalı PUT'tan `403` gelirse hedef yenilenebilir. Önceki PUT yanıtı
kaybolup retry `412` döndürürse istemci completion'a geçer; mevcut
nesneye ancak backend'in sürüm ve byte doğrulaması başarılı olursa kabul verilir.

`frontend/src/applications.ts`, Barkın'ın önceden alınmış `d238d28` istemcisi
temelinde bu sözleşmeye uyarlandı. Bu daldaki aday formu hâlâ demo akışını
kullanır; Barkın'ın ayrı W5 UI dalıyla birleşme ve gerçek tarayıcı kabulü açık.
Personel başvuru okumaları güvenli `processing_status` ve varsa
`processing_anomaly_code` döndürür; token/nesne anahtarı döndürmez.

**Canlı açılış kapısı:** Efe/Emirhan güvenlik süreleri, saklama ve gerçek
SDK/runtime bileşimini; Kaan iş yürütme/toparlanmasını; Barkın/Umut canlı
başlık/CORS/tekrar akışını doğrular. Bu kararlar ve staging kanıtı gelmeden
varsayılan backend upload için `503` döndürür. İstemci AWS kimliği almaz.

## 7. İnsan kontrolü kuralı

Assessment endpoint'inden gelen AI sonucu tavsiyedir. Frontend, assessment'ı
"AI destekli" olarak etiketlemeli; belirsizlik veya anomaly bilgisini görünür
kılmalıdır. `Offer` ve `Rejected` pipeline geçişleri yalnız yetkili, oturum
açmış insan kullanıcı tarafından başlatılabilir. AI sonucuna göre otomatik
geçiş veya otomatik karar veren bir UI akışı oluşturulmaz.

## Bağlantı kontrol listesi

- [ ] Backend `GET /v1/health` yanıtında `status: "ok"` döner.
- [ ] Frontend `.env.local` içinde yalnız `VITE_API_BASE_URL` bulunur.
- [ ] Vite URL'si `/v1` ile biter.
- [ ] Tarayıcı isteğinde CORS hatası yoktur.
- [ ] Atlas URI'si, database user parolası veya JWT anahtarı frontend kodunda
      ya da Git'te yoktur.
