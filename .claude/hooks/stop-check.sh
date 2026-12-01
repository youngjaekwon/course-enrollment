#!/usr/bin/env bash
set -uo pipefail

input=$(cat)
[[ $(jq -r '.stop_hook_active' <<<"$input") == "true" ]] && exit 0
root=$(git -C "$(jq -r '.cwd' <<<"$input")" rev-parse --show-toplevel 2>/dev/null) || exit 0
cd "$root" || exit 0
[[ -z $(git status --porcelain) ]] && exit 0

if ! output=$(make check 2>&1); then
  jq -n --arg reason "make check가 실패했습니다. 고친 뒤 끝내세요.
$(tail -n 40 <<<"$output")" '{decision: "block", reason: $reason}'
fi
exit 0
