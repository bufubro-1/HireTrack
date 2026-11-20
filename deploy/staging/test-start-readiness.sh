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
# The secret writer stub only creates the file, one second in the past.
cat > "$work/repo/deploy/staging/write-runtime-env.sh" <<'EOF'
#!/usr/bin/env bash
mkdir -p "$(dirname "$2")" && : > "$2" && touch -d '-1 second' "$2"
EOF
cat > "$work/bin/docker" <<'EOF'
#!/usr/bin/env bash
echo "docker $*" >> "$FAKE_LOG"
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
  : > "$work/log"
  rc=0
  (cd "$work/repo" && PATH="$work/bin:$PATH" FAKE_LOG="$work/log" FAKE_HEALTH=$1 \
    bash deploy/staging/start.sh) > "$work/out" 2>&1 || rc=$?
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

if [[ $failures -gt 0 ]]; then
  echo "$failures check(s) failed."
  exit 1
fi
echo "All checks passed."
