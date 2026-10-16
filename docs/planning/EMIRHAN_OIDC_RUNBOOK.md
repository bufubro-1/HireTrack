# HireTrack staging — GitHub Actions OIDC kurulum kaydı

**Sahip:** Emirhan Sandal  
**Hedef ortam:** `hiretrack-staging`  
**Durum:** GCP'de kalıcı kimlik ve rol oluşturulması bekleniyor.

## Amaç ve sınır

GitHub Actions, GCP service-account JSON anahtarı kullanmadan Workload Identity
Federation (WIF) ile kimlik doğrular. Bu kayıt yalnız
`bufubro-1/HireTrack` deposunun incelenmiş `main` dalından staging dağıtımına
yetki vermeyi hedefler. PR CI workflow'u bulut yetkisi kullanmaz.

## Oluşturulacak kaynaklar

| Kaynak | Önerilen ad | Amaç |
|---|---|---|
| Deploy service account | `hiretrack-deployer-staging` | Runtime hesabından ayrı CI/CD kimliği |
| Workload Identity Pool | `github-actions-pool` | GitHub OIDC tokenlarının güven sınırı |
| OIDC provider | `github-actions-provider` | `token.actions.githubusercontent.com` issuer doğrulaması |

Provider attribute condition yalnız şu deposu ve dalı kabul etmelidir:

```text
assertion.repository == 'bufubro-1/HireTrack' && assertion.ref == 'refs/heads/main'
```

Gerekli attribute mapping:

```text
google.subject=assertion.sub
attribute.repository=assertion.repository
attribute.ref=assertion.ref
attribute.repository_owner=assertion.repository_owner
```

## En az yetki matrisi

| Principal | Kaynak | Rol | Neden |
|---|---|---|---|
| GitHub WIF principal set | Deploy service account | `roles/iam.workloadIdentityUser` | GitHub tokenının yalnız deploy kimliğini kullanabilmesi |
| Deploy service account | Artifact Registry `hiretrack` | `roles/artifactregistry.writer` | Container image push |
| Deploy service account | Cloud Run projesi/servisi | `roles/run.admin` | Yeni revision dağıtımı |
| Deploy service account | `hiretrack-api-staging` runtime hesabı | `roles/iam.serviceAccountUser` | Cloud Run servisini runtime kimliğiyle çalıştırmak |
| Deploy service account | Gerekli secretların her biri | `roles/secretmanager.secretAccessor` | Yalnız runtime deploy aşamasında secret referansı eklemek |

`Owner`, `Editor`, service-account JSON anahtarı ve proje geneli Secret Manager
erişimi verilmez. Runtime hesabının bucket üzerindeki mevcut sınırlı erişimi
değiştirilmez.

## GitHub workflow sınırı

WIF kaynakları oluşturulup provider resource name doğrulandığında, sadece
`main` push'u veya korumalı `staging` environment için ayrı deploy job'ına
`id-token: write` eklenir. PR workflow'u test/lint/build dışında GCP'ye
erişmez. Image tag yerine commit SHA ve image digest kaydedilir.

## Doğrulama ve geri alma

1. GitHub Actions deploy job'ı WIF ile token alır; JSON key kullanılmadığı
   doğrulanır.
2. Artifact Registry'ye test image push edilir; Cloud Run revision deploy
   edilmez, Atlas/secret sözleşmesi hazır değilse işlem burada biter.
3. Provider condition'ın feature branch ve başka repo tokenlarını reddettiği
   kontrol edilir.
4. Sorunda provider'ın `roles/iam.workloadIdentityUser` binding'i kaldırılır;
   runtime service account ve uygulama revision'ları etkilenmez.
