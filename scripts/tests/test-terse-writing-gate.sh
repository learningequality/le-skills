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

# Autonomous-detection vars are neutralized by default so the host environment can't
# flip a test. Set TERSE_TEST_AUTONOMOUS=1 to exercise the autonomous path.
gate_env() {
  local auto=""
  [ "${TERSE_TEST_AUTONOMOUS:-}" = "1" ] && auto="1"
  PATH="$WORK:$PATH" CLAUDE_PLUGIN_ROOT="$REPO_ROOT" XDG_CACHE_HOME="$WORK/cache" \
    LE_TERSE_GATE_AUTONOMOUS="$auto" GITHUB_AGENT_WORKSPACE="" \
    bash "$GATE"
}

run_gate() {
  : > "$WORK/prompt.txt"
  gate_env >/dev/null 2>&1
}

# Like run_gate but returns the gate's stdout (the deny JSON, or empty on allow).
run_gate_capture() {
  gate_env 2>/dev/null
}

# A `git commit` payload with a session_id, keying retry-cap state.
mk_commit_input() {
  printf '%s' "$1" | jq -Rs --arg sid "$2" \
    '{session_id:$sid, tool_name:"Bash", tool_input:{command:("git commit -m " + (.|@sh))}}'
}

# A raw Bash payload: $1=command, $2=session (optional), $3=cwd (optional).
mk_bash() {
  jq -n --arg c "$1" --arg s "${2:-}" --arg w "${3:-}" \
    '{tool_name:"Bash", tool_input:{command:$c}}
     + (if $s != "" then {session_id:$s} else {} end)
     + (if $w != "" then {cwd:$w} else {} end)'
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
  if ! grep -q 'THRESHOLD — bias toward PASS' "$WORK/prompt.txt"; then
    fail "FAIL-threshold calibration missing from judge prompt"
  fi
  pass "judge prompt has FAIL-threshold calibration"
}

# A `gh pr create` payload whose body is carried in a quoted heredoc.
mk_body() {
  local cmd="gh pr create --draft --body \"\$(cat <<'EOF'
$1
EOF
)\""
  jq -n --arg c "$cmd" --arg s "${2:-}" \
    '{tool_name:"Bash", tool_input:{command:$c}}
     + (if $s != "" then {session_id:$s} else {} end)'
}

SUMMARY_BODY='## Summary

Adds a circuit breaker around the upstream fetch so one slow dependency cannot stall the whole queue.

## Reviewer guidance

- The breaker opens after five consecutive timeouts and half-opens after thirty seconds.'

test_summary_read_only_context_interactive() {
  mk_body "$SUMMARY_BODY" | run_gate
  grep -q 'AUTHOR SUMMARY (context only)' "$WORK/prompt.txt" \
    || fail "interactive: Summary not passed as read-only context"
  grep -q 'circuit breaker around the upstream fetch' "$WORK/prompt.txt" \
    || fail "interactive: Summary text missing from context"
  grep -q 'breaker opens after five' "$WORK/prompt.txt" \
    || fail "interactive: non-Summary section not forwarded for judging"
  pass "interactive: Summary is read-only context, other sections judged"
}

test_summary_judged_inline_autonomous() {
  mk_body "$SUMMARY_BODY" | TERSE_TEST_AUTONOMOUS=1 run_gate
  grep -q 'AUTHOR SUMMARY (context only)' "$WORK/prompt.txt" \
    && fail "autonomous: Summary wrongly held back as context (should be judged)"
  grep -q 'circuit breaker around the upstream fetch' "$WORK/prompt.txt" \
    || fail "autonomous: Summary text not forwarded for judging"
  pass "autonomous: Summary judged inline like any section"
}

test_autonomous_raises_deny_cap() {
  rm -rf "$WORK/cache"
  for _ in 1 2 3; do
    out=$(mk_body "$SUMMARY_BODY" sess-auto \
      | TERSE_TEST_AUTONOMOUS=1 TERSE_FAKE_VERDICT='FAIL: trim it' run_gate_capture)
  done
  echo "$out" | grep -q deny \
    || fail "autonomous 3rd FAIL released — cap not raised above the interactive 2"
  pass "autonomous run keeps denying past the interactive 2-deny cap"
}

test_enumerated_issues_all_reach_deny() {
  rm -rf "$WORK/cache"
  verdict=$'FAIL\n- First: cut the restated motivation.\n- Second: split the bundled bullet.'
  out=$(mk_body "$SUMMARY_BODY" | TERSE_FAKE_VERDICT="$verdict" run_gate_capture)
  echo "$out" | grep -q '"deny"' || fail "multi-issue FAIL was not denied"
  echo "$out" | grep -q 'First: cut the restated' || fail "first enumerated issue missing from deny reason"
  echo "$out" | grep -q 'Second: split the bundled' || fail "second enumerated issue missing from deny reason"
  pass "every enumerated issue reaches the deny reason"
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

# --- bug fix: -m "$(cat <<EOF …)" with embedded quotes must not truncate ------
test_commit_heredoc_embedded_quotes_forwarded() {
  cmd=$(cat <<'CMD'
git commit -m "$(cat <<'EOF'
fix: seed reserved rows

The body mentions "pattern C" inline, then ZZUNIQUE afterwards to prove the
whole message survived the embedded quote rather than truncating at it.
EOF
)"
CMD
)
  mk_bash "$cmd" | run_gate
  grep -q 'ZZUNIQUE' "$WORK/prompt.txt" \
    || fail "embedded-quote heredoc commit body truncated before reaching the judge"
  pass "git commit -m \"\$(cat <<EOF …)\" with embedded quotes forwarded whole"
}

