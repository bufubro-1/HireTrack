#!/usr/bin/env bash
# Failure-path log check for the tls service (#102 / #161 review).
# Runs the pinned Caddy image from compose.https.yaml with the release
# Caddyfile, only swapping the ACME issuer for `tls internal`, and no reachable
# `web` upstream. A request with synthetic path and query markers must return
# 502, be logged as an error, and leave neither marker in the container logs.
# Needs Docker and curl; no AWS call and no public certificate.
#
#   bash deploy/staging/test-caddy-error-log.sh
set -euo pipefail
export LC_ALL=C

here=$(cd -- "$(dirname -- "$0")" && pwd)
repo=$(cd -- "$here/../.." && pwd)
image=$(sed -n 's/^ *image: \(caddy:[^ ]*\)$/\1/p' "$repo/compose.https.yaml")
[[ $image == caddy:*@sha256:* ]] || { echo "FAIL no digest-pinned Caddy image in compose.https.yaml"; exit 1; }
port=${CADDY_TEST_PORT:-18443}
name=hiretrack-caddy-errlog-$$
path_marker=synthetic-path-marker-$RANDOM$RANDOM
query_marker=synthetic-query-marker-$RANDOM$RANDOM

# Same file, with the ACME issuer block replaced by a local CA.
caddyfile=$(sed '/^\ttls {$/,/^\t}$/c\	tls internal' "$here/Caddyfile")
grep -q 'tls internal' <<<"$caddyfile" || { echo "FAIL could not replace the tls block"; exit 1; }

trap 'docker rm -f "$name" >/dev/null 2>&1 || true' EXIT
# The Caddyfile goes in through the environment, so no host path is mounted.
docker run -d --name "$name" -p "127.0.0.1:$port:443" \
  -e STAGING_PUBLIC_IP=127.0.0.1 -e STAGING_ACME_DIRECTORY=https://acme.invalid \
  -e CADDYFILE="$caddyfile" --entrypoint sh "$image" \
  -c 'printf "%s\n" "$CADDYFILE" >/tmp/Caddyfile && exec caddy run --adapter caddyfile --config /tmp/Caddyfile' >/dev/null

# -k only because this local CA is throwaway; release evidence never uses -k.
code=000
for _ in $(seq 1 20); do
  code=$(curl -sk -o /dev/null -w '%{http_code}' -H "Referer: https://127.0.0.1/$path_marker" \
    "https://127.0.0.1:$port/$path_marker?token=$query_marker") || code=000
  [[ $code != 000 ]] && break
  sleep 1
done
sleep 1
logs=$(docker logs "$name" 2>&1)

failures=0
[[ $code == 502 ]] && echo "PASS unreachable upstream returns 502" ||
  { echo "FAIL expected 502, got $code"; failures=$((failures + 1)); }
grep '"logger":"http.log.error"' <<<"$logs" | grep -q '"status":502' && echo "PASS error is logged with its status" ||
  { echo "FAIL no http.log.error entry with status 502"; failures=$((failures + 1)); }
if grep -q -e "$path_marker" -e "$query_marker" <<<"$logs"; then
  echo "FAIL a synthetic marker appears in the tls container logs"; failures=$((failures + 1))
else
  echo "PASS neither marker appears in the tls container logs"
fi

[[ $failures -eq 0 ]] && echo "All checks passed." || { echo "$failures check(s) failed."; exit 1; }
