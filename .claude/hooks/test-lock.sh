#!/bin/bash
# Only the test-writer may edit the tests, and it may edit nothing else.
# Claude Code runs this before every file edit. Exit code 2 blocks the edit.
input=$(cat)
path=$(jq -er '.tool_input.file_path // ""' <<<"$input") || { echo "Blocked: can't read the hook input. Is jq installed?" >&2; exit 2; }
agent=$(jq -r '.agent_type // "main"' <<<"$input")

path=${path#"$CLAUDE_PROJECT_DIR"/}
case "$path" in
  *..*) echo "Blocked: use a path without '..'." >&2; exit 2 ;;
  src/python/tests/*|src/js/*.test.js) is_test=yes ;;
  *) is_test=no ;;
esac

if [ "$is_test" = yes ] && [ "$agent" != "test-writer" ]; then
  echo "Blocked: tests belong to the test-writer. If a test looks wrong, stop and ask Abh." >&2
  exit 2
fi
if [ "$is_test" = no ] && [ "$agent" = "test-writer" ]; then
  echo "Blocked: the test-writer may only edit tests." >&2
  exit 2
fi
exit 0
