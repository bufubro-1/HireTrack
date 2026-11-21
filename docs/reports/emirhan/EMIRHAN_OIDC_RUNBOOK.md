# HireTrack Staging — GitHub Actions OIDC Setup Runbook

**Owner:** Emirhan Sandal
**Target environment:** `hiretrack-staging`
**Status:** On 16 October 2026, the GCP identity and least-privilege role
bindings were created; the GitHub Actions deployment workflow is in a PR for
review.

> **6 November 2026 — AWS-DOC-01:** This is the historical GCP Workload Identity
> Federation (WIF) setup record, not an AWS IAM/STS setup guide. The current
> [AWS transition record](../../architecture/AWS_TRANSITION.md) defines the
> review requirements for short-lived OIDC credentials, repository/environment
> trust boundaries, and separate deploy/runtime roles; AWS permissions remain
> **UNVERIFIED**. The workflow trigger description below is historical: the
> [deploy-staging.yml](https://github.com/bufubro-1/HireTrack/blob/61b1a27689e12109374e1534d6d1969d09278d00/.github/workflows/deploy-staging.yml)
> workflow ran only manually via `workflow_dispatch` and targeted GCP. This
> documentation note does not modify workflows/identities or trigger deployments.
>
> **18 November 2026 correction:** `deploy-staging.yml` was removed from `main`
> by PR #175; the link above is pinned to `61b1a27`, the last `main` commit
> containing it.

## Purpose and scope

GitHub Actions authenticates to GCP via Workload Identity Federation (WIF)
without using exported service-account JSON keys. This runbook authorizes
staging deployments exclusively from the reviewed `main` branch of the
`bufubro-1/HireTrack` repository. The PR CI workflow does not use cloud
credentials.

## Resources to provision

| Resource | Recommended name | Purpose |
|---|---|---|
| Deploy service account | `hiretrack-staging-deployer` | CI/CD identity separate from the runtime service account |
| Workload Identity Pool | `github-actions-pool` | Trust boundary for GitHub OIDC tokens |
| OIDC provider | `github-actions-provider` | Issuer verification for `token.actions.githubusercontent.com` |

The provider attribute condition accepts only the designated repository and
branch:

```text
assertion.repository == 'bufubro-1/HireTrack' && assertion.ref == 'refs/heads/main'
```

Required attribute mapping:

```text
google.subject=assertion.sub
attribute.repository=assertion.repository
attribute.ref=assertion.ref
attribute.repository_owner=assertion.repository_owner
```

## Least-privilege matrix

| Principal | Resource | Role | Rationale |
|---|---|---|---|
| GitHub WIF principal set | Deploy service account | `roles/iam.workloadIdentityUser` | Allows the GitHub OIDC token to impersonate only the deploy identity |
| Deploy service account | Artifact Registry `hiretrack` | `roles/artifactregistry.writer` | Push container images |
| Deploy service account | Cloud Run project/service | `roles/run.admin` | Deploy new Cloud Run revisions |
| Deploy service account | `hiretrack-api-staging` runtime account | `roles/iam.serviceAccountUser` | Attach the runtime service account to the Cloud Run service |
| Deploy service account | Each required secret | `roles/secretmanager.secretAccessor` | Reference secrets only during runtime service deployment |

`Owner`, `Editor`, service-account JSON keys, and project-wide Secret Manager
access are never granted. Existing least-privilege bucket permissions on the
runtime service account remain unchanged.

## Applied access configuration

- Workload Identity Pool: `github-actions-pool`
- OIDC provider: `github-actions-provider`
- Project number: `977524579543`
- Bound GitHub attribute: `repository=bufubro-1/HireTrack`
- Deploy service account:
  `hiretrack-staging-deployer@hiretrack-staging.iam.gserviceaccount.com`
- Runtime service account:
  `hiretrack-api-staging@hiretrack-staging.iam.gserviceaccount.com`

The deploy service account was granted `Artifact Registry Writer` on the
Artifact Registry `hiretrack` repository, `Cloud Run Admin` on the project, and
`Service Account User` on the runtime service account. The WIF principal set
holds the `Workload Identity User` role on the deploy service account.

## GitHub workflow boundary

`.github/workflows/deploy-staging.yml` triggers only on `main` when backend or
workflow files change, or via manual dispatch. Only the deploy job requests
`id-token: write`; the PR CI workflow uses no cloud permissions. Container
images are tagged with the commit SHA, and the resulting Cloud Run revision name
and URL are recorded at the end of deployment.

## Verification and rollback

1. Verify that the GitHub Actions deploy job exchanges an OIDC token via WIF and
   that no JSON key is used.
2. Push a test image to Artifact Registry; if the Atlas/secret contract is not
   yet ready, the workflow stops before deploying a Cloud Run revision.
3. Verify that the provider attribute condition rejects tokens from feature
   branches and other repositories.
4. On incident or rollback, remove the provider's
   `roles/iam.workloadIdentityUser` binding; the runtime service account and
   active application revisions remain unaffected.
