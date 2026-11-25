#!/usr/bin/env bash
# Offline checks for the HTTPS readiness gate in start.sh (#102).
# Linux only (GNU date and stat). docker, aws, curl, sleep and the secret
# writer are stubs; nothing reaches AWS, ECR or a real endpoint.
#
#   bash deploy/staging/test-start-readiness.sh
set -euo pipefail
export LC_ALL=C
here=$(cd -- "$(dirname -- "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
failures=0
pass() { echo "PASS $1"; }
fail() { echo "FAIL $1"; failures=$((failures + 1)); }

mkdir -p "$work/repo/deploy/staging" "$work/bin"
cp "$here/start.sh" "$work/repo/deploy/staging/start.sh"
printf 'synthetic\n' > "$work/ca.pem"
printf 'JWT_SECRET=/hiretrack/runtime/api/jwt-secret:1\n' > "$work/repo/deploy/staging/secrets.ref"
# Record the references supplied to the secret writer, one second in the past.
cat > "$work/repo/deploy/staging/write-runtime-env.sh" <<'EOF'
#!/usr/bin/env bash
mkdir -p "$(dirname "$2")" && cp "$1" "$2" && touch -d '-1 second' "$2"
EOF
cat > "$work/bin/docker" <<'EOF'
#!/usr/bin/env bash
echo "docker $*" >> "$FAKE_LOG"
# Drain the piped registry password like the real login, so the writer never gets SIGPIPE.
[[ $1 == login ]] && cat > /dev/null
case "$*" in
  *"ps -aq index-check"*) echo check-id ;;
  *"ps -q api"*) echo api-id ;;
  *State.ExitCode*) echo 0 ;;
  *State.StartedAt*) date -u +%Y-%m-%dT%H:%M:%SZ ;;
esac
EOF
cat > "$work/bin/aws" <<'EOF'
#!/usr/bin/env bash
echo synthetic-token
EOF
cat > "$work/bin/curl" <<'EOF'
#!/usr/bin/env bash
echo "curl $*" >> "$FAKE_LOG"
case $FAKE_HEALTH in
  down) echo "curl: (7) Failed to connect" >&2; exit 7 ;;
  unavailable) echo '{"status":"ok","database":{"status":"unavailable"}}' ;;
  late) n=$(grep -c '^curl ' "$FAKE_LOG"); [[ $n -ge 3 ]] && echo '{"status":"ok","database":{"status":"connected"}}' || exit 7 ;;
  connected) echo '{"status":"ok","database":{"status":"connected"}}' ;;
esac
EOF
printf '#!/usr/bin/env bash\nexit 0\n' > "$work/bin/sleep"
chmod +x "$work/bin/"* "$work/repo/deploy/staging/"*.sh

release() {
  cat > "$work/repo/deploy/staging/release.env" <<EOF
HIRETRACK_API_IMAGE=123456789012.dkr.ecr.eu-north-1.amazonaws.com/synthetic/api@sha256:$(printf 'a%.0s' {1..64})
HIRETRACK_WEB_IMAGE=123456789012.dkr.ecr.eu-north-1.amazonaws.com/synthetic/web@sha256:$(printf 'b%.0s' {1..64})
STAGING_PUBLIC_IP=192.0.2.10
HIRETRACK_RUNTIME_ENV_FILE=$work/run/api.env
HIRETRACK_READINESS_ATTEMPTS=4
$1
EOF
}

run() {
  local health=$1
  shift
  : > "$work/log"
  rc=0
  (cd "$work/repo" && PATH="$work/bin:$PATH" FAKE_LOG="$work/log" FAKE_HEALTH=$health \
    bash deploy/staging/start.sh "$@") > "$work/out" 2>&1 || rc=$?
  probes=$(grep -c '^curl ' "$work/log" || true)
}

# 1. TLS endpoint unavailable: bounded probes, non-zero exit, no success line.
release "STAGING_TLS_CA_FILE=$work/ca.pem"
run down
if [[ $rc -eq 6 && $probes -eq 4 ]] && ! grep -q 'readiness confirmed' "$work/out"; then
  pass "unavailable TLS endpoint fails after 4 bounded probes"
else
  fail "unavailable TLS endpoint (rc=$rc, probes=$probes)"
fi

