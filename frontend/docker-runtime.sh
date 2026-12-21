#!/bin/sh
set -eu

if ! printf '%s\n' "$API_PREFIX" | grep -Eq '^(/[A-Za-z0-9._~-]+)+$' ||
  printf '%s\n' "$API_PREFIX" | grep -Eq '(^|/)\.{1,2}(/|$)'; then
  printf '%s\n' 'API_PREFIX must be a URL path such as /api/v1.' >&2
  exit 1
fi

if ! printf '%s\n' "$CLINIC_TIMEZONE" | grep -Eq '^[A-Za-z0-9_+/-]+$'; then
  printf '%s\n' 'CLINIC_TIMEZONE must be an IANA timezone.' >&2
  exit 1
fi

if ! printf '%s\n' "$FRONTEND_DOCTOR_IDS" | grep -Eq '^([0-9]+(,[0-9]+)*)?$'; then
  printf '%s\n' 'FRONTEND_DOCTOR_IDS must be a comma-separated list of doctor IDs.' >&2
  exit 1
fi

printf 'window.clinicConfig = { apiPrefix: "%s", timezone: "%s", doctorIds: "%s" };\n' \
  "$API_PREFIX" "$CLINIC_TIMEZONE" "$FRONTEND_DOCTOR_IDS" > /usr/share/nginx/html/runtime-config.js
