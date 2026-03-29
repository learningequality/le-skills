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

reset_mocks() {
  source "$SCRIPT_DIR/../lib/gh-issue-lib.sh"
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
  get_current_owner() { echo "testowner"; }

  local result
  result=$(parse_issue_ref "kolibri#789")
  if [[ "$result" == "testowner/kolibri 789" ]]; then
    pass "parse_issue_ref 'kolibri#789' -> '$result'"
  else
    fail "parse_issue_ref 'kolibri#789' expected 'testowner/kolibri 789', got '$result'"
  fi

  reset_mocks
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

test_parse_cross_repo() {
  # Cross-repo: parent and child from different repos (issue #58 scenario)
  local parent child
  parent=$(parse_issue_ref "learningequality/kolibri-ecosystem#48")
  child=$(parse_issue_ref "learningequality/kolibri#14468")
  if [[ "$parent" == "learningequality/kolibri-ecosystem 48" ]] && \
     [[ "$child" == "learningequality/kolibri 14468" ]]; then
    pass "cross-repo: parent='$parent', child='$child'"
  else
    fail "cross-repo: expected 'learningequality/kolibri-ecosystem 48' + 'learningequality/kolibri 14468', got '$parent' + '$child'"
  fi
}

test_parse_invalid_format() {
  if parse_issue_ref "invalid" 2>/dev/null; then
    fail "parse_issue_ref 'invalid' should have failed"
  else
    pass "parse_issue_ref 'invalid' correctly fails"
  fi
}

test_parse_repo_no_owner_fails() {
  get_current_owner() { echo ""; }

  if result=$(parse_issue_ref "kolibri#123" 2>/dev/null); then
    fail "parse_issue_ref 'kolibri#123' with no owner should fail, got '$result'"
  else
    pass "parse_issue_ref 'kolibri#123' with no owner correctly fails"
  fi

  reset_mocks
}

test_get_current_owner_git_remote_fallback() {
  # Simulate: gh fails but git remote has owner info
  get_current_owner() {
    local url="https://github.com/testorg/testrepo.git"
    echo "$url" | sed -n 's|.*github\.com[:/]\([^/]*\)/.*|\1|p'
  }

  local result
  result=$(parse_issue_ref "kolibri#789")
  if [[ "$result" == "testorg/kolibri 789" ]]; then
    pass "git remote fallback: parse_issue_ref 'kolibri#789' -> '$result'"
  else
    fail "git remote fallback: parse_issue_ref 'kolibri#789' expected 'testorg/kolibri 789', got '$result'"
  fi

  reset_mocks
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
  get_current_owner() { echo "testowner"; }

  local result
  result=$(format_issue_ref "kolibri#456")
  if [[ "$result" == "testowner/kolibri#456" ]]; then
    pass "format_issue_ref 'kolibri#456' -> '$result'"
  else
    fail "format_issue_ref 'kolibri#456' expected 'testowner/kolibri#456', got '$result'"
  fi

  reset_mocks
}

# Run tests
echo "Running tests for gh-issue-lib.sh..."
echo ""

test_parse_just_number
test_parse_hash_number
test_parse_repo_hash_number
test_parse_full_qualified
test_parse_cross_repo
test_parse_invalid_format
test_parse_repo_no_owner_fails
test_get_current_owner_git_remote_fallback
test_format_issue_ref_number
test_format_issue_ref_repo

echo ""
echo "========================================="
echo -e "Tests passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Tests failed: ${RED}$TESTS_FAILED${NC}"

if [[ $TESTS_FAILED -gt 0 ]]; then
  exit 1
fi
echo -e "${GREEN}All tests passed!${NC}"
