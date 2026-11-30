#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 2 ]]; then
  echo "사용법: create.sh <이슈번호> <브랜치>" >&2
  exit 2
fi
issue=$1
branch=$2

if [[ ! $issue =~ ^[0-9]+$ ]]; then
  echo "이슈 번호는 숫자여야 합니다: $issue" >&2
  exit 2
fi
if [[ ! $branch =~ ^(feat|fix|docs|chore|test|refactor)/${issue}-[a-z0-9]+(-[a-z0-9]+)*$ ]]; then
  echo "브랜치는 <type>/${issue}-<설명> 형식이어야 합니다: $branch" >&2
  exit 2
fi

main_dir=$(git worktree list --porcelain | sed -n '1s/^worktree //p')
target="$(dirname "$main_dir")/$(basename "$main_dir")-${issue}"

if [[ -e $target ]]; then
  echo "이미 있습니다: $target" >&2
  exit 1
fi
if [[ ! -f $main_dir/.env ]]; then
  echo "$main_dir/.env가 없습니다. .env.example을 복사해 먼저 채우세요." >&2
  exit 1
fi

project="$(sed -n 's/^name:[[:space:]]*//p' "$main_dir/compose.yml" | head -n 1)-${issue}"
http_port=$((20000 + issue * 10))
postgres_port=$((http_port + 1))
redis_port=$((http_port + 2))
s3_port=$((http_port + 3))
mailpit_port=$((http_port + 4))
grafana_port=$((http_port + 5))

for port in "$http_port" "$postgres_port" "$redis_port" "$s3_port" "$mailpit_port" "$grafana_port"; do
  if (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; then
    echo "포트 $port를 이미 쓰고 있습니다." >&2
    exit 1
  fi
done

git -C "$main_dir" fetch --quiet origin main
git -C "$main_dir" worktree add --quiet --no-track -b "$branch" "$target" origin/main

awk \
  -v project="$project" \
  -v http="$http_port" \
  -v postgres="$postgres_port" \
  -v redis="$redis_port" \
  -v s3="$s3_port" \
  -v mailpit="$mailpit_port" \
  -v grafana="$grafana_port" '
  BEGIN {
    value["COMPOSE_PROJECT_NAME"] = project
    value["HTTP_PORT"] = http
    value["POSTGRES_PORT"] = postgres
    value["REDIS_PORT"] = redis
    value["S3_PORT"] = s3
    value["MAILPIT_PORT"] = mailpit
    value["GRAFANA_PORT"] = grafana
  }
  {
    key = $0
    sub(/=.*/, "", key)
    if (key in value) {
      print key "=" value[key]
      seen[key] = 1
      next
    }
    print
  }
  END {
    for (key in value) {
      if (!(key in seen)) print key "=" value[key]
    }
  }
' "$main_dir/.env" >"$target/.env"
chmod 600 "$target/.env"

(cd "$target" && uv sync --locked --quiet)

cat <<EOF
worktree: $target
브랜치: $branch (origin/main 기준)
compose 프로젝트: $project
포트: HTTP $http_port, Postgres $postgres_port, Redis $redis_port, S3 $s3_port, Mailpit $mailpit_port, Grafana $grafana_port
개발 스택 주소: http://localhost:$http_port/
메일 확인 주소: http://localhost:$mailpit_port/
Grafana 주소: http://localhost:$grafana_port/
새 세션 시작: cd $target && claude
EOF
