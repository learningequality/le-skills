#!/usr/bin/env bash
# Tests for gh-issue-lib.sh shared library
# Usage: ./test-gh-issue-lib.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/../lib/gh-issue-lib.sh"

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

# Test parse_issue_ref with various formats
test_parse_just_number() {
  local result
  result=$(parse_issue_ref "123")
  if [[ "$result" == "- 123" ]]; then
    pass "parse_issue_ref '123' -> '- 123'"
  else
    fail "parse_issue_ref '123' expected '- 123', got '$result'"
  fi
}

test_parse_hash_number() {
  local result
  result=$(parse_issue_ref "#456")
  if [[ "$result" == "- 456" ]]; then
    pass "parse_issue_ref '#456' -> '- 456'"
  else
    fail "parse_issue_ref '#456' expected '- 456', got '$result'"
  fi
}

test_parse_repo_hash_number() {
  local result
  result=$(parse_issue_ref "kolibri#789")
  # Should expand to owner/repo format
  if [[ "$result" =~ ^[a-zA-Z0-9_.-]+/kolibri\ 789$ ]]; then
    pass "parse_issue_ref 'kolibri#789' -> '$result'"
  else
    fail "parse_issue_ref 'kolibri#789' expected 'owner/kolibri 789', got '$result'"
  fi
}

test_parse_full_qualified() {
  local result
  result=$(parse_issue_ref "learningequality/kolibri#999")
  if [[ "$result" == "learningequality/kolibri 999" ]]; then
    pass "parse_issue_ref 'learningequality/kolibri#999' -> '$result'"
  else
    fail "parse_issue_ref 'learningequality/kolibri#999' expected 'learningequality/kolibri 999', got '$result'"
  fi
}

test_parse_invalid_format() {
  if parse_issue_ref "invalid" 2>/dev/null; then
    fail "parse_issue_ref 'invalid' should have failed"
  else
    pass "parse_issue_ref 'invalid' correctly fails"
  fi
}

test_format_issue_ref_number() {
  local result
  result=$(format_issue_ref "123")
  if [[ "$result" == "#123" ]]; then
    pass "format_issue_ref '123' -> '#123'"
  else
    fail "format_issue_ref '123' expected '#123', got '$result'"
  fi
}

test_format_issue_ref_repo() {
  local result
  result=$(format_issue_ref "kolibri#456")
  # Should include the expanded owner/repo
  if [[ "$result" =~ kolibri#456$ ]]; then
    pass "format_issue_ref 'kolibri#456' -> '$result'"
  else
    fail "format_issue_ref 'kolibri#456' expected to end with 'kolibri#456', got '$result'"
  fi
}

MOCK_DIR=$(mktemp -d)
trap 'rm -rf "$MOCK_DIR"' EXIT
cat > "$MOCK_DIR/gh" << 'MOCK_SCRIPT'
#!/usr/bin/env bash
echo "$MOCK_PERMISSION"
MOCK_SCRIPT
chmod +x "$MOCK_DIR/gh"

with_permission() {
  local permission="$1"
  shift
  (MOCK_PERMISSION="$permission" PATH="$MOCK_DIR:$PATH" "$@")
}

test_require_triage_skips_read_only() {
  local err status=0
  err=$(with_permission READ require_triage owner/repo "set the issue type" 2>&1) || status=$?
  if [[ $status -eq 3 && "$err" == Skipped:*"set the issue type"*owner/repo* ]]; then
    pass "require_triage exits 3 with a Skipped line on READ"
  else
    fail "require_triage on READ -> status $status, stderr: $err"
  fi
}

test_require_triage_skips_no_access() {
  local status=0
  with_permission NONE require_triage - "add a sub-issue" 2>/dev/null || status=$?
  if [[ $status -eq 3 ]]; then
    pass "require_triage exits 3 on NONE"
  else
    fail "require_triage on NONE -> status $status"
  fi
}

test_require_triage_allows_triage_and_up() {
  local permission
  for permission in TRIAGE WRITE MAINTAIN ADMIN ""; do
    if ! with_permission "$permission" require_triage owner/repo "set the issue type" 2>/dev/null; then
      fail "require_triage should allow '$permission'"
      return
    fi
  done
  pass "require_triage allows TRIAGE and above, and an unknown permission"
}

# Run tests
echo "Running tests for gh-issue-lib.sh..."
echo ""

test_parse_just_number
test_parse_hash_number
test_parse_repo_hash_number
test_parse_full_qualified
test_parse_invalid_format
test_format_issue_ref_number
test_format_issue_ref_repo
test_require_triage_skips_read_only
test_require_triage_skips_no_access
test_require_triage_allows_triage_and_up

echo ""
echo "========================================="
echo -e "Tests passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Tests failed: ${RED}$TESTS_FAILED${NC}"

if [[ $TESTS_FAILED -gt 0 ]]; then
  exit 1
fi
echo -e "${GREEN}All tests passed!${NC}"
