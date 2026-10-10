#!/usr/bin/env bash
set -euo pipefail

# Test: Freshness Gate template in reviewing-dependabot-prs.md
# Validates that the reviewer issues @dependabot rebase as its own comment only
# when it has push access, and otherwise asks a maintainer in an escaped mention,
# and that staleness keys on branch currency (behind_by, head commit date), not PR age.

RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m'

pass() { echo -e "${GREEN}PASS${NC}: $1"; }
fail() { echo -e "${RED}FAIL${NC}: $1"; exit 1; }

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FILE="$SCRIPT_DIR/../../skills/github-pr-review/reviewing-dependabot-prs.md"

# --------------------------------------------------
# Test 1: File exists
# --------------------------------------------------
test_file_exists() {
    if [[ -f "$FILE" ]]; then
        pass "reviewing-dependabot-prs.md exists"
    else
        fail "reviewing-dependabot-prs.md not found at $FILE"
    fi
}

# --------------------------------------------------
# Test 2: No bare @dependabot rebase line
# A bare line is one where @dependabot rebase appears
# outside of backticks (code spans).
# --------------------------------------------------
test_no_bare_dependabot_rebase() {
    # Match lines that start with @dependabot rebase (possibly with
    # leading whitespace) and are NOT inside a backtick code span.
    # A bare mention looks like: @dependabot rebase
    # An escaped mention looks like: `@dependabot rebase`
    if grep -Pn '^\s*@dependabot rebase' "$FILE" > /dev/null 2>&1; then
        fail "Found bare '@dependabot rebase' line — the command belongs only in the gated gh pr comment"
    else
        pass "No bare '@dependabot rebase' line found"
    fi
}

# --------------------------------------------------
# Test 3: The @dependabot mention still appears
# (inside a code span for documentation purposes)
# --------------------------------------------------
test_dependabot_mention_exists_in_code_span() {
    if grep -P '`@dependabot rebase`' "$FILE" > /dev/null 2>&1; then
        pass "'@dependabot rebase' appears inside a code span"
    else
        fail "'@dependabot rebase' should appear inside backticks (code span) for documentation"
    fi
}

# --------------------------------------------------
# Test 4: Action-needed message for maintainers exists
# --------------------------------------------------
test_action_needed_message() {
    if grep -q 'maintainer.*push access' "$FILE" > /dev/null 2>&1; then
        pass "Instructional text directing maintainers found"
    elif grep -iq 'action needed' "$FILE" > /dev/null 2>&1; then
        pass "Action needed message found"
    else
        fail "Missing instructional text for maintainers about running the rebase command"
    fi
}

# --------------------------------------------------
# Test 5: With push access, the command is a comment of its own,
# and the access check comes before it
# --------------------------------------------------
test_command_issued_after_push_check() {
    local check_line command_line
    check_line=$(grep -n 'permissions.push' "$FILE" | head -1 | cut -d: -f1)
    command_line=$(grep -nF -- "--body '@dependabot rebase'" "$FILE" | head -1 | cut -d: -f1)
    if [[ -z "$check_line" ]]; then
        fail "Missing push-access check before issuing the rebase command"
    elif [[ -z "$command_line" ]]; then
        fail "Missing a comment whose whole body is '@dependabot rebase'"
    elif (( check_line < command_line )); then
        pass "Push-access check precedes the standalone rebase command"
    else
        fail "Rebase command appears before the push-access check"
    fi
}

# --------------------------------------------------
# Test 6: The PR view call sources <base> and <head-sha>
# --------------------------------------------------
test_pr_view_sources_base_and_head() {
    if grep -E 'gh pr view .*--json .*baseRefName' "$FILE" | grep -q 'headRefOid'; then
        pass "gh pr view fetches baseRefName and headRefOid"
    else
        fail "gh pr view must fetch baseRefName and headRefOid for the staleness checks"
    fi
}

# --------------------------------------------------
# Test 7: The gate checks whether the branch is behind its base
# --------------------------------------------------
test_behind_by_check() {
    if grep -F 'compare/<base>...<head-sha>' "$FILE" | grep -q 'behind_by'; then
        pass "Gate checks behind_by against the base"
    else
        fail "Missing compare/<base>...<head-sha> behind_by check"
    fi
}

# --------------------------------------------------
# Test 8: The gate dates the head commit, not the PR
# jq prints the comparison, so a head 30d 23h old is not truncated to 30 days.
# --------------------------------------------------
test_head_commit_date_check() {
    if grep -F 'commits/<head-sha>' "$FILE" | grep -qF "'.commit.committer.date | fromdate < now - 30 * 86400'"; then
        pass "Gate checks whether the head commit is more than 30 days old"
    else
        fail "Missing commits/<head-sha> check printing whether the committer date is over 30 days old"
    fi
}

# --------------------------------------------------
# Test 9: Nothing keys staleness on PR age
# A rebase never resets PR age, so a PR-age test fails forever.
# --------------------------------------------------
test_no_pr_age_clause() {
    if awk '/^## Freshness Gate/{f=1; next} /^## /{f=0} f' "$FILE" \
        | grep -nE '(PR|opened).*(more than|over) 30 days|created'; then
        fail "Gate still keys staleness on PR age"
    else
        pass "No PR-age staleness test"
    fi
}

# --------------------------------------------------
# Test 10: CONFLICTING still fails the gate
# --------------------------------------------------
test_conflicting_is_stale() {
    if grep -qE 'stale if .*`CONFLICTING`' "$FILE"; then
        pass "CONFLICTING still marks the branch stale"
    else
        fail "CONFLICTING no longer marks the branch stale"
    fi
}

# --------------------------------------------------
# Test 11: Behind alone, or old alone, is not stale; both together are
# --------------------------------------------------
test_stale_needs_behind_and_old() {
    if ! grep -qE '`behind_by` > 0.*and.*prints `true`' "$FILE"; then
        fail "Stale rule must require behind_by > 0 and a head older than 30 days"
    elif ! grep -qE '`behind_by: 0` passes' "$FILE"; then
        fail "Missing the rule that behind_by: 0 passes whatever its age"
    else
        pass "Stale requires behind and old; behind_by: 0 passes"
    fi
}

# --------------------------------------------------
# Test 12: A failed check is not read as a current branch
# --------------------------------------------------
test_failed_check_stops() {
    if grep -qE 'If either call fails, stop' "$FILE"; then
        pass "A failed staleness check stops the review"
    else
        fail "Missing the rule that a failed compare/commits call stops the review"
    fi
}

# --------------------------------------------------
# Run all tests
# --------------------------------------------------
test_file_exists
test_no_bare_dependabot_rebase
test_dependabot_mention_exists_in_code_span
test_action_needed_message
test_command_issued_after_push_check
test_pr_view_sources_base_and_head
test_behind_by_check
test_head_commit_date_check
test_no_pr_age_clause
test_conflicting_is_stale
test_stale_needs_behind_and_old
test_failed_check_stops

echo ""
echo -e "${GREEN}All tests passed!${NC}"
