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

## DEL-04 contract handoff — 12 November 2026

Tracking: #87/#88 backend; Barkın owns #93/#94 UI; Umut owns independent
#105/#106 acceptance. Oğuzhan has no responsibility or dependency.
The [OpenAPI contract](../../api/openapi.yaml) defines the new mandatory write
payloads. This section describes backend behavior, not completed UI integration.

- All workflow mutations require a UUID `operation_id` and strict integer
  `expected_revision`. Applications and scorecard-list envelopes expose
  `workflow_revision`; assignment GET responses expose the owning document's
  revision. A job has its own revision independent of application revisions.
- A transition additionally requires `expected_state` and `target_state`.
  Retry an uncertain outcome with the **same identifier and identical body**.
  Authorized replay returns the original state/revision; other Application
  fields are read from the current record. Refresh the application before a
  new action. A different actor/body reusing the identifier receives `409`.
- On `409`, reload current state/version before creating a new operation.
  A lost response or `503` may be retried identically. A new operation identifier
  is not a safe substitute for reconciling an uncertain prior outcome.
  Invalid transition pairs return `422`; removed authority remains `403/404`,
  even when replaying a formerly successful request.
- Recruiter-only GET/PUT `/requisitions/{id}/responsible-managers` reads/replaces
  `manager_ids`. Only active human hiring managers are assignable. Responsibility
  controls manager transitions but does not broaden their organization-wide reads;
  old application-local `transition_manager_ids` grants no authority.
- Recruiter-only GET/PUT `/applications/{id}/interviewers` reads/replaces
  `interviewer_ids`. PUT requires Technical Interview; an empty list revokes
  assignments. Public job responses contain no responsibility membership.
- POST `/applications/{id}/scorecards` creates an assigned author's draft.
  PATCH `/applications/{id}/scorecards/{card_id}` replaces draft `criteria`.
  The four keys are `technical_knowledge`, `problem_solving`,
  `solution_reasoning`, `technical_communication`; values contain `rating` and
  `justification`. Draft criteria may be incomplete; omission/empty criteria
  clears the draft. Ratings, when provided, must be integers 1–5.
- POST `.../{card_id}/submit` requires all four complete criteria. POST
  `.../{card_id}/reopen` is recruiter-only and creates the next linked draft.
  Both take only operation/revision metadata. Submitted versions cannot be edited;
  the author must remain assigned. All scorecard writes require Technical Interview.
- Scorecard mutations return a stable receipt (`id`, `application_id`,
  `interviewer_id`, `version`, `status`, `previous_version_id`, `workflow_revision`),
  not feedback content. GET scorecards supplies current authorized content.
  Recruiter/manager reviewers see submissions; assigned interviewers also see
  their own drafts. Administrator reads remain audited. `format: legacy`
  records are read-only and retain the original two-rating fields; reopening
  one starts an empty version-one draft without inferred four-criterion values.

Old transition payloads and two-rating scorecard writes now return `422`.
AI assessments and scorecards remain advisory and never initiate transitions.

## DEL-05 candidate own-status handoff — 13 November 2026

Tracking: #72 backend; #95 frontend; #102 SES/security runtime; #105/#106 independent acceptance. The implementation is published in [PR #115](https://github.com/bufubro-1/HireTrack/pull/115); deployment and independent acceptance remain pending.

1. POST `/v1/candidate-access-requests` with `{application_id, email}`. Every syntactically valid matched/unmatched/throttled request receives the same empty 202; do not parse JSON or claim email delivery/existence. Candidate-access configuration/service unavailability may return sanitized 503; invalid payloads return sanitized 422.
2. POST `/v1/candidate-access-sessions` with `{application_id, code}`. Eight-digit codes expire after 600 seconds, are single-use and exhaust after five incorrect attempts. Invalid/expired/consumed/exhausted codes return the same 401. A successful exchange returns `{access_token, token_type: "bearer", expires_in: 900}`. A lost exchange response may leave the code consumed; request a fresh code rather than assuming replay returns the original token.
3. GET `/v1/applications/{application_id}/candidate-view` with `Authorization: Bearer <candidate token>`. The allowlist is `id`, `job_id`, `state`, `created_at`, optional `updated_at`. Pipeline state is public to the verified candidate; AI processing stages and all contact/resume/assessment/scorecard/audit data are excluded. Invalid/expired credentials return 401; a valid cross-application token or absent application returns 404.

All three operations use `Cache-Control: no-store`. Keep codes/tokens only in memory, separate from the staff session. Never use URLs, browser storage, logs or analytics payloads for credentials. Requesting another code does not revoke existing read sessions; new issuance supersedes the prior code. Tokens have fixed 900-second expiry and no refresh operation.

Selected rolling limits: three requests per application and normalized email per 900 seconds, 60-second issuance cooldown and twenty requests per trusted source IP per 900 seconds. Throttled requests still receive 202. The UI may display the resend timer but must not infer remaining server budget or application existence. No constant-time response guarantee is claimed.

Background delivery retains no plaintext code for restart recovery. Interrupted or uncertain sending is never automatically retried; the user can request a new code subject to the same limits. SES acceptance is not proof of mailbox receipt. Barkin owns UI behavior; Emirhan reviews runtime/proxy/SDK/secret configuration; Umut verifies the actual synthetic browser/email journey. Local captured-sender tests do not complete these gates.

Runtime/SES preparation follows the single [AWS-REGION-01 decision](../decisions.md#aws-region-01--confirmed-stockholm-staging-region): Stockholm (`eu-north-1`). This does not authorize provisioning or establish live email delivery.
