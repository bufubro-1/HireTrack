#!/usr/bin/env bash
# Write the API container's secret env file from pinned SSM SecureString
# parameter versions (#102). Values are never printed, logged or passed as
# command-line arguments; only parameter names and versions are reported.
#
#   sudo deploy/staging/write-runtime-env.sh deploy/staging/secrets.ref /run/hiretrack/api.env
set -euo pipefail
# Byte-wise character ranges; some locales (e.g. tr_TR) break [A-Z] matching.
export LC_ALL=C
umask 077

usage() {
  echo "usage: $0 <secrets.ref> <output env file>" >&2
  exit 2
}

[[ $# -eq 2 ]] || usage
refs=$1
out=$2
region=eu-north-1

[[ -f $refs ]] || { echo "Reference file not found." >&2; exit 2; }
case $out in
  /run/*|/dev/shm/*) ;;
  *) echo "Output must be on tmpfs (/run or /dev/shm)." >&2; exit 2 ;;
esac

out_dir=$(dirname -- "$out")
mkdir -p -m 0700 -- "$out_dir"
tmp=$(mktemp -- "$out_dir/.runtime-env.XXXXXX")
trap 'rm -f -- "$tmp"' EXIT

count=0
while IFS= read -r line || [[ -n $line ]]; do
  [[ -z $line || $line == \#* ]] && continue
  if [[ ! $line =~ ^([A-Z][A-Z0-9_]*)=(/hiretrack/runtime/[A-Za-z0-9/_.-]+):([1-9][0-9]*)$ ]]; then
    echo "Invalid reference line; expected VARIABLE=/hiretrack/runtime/<name>:<version>." >&2
    exit 3
  fi
  var=${BASH_REMATCH[1]}
  name=${BASH_REMATCH[2]}
  version=${BASH_REMATCH[3]}
  # A pinned version selector; an unversioned (latest) read is never used.
  if ! value=$(aws ssm get-parameter --region "$region" --with-decryption \
      --name "$name:$version" --query Parameter.Value --output text 2>/dev/null); then
    echo "Parameter read failed: $name:$version (check name, version and permissions)." >&2
    exit 4
  fi
  # Compose reads single-quoted env_file values literally (no interpolation).
  if [[ -z $value || $value == *$'\n'* || $value == *"'"* ]]; then
    echo "Parameter value rejected for $name:$version (empty, multi-line or quoted)." >&2
    exit 4
  fi
  printf "%s='%s'\n" "$var" "$value" >>"$tmp"
  unset value
  echo "Read $var from $name:$version"
  count=$((count + 1))
done <"$refs"

[[ $count -gt 0 ]] || { echo "No references found." >&2; exit 3; }
chmod 0600 -- "$tmp"
mv -f -- "$tmp" "$out"
trap - EXIT
echo "Wrote $count variable(s) to $out (mode 0600)."
