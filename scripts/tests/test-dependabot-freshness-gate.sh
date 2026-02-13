#!/usr/bin/env bash
set -euo pipefail

# Test: Freshness Gate template in reviewing-dependabot-prs.md
# Validates that the template does NOT contain a bare @dependabot rebase command
# and instead uses an escaped mention inside instructional text.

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
        fail "Found bare '@dependabot rebase' line — this triggers the bot without push access"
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
# Run all tests
# --------------------------------------------------
test_file_exists
test_no_bare_dependabot_rebase
test_dependabot_mention_exists_in_code_span
test_action_needed_message

echo ""
echo -e "${GREEN}All tests passed!${NC}"
