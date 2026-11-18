# EC2 release runbook — #102 / #75 (EMI-01)

**Status:** draft for review, 16 November 2026. This document authorizes no AWS
change, image push, secret creation, deployment or acceptance. Each step that
changes AWS, Atlas or the host keeps its own authorization (#144). Configuration
readiness is not deployment success.

Scope: one Arm64 host from the #156 stack, running `tls` (Caddy) → `web` (nginx,
SPA and `/v1` proxy) → `api`, with a one-shot `index-check` gate. There is no
worker service until #142, and candidate access stays disabled
(`CANDIDATE_ACCESS_ENABLED=false`) until its sender composition is reviewed and
deployed.

## Files

| File | Purpose |
|---|---|
| `compose.staging.yaml` | `index-check`, `api` and `web`; hardened containers, awslogs to the #156 log group, digest-pinned images. |
| `compose.https.yaml` | `tls` service; Caddy pinned by digest. |
| `deploy/staging/Caddyfile` | IP-address site, ACME `shortlived` profile, Let's Encrypt **staging** directory by default. |
| `frontend/Dockerfile`, `frontend/nginx.staging.conf` | Static web image; explicit SPA route allow-list. |
| `deploy/staging/release.env.example` | Non-secret references (image digests, stack outputs, origin). |
| `deploy/staging/secrets.ref.example` | SSM SecureString names with pinned versions; no values. |
| `deploy/staging/write-runtime-env.sh` | Writes the API secret env file (0600, tmpfs) from the pinned versions. |
| `deploy/staging/test-write-runtime-env.sh` | Synthetic negative checks for the writer and the log formats; no AWS call. |
| `deploy/staging/check-routes.sh` | SPA/API route checks, locally and on the host. |
| `deploy/staging/compose.local.yaml` | Local-only logging override for verification. |

## Prerequisites and dependencies

| Item | Owner | State on 16 November |
|---|---|---|
| #158 runtime index command (`app.prepare_runtime_indexes`) merged | Efe | Approved, not merged. `index-check` requires it. |
| #159 default backend image installs `requirements.lock` with hashes | Efe | Approved, not merged. The API image uses the default `standard` target. |
| #141 storage stack, then #156 host stack, executed by authorized change sets | Emirhan; Efe authorizes | Not executed. Order and cost are in the #144 execution package. |
| Atlas setup and runtime users; Elastic IP on the Atlas allowlist | Efe | Users reported created; the allowlist depends on the #156 Elastic IP. |
| SecureString parameters under `/hiretrack/runtime/` (names and versions only in Git) | Efe stores values; Emirhan supplies names | Not created. |
| Trusted-proxy decision (see blockers) | Efe (EFE-05) with Emirhan | Open. |
| Docker Compose plugin on the host | Emirhan | Missing: the #156 user data installs only `docker`. |

## 1. Identify the source

1. Use a commit on `main`; record its full SHA.
2. Confirm that CI passed on that exact SHA (`gh run list --commit <sha>`). A
   deployed SHA without passing checks is not a release candidate.

## 2. Build and record images (operator workstation)

Build both images for `linux/arm64` from a clean `git archive` of that SHA.
Then push them to the two ECR repositories named in the #156 parameters.

```sh
docker buildx build --platform linux/arm64 --tag <api-repo>:<sha> --push backend
docker buildx build --platform linux/arm64 --tag <web-repo>:<sha> --push frontend
docker buildx imagetools inspect <api-repo>:<sha>   # record the digest
docker buildx imagetools inspect <web-repo>:<sha>
```

- The API build runs `pip install` for Arm64, which needs emulation (QEMU/binfmt)
  on an x86-64 workstation. The web build runs Node on the build platform and
  only copies files into the Arm64 runtime stage.
- Record the following for each release in #102 and the weekly report:
  - source SHA and image digests;
  - the base image digests (`python:3.12-slim`, `node:22.13.0-bookworm-slim`,
    `nginx:stable-alpine`);
  - the Python version;
  - installed packages compared with `backend/requirements.lock`, using
    `pip list --format=freeze` inside the image.
- The lock still contains test tools; splitting runtime and development
  dependencies is a separate reviewed task.

## 3. Prepare the host (SSM Session Manager; no SSH)

1. Install the Docker Compose plugin from a pinned release with checksum
   verification (needs approval; AL2023 does not package it).
2. Check clock synchronization (`chronyc tracking`). Signed URLs, JWT expiry and
   ACME all depend on it.
