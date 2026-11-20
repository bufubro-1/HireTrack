#!/usr/bin/env bash
# Synthetic negative checks for write-runtime-env.sh (#102 / #161 review).
# Linux only (needs /dev/shm on tmpfs); uses a stub `aws` and never calls AWS.
# Optional: with python-dotenv available, also round-trips accepted values
# through the parser that pydantic-settings uses for the mounted /app/.env.
#
#   bash deploy/staging/test-write-runtime-env.sh
set -euo pipefail
export LC_ALL=C

here=$(cd -- "$(dirname -- "$0")" && pwd)
writer=$here/write-runtime-env.sh
repo=$(cd -- "$here/../.." && pwd)
work=$(mktemp -d)
shm=$(mktemp -d -p /dev/shm)
disk=$(mktemp -d -p /var/tmp)
trap 'rm -rf -- "$work" "$shm" "$disk"' EXIT
failures=0

pass() { echo "PASS $1"; }
fail() { echo "FAIL $1"; failures=$((failures + 1)); }

# Stub aws: records each call and prints the synthetic value from $STUB_VALUE.
mkdir -p "$work/bin"
cat >"$work/bin/aws" <<'EOF'
#!/usr/bin/env bash
echo call >>"$STUB_CALLS"
printf '%s\n' "$STUB_VALUE"
EOF
chmod +x "$work/bin/aws"
export PATH="$work/bin:$PATH" STUB_CALLS="$work/calls"
# The writer chowns to the API container user; a non-root test owns the file itself.
export HIRETRACK_RUNTIME_OWNER="$(id -u):$(id -g)"
printf 'JWT_SECRET=/hiretrack/runtime/jwt:1\n' >"$work/refs"

run() { # run <out> <value>; sets rc
  : >"$STUB_CALLS"
  STUB_VALUE=$2 bash "$writer" "$work/refs" "$1" >/dev/null 2>&1 && rc=0 || rc=$?
}

# 1. Destinations that are not really on tmpfs are refused before any AWS call
#    or file creation.
ln -s "$disk" "$shm/escape"
for out in "/run/../var/tmp/x.env" "/dev/shm/../../var/tmp/x.env" "$shm/./x.env" \
  "$shm/escape/x.env" "relative/x.env" "$disk/x.env"; do
  run "$out" "synthetic"
  if [[ $rc -eq 2 && ! -s $STUB_CALLS && -z $(ls -A "$disk") ]]; then
    pass "refused $out"
  else
    fail "refused $out (rc=$rc, aws calls=$(wc -l <"$STUB_CALLS"))"
  fi
done

# 2. An accepted destination works and gets mode 0600.
good=$shm/api/api.env
run "$good" "synthetic-value"
if [[ $rc -eq 0 && $(stat -c %a "$good") == 600 && $(cat "$good") == "JWT_SECRET='synthetic-value'" ]]; then
  pass "writes tmpfs destination"
else
  fail "writes tmpfs destination (rc=$rc)"
fi

# 3. Values with backslashes are refused and the previous file is kept.
for n in 1 2 3 4; do
  value="synthetic$(printf '%*s' "$n" '' | tr ' ' '\\')"
  run "$good" "$value"
  if [[ $rc -eq 4 && $(cat "$good") == "JWT_SECRET='synthetic-value'" ]]; then
    pass "refused $n trailing backslash(es), previous file kept"
  else
    fail "refused $n trailing backslash(es) (rc=$rc)"
  fi
done

# 4. Trailing line breaks are refused, not trimmed, and the previous file is kept.
for value in $'synthetic-value\n' $'synthetic-value\n\n' $'\n'; do
  run "$good" "$value"
  if [[ $rc -eq 4 && $(cat "$good") == "JWT_SECRET='synthetic-value'" ]]; then
    pass "refused trailing line break, previous file kept"
  else
    fail "refused trailing line break (rc=$rc)"
  fi
done

# 4b. python-dotenv normalizes CR to LF, so embedded, trailing and CRLF carriage
#     returns are refused and the previous file is kept.
for value in $'synthetic\rvalue' $'synthetic-value\r' $'synthetic\r\nvalue' $'\r'; do
  run "$good" "$value"
  if [[ $rc -eq 4 && $(cat "$good") == "JWT_SECRET='synthetic-value'" ]]; then
    pass "refused carriage return, previous file kept"
  else
    fail "refused carriage return (rc=$rc)"
  fi
done

# 5. python-dotenv would expand ${VAR}, so such values are refused.
run "$good" 'x{${HOME}}y'
[[ $rc -eq 4 && $(cat "$good") == "JWT_SECRET='synthetic-value'" ]] &&
  pass "refused \${ interpolation, previous file kept" || fail "refused \${ interpolation (rc=$rc)"
run "$good" 'synthetic-value'

# 6. Accepted values survive the python-dotenv parser unchanged.
if python3 -c 'import dotenv' 2>/dev/null; then
  for value in 'synthetic-value' 'a$b%c"d e' 'mongodb+srv://u:p@h.example.test/db?x=1&y=2' 'p$q{x}'; do
    run "$good" "$value"
    got=$(python3 -c 'import sys; from dotenv import dotenv_values; print(dotenv_values(sys.argv[1])["JWT_SECRET"], end="")' "$good")
    [[ $rc -eq 0 && $got == "$value" ]] && pass "dotenv round-trip" || fail "dotenv round-trip for a synthetic value"
  done
else
  echo "SKIP dotenv round-trip (python-dotenv not available)"
fi

# 7. No request path or query reaches the log sinks.
if grep -q -- '--no-access-log' "$repo/compose.staging.yaml" &&
  grep -q 'access_log /dev/stdout sanitized;' "$repo/frontend/nginx.staging.conf" &&
  ! grep -E '^\s*log_format' "$repo/frontend/nginx.staging.conf" | grep -q -E '\$(request|args|query_string|request_uri|uri|document_uri)\b'; then
  pass "access logs exclude request paths and query strings"
else
  fail "access logs exclude request paths and query strings"
fi

[[ $failures -eq 0 ]] && echo "All checks passed." || { echo "$failures check(s) failed."; exit 1; }
