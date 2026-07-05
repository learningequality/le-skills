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

# A `gh issue create` payload with a session_id, keying retry-cap state.
mk_issue_input() {
  printf '%s' "$1" | jq -Rs --arg sid "$2" \
    '{session_id:$sid, tool_name:"Bash", tool_input:{command:("gh issue create --title x --body " + (.|@sh))}}'
}

# A `gh issue edit <N>` payload: $1=body, $2=session, $3=issue number — the number
# is the per-artifact key discriminator.
mk_issue_edit() {
  printf '%s' "$1" | jq -Rs --arg sid "$2" --arg n "$3" \
    '{session_id:$sid, tool_name:"Bash", tool_input:{command:("gh issue edit " + $n + " --body " + (.|@sh))}}'
}

# A raw Bash payload: $1=command, $2=session (optional), $3=cwd (optional).
mk_bash() {
  jq -n --arg c "$1" --arg s "${2:-}" --arg w "${3:-}" \
    '{tool_name:"Bash", tool_input:{command:$c}}
     + (if $s != "" then {session_id:$s} else {} end)
     + (if $w != "" then {cwd:$w} else {} end)'
}

test_provenance_stripped() {
  body='Refactor the widget loader to stream chunks lazily instead of buffering the whole payload in memory before parsing it.

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_abc'
  mk_body "$body" | run_gate

  if grep -q 'Co-Authored-By' "$WORK/prompt.txt"; then
    fail "provenance 'Co-Authored-By' line reached the judge (should be stripped)"
  fi
  if grep -q 'Claude-Session' "$WORK/prompt.txt"; then
    fail "provenance 'Claude-Session' line reached the judge (should be stripped)"
  fi
  if ! grep -q 'stream chunks lazily' "$WORK/prompt.txt"; then
    fail "PR body prose did not reach the judge"
  fi
  pass "provenance trailers stripped, body prose forwarded"
}

test_edit_not_judged() {
  : > "$WORK/prompt.txt"
  jq -n '{tool_name:"Edit",tool_input:{file_path:"x.md",new_string:"A verbose freshly added prose paragraph with plenty of words to exceed the threshold easily."}}' \
    | run_gate
  [ -s "$WORK/prompt.txt" ] && fail "judge ran on an Edit (narrowed gate should skip local writes)"
  pass "Edit is not judged"
}

test_write_not_judged() {
  : > "$WORK/prompt.txt"
  jq -n '{tool_name:"Write",tool_input:{file_path:"x.md",content:"# Title\n\nA verbose prose body with plenty of words that the old gate would have judged."}}' \
    | run_gate
  [ -s "$WORK/prompt.txt" ] && fail "judge ran on a Write (narrowed gate should skip local writes)"
  pass "Write is not judged"
}

test_git_commit_not_judged() {
  : > "$WORK/prompt.txt"
  printf '%s' 'This commit message is deliberately wordy and verbose enough that the old gate would judge it.' \
    | jq -Rs '{tool_name:"Bash",tool_input:{command:("git commit -m " + (.|@sh))}}' \
    | run_gate
  [ -s "$WORK/prompt.txt" ] && fail "judge ran on a git commit message (narrowed gate should skip)"
  pass "git commit message is not judged"
}

test_only_provenance_skipped() {
  body='Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_abc'
  : > "$WORK/prompt.txt"
  mk_body "$body" | run_gate
  if [ -s "$WORK/prompt.txt" ]; then
    fail "judge was invoked on a provenance-only body (should be skipped)"
  fi
  pass "provenance-only body skipped without judging"
}

test_calibration_in_prompt() {
  mk_body "$SUMMARY_BODY" | run_gate
  if ! grep -q 'THRESHOLD — judge strictly' "$WORK/prompt.txt"; then
    fail "strict-threshold calibration missing from judge prompt"
  fi
  pass "judge prompt has strict-threshold calibration"
}

test_ai_usage_protected_in_prompt() {
  mk_body "$SUMMARY_BODY" | run_gate
  if ! grep -q 'REQUIRED DISCLOSURE' "$WORK/prompt.txt"; then
    fail "AI-usage disclosure protection missing from judge prompt"
  fi
  pass "judge prompt forbids trimming the AI usage section away"
}

# PR bodies accompany a code change → the disclosure MUST carry a verification sentence.
test_ai_usage_pr_requires_verification() {
  mk_body "$SUMMARY_BODY" | run_gate
  grep -q 'verification methods' "$WORK/prompt.txt" \
    || fail "pr body: AI-usage note should require a verification sentence"
  grep -q 'never require a second sentence' "$WORK/prompt.txt" \
    && fail "pr body: issue-only optional-verification phrasing leaked into the PR note"
  pass "pr body: AI-usage note requires verification"
}

