#!/usr/bin/env bash
set -uo pipefail

bypasses_git_hooks=$(jq '
  .tool_input.command // ""
  | gsub("(?<head>(?<!<)<<(?!<)-?[ \t]*(?<quote>[\"\\x27]?)(?<delimiter>\\w+)\\k<quote>[^\n]*)\n[\\s\\S]*?\n[ \t]*\\k<delimiter>(?=\n|$)"; .head)
  | gsub("\\x27[^\\x27]*\\x27|\"(\\\\.|[^\"\\\\])*\""; "")
  | [splits("[;&|()`\n]")]
  | any(
      test("^\\s*((env|export)\\s+|\\w+=\\S*\\s+)*SKIP=")
      or (test("(^|[\\s/])git\\s") and test("\\s--no-verify(\\s|$)"))
      or test("(^|[\\s/])git\\s(.*\\s)?commit\\s(.*\\s)?-n(\\s|$)")
    )
')

if [[ $bypasses_git_hooks == true ]]; then
  jq -n '{
    hookSpecificOutput: {
      hookEventName: "PreToolUse",
      permissionDecision: "deny",
      permissionDecisionReason: "git 훅 우회(--no-verify, git commit -n, SKIP=)는 금지입니다. 실패한 검사를 고친 뒤 다시 실행하세요."
    }
  }'
fi
exit 0
