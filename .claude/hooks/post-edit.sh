#!/usr/bin/env bash
set -uo pipefail

input=$(cat)
file=$(jq -r '.tool_input.file_path // empty' <<<"$input")
root=$(git -C "$(jq -r '.cwd' <<<"$input")" rev-parse --show-toplevel 2>/dev/null) || exit 0
[[ "$file" == "$root"/*.py ]] || exit 0
cd "$root" || exit 0

uv run --quiet ruff check --fix --quiet "$file" >/dev/null 2>&1
uv run --quiet ruff format --quiet "$file"
if ! output=$(uv run --quiet ruff check --quiet "$file" 2>&1); then
  jq -n --arg reason "ruff 위반이 남아 있습니다. 고친 뒤 계속하세요.
$output" '{decision: "block", reason: $reason}'
fi
exit 0
