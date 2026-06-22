#!/usr/bin/env bash
set -euo pipefail

# Tests for terse-writing-gate.sh content extraction. A fake `claude` on PATH
# records the judge prompt and answers PASS, so assertions cover what reaches the
# judge, not the model verdict.

RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m'

pass() { echo -e "${GREEN}PASS${NC}: $1"; }
fail() { echo -e "${RED}FAIL${NC}: $1"; exit 1; }

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
GATE="$REPO_ROOT/scripts/terse-writing-gate.sh"

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

cat > "$WORK/claude" <<EOF
#!/usr/bin/env bash
cat > "$WORK/prompt.txt"
echo "PASS"
EOF
chmod +x "$WORK/claude"

run_gate() {
  : > "$WORK/prompt.txt"
  PATH="$WORK:$PATH" CLAUDE_PLUGIN_ROOT="$REPO_ROOT" \
    bash "$GATE" >/dev/null 2>&1
}

test_provenance_stripped() {
  msg='Refactor the widget loader to stream chunks lazily instead of buffering the whole payload in memory before parsing it.

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_abc'
  printf '%s' "$msg" \
    | jq -Rs '{tool_name:"Bash",tool_input:{command:("git commit -m " + (.|@sh))}}' \
    | run_gate

  if grep -q 'Co-Authored-By' "$WORK/prompt.txt"; then
    fail "provenance 'Co-Authored-By' line reached the judge (should be stripped)"
  fi
  if grep -q 'Claude-Session' "$WORK/prompt.txt"; then
    fail "provenance 'Claude-Session' line reached the judge (should be stripped)"
  fi
  if ! grep -q 'stream chunks lazily' "$WORK/prompt.txt"; then
    fail "commit body prose did not reach the judge"
  fi
  pass "provenance trailers stripped, body prose forwarded"
}

test_code_comment_forwarded() {
  newstr='// This comment explains at great length why the retry loop exists,
// restating what the code below already makes perfectly obvious to any reader.
function retry() { return doWork(); }'
  jq -n --arg s "$newstr" \
    '{tool_name:"Edit",tool_input:{file_path:"x.js",new_string:$s}}' \
    | run_gate

  if ! grep -q 'retry loop exists' "$WORK/prompt.txt"; then
    fail "code comment text did not reach the judge"
  fi
  pass "code comment forwarded to judge"
}

test_write_forwarded() {
  jq -n '{tool_name:"Write",tool_input:{file_path:"x.md",content:"# Title\n\nThis prose body is long enough that the gate must forward it to the judge."}}' \
    | run_gate

  if ! grep -q 'forward it to the judge' "$WORK/prompt.txt"; then
    fail "Write content did not reach the judge"
  fi
  pass "Write content forwarded to judge"
}

test_multi_edit_forwarded() {
  jq -n '{tool_name:"Edit",tool_input:{file_path:"x.js",edits:[
    {new_string:"// first verbose comment chunk that restates the obvious at length"},
    {new_string:"// second verbose comment chunk padding the explanation further still"}
  ]}}' | run_gate

  if ! grep -q 'first verbose comment chunk' "$WORK/prompt.txt"; then
    fail "multi-edit new_string did not reach the judge"
  fi
  if ! grep -q 'second verbose comment chunk' "$WORK/prompt.txt"; then
    fail "second multi-edit new_string did not reach the judge"
  fi
  pass "multi-edit new_strings forwarded to judge"
}

test_only_provenance_skipped() {
  msg='Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_abc'
  printf '%s' "$msg" \
    | jq -Rs '{tool_name:"Bash",tool_input:{command:("git commit -m " + (.|@sh))}}' \
    | run_gate

  if [ -s "$WORK/prompt.txt" ]; then
    fail "judge was invoked on a provenance-only message (should be skipped)"
  fi
  pass "provenance-only message skipped without judging"
}

test_provenance_stripped
test_code_comment_forwarded
test_write_forwarded
test_multi_edit_forwarded
test_only_provenance_skipped

echo ""
echo -e "${GREEN}All tests passed!${NC}"
