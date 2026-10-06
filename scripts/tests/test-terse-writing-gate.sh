#!/usr/bin/env bash
set -euo pipefail

# A fake `vale` on PATH records the content it was handed and returns a
# configurable alert payload. Assertions cover what reaches the linter and how
# the gate acts on its verdict — not Vale's own rule accuracy, which is
# measured separately (see test-vale-rules.sh).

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

# Appends, and records which config each invocation ran under: a review
# submission now calls vale once for the summary and once per inline comment,
# each on its own config.
cat > "$WORK/vale" <<EOF
#!/usr/bin/env bash
for a in "\$@"; do
  case "\$prev" in --config) basename "\$a" >> "$WORK/configs.txt" ;; esac
  prev="\$a"
done
cat >> "$WORK/content.txt"
echo "\${VALE_FAKE_JSON:-{\}}"
EOF
chmod +x "$WORK/vale"

# Autonomous-detection vars are neutralized by default so the host environment
# can't flip a test. Set TERSE_TEST_AUTONOMOUS=1 to exercise the autonomous path.
gate_env() {
  local auto=""
  [ "${TERSE_TEST_AUTONOMOUS:-}" = "1" ] && auto="1"
  PATH="$WORK:$PATH" CLAUDE_PLUGIN_ROOT="$REPO_ROOT" \
    LE_TERSE_GATE_AUTONOMOUS="$auto" GITHUB_AGENT_WORKSPACE="" \
    bash "$GATE"
}

run_gate() {
  : > "$WORK/content.txt"
  : > "$WORK/configs.txt"
  gate_env >/dev/null 2>&1
}

run_gate_capture() {
  : > "$WORK/content.txt"
  : > "$WORK/configs.txt"
  gate_env 2>/dev/null
}

# A vale JSON payload with one alert, in Vale's real output shape.
ALERT_JSON='{"stdin.md":[{"Check":"LeSkills.BodyBudget","Message":"Body runs 400 words — over the section budget (~150).","Line":1,"Severity":"error"}]}'

# A `gh pr create` payload whose body is carried in a quoted heredoc.
mk_body() {
  local cmd="gh pr create --draft --body \"\$(cat <<'EOF'
$1
EOF
)\""
  jq -n --arg c "$cmd" '{tool_name:"Bash", tool_input:{command:$c}}'
}

mk_issue_input() {
  printf '%s' "$1" | jq -Rs \
    '{tool_name:"Bash", tool_input:{command:("gh issue create --title x --body " + (.|@sh))}}'
}

mk_bash() {
  jq -n --arg c "$1" --arg w "${2:-}" \
    '{tool_name:"Bash", tool_input:{command:$c}}
     + (if $w != "" then {cwd:$w} else {} end)'
}

SUMMARY_BODY='## Summary

Adds a circuit breaker around the upstream fetch so one slow dependency cannot stall the whole queue.

## Reviewer guidance

- The breaker opens after five consecutive timeouts and half-opens after thirty seconds.'

VERBOSE_MSG='This issue body is deliberately wordy and verbose enough that the terse gate will judge it.'

# --- what reaches the linter --------------------------------------------------

test_provenance_stripped() {
  body='Refactor the widget loader to stream chunks lazily instead of buffering the whole payload in memory before parsing it.

Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_abc'
  mk_body "$body" | run_gate

  grep -q 'Co-Authored-By' "$WORK/content.txt" \
    && fail "provenance 'Co-Authored-By' line reached the linter (should be stripped)"
  grep -q 'Claude-Session' "$WORK/content.txt" \
    && fail "provenance 'Claude-Session' line reached the linter (should be stripped)"
  grep -q 'stream chunks lazily' "$WORK/content.txt" \
    || fail "PR body prose did not reach the linter"
  pass "provenance trailers stripped, body prose forwarded"
}

test_only_provenance_skipped() {
  body='Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_abc'
  mk_body "$body" | run_gate
  [ -s "$WORK/content.txt" ] && fail "linter ran on a provenance-only body (should be skipped)"
  pass "provenance-only body skipped without linting"
}

