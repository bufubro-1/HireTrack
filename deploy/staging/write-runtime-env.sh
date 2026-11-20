#!/usr/bin/env bash
# Write the API container's secret env file from pinned SSM SecureString
# parameter versions (#102). Values are never printed, logged or passed as
# command-line arguments; only parameter names and versions are reported.
# The file is owned by the API container user (HIRETRACK_RUNTIME_OWNER,
# default 10001:10001 as in compose.staging.yaml) and mounted read-only.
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
owner=${HIRETRACK_RUNTIME_OWNER:-10001:10001}
[[ $owner =~ ^[0-9]+:[0-9]+$ ]] || { echo "HIRETRACK_RUNTIME_OWNER must be UID:GID." >&2; exit 2; }

[[ -f $refs ]] || { echo "Reference file not found." >&2; exit 2; }
# Validate the real destination before any AWS read or file creation: an
# absolute path with no '.'/'..' components and no symlinks, whose nearest
# existing ancestor is actually backed by tmpfs.
if [[ $out != /* || /$out/ == */../* || /$out/ == */./* || $(realpath -m -- "$out") != "$out" ]]; then
  echo "Output must be an absolute path without '.', '..' or symlinks." >&2
  exit 2
fi
out_dir=$(dirname -- "$out")
existing=$out_dir
until [[ -d $existing ]]; do existing=$(dirname -- "$existing"); done
if [[ $(stat -f -c %T -- "$existing") != tmpfs ]]; then
  echo "Output must be on tmpfs." >&2
  exit 2
fi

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
  # Command substitution drops every trailing newline, so a sentinel keeps them;
  # only the single newline that `--output text` appends is removed below.
  if ! value=$(aws ssm get-parameter --region "$region" --with-decryption \
      --name "$name:$version" --query Parameter.Value --output text 2>/dev/null && printf x); then
    echo "Parameter read failed: $name:$version (check name, version and permissions)." >&2
    exit 4
  fi
  value=${value%x}
  value=${value%$'\n'}
  # pydantic-settings parses the mounted file with python-dotenv. Inside single
  # quotes it still applies backslash and quote escapes and expands ${VAR}
  # (python-dotenv 1.2.4), so all three are refused. It also normalizes CR to LF,
  # so a carriage return is refused like a line feed.
  if [[ -z $value || $value == *$'\n'* || $value == *$'\r'* || $value == *"'"* || $value == *'${'* || $value == *\\* ]]; then
    echo "Parameter value rejected for $name:$version (empty, multi-line, carriage return, quote, backslash or \${)." >&2
    exit 4
  fi
  printf "%s='%s'\n" "$var" "$value" >>"$tmp"
  unset value
  echo "Read $var from $name:$version"
  count=$((count + 1))
done <"$refs"

[[ $count -gt 0 ]] || { echo "No references found." >&2; exit 3; }
chown -- "$owner" "$tmp"
chmod 0600 -- "$tmp"
mv -f -- "$tmp" "$out"
trap - EXIT
echo "Wrote $count variable(s) to $out (mode 0600)."
