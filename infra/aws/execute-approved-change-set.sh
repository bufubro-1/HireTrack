#!/usr/bin/env bash
# Execute the notification-sender change set only if its ID is the approved ID (#90, README step 4).
# Usage: execute-approved-change-set.sh <change-set ID> <approved change-set ID>
# A missing, empty or different ID exits 1 without calling execute-change-set.
set -euo pipefail

CS_ID=${1:-}
APPROVED_CS_ID=${2:-}

if [ -z "$CS_ID" ] || [ -z "$APPROVED_CS_ID" ] || [ "$CS_ID" != "$APPROVED_CS_ID" ]; then
  echo "Change set: OTHER ID"
  exit 1
fi

echo "Change set: APPROVED ID"
aws cloudformation execute-change-set --region eu-north-1 --change-set-name "$CS_ID"