# The summary carries the length budget; a comment is judged by the writing
# rules on its own config. Pooling them made anchoring a finding cost summary
# words, so the cheapest way past the gate was to fold findings into the body
# — kolibri#15036 R15 moved 10 of 14 that way.
test_review_body_and_comments_judged_on_own_configs() {
  json='{"body":"This review summary restates the diff at length and pads with hedging filler.","comments":[{"path":"a.py","line":4,"side":"RIGHT","body":"**blocking:** the inline comment prose, judged by the writing rules and not against the summary budget"}]}'
  cmd=$(printf 'gh api repos/o/r/pulls/7/reviews --method POST --input - <<'"'"'EOF'"'"'\n%s\nEOF' "$json")
  mk_bash "$cmd" | run_gate

  grep -q 'restates the diff at length' "$WORK/content.txt" \
    || fail "review .body prose did not reach the linter"
  grep -q 'judged by the writing rules' "$WORK/content.txt" \
    || fail "an inline comment was not judged at all"
  grep -qx 'review.vale.ini' "$WORK/configs.txt" \
    || fail "the summary was not judged on the review config"
  grep -qx 'review-comment.vale.ini' "$WORK/configs.txt" \
    || fail "an inline comment was judged on the summary's config — that is the pooling that caused the fold"
  pass "summary and each comment judged on their own config"
}

# One comment's prose must not be measured alongside another's, or the tenth
# finding is the one that pays.
test_each_comment_judged_separately() {
  json='{"body":"Short summary line that still clears the ten-word floor for judging.","comments":[{"path":"a.py","line":4,"side":"RIGHT","body":"first inline comment with enough words in it to clear the short-content floor"},{"path":"b.py","line":9,"side":"RIGHT","body":"second inline comment with enough words in it to clear the short-content floor"}]}'
  cmd=$(printf 'gh api repos/o/r/pulls/7/reviews --method POST --input - <<'"'"'EOF'"'"'\n%s\nEOF' "$json")
  mk_bash "$cmd" | run_gate

  [ "$(grep -cx 'review-comment.vale.ini' "$WORK/configs.txt")" = "2" ] \
    || fail "two comments were not judged as two documents"
  pass "each inline comment is judged on its own"
}

# Boilerplate the publishing pipeline mandates is not the author's to cut, so
# its words must not spend the budget it is judged against. The disclosure
# block alone is 94 of the 200.
test_mandated_disclosure_stripped() {
  body='The handler drops its listener on teardown now, so the mediator no longer outlives the component.

---
_@somebot'"'"'s comments are generated by an LLM, and should be evaluated accordingly_

<details><summary>How was this generated?</summary>

Ran an automatic code-only delta review triggered by new commits on a previously reviewed PR:
- Retrieved prior bot reviews via the GitHub API
- Only raised NEW findings for newly introduced code

</details>'
  json=$(jq -n --arg b "$body" '{body:$b}')
  cmd=$(printf 'gh api repos/o/r/pulls/7/reviews --method POST --input - <<'"'"'EOF'"'"'\n%s\nEOF' "$json")
  mk_bash "$cmd" | run_gate

  grep -q 'drops its listener on teardown' "$WORK/content.txt" \
    || fail "review prose did not reach the linter"
  grep -q 'generated by an LLM' "$WORK/content.txt" \
    && fail "the mandated LLM disclaimer was measured"
  grep -q 'Retrieved prior bot reviews' "$WORK/content.txt" \
    && fail "the mandated disclosure block was measured"
  pass "mandated disclaimer and disclosure block stripped"
}

# The per-finding ledger a delta review must carry is one status line per
# prior finding — 542 prose words at 74 findings, against a 200 budget. Only
# the ledger lines are boilerplate; prose written inside the block is not.
test_prior_finding_ledger_stripped() {
  body='Two prior findings are still open, both on the loader.

<details><summary>Prior-finding status</summary>

RESOLVED — mainClient.js:30 — the server-clock sync was dropped and is now read
UNADDRESSED — handlerLoader.js:44 — the appended script is still never torn down
This sentence is ordinary prose smuggled into the collapsed block and must still be judged.

</details>'
  json=$(jq -n --arg b "$body" '{body:$b}')
  cmd=$(printf 'gh api repos/o/r/pulls/7/reviews --method POST --input - <<'"'"'EOF'"'"'\n%s\nEOF' "$json")
  mk_bash "$cmd" | run_gate

  grep -q 'still open, both on the loader' "$WORK/content.txt" \
    || fail "review prose did not reach the linter"
  grep -q 'server-clock sync' "$WORK/content.txt" \
    && fail "a RESOLVED ledger line was measured"
  grep -q 'still never torn down' "$WORK/content.txt" \
    && fail "an UNADDRESSED ledger line was measured"
  grep -q 'smuggled into the collapsed block' "$WORK/content.txt" \
    || fail "prose inside the ledger block escaped measurement — the block is not a hiding place"
  pass "ledger status lines stripped, prose inside the block still judged"
}