# 2. HTTPS answers but the database is not connected: not a successful release.
run unavailable
if [[ $rc -eq 6 && $probes -eq 4 ]]; then
  pass "unconnected database fails"
else
  fail "unconnected database (rc=$rc, probes=$probes)"
fi

# 3. Ready on the third probe: success, verified against the expected CA over HTTPS.
run late
if [[ $rc -eq 0 && $probes -eq 3 ]] && grep -q -- "--proto =https" "$work/log" &&
    grep -q -- "--cacert $work/ca.pem" "$work/log" && grep -q 'https://192.0.2.10:443/v1/health' "$work/log" &&
    ! grep -q -- ' -k\| --insecure' "$work/log"; then
  pass "readiness after retries uses HTTPS and the staging CA"
else
  fail "readiness after retries (rc=$rc, probes=$probes)"
fi

# 4. Let's Encrypt production: system trust store, no --cacert needed.
release "STAGING_ACME_DIRECTORY=https://acme-v02.api.letsencrypt.org/directory"
run connected
if [[ $rc -eq 0 && $probes -eq 1 ]] && ! grep -q -- '--cacert' "$work/log"; then
  pass "production issuer uses the system trust store"
else
  fail "production issuer (rc=$rc, probes=$probes)"
fi

# 5. Non-production issuer without a CA file: refused before any change.
release ""
run connected
if [[ $rc -eq 2 && ! -s $work/log ]]; then
  pass "missing staging CA refused before docker or curl"
else
  fail "missing staging CA (rc=$rc)"
fi

# 6. STAGING_HTTPS_PORT override: the probe uses the port Compose publishes.
release "STAGING_TLS_CA_FILE=$work/ca.pem
STAGING_HTTPS_PORT=8443"
run connected
if [[ $rc -eq 0 ]] && grep -q 'https://192.0.2.10:8443/v1/health' "$work/log" &&
    ! grep -q 'https://192.0.2.10/v1/health\|:443/' "$work/log"; then
  pass "HTTPS port override is probed"
else
  fail "HTTPS port override (rc=$rc)"
fi

# 7. An invalid port is refused before any change.
release "STAGING_TLS_CA_FILE=$work/ca.pem
STAGING_HTTPS_PORT=443x"
run connected
if [[ $rc -eq 2 && ! -s $work/log ]]; then
  pass "invalid HTTPS port refused before docker or curl"
else
  fail "invalid HTTPS port (rc=$rc)"
fi

# 8. A manual start while another process holds the host lock (an SSM release
#    in progress): refused with exit 7 before any docker or curl call.
release "STAGING_TLS_CA_FILE=$work/ca.pem"
# exec keeps the lock in the background process itself, so killing it releases the lock.
bash -c 'exec 8>"$1"; flock 8; exec sleep 30' _ "$work/repo/.release.lock" &
holder=$!
for _ in $(seq 50); do
  flock -n "$work/repo/.release.lock" true 2>/dev/null || break
  command sleep 0.1
done
run connected
if [[ $rc -eq 7 && ! -s $work/log ]] && grep -q 'Another release or start is running' "$work/out"; then
  pass "manual start during a held lock exits 7 before any change"
else
  fail "manual start during a held lock (rc=$rc)"
fi

cat > "$work/bin/rotation-editor" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
# The editor must run with the release lock held.
if flock -n .release.lock true; then
  exit 1
fi
printf 'JWT_SECRET=/hiretrack/runtime/api/jwt-secret:2\n' > "$1"
EOF
chmod +x "$work/bin/rotation-editor"
refs=$work/repo/deploy/staging/secrets.ref
EDITOR="$work/bin/rotation-editor" run connected --rotate-secrets
kill "$holder" 2>/dev/null || true
wait "$holder" 2>/dev/null || true
if [[ $rc -eq 7 && ! -s $work/log ]] &&
    grep -qx 'JWT_SECRET=/hiretrack/runtime/api/jwt-secret:1' "$refs"; then
  pass "manual rotation during a held lock preserves the secret references"
else
  fail "manual rotation during a held lock (rc=$rc)"
fi

