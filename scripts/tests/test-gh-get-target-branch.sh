#!/usr/bin/env bash
# Tests for gh-get-target-branch
# Usage: ./test-gh-get-target-branch.sh
#
# Calls the actual script with a mock gh command to avoid network calls.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT_UNDER_TEST="$SCRIPT_DIR/../gh-get-target-branch"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m'

TESTS_PASSED=0
TESTS_FAILED=0

pass() {
  echo -e "${GREEN}PASS${NC}: $1"
  TESTS_PASSED=$((TESTS_PASSED + 1))
}

fail() {
  echo -e "${RED}FAIL${NC}: $1"
  TESTS_FAILED=$((TESTS_FAILED + 1))
}

# Create a mock gh that returns a canned issue body
MOCK_DIR=$(mktemp -d)
MOCK_BODY_FILE="$MOCK_DIR/body.txt"
trap 'rm -rf "$MOCK_DIR"' EXIT

cat > "$MOCK_DIR/gh" << 'MOCK_SCRIPT'
#!/usr/bin/env bash
# Mock gh: reads body from $MOCK_BODY_FILE, returns it as JSON
# Handles: gh issue view <number> --json body
# Handles: gh repo view --json owner|defaultBranchRef --jq ...
if [[ "$1" == "repo" ]]; then
  if [[ "$*" == *defaultBranchRef* ]]; then
    echo "default-branch"
  else
    echo "testowner"
  fi
  exit 0
fi
body=$(cat "$MOCK_BODY_FILE")
python3 -c "import json,sys; print(json.dumps({'body': sys.stdin.read()}))" <<< "$body"
MOCK_SCRIPT
chmod +x "$MOCK_DIR/gh"

# Run gh-get-target-branch with mock gh, feeding the given body
run_with_body() {
  local body="$1"
  echo "$body" > "$MOCK_BODY_FILE"
  MOCK_BODY_FILE="$MOCK_BODY_FILE" PATH="$MOCK_DIR:$PATH" "$SCRIPT_UNDER_TEST" 123 2>/dev/null || true
}

falls_back_to_default() {
  local body="$1" result
  echo "$body" > "$MOCK_BODY_FILE"
  result=$(MOCK_BODY_FILE="$MOCK_BODY_FILE" PATH="$MOCK_DIR:$PATH" "$SCRIPT_UNDER_TEST" 123 2>/dev/null) || return 1
  [[ "$result" == "default-branch" ]]
}

# --- Should match ---

test_simple_colon() {
  local result
  result=$(run_with_body "Target Branch: main")
  if [[ "$result" == "main" ]]; then
    pass "Target Branch: main"
  else
    fail "Target Branch: main -> expected 'main', got '$result'"
  fi
}

test_bold_markdown_backticks() {
  local result
  result=$(run_with_body '**Target Branch:** `release-0.17.x`')
  if [[ "$result" == "release-0.17.x" ]]; then
    pass "**Target Branch:** \`release-0.17.x\`"
  else
    fail "**Target Branch:** \`release-0.17.x\` -> expected 'release-0.17.x', got '$result'"
  fi
}

test_markdown_table() {
  local result
  result=$(run_with_body "| Target Branch | develop |")
  if [[ "$result" == "develop" ]]; then
    pass "| Target Branch | develop |"
  else
    fail "| Target Branch | develop | -> expected 'develop', got '$result'"
  fi
}

test_underscore_separator() {
  local result
  result=$(run_with_body "Target_Branch: feature/my-thing")
  if [[ "$result" == "feature/my-thing" ]]; then
    pass "Target_Branch: feature/my-thing"
  else
    fail "Target_Branch: feature/my-thing -> expected 'feature/my-thing', got '$result'"
  fi
}

test_lowercase() {
  local result
  result=$(run_with_body "target branch: hotfix/v2.1")
  if [[ "$result" == "hotfix/v2.1" ]]; then
    pass "target branch: hotfix/v2.1"
  else
    fail "target branch: hotfix/v2.1 -> expected 'hotfix/v2.1', got '$result'"
  fi
}

test_uppercase() {
  local result
  result=$(run_with_body "TARGET BRANCH: some-branch")
  if [[ "$result" == "some-branch" ]]; then
    pass "TARGET BRANCH: some-branch"
  else
    fail "TARGET BRANCH: some-branch -> expected 'some-branch', got '$result'"
  fi
}

test_hyphen_separator() {
  local result
  result=$(run_with_body "Target-Branch: release/1.0")
  if [[ "$result" == "release/1.0" ]]; then
    pass "Target-Branch: release/1.0"
  else
    fail "Target-Branch: release/1.0 -> expected 'release/1.0', got '$result'"
  fi
}

test_dots_in_branch() {
  local result
  result=$(run_with_body "Target Branch: release-0.17.x")
  if [[ "$result" == "release-0.17.x" ]]; then
    pass "Target Branch: release-0.17.x"
  else
    fail "Target Branch: release-0.17.x -> expected 'release-0.17.x', got '$result'"
  fi
}

test_multiline_body() {
  local body
  body="## Issue Details
Some description here.

**Target Branch:** \`develop\`

## Acceptance Criteria
- stuff"
  local result
  result=$(run_with_body "$body")
  if [[ "$result" == "develop" ]]; then
    pass "multiline body with target branch in middle"
  else
    fail "multiline body -> expected 'develop', got '$result'"
  fi
}

# --- Should NOT match ---

test_no_match_prose() {
  if falls_back_to_default "No target branch here"; then
    pass "no match: 'No target branch here'"
  else
    fail "no match: 'No target branch here' -> should fall back to default branch"
  fi
}

test_no_match_sentence() {
  if falls_back_to_default "The target branch is not specified"; then
    pass "no match: 'The target branch is not specified'"
  else
    fail "no match: 'The target branch is not specified' -> should fall back to default branch"
  fi
}

test_no_match_empty() {
  if falls_back_to_default ""; then
    pass "no match: empty string"
  else
    fail "no match: empty string -> should fall back to default branch"
  fi
}

test_no_match_no_field() {
  if falls_back_to_default "This issue is about branch management"; then
    pass "no match: 'branch management' without target"
  else
    fail "no match: 'branch management' -> should fall back to default branch"
  fi
}

# Run tests
echo "Running tests for gh-get-target-branch..."
echo ""

test_simple_colon
test_bold_markdown_backticks
test_markdown_table
test_underscore_separator
test_lowercase
test_uppercase
test_hyphen_separator
test_dots_in_branch
test_multiline_body

echo ""
echo "--- Negative cases ---"
echo ""

test_no_match_prose
test_no_match_sentence
test_no_match_empty
test_no_match_no_field

echo ""
echo "========================================="
echo -e "Tests passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Tests failed: ${RED}$TESTS_FAILED${NC}"

if [[ $TESTS_FAILED -gt 0 ]]; then
  exit 1
fi
echo -e "${GREEN}All tests passed!${NC}"
