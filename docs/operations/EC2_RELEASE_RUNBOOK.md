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
| `compose.staging.yaml` | `index-check`, `api` and `web`; hardened containers, awslogs to the #156 log group, digest-pinned images. The `worker` service (#142) exists only under the `worker` profile, which `start.sh` adds when `release.env` sets `WORKER_ENABLED=true` (a separate PM decision, #98). |
| `compose.https.yaml` | `tls` service; Caddy pinned by digest. |
| `deploy/staging/Caddyfile` | IP-address site, ACME `shortlived` profile, Let's Encrypt **staging** directory by default; error logs without request target or headers. |
| `frontend/Dockerfile`, `frontend/nginx.staging.conf` | Static web image; explicit SPA route allow-list. |
| `deploy/staging/release.env.example` | Non-secret references (image digests, stack outputs, origin). |
| `deploy/staging/secrets.ref.example` | SSM SecureString names with pinned versions; no values. |
| `deploy/staging/worker-secrets.ref.example` | The worker's own references (`MONGODB_URI`, `GEMINI_API_KEY`), read only when `WORKER_ENABLED=true` and written to `HIRETRACK_WORKER_ENV_FILE` (default `/run/hiretrack/worker.env`), so the API never holds the Gemini key. |
| `deploy/staging/write-runtime-env.sh` | Writes the API secret file (0600, owned by the container user, tmpfs) from the pinned versions. |
| `deploy/staging/start.sh` | The only start path: secret delivery, Compose preflight, ECR login, digest pull, recreate, post-start checks and the HTTPS readiness gate. |
| `deploy/staging/hiretrack-staging.service` | Optional `systemd` oneshot boot unit that runs `start.sh` after `network-online.target` and `docker.service` so EC2 stop/start recovers automatically while keeping secrets RAM-only (`tmpfs`). |
| `deploy/staging/test-start-readiness.sh` | Offline checks for the readiness gate: unavailable TLS endpoint, unconnected database, retries, CA selection; stubs only, no AWS call. |
| `deploy/staging/test-write-runtime-env.sh` | Synthetic negative checks for the writer and the log formats; no AWS call. |
| `deploy/staging/test-caddy-error-log.sh` | Failure-path check: the pinned Caddy image with an unavailable upstream logs a 502 without the synthetic path or query markers; Docker only, no AWS call. |
| `deploy/staging/check-routes.sh` | SPA/API route checks, locally and on the host. |
| `deploy/staging/compose.local.yaml` | Local-only logging override for verification. |

## Prerequisites and dependencies

