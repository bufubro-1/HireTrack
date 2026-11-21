#!/usr/bin/env bash
# Check the web container's SPA route allow-list and API proxying (#102).
# Usage: deploy/staging/check-routes.sh [base URL] [extra curl options...]
#   local: deploy/staging/check-routes.sh http://127.0.0.1:8080
#   host:  deploy/staging/check-routes.sh https://<PublicIp> --cacert <staging root>
set -euo pipefail
# Byte-wise character ranges; some locales (e.g. tr_TR) break [A-Z] matching.
export LC_ALL=C
base=${1:-http://127.0.0.1:8080}
shift || true

curl_extra=("$@")
fail=0
expect() {
  local want=$1 method=$2 path=$3 got
  got=$(curl -sS -o /dev/null -w '%{http_code}' -X "$method" ${curl_extra[@]+"${curl_extra[@]}"} "$base$path") || got=000
  if [[ $got == "$want" ]]; then
    printf 'ok   %s %-34s %s\n' "$method" "$path" "$got"
  else
    printf 'FAIL %s %-34s %s (expected %s)\n' "$method" "$path" "$got" "$want"
    fail=1
  fi
}

# Browser routes from frontend/src/App.tsx, Staff.tsx and Interviews.tsx.
for path in / /status /jobs/abc123 /jobs/abc123/apply /staff /staff/ /staff/login \
    /staff/applications /staff/applications/abc123 /staff/jobs /staff/jobs/new \
    /staff/jobs/abc123/edit /staff/users /interviews /interviews/abc123/scorecard; do
  expect 200 GET "$path"
done

# Unknown paths, traversal-like paths and non-GET methods are refused.
for path in /unknown /staff/unknown /staff/jobs/abc123 /interviews/abc123 \
    /jobs /jobs/abc123/apply/extra /status/extra /index.htm /.env; do
  expect 404 GET "$path"
done
expect 403 POST /staff/login

# The API is proxied under /v1 only.
expect 200 GET /v1
expect 404 GET /v1x

exit $fail