# The gate resolves --input at hook time, i.e. BEFORE the command runs. A
# payload written by the same command is therefore read stale or not at all,
# and the review ships unjudged — 40 of 84 bot submissions took that path.
# Allowing is what made enforcement a coin flip, so this one surface denies.
test_unreadable_review_payload_denies() {
  out=$(mk_bash 'python3 build.py > ./payload.json && gh api repos/o/r/pulls/7/reviews --method POST --input ./payload.json' "$WORK" \
    | gate_env 2>/dev/null)
  printf '%s' "$out" | grep -q '"deny"' \
    || fail "an unreadable review payload was allowed through unjudged"
  printf '%s' "$out" | grep -q 'SEPARATE call' \
    || fail "the denial does not say how to clear it"
  pass "an unreadable review payload denies, with the fix in the message"
}

# The gate's standing contract is that a missing dependency never blocks. The
# unreadable-payload deny is a verdict, so it waits until the gate is known to
# be working — otherwise a host without vale could not submit a review at all.
test_unreadable_review_payload_allows_with_no_vale() {
  out=$(mk_bash 'python3 build.py > ./payload.json && gh api repos/o/r/pulls/7/reviews --method POST --input ./payload.json' "$WORK" \
    | PATH="/usr/bin:/bin" CLAUDE_PLUGIN_ROOT="$REPO_ROOT" XDG_CACHE_HOME="$WORK/cache-np" \
      LE_TERSE_GATE_AUTONOMOUS=1 GITHUB_AGENT_WORKSPACE="" bash "$GATE" 2>/dev/null)
  printf '%s' "$out" | grep -q '"deny"' \
    && fail "denied an unreadable payload with vale absent — a broken gate must never block"
  pass "unreadable payload does not block when the gate is inactive"
}

# Reading reviews is not submitting one. The branch matches any gh api call
# carrying pulls/N/reviews, so a GET must not be dragged into the deny above.
test_review_read_allows() {
  out=$(mk_bash 'gh api repos/o/r/pulls/7/reviews --paginate --jq ".[].id"' "$WORK" | gate_env 2>/dev/null)
  [ -n "$out" ] && fail "a GET of the reviews endpoint was denied: $out"
  pass "reading the reviews endpoint is not gated"
}

# The human's Summary is not the agent's to trim, so its words must not count
# toward the body budget interactively — but must count autonomously.
test_summary_excluded_interactive() {
  mk_body "$SUMMARY_BODY" | run_gate
  grep -q 'circuit breaker around the upstream fetch' "$WORK/content.txt" \
    && fail "interactive: human Summary was measured (should be excluded)"
  grep -q 'breaker opens after five' "$WORK/content.txt" \
    || fail "interactive: non-Summary section was not forwarded"
  pass "interactive: human Summary excluded from measurement"
}

test_summary_measured_autonomous() {
  mk_body "$SUMMARY_BODY" | TERSE_TEST_AUTONOMOUS=1 run_gate
  grep -q 'circuit breaker around the upstream fetch' "$WORK/content.txt" \
    || fail "autonomous: Summary not forwarded (Claude wrote it, so it counts)"
  pass "autonomous: Summary measured like any section"
}

# --- acting on the verdict ----------------------------------------------------

test_alert_denies() {
  out=$(mk_issue_input "$VERBOSE_MSG" | VALE_FAKE_JSON="$ALERT_JSON" run_gate_capture)
  echo "$out" | grep -q '"permissionDecision": "deny"' || fail "an alert did not produce a deny"
  echo "$out" | grep -q 'over the section budget' || fail "alert message missing from deny reason"
  pass "a Vale alert denies, carrying the rule message"
}