# Issue/release bodies have nothing to verify → tool+role alone is complete; the gate must
# not demand a verification sentence (regression: honest role-only disclosures were denied).
test_ai_usage_issue_verification_optional() {
  mk_issue_input "$VERBOSE_MSG" issue-aiu | run_gate
  grep -q 'never require a second sentence' "$WORK/prompt.txt" \
    || fail "issue body: AI-usage note should make the verification sentence optional"
  pass "issue body: AI-usage verification sentence is optional"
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
    || fail "autonomous 3rd FAIL released — cap not raised above the interactive 1"
  pass "autonomous run keeps denying past the interactive 1-deny cap"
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
VERBOSE_MSG='This issue body is deliberately wordy and verbose enough that the terse gate will judge it.'

test_retry_cap_allows_after_one_deny() {
  rm -rf "$WORK/cache"
  out1=$(mk_issue_input "$VERBOSE_MSG" sess-cap | TERSE_FAKE_VERDICT='FAIL: trim it' run_gate_capture)
  out2=$(mk_issue_input "$VERBOSE_MSG" sess-cap | TERSE_FAKE_VERDICT='FAIL: trim it' run_gate_capture)
  echo "$out1" | grep -q '"permissionDecision": "deny"' || fail "1st FAIL was not denied"
  echo "$out2" | grep -q deny && fail "2nd FAIL still denied — interactive cap should release after one deny"
  pass "interactive retry cap allows the 2nd attempt after one deny"
}

test_pass_resets_counter() {
  rm -rf "$WORK/cache"
  mk_issue_input "$VERBOSE_MSG" sess-reset | TERSE_FAKE_VERDICT='FAIL: trim' run_gate_capture >/dev/null
  mk_issue_input "$VERBOSE_MSG" sess-reset | TERSE_FAKE_VERDICT='PASS' run_gate_capture >/dev/null
  out1=$(mk_issue_input "$VERBOSE_MSG" sess-reset | TERSE_FAKE_VERDICT='FAIL: trim' run_gate_capture)
  out2=$(mk_issue_input "$VERBOSE_MSG" sess-reset | TERSE_FAKE_VERDICT='FAIL: trim' run_gate_capture)
  echo "$out1" | grep -q deny || fail "post-reset 1st FAIL not denied — PASS should have cleared the counter"
  echo "$out2" | grep -q deny && fail "post-reset 2nd FAIL still denied — cap should release one deny after the reset"
  pass "a PASS verdict resets the deny counter"
}

test_retry_cap_isolated_per_target() {
  rm -rf "$WORK/cache"
  mk_issue_input "$VERBOSE_MSG" sess-iso | TERSE_FAKE_VERDICT='FAIL: x' run_gate_capture >/dev/null
  out=$(mk_body "$SUMMARY_BODY" sess-iso | TERSE_FAKE_VERDICT='FAIL: y' run_gate_capture)
  echo "$out" | grep -q deny || fail "a different target shared the issue counter — cap not keyed per target"
  pass "retry cap is keyed per target, not just per session"
}

# The fix: the counter is keyed by the CONCRETE artifact (issue number), so denying one
# issue never spends another issue's budget — the bug that let a bulk session rewrite every
# issue repeatedly when their per-type counter kept resetting.
test_retry_cap_keyed_per_artifact() {
  rm -rf "$WORK/cache"
  a1=$(mk_issue_edit "$VERBOSE_MSG" sess-art 101 | TERSE_FAKE_VERDICT='FAIL: x' run_gate_capture)
  a2=$(mk_issue_edit "$VERBOSE_MSG" sess-art 101 | TERSE_FAKE_VERDICT='FAIL: x' run_gate_capture)
  b1=$(mk_issue_edit "$VERBOSE_MSG" sess-art 202 | TERSE_FAKE_VERDICT='FAIL: y' run_gate_capture)
  echo "$a1" | grep -q deny || fail "issue #101 1st FAIL not denied"
  echo "$a2" | grep -q deny && fail "issue #101 2nd FAIL still denied — cap should release per artifact"
  echo "$b1" | grep -q deny || fail "issue #202 shared #101's counter — cap not keyed per artifact"
  pass "retry cap is keyed per artifact, not per artifact-type"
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

# --- allow paths: content the gate cannot reliably read -----------------------
test_gh_body_var_allows() {
  : > "$WORK/prompt.txt"
  mk_bash 'gh pr create --title x --body "$BODY"' | run_gate
  [ -s "$WORK/prompt.txt" ] && fail "judge ran on a --body value containing a variable (should allow)"
  pass "gh --body with a variable allows without judging a pre-expansion fragment"
}

test_gh_body_file_var_path_allows() {
  : > "$WORK/prompt.txt"
  mk_bash 'gh pr create --title x --body-file "$BODYFILE"' | run_gate
  [ -s "$WORK/prompt.txt" ] && fail "judge ran on an unresolvable \$VAR --body-file path (should allow)"
  pass "gh --body-file \"\$VAR\" allows without judging an unreadable path"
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

# --- narrowed scope: local prose files are no longer gated --------------------
test_md_redirect_not_judged() {
  : > "$WORK/prompt.txt"
  cmd=$(cat <<'CMD'
cat > NOTES.md <<'EOF'
This release note paragraph is wordy and verbose but the narrowed gate does not
judge local markdown files anymore.
EOF
CMD
)
  mk_bash "$cmd" | run_gate
  [ -s "$WORK/prompt.txt" ] && fail "judge ran on a local .md heredoc (narrowed gate should skip)"
  pass "heredoc redirected to a local .md file is not judged"
}

test_provenance_stripped
test_review_body_and_comments_forwarded
test_edit_not_judged
test_write_not_judged
test_git_commit_not_judged
test_only_provenance_skipped
test_calibration_in_prompt
test_ai_usage_protected_in_prompt
test_ai_usage_pr_requires_verification
test_ai_usage_issue_verification_optional
test_summary_read_only_context_interactive
test_summary_judged_inline_autonomous
test_autonomous_raises_deny_cap
test_enumerated_issues_all_reach_deny
test_retry_cap_allows_after_one_deny
test_pass_resets_counter
test_retry_cap_isolated_per_target
test_retry_cap_keyed_per_artifact
test_gh_body_var_allows
test_gh_body_file_var_path_allows
test_gh_body_file_relative_resolved
test_md_redirect_not_judged

echo ""
echo -e "${GREEN}All tests passed!${NC}"