EDITOR="$work/bin/rotation-editor" run connected --rotate-secrets
if [[ $rc -eq 0 ]] &&
    grep -qx 'JWT_SECRET=/hiretrack/runtime/api/jwt-secret:2' "$work/run/api.env" &&
    grep -qx 'JWT_SECRET=/hiretrack/runtime/api/jwt-secret:2' "$work/out"; then
  pass "manual rotation edits under the lock and delivers the new version"
else
  fail "manual rotation did not deliver the new version (rc=$rc)"
fi

# 9. Started by the SSM document, which holds the lock on fd 9: the inherited
#    lock is reused, so the release proceeds instead of deadlocking.
: > "$work/log"
rc=0
(cd "$work/repo" && exec 9> .release.lock && flock -n 9 &&
  PATH="$work/bin:$PATH" FAKE_LOG="$work/log" FAKE_HEALTH=connected bash deploy/staging/start.sh) \
  > "$work/out" 2>&1 || rc=$?
if [[ $rc -eq 0 ]] && grep -q 'readiness confirmed' "$work/out"; then
  pass "start under the SSM document's inherited lock succeeds"
else
  fail "start under the inherited lock (rc=$rc)"
fi

# 10. Worker disabled (the default): no worker secret file, the pull and the
#     recreate are unchanged, and a worker left from an earlier release is removed.
rm -f "$work/repo/deploy/staging/worker-secrets.ref" "$work/run/worker.env"
release "STAGING_TLS_CA_FILE=$work/ca.pem
HIRETRACK_WORKER_ENV_FILE=$work/run/worker.env"
run connected
if [[ $rc -eq 0 && ! -e $work/run/worker.env ]] &&
    grep -q 'pull --quiet index-check api web tls$' "$work/log" &&
    grep -q -- '--profile worker rm -sf worker$' "$work/log" &&
    grep 'up -d' "$work/log" | grep -qv -- '--profile' &&
    grep -q '^Worker: disabled' "$work/out"; then
  pass "disabled worker leaves the release unchanged and removes a stale worker"
else
  fail "disabled worker (rc=$rc)"
fi

# 11. Worker enabled: its own secret file, pulled and started with the profile.
printf 'MONGODB_URI=/hiretrack/runtime/worker/mongodb-uri:1\nGEMINI_API_KEY=/hiretrack/runtime/worker/gemini-api-key:1\n' \
  > "$work/repo/deploy/staging/worker-secrets.ref"
release "STAGING_TLS_CA_FILE=$work/ca.pem
HIRETRACK_WORKER_ENV_FILE=$work/run/worker.env
WORKER_ENABLED=true"
run connected
if [[ $rc -eq 0 ]] &&
    grep -qx 'GEMINI_API_KEY=/hiretrack/runtime/worker/gemini-api-key:1' "$work/run/worker.env" &&
    ! grep -q 'GEMINI_API_KEY' "$work/run/api.env" &&
    grep -q -- '--profile worker pull --quiet index-check api web tls worker$' "$work/log" &&
    grep -q -- '--profile worker up -d --force-recreate --remove-orphans$' "$work/log" &&
    ! grep -q 'rm -sf worker' "$work/log" &&
    grep -q '^Worker: enabled' "$work/out" &&
    grep -qx 'GEMINI_API_KEY=/hiretrack/runtime/worker/gemini-api-key:1' "$work/out"; then
  pass "enabled worker gets its own secret file and the worker profile"
else
  fail "enabled worker (rc=$rc)"
fi

# 12. Worker enabled without its secret references: refused before any change.
rm -f "$work/repo/deploy/staging/worker-secrets.ref"
run connected
if [[ $rc -eq 2 && ! -s $work/log ]] && grep -q 'worker-secrets.ref is required' "$work/out"; then
  pass "enabled worker without worker-secrets.ref refused before docker or curl"
else
  fail "enabled worker without worker-secrets.ref (rc=$rc)"
fi

# 13. Only true or false: anything else is refused before any change.
release "STAGING_TLS_CA_FILE=$work/ca.pem
WORKER_ENABLED=yes"
run connected
if [[ $rc -eq 2 && ! -s $work/log ]]; then
  pass "invalid WORKER_ENABLED refused before docker or curl"
else
  fail "invalid WORKER_ENABLED (rc=$rc)"
fi

if [[ $failures -gt 0 ]]; then
  echo "$failures check(s) failed."
  exit 1
fi
echo "All checks passed."