# CLAUDE_PLUGIN_ROOT wins over the gate's own path when both are known.
test_plugin_root_wins_over_gate_path() {
  mkdir -p "$WORK/linked/scripts"
  ln -sf "$GATE" "$WORK/linked/scripts/terse-writing-gate.sh"
  out=$(mk_issue_input "$VERBOSE_MSG" | PATH="$WORK:$PATH" CLAUDE_PLUGIN_ROOT="$REPO_ROOT" \
    VALE_FAKE_JSON="$ALERT_JSON" LE_TERSE_GATE_AUTONOMOUS="" GITHUB_AGENT_WORKSPACE="" \
    bash "$WORK/linked/scripts/terse-writing-gate.sh" 2>/dev/null)
  echo "$out" | grep -q '"permissionDecision": "deny"' \
    || fail "symlinked gate ignored CLAUDE_PLUGIN_ROOT: $out"
  pass "CLAUDE_PLUGIN_ROOT locates the Vale configs"
}

test_clean_allows() {
  out=$(mk_issue_input "$VERBOSE_MSG" | VALE_FAKE_JSON='{}' run_gate_capture)
  [ -z "$out" ] && pass "no alerts allows" || fail "clean content was denied: $out"
}

# Deterministic verdict: the same padded content denies every time. The old
# LLM judge needed a retry cap because it could contradict itself; releasing
# after N tries here would just let padded bodies through.
test_deny_repeats_for_same_content() {
  for i in 1 2 3; do
    out=$(mk_issue_input "$VERBOSE_MSG" | VALE_FAKE_JSON="$ALERT_JSON" run_gate_capture)
    echo "$out" | grep -q deny || fail "attempt $i was allowed — verdict must not decay with retries"
  done
  pass "deny repeats for unchanged content (no retry cap)"
}

# --- surface routing ----------------------------------------------------------
# Each surface has its own config and its own budget, so the wrong route means
# the wrong threshold. `gh pr review` is the trap: it matches "gh pr <verb>"
# and was previously classified as a PR *body*, giving it the 350-word body
# budget instead of the 200-word review budget.
#
# Uses the REAL vale + configs, not the fake, since the point is which config
# ran. The body below is over both budgets; the rule name in the message is
# what identifies the route.
route_of() {
  local out
  out=$(jq -n --arg c "$1" '{tool_name:"Bash", tool_input:{command:$c}}' \
    | CLAUDE_PLUGIN_ROOT="$REPO_ROOT" LE_TERSE_GATE_AUTONOMOUS=1 GITHUB_AGENT_WORKSPACE="" \
      bash "$GATE" 2>/dev/null)
  case "$out" in
    *ReviewBudget*|*"Review runs"*) echo review ;;
    *"Body runs"*)                  echo body ;;
    "")                             echo allow ;;
    *)                              echo other ;;
  esac
}