# --- bug fix: git commit -F <file> must be read, not bypassed ------------------
test_commit_file_flag_forwarded() {
  printf '%s\n' 'Refactor the loader to stream chunks lazily instead of buffering the whole payload before parsing it.' > "$WORK/msg.txt"
  mk_bash "git commit -F $WORK/msg.txt" | run_gate
  grep -q 'stream chunks lazily' "$WORK/prompt.txt" \
    || fail "git commit -F <file> content was not read and forwarded"
  pass "git commit -F <file> reads and judges the message file"
}

test_commit_file_var_path_allows() {
  : > "$WORK/prompt.txt"
  mk_bash 'git commit -F "$MSGFILE"' | run_gate
  [ -s "$WORK/prompt.txt" ] && fail "judge ran on an unresolvable \$VAR -F path (should allow)"
  pass "git commit -F \"\$VAR\" allows without judging an unreadable path"
}

test_commit_inline_var_allows() {
  : > "$WORK/prompt.txt"
  mk_bash 'git commit -m "$SUBJECT and more"' | run_gate
  [ -s "$WORK/prompt.txt" ] && fail "judge ran on a -m value containing a variable (should allow)"
  pass "git commit -m with a variable allows without judging a pre-expansion fragment"
}

# --- bug fix: gh --body-file resolves (incl. relative-to-cwd) ------------------
test_gh_body_file_relative_resolved() {
  mkdir -p "$WORK/repo"
  printf '%s\n' 'This PR description rambles on at considerable length about a change in far too many words.' > "$WORK/repo/body.md"
  mk_bash "gh pr create --title x --body-file body.md" "" "$WORK/repo" | run_gate
  grep -q 'rambles on at considerable length' "$WORK/prompt.txt" \
    || fail "relative --body-file was not resolved against the hook cwd"
  pass "gh --body-file resolves relative paths against the hook cwd"
}

# --- new scope: heredoc/redirect to a durable prose destination ---------------
test_prose_file_redirect_judged() {
  cmd=$(cat <<'CMD'
cat > NOTES.md <<'EOF'
This release note paragraph is wordy and verbose enough that the terse gate
should now judge it as a durable prose artifact written to a markdown file.
EOF
CMD
)
  mk_bash "$cmd" | run_gate
  grep -q 'release note paragraph' "$WORK/prompt.txt" \
    || fail "prose redirected to a .md file was not forwarded to the judge"
  pass "heredoc redirected to a .md file is judged"
}

test_code_heredoc_redirect_skipped() {
  : > "$WORK/prompt.txt"
  cmd=$(cat <<'CMD'
cat > setup.py <<'EOF'
from setuptools import setup
setup(name="x", version="1.0", description="a package that does many things in words")
EOF
CMD
)
  mk_bash "$cmd" | run_gate
  [ -s "$WORK/prompt.txt" ] && fail "judge ran on a heredoc redirected to a .py file (should skip)"
  pass "heredoc redirected to a code file is not judged"
}

test_data_heredoc_no_dest_skipped() {
  : > "$WORK/prompt.txt"
  cmd=$(cat <<'CMD'
python3 - <<'EOF'
print("doing a bunch of work with plenty of words to exceed the ten word threshold here")
EOF
CMD
)
  mk_bash "$cmd" | run_gate
  [ -s "$WORK/prompt.txt" ] && fail "judge ran on a heredoc with no prose-file destination (should skip)"
  pass "heredoc with no durable prose destination is not judged"
}

test_stderr_redirect_not_treated_as_prose() {
  : > "$WORK/prompt.txt"
  mk_bash 'make build 2> build_errors.md_not_really.log' | run_gate
  [ -s "$WORK/prompt.txt" ] && fail "a .log stderr redirect was treated as a prose destination"
  pass "non-prose redirect destinations do not trigger judging"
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
test_summary_read_only_context_interactive
test_summary_judged_inline_autonomous
test_autonomous_raises_deny_cap
test_enumerated_issues_all_reach_deny
test_retry_cap_allows_after_two_denies
test_pass_resets_counter
test_retry_cap_isolated_per_target
test_commit_heredoc_embedded_quotes_forwarded
test_commit_file_flag_forwarded
test_commit_file_var_path_allows
test_commit_inline_var_allows
test_gh_body_file_relative_resolved
test_prose_file_redirect_judged
test_code_heredoc_redirect_skipped
test_data_heredoc_no_dest_skipped
test_stderr_redirect_not_treated_as_prose

echo ""
echo -e "${GREEN}All tests passed!${NC}"
