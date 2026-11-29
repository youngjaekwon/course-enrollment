#!/usr/bin/env bash
set -uo pipefail

file=$(jq -r '.tool_input.file_path // empty')
[[ "$file" == "$CLAUDE_PROJECT_DIR"/*.py ]] || exit 0
cd "$CLAUDE_PROJECT_DIR" || exit 0

uv run --quiet ruff check --fix --quiet "$file" >/dev/null 2>&1
uv run --quiet ruff format --quiet "$file"
if ! output=$(uv run --quiet ruff check --quiet "$file" 2>&1); then
  jq -n --arg reason "ruff 위반이 남아 있습니다. 고친 뒤 계속하세요.
$output" '{decision: "block", reason: $reason}'
fi
exit 0
