# HireTrack staging — GitHub Actions OIDC kurulum kaydı

**Sahip:** Emirhan Sandal  
**Hedef ortam:** `hiretrack-staging`  
**Durum:** 16 Ekim 2026'da GCP kimliği ve en az yetkili rol bağlantıları
oluşturuldu; GitHub Actions deploy workflow'u inceleme için PR'dadır.

> **6 Kasım 2026 — AWS-DOC-01:** Bu, tarihsel GCP WIF kurulum kaydıdır;
> AWS IAM/STS kurulum yönergesi değildir. Güncel [AWS geçiş kaydı](../../architecture/AWS_TRANSITION.md)
> kısa ömürlü OIDC, repo/environment güven sınırı ve ayrı deploy/runtime
> rollerinin inceleme gereksinimlerini tanımlar; AWS izinleri **UNVERIFIED**.
> Aşağıdaki workflow tetikleme açıklaması tarihsel kalır: mevcut
> [deploy-staging.yml](https://github.com/bufubro-1/HireTrack/blob/61b1a27689e12109374e1534d6d1969d09278d00/.github/workflows/deploy-staging.yml) yalnız
> `workflow_dispatch` ile manuel çalışır ve hâlâ GCP'ye yöneliktir. Bu görev
> workflow'u/kimlikleri değiştirmez veya dağıtım başlatmaz.
>
> **18 November 2026 correction:** `deploy-staging.yml` was removed from `main`
> by PR #175; the link above is pinned to `61b1a27`, the last `main` commit
> containing it.

## Amaç ve sınır

GitHub Actions, GCP service-account JSON anahtarı kullanmadan Workload Identity
Federation (WIF) ile kimlik doğrular. Bu kayıt yalnız
`bufubro-1/HireTrack` deposunun incelenmiş `main` dalından staging dağıtımına
yetki vermeyi hedefler. PR CI workflow'u bulut yetkisi kullanmaz.

## Oluşturulacak kaynaklar

| Kaynak | Önerilen ad | Amaç |
|---|---|---|
| Deploy service account | `hiretrack-staging-deployer` | Runtime hesabından ayrı CI/CD kimliği |
| Workload Identity Pool | `github-actions-pool` | GitHub OIDC tokenlarının güven sınırı |
| OIDC provider | `github-actions-provider` | `token.actions.githubusercontent.com` issuer doğrulaması |

Provider attribute condition yalnız şu deposu ve dalı kabul eder:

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

## Uygulanan erişim sınırı

- Workload Identity Pool: `github-actions-pool`
- OIDC provider: `github-actions-provider`
- Project number: `977524579543`
- Bağlı GitHub attribute: `repository=bufubro-1/HireTrack`
- Deploy service account:
  `hiretrack-staging-deployer@hiretrack-staging.iam.gserviceaccount.com`
- Runtime service account:
  `hiretrack-api-staging@hiretrack-staging.iam.gserviceaccount.com`

Deploy hesabına Artifact Registry `hiretrack` deposunda `Artifact Registry
Writer`, projede `Cloud Run Admin` ve runtime hesabında `Service Account User`
verildi. WIF principal seti aynı deploy hesabında `Workload Identity User`
rolüne sahiptir.

## GitHub workflow sınırı

`.github/workflows/deploy-staging.yml` yalnız `main` dalında backend veya
workflow değiştiğinde ya da elle çalıştırıldığında devreye girer. Deploy job'ı
`id-token: write` iznini alır; PR CI workflow'u bulut yetkisi kullanmaz. İmaj
etiketi commit SHA'dır; deploy sonunda Cloud Run revision adı ve URL'si
kaydedilir.

## Doğrulama ve geri alma

1. GitHub Actions deploy job'ı WIF ile token alır; JSON key kullanılmadığı
   doğrulanır.
2. Artifact Registry'ye test image push edilir; Cloud Run revision deploy
   edilmez, Atlas/secret sözleşmesi hazır değilse işlem burada biter.
3. Provider condition'ın feature branch ve başka repo tokenlarını reddettiği
   kontrol edilir.
4. Sorunda provider'ın `roles/iam.workloadIdentityUser` binding'i kaldırılır;
   runtime service account ve uygulama revision'ları etkilenmez.
