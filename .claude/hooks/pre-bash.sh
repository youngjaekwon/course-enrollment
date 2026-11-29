#!/usr/bin/env bash
set -uo pipefail

command=$(jq -r '.tool_input.command // empty')
bypass='--no-verify|(^|[;&|[:space:]])SKIP=|git[[:space:]]+commit[^;&|]*[[:space:]]-n([[:space:]]|$)'

if grep -Eq -- "$bypass" <<<"$command"; then
  jq -n '{
    hookSpecificOutput: {
      hookEventName: "PreToolUse",
      permissionDecision: "deny",
      permissionDecisionReason: "git 훅 우회(--no-verify, git commit -n, SKIP=)는 금지입니다. 실패한 검사를 고친 뒤 다시 실행하세요."
    }
  }'
fi
exit 0
