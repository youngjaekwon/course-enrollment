#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

if [[ -e .env ]]; then
  echo ".env가 이미 있습니다. 다시 만들려면 .env를 지운 뒤 실행하세요." >&2
  exit 1
fi

secret_keys=" DJANGO_SECRET_KEY POSTGRES_PASSWORD REDIS_PASSWORD S3_SECRET_ACCESS_KEY "

env_text=$(
  while IFS= read -r line || [[ -n $line ]]; do
    key=${line%%=*}
    if [[ $line == "$key=" && $secret_keys == *" $key "* ]]; then
      secret=$(openssl rand -hex 32) || exit 1
      line="$key=$secret"
    fi
    printf '%s\n' "$line"
  done <.env.example
)

umask 077
printf '%s\n' "$env_text" >.env
echo ".env를 만들었습니다."