3. Copy the reviewed `compose*.yaml`, `deploy/staging/` and a `release.env`
   containing the stack outputs and image digests. `release.env` is not secret
   and is git-ignored.

## 4. Deliver runtime secrets

```sh
sudo deploy/staging/write-runtime-env.sh deploy/staging/secrets.ref /run/hiretrack/api.env
```

- Only pinned `name:version` selectors are accepted; an unversioned (latest)
  read is never used.
- Values are never printed and are written single-quoted, so Compose does not
  interpolate them. Empty, multi-line, single-quote and backslash values are
  refused before the previous file is replaced (a trailing backslash would
  break Compose parsing).
- The destination must be an absolute path without `.`, `..` or symlinks, on a
  filesystem that `stat -f` reports as `tmpfs`. This is checked before any SSM
  read. The file lives on tmpfs, so a reboot requires rerunning this step.
- `bash deploy/staging/test-write-runtime-env.sh` runs the synthetic negative
  checks (Linux; stub `aws`, no AWS call; Compose round-trip when Docker is
  available).
- Rotation = a new parameter version, then an updated `secrets.ref`, then this
  step and a restart.
- Limitation: host root can read the value (the file, `docker inspect`). The
  instance role is shared by every container, and IMDS hop limit 2 lets every
  container obtain its credentials (accepted shared-role limitation, #144).

## 5. Prepare indexes (once per environment, separately authorized)

- Run `python -m app.prepare_runtime_indexes --prepare` from the API image with
  the **setup** identity. Use a separate tmpfs env file and delete it afterwards.
  The setup credential is never stored under `/hiretrack/runtime/` and never
  placed in the API env file.
- Exit codes and recovery are described in
  [RUNTIME_INDEX_SETUP.md](RUNTIME_INDEX_SETUP.md) (#158).

## 6. Start

```sh
docker compose -f compose.staging.yaml -f compose.https.yaml --env-file deploy/staging/release.env up -d
```

- `index-check` runs `--check` with the runtime identity. The API starts only if
  it exits 0. `/v1/health` does not report index readiness.
- The first certificate comes from the Let's Encrypt **staging** directory. When
  staging issuance and the checks below pass, set the production
  `STAGING_ACME_DIRECTORY` in `release.env` and restart `tls`.
- After browser-trusted HTTPS works, update the #141 `FrontendOrigin` (CORS-only
  change set) to the exact `https://<PublicIp>` origin.

## 7. Verify

- `deploy/staging/check-routes.sh https://<PublicIp>`. With the staging CA, add
  `--cacert <staging root>`; do not use `-k` for recorded evidence.
- `curl https://<PublicIp>/v1/health`: record the reported state.
- Log streams for `index-check`, `api`, `web` and `tls` appear in the #156 log
  group, without URIs, secrets or candidate content. Request a synthetic query
  value (for example `/status?upload_secret=synthetic`) and confirm it is absent:
  the API runs with `--no-access-log`, nginx logs only `$uri` (no query string)
  with `error_log` at `crit`, and Caddy has no access-log directive.
- Negative checks with the shared role:
  - `ssm:PutParameter` is denied;
  - a parameter outside the granted path is denied;
  - S3 list/delete is denied;
  - the web container environment holds no database secret.

## Rollback and stop

- **Application:** set the previous image digests in `release.env`, then run
  `docker compose ... up -d`. Index preparation is additive and needs no
  rollback; data is never rewritten by this procedure.
- **Host:** stop and start manually (`aws ec2 stop-instances` /
  `start-instances`) according to the #144 operating window. Stack deletion and
  cleanup are separate authorized actions.

## Known blockers and limitations

1. **Proxy headers make the candidate per-IP limit global.**
   `backend/app/candidate_access.py` limits requests per `request.client.host`.
   Behind Caddy → nginx, that is the nginx container address, so the per-IP
   limit becomes a global limit. Two things are needed:
   - uvicorn `--proxy-headers` with `--forwarded-allow-ips` restricted to the
     web container;
   - a controlled `X-Forwarded-For`: Caddy already replaces client values, and
     nginx would forward Caddy's value.

   This configuration is **not** included and waits for the trusted-proxy
   decision (EFE-05). Candidate access is disabled in this release, which
   contains the impact.
2. No worker process (#142); assessments are not processed on this host.
3. The `nginx:stable-alpine` and `node` base images are referenced by tag and
   must be recorded by digest per release (step 2).
4. Arm64 builds and container route checks are recorded only once they are
   actually run; see the #102 PR for the actual checks.