| Item | Owner | State on 16 November | Update, 18 November | Update, 21 November |
|---|---|---|---|---|
| #158 runtime index command (`app.prepare_runtime_indexes`) merged | Efe | Approved, not merged. `index-check` requires it. | Merged on 17 November. | Verified on live Atlas in Gate 3 (`--prepare` and `--check` exit 0). |
| #159 default backend image installs `requirements.lock` with hashes | Efe | Approved, not merged. The API image uses the default `standard` target. | Merged on 17 November. | Gate 2c Arm64 API (`sha256:266852...`) and web (`sha256:189539...`) images built from `9813023` and verified in ECR. |
| #141 storage stack, then #156 host stack, executed by authorized change sets | Emirhan; Efe authorizes | Not executed. Order and cost are in the #144 execution package. | Both stacks created on 18 November from the pinned PR heads (`dce93c8`, `4afa1b6`); record in #171. Pre-execution authorization is **UNVERIFIED** and waits for PM disposition on #144. | Retained under #144 PM decision C; Gate 3 completed on `i-0fe57c4321877900b` (`14:15`–`15:07 UTC`) and host returned to `stopped`. |
| Atlas setup and runtime users; Elastic IP on the Atlas allowlist | Efe | Users reported created; the allowlist depends on the #156 Elastic IP. | Elastic IP is `13.51.244.223`. The allowlist entry is not yet confirmed. | Gate 2a allowlist (`13.51.244.223/32`) and roles confirmed; initial admin bootstrapped in Gate 3; temporary `hiretrack_setup` user deleted by PM (~`15:19 UTC`). |
| SecureString parameters under `/hiretrack/runtime/` (names and versions only in Git) | Efe stores values; Emirhan supplies names | Not created. | Not created. Names: `/hiretrack/runtime/api/mongodb-uri`, `/hiretrack/runtime/api/jwt-secret`. | Gate 2b done: `/hiretrack/runtime/api/mongodb-uri:1` and `/hiretrack/runtime/api/jwt-secret:1` created (`alias/aws/ssm`). |
| Trusted-proxy decision (see blockers) | Efe (EFE-05) with Emirhan | Open. | Open. | Open (`CANDIDATE_ACCESS_ENABLED=false` remains in effect). |
| Docker Compose plugin on the host | Emirhan | Missing: the #156 user data installs only `docker`. | Still missing on the host (`docker compose version` failed on 18 November). A pinned, checksum-verified install is now in step 3.1. | Gate 3 done: `docker/compose` `v5.7.1` installed and SHA-256 verified on host (`Docker engine 25.0.18`). |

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
   verification (needs approval; AL2023 does not package it). The #156 user
   data installs only `docker`. The plugin is installed here and not in user
   data, because changing the launch template would replace the instance and
   its root volume.

   Pinned release: `docker/compose` **v5.7.1** (published 11 November 2026),
   asset `docker-compose-linux-aarch64`, SHA-256
   `f2f49f903240895fa764c0dca3a14548b754ad9426f6b609ccaf55ec5a3aa2a5`. On 18
   November 2026 this value matched in both the release's `.sha256` asset and
   its `checksums.txt`. The newer v5.7.2 and v5.8.0 were released the day
   before. A version change is a reviewed runbook edit with a new checksum.

   Run as root through SSM Session Manager or Run Command:

   ```sh
   set -euo pipefail
   COMPOSE_VERSION=v5.7.1
   COMPOSE_SHA256=f2f49f903240895fa764c0dca3a14548b754ad9426f6b609ccaf55ec5a3aa2a5
   [ "$(uname -m)" = aarch64 ]
   tmp=$(mktemp)
   curl -fsSL --proto '=https' --tlsv1.2 -o "$tmp" \
     "https://github.com/docker/compose/releases/download/${COMPOSE_VERSION}/docker-compose-linux-aarch64"
   echo "${COMPOSE_SHA256}  $tmp" | sha256sum -c -   # stops on mismatch
   install -D -o root -g root -m 0755 "$tmp" /usr/local/lib/docker/cli-plugins/docker-compose
   rm -f "$tmp"
   docker compose version   # expect: Docker Compose version v5.7.1
   ```

   - `curl` is restricted to HTTPS. The binary is installed only after its
     checksum matches. A failed download or a mismatch leaves no plugin
     installed.
   - `start.sh` (step 6) runs `docker compose ... --env-file
     deploy/staging/release.env config --quiet` after secret delivery, with the
     real release inputs. Separately, confirm on the authorized host that this
     Compose release works with the host Docker engine (25.0.14 on 18 November
     2026) by running `start.sh` once. If either fails, stop and record the
     error. Do not switch to an unpinned version.
   - Record the version and checksum with the release evidence. To remove the
     plugin, delete `/usr/local/lib/docker/cli-plugins/docker-compose`.
2. Check clock synchronization (`chronyc tracking`). Signed URLs, JWT expiry and
   ACME all depend on it.
3. Copy the reviewed `compose*.yaml`, `deploy/staging/` and a `release.env`
   containing the stack outputs and image digests. `release.env` is not secret
   and is git-ignored.

## 4. Runtime secrets

`start.sh` runs this step itself on every start:

```sh
sudo deploy/staging/write-runtime-env.sh deploy/staging/secrets.ref /run/hiretrack/api.env
```

- Only pinned `name:version` selectors are accepted; an unversioned (latest)
  read is never used.
- The file is **not** passed as container environment. `index-check` and `api`
  run as `10001:10001` and mount it read-only at `/app/.env`, which
  pydantic-settings loads. Docker therefore does not store the values in
  container metadata (`docker inspect` shows only the mount). The writer chowns
  the file to `10001:10001` with mode 0600.
- Values are never printed and are written single-quoted. Values that are empty,
  contain a line break (including a trailing one), a single quote, a backslash
  or `${` are refused, because python-dotenv would change them. A refused value
  leaves the previous file intact. The trailing newline added by the AWS CLI is
  the only one removed.
- The destination must be an absolute path without `.`, `..` or symlinks, on a
  filesystem that `stat -f` reports as `tmpfs`. This is checked before any SSM
  read. The file lives on tmpfs, so a reboot requires rerunning this step.
