#!/usr/bin/env bash
set -euo pipefail

# A fake `claude` on PATH records the judge prompt and returns a configurable
# PASS/FAIL verdict. Assertions cover what reaches the judge and how the gate
# acts on it, not model judgment.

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
echo "\${TERSE_FAKE_VERDICT:-PASS}"
EOF
chmod +x "$WORK/claude"

run_gate() {
  : > "$WORK/prompt.txt"
  PATH="$WORK:$PATH" CLAUDE_PLUGIN_ROOT="$REPO_ROOT" XDG_CACHE_HOME="$WORK/cache" \
    bash "$GATE" >/dev/null 2>&1
}

# Like run_gate but returns the gate's stdout (the deny JSON, or empty on allow).
run_gate_capture() {
  PATH="$WORK:$PATH" CLAUDE_PLUGIN_ROOT="$REPO_ROOT" XDG_CACHE_HOME="$WORK/cache" \
    bash "$GATE" 2>/dev/null
}

# A `git commit` payload with a session_id, keying retry-cap state.
mk_commit_input() {
  printf '%s' "$1" | jq -Rs --arg sid "$2" \
    '{session_id:$sid, tool_name:"Bash", tool_input:{command:("git commit -m " + (.|@sh))}}'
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

test_edit_unchanged_context_excluded() {
  oldstr='This unchanged paragraph was written long ago and the author is not touching it at all right now.
A short line.'
  newstr='This unchanged paragraph was written long ago and the author is not touching it at all right now.
This is the freshly rewritten sentence the author is adding right now with plenty of words in it.'
  jq -n --arg o "$oldstr" --arg n "$newstr" \
    '{tool_name:"Edit",tool_input:{file_path:"x.md",old_string:$o,new_string:$n}}' \
    | run_gate

  if grep -q 'unchanged paragraph was written long ago' "$WORK/prompt.txt"; then
    fail "unchanged context line reached the judge (should be diffed out)"
  fi
  if ! grep -q 'freshly rewritten sentence' "$WORK/prompt.txt"; then
    fail "the added line did not reach the judge"
  fi
  pass "Edit judges only lines added vs old_string"
}

test_write_overwrite_diffed_against_disk() {
  printf '%s\n' 'This pre-existing paragraph already on disk rambles on and the author leaves it fully untouched.' > "$WORK/doc.md"
  newstr='This pre-existing paragraph already on disk rambles on and the author leaves it fully untouched.
A brand new authored sentence appended now that is long enough to be judged by the terse gate.'
  jq -n --arg p "$WORK/doc.md" --arg n "$newstr" \
    '{tool_name:"Write",tool_input:{file_path:$p,content:$n}}' \
    | run_gate

  if grep -q 'pre-existing paragraph already on disk' "$WORK/prompt.txt"; then
    fail "on-disk paragraph reached the judge (should be diffed out)"
  fi
  if ! grep -q 'brand new authored sentence' "$WORK/prompt.txt"; then
    fail "the appended line did not reach the judge"
  fi
  pass "Write judges only lines added vs the on-disk file"
}

test_edit_no_net_change_skipped() {
  str='This identical paragraph is reindented or re-saved without any wording change whatsoever here.'
  jq -n --arg s "$str" \
    '{tool_name:"Edit",tool_input:{file_path:"x.md",old_string:$s,new_string:$s}}' \
    | run_gate

  if [ -s "$WORK/prompt.txt" ]; then
    fail "judge was invoked on an Edit that adds no new line (should be skipped)"
  fi
  pass "Edit with no added lines skipped without judging"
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

test_calibration_in_prompt() {
  jq -n '{tool_name:"Write",tool_input:{file_path:"x.md",content:"# Title\n\nThis prose is long enough to trigger judge forwarding here now."}}' \
    | run_gate
  if ! grep -q 'When borderline, answer PASS' "$WORK/prompt.txt"; then
    fail "FAIL-threshold calibration missing from judge prompt"
  fi
  pass "judge prompt has FAIL-threshold calibration"
}

# --- retry cap: a non-deterministic judge must not trap the author forever -----
VERBOSE_MSG='This commit message is deliberately wordy and verbose enough that the terse gate will judge it.'

test_retry_cap_allows_after_two_denies() {
  rm -rf "$WORK/cache"
  out1=$(mk_commit_input "$VERBOSE_MSG" sess-cap | TERSE_FAKE_VERDICT='FAIL: trim it' run_gate_capture)
  out2=$(mk_commit_input "$VERBOSE_MSG" sess-cap | TERSE_FAKE_VERDICT='FAIL: trim it' run_gate_capture)
  out3=$(mk_commit_input "$VERBOSE_MSG" sess-cap | TERSE_FAKE_VERDICT='FAIL: trim it' run_gate_capture)
  echo "$out1" | grep -q '"permissionDecision": "deny"' || fail "1st FAIL was not denied"
  echo "$out2" | grep -q '"permissionDecision": "deny"' || fail "2nd FAIL was not denied"
  echo "$out3" | grep -q deny && fail "3rd FAIL still denied — retry cap did not release"
  pass "retry cap allows the 3rd attempt after two consecutive denies"
}

test_pass_resets_counter() {
  rm -rf "$WORK/cache"
  mk_commit_input "$VERBOSE_MSG" sess-reset | TERSE_FAKE_VERDICT='FAIL: trim' run_gate_capture >/dev/null
  mk_commit_input "$VERBOSE_MSG" sess-reset | TERSE_FAKE_VERDICT='PASS' run_gate_capture >/dev/null
  out1=$(mk_commit_input "$VERBOSE_MSG" sess-reset | TERSE_FAKE_VERDICT='FAIL: trim' run_gate_capture)
  out2=$(mk_commit_input "$VERBOSE_MSG" sess-reset | TERSE_FAKE_VERDICT='FAIL: trim' run_gate_capture)
  out3=$(mk_commit_input "$VERBOSE_MSG" sess-reset | TERSE_FAKE_VERDICT='FAIL: trim' run_gate_capture)
  echo "$out1" | grep -q deny || fail "post-reset 1st FAIL not denied"
  echo "$out2" | grep -q deny || fail "post-reset 2nd FAIL not denied"
  echo "$out3" | grep -q deny && fail "post-reset 3rd FAIL still denied — PASS did not reset counter"
  pass "a PASS verdict resets the deny counter"
}

test_retry_cap_isolated_per_target() {
  rm -rf "$WORK/cache"
  mk_commit_input "$VERBOSE_MSG" sess-iso | TERSE_FAKE_VERDICT='FAIL: x' run_gate_capture >/dev/null
  mk_commit_input "$VERBOSE_MSG" sess-iso | TERSE_FAKE_VERDICT='FAIL: x' run_gate_capture >/dev/null
  edit_prose='This is a freshly added verbose prose line with plenty of words for the gate to judge now.'
  out=$(jq -n --arg s "$edit_prose" \
    '{session_id:"sess-iso",tool_name:"Edit",tool_input:{file_path:"other.md",new_string:$s}}' \
    | TERSE_FAKE_VERDICT='FAIL: y' run_gate_capture)
  echo "$out" | grep -q deny || fail "a different target shared the commit counter — cap not keyed per target"
  pass "retry cap is keyed per target, not just per session"
}

test_review_body_and_comments_forwarded() {
  json='{"body":"This review summary restates the diff at length and pads with hedging filler.","comments":[{"path":"a.py","line":4,"side":"RIGHT","body":"**blocking:** the inline comment prose that the gate must also forward to the judge"}]}'
  cmd=$(printf 'gh api repos/o/r/pulls/7/reviews --method POST --input - <<'"'"'EOF'"'"'\n%s\nEOF' "$json")
  jq -n --arg c "$cmd" '{tool_name:"Bash",tool_input:{command:$c}}' | run_gate

  if ! grep -q 'restates the diff at length' "$WORK/prompt.txt"; then
    fail "review .body prose did not reach the judge"
  fi
  if ! grep -q 'inline comment prose that the gate must also forward' "$WORK/prompt.txt"; then
    fail "review .comments[].body prose did not reach the judge"
  fi
  if ! grep -q 'GitHub PR review' "$WORK/prompt.txt"; then
    fail "review target label not passed to the judge"
  fi
  pass "gh api review body and comments forwarded to judge"
}

test_provenance_stripped
test_review_body_and_comments_forwarded
test_code_comment_forwarded
test_write_forwarded
test_multi_edit_forwarded
test_edit_unchanged_context_excluded
test_write_overwrite_diffed_against_disk
test_edit_no_net_change_skipped
test_only_provenance_skipped
test_calibration_in_prompt
test_retry_cap_allows_after_two_denies
test_pass_resets_counter
test_retry_cap_isolated_per_target

echo ""
echo -e "${GREEN}All tests passed!${NC}"
