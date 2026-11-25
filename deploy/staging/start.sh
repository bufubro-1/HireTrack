#!/usr/bin/env bash
# The only start path for the EC2 release (#102): first start, start after a
# host reboot, secret rotation, ACME directory change and rollback. Each run
# redelivers the pinned secrets, checks the merged Compose configuration,
# pulls the digest-pinned images from private ECR and recreates every
# container, so no previous secret or setting stays active. index-check must
# pass before the API starts. Run as root from the repository root on the host.
#
#   sudo deploy/staging/start.sh
set -euo pipefail
if (( $# > 1 )) || [[ $# -eq 1 && $1 != --rotate-secrets ]]; then
  echo "Usage: $0 [--rotate-secrets]" >&2
  exit 2
fi
export LC_ALL=C
cd -- "$(dirname -- "$0")/../.."

# One release or start at a time on this host, shared with the SSM release
# document (#197). Reuse the lock that document already holds on fd 9;
# otherwise take it. A held lock stops this run before anything changes.
lock=.release.lock
[[ /proc/self/fd/9 -ef $lock ]] || exec 9>"$lock"
flock -n 9 || { echo "Another release or start is running on this host." >&2; exit 7; }

release=deploy/staging/release.env
refs=deploy/staging/secrets.ref
[[ -f $release && -f $refs ]] || { echo "release.env and secrets.ref are required." >&2; exit 2; }
# release.env holds only non-secret references (see release.env.example).
set -a
# shellcheck source=/dev/null
. "./$release"
set +a
env_file=${HIRETRACK_RUNTIME_ENV_FILE:-/run/hiretrack/api.env}
# The worker (#142) is off unless release.env sets WORKER_ENABLED=true; enabling
# it is a separate PM decision (#98). Its secrets (MONGODB_URI, GEMINI_API_KEY)
# go to their own file, so the API never holds the Gemini key (#99 decision).
worker_enabled=${WORKER_ENABLED:-false}
[[ $worker_enabled == true || $worker_enabled == false ]] ||
  { echo "WORKER_ENABLED must be true or false." >&2; exit 2; }
worker_refs=deploy/staging/worker-secrets.ref
worker_env_file=${HIRETRACK_WORKER_ENV_FILE:-/run/hiretrack/worker.env}
[[ $worker_enabled == false || -f $worker_refs ]] ||
  { echo "worker-secrets.ref is required when WORKER_ENABLED=true." >&2; exit 2; }

for image in "$HIRETRACK_API_IMAGE" "$HIRETRACK_WEB_IMAGE"; do
  [[ $image == *.dkr.ecr.eu-north-1.amazonaws.com/*@sha256:* ]] ||
    { echo "Images must be ECR references pinned by digest: $image" >&2; exit 2; }
done
registry=${HIRETRACK_API_IMAGE%%/*}
[[ ${HIRETRACK_WEB_IMAGE%%/*} == "$registry" ]] || { echo "API and web images must share one registry." >&2; exit 2; }

# The readiness probe (step 6) verifies the certificate against the expected
# CA: the system trust store for Let's Encrypt production, otherwise the CA
# root named by STAGING_TLS_CA_FILE. Checked before anything changes.
ca_opt=()
if [[ ${STAGING_ACME_DIRECTORY:-} != https://acme-v02.api.letsencrypt.org/directory ]]; then
  [[ -n ${STAGING_TLS_CA_FILE:-} && -f $STAGING_TLS_CA_FILE ]] ||
    { echo "STAGING_TLS_CA_FILE must name the issuing CA root for the HTTPS readiness probe." >&2; exit 2; }
  ca_opt=(--cacert "$STAGING_TLS_CA_FILE")
fi
# The same host port that compose.https.yaml publishes for Caddy's 443.
https_port=${STAGING_HTTPS_PORT:-443}
[[ $https_port =~ ^[1-9][0-9]{0,4}$ && $https_port -le 65535 ]] ||
  { echo "STAGING_HTTPS_PORT must be a TCP port number." >&2; exit 2; }
readiness_url="https://${STAGING_PUBLIC_IP:?STAGING_PUBLIC_IP is required in release.env}:$https_port/v1/health"
readiness_attempts=${HIRETRACK_READINESS_ATTEMPTS:-24}
[[ $readiness_attempts =~ ^[1-9][0-9]?$ ]] || { echo "HIRETRACK_READINESS_ATTEMPTS must be 1-99." >&2; exit 2; }

compose=(docker compose -f compose.staging.yaml -f compose.https.yaml --env-file "$release")
pull=(index-check api web tls)
if [[ $worker_enabled == true ]]; then
  compose+=(--profile worker)
  pull+=(worker)
fi

# 1. Secrets first: the merged configuration needs the mounted file to exist.
if [[ ${1:-} == --rotate-secrets ]]; then
  "${EDITOR:-vi}" "$refs"
fi
deploy/staging/write-runtime-env.sh "$refs" "$env_file"
if [[ $worker_enabled == true ]]; then
  deploy/staging/write-runtime-env.sh "$worker_refs" "$worker_env_file"
fi

# 2. Preflight with the real release inputs.
"${compose[@]}" config --quiet

# 3. Authenticate to private ECR with the instance role, pull by digest (also
#    for an uncached rollback) and drop the registry credential afterwards.
trap 'docker logout "$registry" >/dev/null 2>&1 || true' EXIT
aws ecr get-login-password --region eu-north-1 |
  docker login --username AWS --password-stdin "$registry" >/dev/null
"${compose[@]}" pull --quiet "${pull[@]}"
docker logout "$registry" >/dev/null

# 4. Recreate everything; Compose starts the API only after index-check exits 0.
#    A disabled worker is removed: an inactive profile is not an orphan, so
#    --remove-orphans would leave a worker from an earlier release running.
if [[ $worker_enabled == false ]]; then
  "${compose[@]}" --profile worker rm -sf worker
fi
"${compose[@]}" up -d --force-recreate --remove-orphans

# 5. Confirm the new containers are the active ones.
check_id=$("${compose[@]}" ps -aq index-check)
[[ $(docker inspect -f '{{.State.ExitCode}}' "$check_id") == 0 ]] ||
  { echo "index-check failed; the API was not started." >&2; exit 5; }
api_id=$("${compose[@]}" ps -q api)
[[ -n $api_id ]] || { echo "The API container is not running." >&2; exit 5; }
started=$(date -d "$(docker inspect -f '{{.State.StartedAt}}' "$api_id")" +%s)
[[ $started -ge $(stat -c %Y -- "$env_file") ]] ||
  { echo "The API started before the current secret file was written." >&2; exit 5; }

# 6. Readiness at the public entry point: HTTPS through Caddy with the expected
#    CA, and the API reporting a connected database. Bounded: attempts x 5 s.
for ((attempt = 1; ; attempt++)); do
  body=$(curl -sS --proto '=https' --connect-timeout 5 --max-time 10 ${ca_opt[@]+"${ca_opt[@]}"} \
    "$readiness_url" 2>/dev/null) || body=
  if [[ $body =~ \"database\":[[:space:]]*\{[[:space:]]*\"status\":[[:space:]]*\"connected\" ]]; then
    echo "HTTPS readiness confirmed at $readiness_url (attempt $attempt)."
    break
  fi
  ((attempt < readiness_attempts)) ||
    { echo "HTTPS readiness failed after $attempt attempt(s) at $readiness_url; the release is not successful." >&2; exit 6; }
  sleep 5
done
# Parameter names and versions only; never values.
echo "Active secret references:"
grep -E '^[A-Z]' "$refs"
if [[ $worker_enabled == true ]]; then
  echo "Worker: enabled; worker secret references:"
  grep -E '^[A-Z]' "$worker_refs"
else
  echo "Worker: disabled"
fi
echo "Images: $HIRETRACK_API_IMAGE $HIRETRACK_WEB_IMAGE"
echo "ACME directory: ${STAGING_ACME_DIRECTORY:-https://acme-staging-v02.api.letsencrypt.org/directory}"