- `bash deploy/staging/test-write-runtime-env.sh` runs the synthetic negative
  checks (Linux; stub `aws`, no AWS call; Compose round-trip when Docker is
  available).
- For rotation, create the approved parameter version, then run from the
  repository root:

  ```sh
  sudo deploy/staging/start.sh --rotate-secrets
  ```

  Update the pinned versions in the editor that opens. The command holds the
  release lock while editing `secrets.ref`, delivering secrets and recreating
  the containers. If the lock is held, it exits 7 before opening the editor.
  If the editor exits with an error, startup stops before secret delivery.
- After a host reboot the tmpfs file is gone, so the API container cannot start
  (`create_host_path: false`), and `on-failure` containers are not restarted by
  the Docker daemon. Run `start.sh` again; it redelivers secrets and reruns
  `index-check` before the API starts.
- Limitation: host root can read the value (the tmpfs file). The
  instance role is shared by every container, and IMDS hop limit 2 lets every
  container obtain its credentials (accepted shared-role limitation, #144).

## 5. Prepare indexes (once per environment, separately authorized)

- Run `python -m app.prepare_runtime_indexes --prepare` from the API image with
  the **setup** identity. Use a separate tmpfs env file and delete it afterwards.
  The setup credential is never stored under `/hiretrack/runtime/` and never
  placed in the API env file.
- Exit codes and recovery are described in
  [RUNTIME_INDEX_SETUP.md](RUNTIME_INDEX_SETUP.md) (#158).

### First release including staff-session restoration (#250)

Complete this sequence before the first staging release that includes #250.
The new `index-check` requires `ttl_staff_sessions` before the API can
start. The staging workflow builds the images and then triggers the host
recreate in the same run, so finish the preflight before dispatching it.

1. Obtain separate PM approval for the Atlas role change. Grant these actions
   only on the `staff_sessions` collection in the staging database.

   | Atlas role | Required actions on `staff_sessions` |
   |---|---|
   | `hiretrack_setup_role` | `listIndexes`, `createIndex`, `createCollection` |
   | `hiretrack_api_role` | `listIndexes`, `find`, `insert`, `remove` |

2. From the approved release SHA, run `python -m app.prepare_runtime_indexes
   --prepare` with the setup identity. Use the release API image if it is
   already available, or run from `backend/` in the reviewed Python 3.12
   environment with hash-locked dependencies. This creates
   `ttl_staff_sessions` on `staff_sessions.expires_at` with a TTL of zero
   seconds. Handle the setup credential as described above.
3. From the same release SHA, run `python -m app.prepare_runtime_indexes
   --check` against the same database with the actual API runtime identity.
   This verifies the manifest and the runtime identity's index visibility.
   Record the scoped grant evidence, release SHA, and both exit codes in the
   release record.
4. Trigger the staging workflow or start the release manually after both
   commands exit `0`. If either fails, keep the current deployment in place
   and resolve the preflight failure before retrying the release.

## 6. Start

```sh
sudo deploy/staging/start.sh
```

`start.sh` first takes the host release lock `/opt/hiretrack/.release.lock`
(fd 9, `flock -n`). The SSM release document (#197) holds the same lock, and
`start.sh` reuses it when started from that document. If another release or
start holds the lock, `start.sh` exits 7 before changing anything; wait and run
it again. A manual change to `release.env` must happen under the same lock (see
Rollback).

In order, and stopping on the first failure:

1. Writes the secret file (step 4).
2. Runs the Compose preflight with `release.env`.
3. Logs in to private ECR with the instance role
   (`aws ecr get-login-password | docker login --password-stdin`), pulls the
   digest-pinned images, then logs out. Image references must be ECR
   `@sha256:` digests.
4. Runs `up -d --force-recreate`. `index-check` runs `--check` with the
   runtime identity, and the API starts only if it exits 0. `/v1/health` does
   not report index readiness.
5. Confirms that `index-check` exited 0 and that the API started after the
   current secret file was written. Prints parameter names and versions,
   image digests and the ACME directory for the release evidence; never values.
6. Probes `https://$STAGING_PUBLIC_IP:$STAGING_HTTPS_PORT/v1/health` through
   Caddy, using the same host port that `compose.https.yaml` publishes (default
   443), and returns success only when the response reports
   `"database": {"status": "connected"}`.
   The probe is HTTPS-only and verifies the certificate: with the Let's Encrypt
   production directory against the system trust store, otherwise against the
   CA root file named by `STAGING_TLS_CA_FILE` in `release.env`. Without that file
   `start.sh` stops before changing anything. It retries
   `HIRETRACK_READINESS_ATTEMPTS` times (default 24, 5 s apart) and exits 6 when
   readiness is not reached, so the release is not recorded as successful. It
   never uses `-k`.

- The first certificate comes from the Let's Encrypt **staging** directory. When
  staging issuance and the checks below pass, set the production
  `STAGING_ACME_DIRECTORY` in `release.env` and rerun `start.sh`, which recreates
  `tls` with the new directory. Then confirm the active issuer:

  ```sh
  echo | openssl s_client -connect <PublicIp>:443 2>/dev/null | openssl x509 -noout -issuer
  # Staging: an issuer containing "(STAGING)". Production: no "(STAGING)".
  ```
- After browser-trusted HTTPS works, update the #141 `FrontendOrigin` (CORS-only
  change set) to the exact `https://<PublicIp>` origin.

### Automatic start on EC2 boot (`systemd`)

Because `compose.staging.yaml` intentionally uses `restart: "on-failure:5"` and
reads secrets only from RAM (`tmpfs` `/run/hiretrack/api.env`), containers stay
`exited 0` after an EC2 stop/start until `start.sh` runs again. To make future
host starts recover automatically without weakening the `tmpfs` secret boundary,
install the reviewed oneshot boot unit once on the host:

```sh
sudo install -m 0644 /opt/hiretrack/deploy/staging/hiretrack-staging.service /etc/systemd/system/hiretrack-staging.service
sudo systemctl daemon-reload
sudo systemctl enable hiretrack-staging.service
```

On subsequent EC2 starts, `systemd` waits for `network-online.target` and
`docker.service`, invokes `/opt/hiretrack/deploy/staging/start.sh` (which holds
`/opt/hiretrack/.release.lock`, redelivers pinned SSM secrets into `tmpfs`, runs
`index-check`, recreates the containers, renews short-lived Caddy TLS if due,
and verifies HTTPS `/v1/health`). Check boot status with:

```sh
sudo systemctl status hiretrack-staging.service --no-pager
```

### Optional AI worker (#142)

The worker stays off unless `release.env` sets `WORKER_ENABLED=true`.
Enabling it is a separate PM decision (#98) and is not part of a base release.

- **Prerequisites:** pinned `MONGODB_URI` and `GEMINI_API_KEY` SecureString
  parameters under `/hiretrack/runtime/worker/` (the host role already reads
  `/hiretrack/runtime/*`); `AI_PROVIDER=gemini` and verified
  `GEMINI_MODEL_ID` and `GEMINI_EMBEDDING_MODEL_ID` in `release.env`; and
  `deploy/staging/worker-secrets.ref` copied from
  `worker-secrets.ref.example`. Never put `GEMINI_API_KEY` in `secrets.ref`:
  that file feeds the API.
- **Worker-only key access — gate before provisioning `GEMINI_API_KEY`:**
  - Enforced today: only the worker mounts `worker.env`, so the key is not in
    the environment of `index-check`, `api`, `web` or `tls`. `secrets.ref`
    cannot name it (see above).
  - Not enforced: the host role reads `/hiretrack/runtime/*`
    (`infra/aws/runtime-host.yml`), and IMDS hop limit 2 gives every container
    that role's credentials. Any container can therefore call
    `ssm:GetParameter` with decryption on the worker's `GEMINI_API_KEY`
    parameter (for example `/hiretrack/runtime/worker/gemini-api-key`).
    IAM cannot tell the containers apart, because they share one principal.
    The API needs IMDS for S3 and SES, so hop limit 1 alone is not a fix.
  - Do not create the `GEMINI_API_KEY` parameter until the PM records one of
    these, with its IAM/network change separately approved and tested:
    (a) block IMDS from the containers that do not need it (for example a
    `DOCKER-USER` rule for `web` and `tls`) and accept the residual
    API-container read in writing; (b) move the worker to its own instance or
    role, with an explicit deny on `/hiretrack/runtime/worker/*` for the
    shared role; or (c) record the shared-role read as an accepted limitation,
    as #144 did for the API secrets.
- **Enable or disable:** edit `release.env` under the release lock and run
  `start.sh`, as for a rollback. With `true`, `start.sh` writes
  `HIRETRACK_WORKER_ENV_FILE` (default `/run/hiretrack/worker.env`), then pulls
  and recreates with `--profile worker`. With `false` or unset, it removes any
  worker container (`--profile worker rm -sf worker`). An inactive profile is
  not an orphan, so `--remove-orphans` alone would leave the old worker
  running.
- **Rotate worker secrets:** `--rotate-secrets` opens only `secrets.ref`.
  Edit `worker-secrets.ref` under the lock instead:

  ```sh
  cd /opt/hiretrack
  sudo bash -c 'exec 9>.release.lock && flock -n 9 &&
    "${EDITOR:-vi}" deploy/staging/worker-secrets.ref && deploy/staging/start.sh'
  ```
- **Check:** `start.sh` prints `Worker: enabled` and the worker's parameter
  names and versions, never values. A worker that cannot start exits 78 and logs
  `Worker not started: <reason>` (for example `missing MONGODB_URI` or
  `AI provider configuration invalid`), never a value. The `restart: "on-failure:5"` policy
  stops retrying after five failed starts.

## 7. Verify

- `deploy/staging/check-routes.sh https://<PublicIp>`. With the staging CA, add
  `--cacert <staging root>`; do not use `-k` for recorded evidence.
- `curl https://<PublicIp>/v1/health`: record the reported state.
- Log streams for `index-check`, `api`, `web` and `tls` appear in the #156 log
  group, without URIs, secrets or candidate content. Request a synthetic query
  path and query marker (for example `/synthetic-path-marker?upload_secret=synthetic`)
  and confirm that neither appears: the API runs with `--no-access-log`, nginx
  logs only a fixed route label (`api`, `asset` or `page`) with `error_log` at
  `crit`, and Caddy has no access-log directive.
- Failure path, before each release from the release commit:
  `bash deploy/staging/test-caddy-error-log.sh` and
  `bash deploy/staging/test-start-readiness.sh` must each end with `All checks passed.`
  Caddy error logs (for example an upstream 502) embed the request, so the
  Caddyfile deletes `request>uri` and `request>headers`; `status` and `err_id`
  remain. Record only the PASS/FAIL lines.
- Negative checks with the shared role:
  - `ssm:PutParameter` is denied;
  - a parameter outside the granted path is denied;
  - S3 list/delete is denied;
  - the web container environment holds no database secret.

## Rollback and stop

- **Application:** prefer the #197 workflow with `rollback_sha`. It records
  the rolled-back source in `DEPLOYED_SHA`; a manual rollback does not. For a
  manual rollback, set the previous image digests in `release.env` and run
  `start.sh` while holding the release lock for both, so an SSM release cannot
  interleave:

  ```sh
  cd /opt/hiretrack
  sudo bash -c 'exec 9>.release.lock && flock -n 9 &&
    "${EDITOR:-vi}" deploy/staging/release.env && deploy/staging/start.sh'
  ```

  A non-zero exit before the editor opens means another release holds the
  lock. Record the manual rollback, its digests and the stale `DEPLOYED_SHA`
  in #102. `start.sh` authenticates to ECR and pulls by digest, so the rollback
  works even when the previous image is not cached. Index preparation is additive and
  needs no rollback; data is never rewritten by this procedure.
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
5. **AWS Free Plan OIDC limitation (`NFR-09` disposition, 21 November 2026):**
   Per the [PM decision on #102](https://github.com/bufubro-1/HireTrack/issues/102#issuecomment-7063720302),
   automated GitHub Actions OIDC deployment (`NFR-09`, `.github/workflows/deploy-staging.yml`
   from #197 and `infra/aws/deploy-role.yml`) remains **BLOCKED** by the AWS Free Plan
   account restriction on creating IAM OIDC identity providers. To avoid introducing
   long-lived static IAM access keys into GitHub, `.github/workflows/deploy-staging.yml`
   stays inert (`STAGING_*` repository variables unset, verified offline in CI by
   `infra/aws/tests/test_deploy_role_policy.py` and `test_release_scripts.py`), and
   staging releases execute through this reviewed manual SSM runbook with pinned
   source SHAs and immutable ECR `@sha256:` image digests.