test_surface_routing() {
  command -v vale >/dev/null 2>&1 || { pass "surface routing (skipped: no vale)"; return; }
  local long cmd
  long=$(for _ in $(seq 1 60); do
    printf 'This sentence exists purely to push the body well past every configured budget so the route shows up. '
  done)

  cmd="gh pr review 7 --comment --body '$long'"
  [ "$(route_of "$cmd")" = "review" ] \
    || fail "gh pr review routed to the PR-body config (wrong budget: 350 instead of 200)"

  cmd="gh api repos/o/r/pulls/7/reviews --method POST --input - <<'EOF'
{\"body\":\"$long\"}
EOF"
  [ "$(route_of "$cmd")" = "review" ] || fail "gh api reviews did not route to the review config"

  cmd="gh pr create --draft --body '$long'"
  [ "$(route_of "$cmd")" = "body" ] || fail "gh pr create did not route to the PR-body config"

  # No rule is calibrated for issue bodies or standalone comments, so both must
  # fall through to the non-blocking default config.
  cmd="gh issue create --title x --body '$long'"
  [ "$(route_of "$cmd")" = "allow" ] || fail "issue body was denied — the default config must not block"

  cmd="gh pr comment 7 --body '$long'"
  [ "$(route_of "$cmd")" = "allow" ] || fail "standalone comment was denied — no calibrated rule for comments"

  pass "each surface routes to its own config (review/body/default)"
}

# Vale is an external binary and a plugin manifest cannot require one, so the
# gate must never block when it is absent — but it must say so once, or a user
# would believe their prose was being checked when it was not.
no_vale() {  # $1 = session id
  printf '%s' "$VERBOSE_MSG" \
    | jq -Rs --arg sid "$1" '{session_id:$sid, tool_name:"Bash", tool_input:{command:("gh issue create --title x --body " + (.|@sh))}}' \
    | PATH="/usr/bin:/bin" CLAUDE_PLUGIN_ROOT="$REPO_ROOT" XDG_CACHE_HOME="$WORK/cache" \
      LE_TERSE_GATE_AUTONOMOUS="" GITHUB_AGENT_WORKSPACE="" bash "$GATE" 2>/dev/null
}

test_missing_vale_never_blocks() {
  out=$(no_vale sess-novale-1)
  printf '%s' "$out" | grep -q '"deny"' && fail "gate denied with vale absent — it must never block"
  pass "missing vale never blocks"
}

test_missing_vale_notifies_once() {
  rm -rf "$WORK/cache"
  first=$(no_vale sess-novale-2)
  second=$(no_vale sess-novale-2)
  printf '%s' "$first" | grep -q 'vale is not installed' \
    || fail "no notice on the first judgeable command with vale absent"
  printf '%s' "$first" | grep -q '"defer"' \
    || fail "notice did not defer to the normal permission flow"
  [ -n "$second" ] && fail "notice repeated within the same session"
  # A different session gets its own notice.
  other=$(no_vale sess-novale-3)
  printf '%s' "$other" | grep -q 'vale is not installed' \
    || fail "a new session did not get its own notice"
  pass "missing vale notifies once per session, deferring not blocking"
}

# A session that never writes GitHub prose should stay silent.
test_missing_vale_quiet_when_nothing_to_judge() {
  rm -rf "$WORK/cache"
  out=$(mk_bash 'git status' \
    | PATH="/usr/bin:/bin" CLAUDE_PLUGIN_ROOT="$REPO_ROOT" XDG_CACHE_HOME="$WORK/cache" \
      bash "$GATE" 2>/dev/null)
  [ -n "$out" ] && fail "notice fired on a command carrying no judgeable prose"
  pass "no notice when there was nothing to judge"
}

# --- scope: local writes are not gated ----------------------------------------

test_edit_not_judged() {
  jq -n '{tool_name:"Edit",tool_input:{file_path:"x.md",new_string:"A verbose freshly added prose paragraph with plenty of words to exceed the threshold easily."}}' \
    | run_gate
  [ -s "$WORK/content.txt" ] && fail "linter ran on an Edit (narrowed gate should skip local writes)"
  pass "Edit is not judged"
}

test_write_not_judged() {
  jq -n '{tool_name:"Write",tool_input:{file_path:"x.md",content:"# Title\n\nA verbose prose body with plenty of words that the old gate would have judged."}}' \
    | run_gate
  [ -s "$WORK/content.txt" ] && fail "linter ran on a Write (narrowed gate should skip local writes)"
  pass "Write is not judged"
}

test_git_commit_not_judged() {
  printf '%s' 'This commit message is deliberately wordy and verbose enough that the old gate would judge it.' \
    | jq -Rs '{tool_name:"Bash",tool_input:{command:("git commit -m " + (.|@sh))}}' \
    | run_gate
  [ -s "$WORK/content.txt" ] && fail "linter ran on a git commit message (narrowed gate should skip)"
  pass "git commit message is not judged"
}

test_md_redirect_not_judged() {
  cmd=$(cat <<'CMD'
cat > NOTES.md <<'EOF'
This release note paragraph is wordy and verbose but the narrowed gate does not
judge local markdown files anymore.
EOF
CMD
)
  mk_bash "$cmd" | run_gate
  [ -s "$WORK/content.txt" ] && fail "linter ran on a local .md heredoc (narrowed gate should skip)"
  pass "heredoc redirected to a local .md file is not judged"
}

# --- allow paths: content the gate cannot reliably read -----------------------

# An inline "$VAR" body resolves from its assignment in the same command, for
# the same reason as --body-file: shell state does not survive between calls.
test_gh_body_var_resolved() {
  mk_bash 'BODY="This inline body was carried in a shell variable and must still reach the linter for judging."
gh pr create --title x --body "$BODY"' | run_gate
  grep -q 'carried in a shell variable' "$WORK/content.txt" \
    || fail "an inline --body \$VAR assigned in the same command was not resolved"
  pass "gh --body \"\$VAR\" resolves from an assignment in the same command"
}

test_gh_body_unassigned_var_allows() {
  mk_bash 'gh pr create --title x --body "$BODY"' | run_gate
  [ -s "$WORK/content.txt" ] && fail "linter ran on a --body \$VAR with no visible assignment"
  pass "gh --body with an unassigned variable allows"
}

# The regression this guard exists for: a heredoc reaching inline_value must
# never be judged as a mid-sentence fragment.
test_gh_body_command_substitution_allows() {
  mk_bash 'gh pr create --title x --body "$(generate_body --from-diff)"' | run_gate
  [ -s "$WORK/content.txt" ] && fail "linter ran on a command-substitution --body value"
  pass "gh --body \"\$(...)\" allows without judging a pre-expansion fragment"
}

# Shell state does not persist between Bash tool calls, so a variable a gh
# command uses must be assigned in that same command — which means the gate
# can resolve it from the text rather than giving up.
test_gh_body_file_var_resolved() {
  mkdir -p "$WORK/repo2"
  printf '%s\n' 'This PR description rambles on at considerable length about a change in far too many words.' > "$WORK/repo2/body.md"
  mk_bash "BODYFILE=$WORK/repo2/body.md
gh pr create --title x --body-file \"\$BODYFILE\"" | run_gate
  grep -q 'rambles on at considerable length' "$WORK/content.txt" \
    || fail "a \$VAR --body-file path assigned in the same command was not resolved"
  pass "gh --body-file \"\$VAR\" resolves from an assignment in the same command"
}

# ${VAR} form, and the last assignment winning, as the shell would do.
test_gh_body_file_var_braced_and_reassigned() {
  mkdir -p "$WORK/repo3"
  printf '%s\n' 'The second assignment is the one the shell would actually use here.' > "$WORK/repo3/second.md"
  printf '%s\n' 'stale first value that must not be read' > "$WORK/repo3/first.md"
  mk_bash "F=$WORK/repo3/first.md
F=$WORK/repo3/second.md
gh pr create --title x --body-file \"\${F}\"" | run_gate
  grep -q 'second assignment is the one' "$WORK/content.txt" \
    || fail "\${VAR} form or last-assignment-wins not honored"
  grep -q 'stale first value' "$WORK/content.txt" \
    && fail "read the superseded first assignment"
  pass "\${VAR} resolves, and the last assignment wins"
}

# A path the gate genuinely cannot know still falls through to allow.
test_gh_body_file_dynamic_path_allows() {
  mk_bash 'BODYFILE="$(mktemp)"
gh pr create --title x --body-file "$BODYFILE"' | run_gate
  [ -s "$WORK/content.txt" ] && fail "linter ran on a command-substitution path (should allow)"
  pass "a \$(...) path allows without judging an unreadable file"
}

test_gh_body_file_unassigned_var_allows() {
  mk_bash 'gh pr create --title x --body-file "$BODYFILE"' | run_gate
  [ -s "$WORK/content.txt" ] && fail "linter ran on a \$VAR with no assignment in the command"
  pass "an unassigned \$VAR path allows"
}

test_gh_body_file_relative_resolved() {
  mkdir -p "$WORK/repo"
  printf '%s\n' 'This PR description rambles on at considerable length about a change in far too many words.' > "$WORK/repo/body.md"
  mk_bash "gh pr create --title x --body-file body.md" "$WORK/repo" | run_gate
  grep -q 'rambles on at considerable length' "$WORK/content.txt" \
    || fail "relative --body-file was not resolved against the hook cwd"
  pass "gh --body-file resolves relative paths against the hook cwd"
}

test_provenance_stripped
test_only_provenance_skipped
test_review_body_and_comments_judged_on_own_configs
test_each_comment_judged_separately
test_mandated_disclosure_stripped
test_prior_finding_ledger_stripped
test_unreadable_review_payload_denies
test_unreadable_review_payload_allows_with_no_vale
test_review_read_allows
test_summary_excluded_interactive
test_summary_measured_autonomous
test_alert_denies
test_plugin_root_wins_over_gate_path
test_clean_allows
test_deny_repeats_for_same_content
test_surface_routing
test_missing_vale_never_blocks
test_missing_vale_notifies_once
test_missing_vale_quiet_when_nothing_to_judge
test_edit_not_judged
test_write_not_judged
test_git_commit_not_judged
test_md_redirect_not_judged
test_gh_body_var_resolved
test_gh_body_unassigned_var_allows
test_gh_body_command_substitution_allows
test_gh_body_file_var_resolved
test_gh_body_file_var_braced_and_reassigned
test_gh_body_file_dynamic_path_allows
test_gh_body_file_unassigned_var_allows
test_gh_body_file_relative_resolved

echo ""
echo -e "${GREEN}All tests passed!${NC}"
