#!/usr/bin/env bash
# Tests for gh-plan-iteration script
# Usage: ./test-gh-plan-iteration.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT_UNDER_TEST="$SCRIPT_DIR/../gh-plan-iteration"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m'

pass() {
  echo -e "${GREEN}PASS${NC}: $1"
}

fail() {
  echo -e "${RED}FAIL${NC}: $1"
  exit 1
}

# Test 1: Script exists and is executable
test_script_exists() {
  if [[ -x "$SCRIPT_UNDER_TEST" ]]; then
    pass "Script exists and is executable"
  else
    fail "Script does not exist or is not executable at $SCRIPT_UNDER_TEST"
  fi
}

# Test 2: Shows usage when no arguments
test_usage_no_args() {
  local output
  if output=$("$SCRIPT_UNDER_TEST" 2>&1); then
    fail "Should exit non-zero when no arguments provided"
  else
    if echo "$output" | grep -q "Usage:"; then
      pass "Shows usage when no arguments"
    else
      fail "Should show usage message when no arguments"
    fi
  fi
}

# Test 3: Returns valid JSON with required structure (using real issues)
test_valid_json_structure() {
  local output
  # Use a known issue with sub-issues
  output=$("$SCRIPT_UNDER_TEST" --start-date 2026-01-27 --weeks 2 learningequality/kolibri#13436 2>&1)

  if ! echo "$output" | jq . > /dev/null 2>&1; then
    fail "Output is not valid JSON"
  fi

  # Check for issues field
  if ! echo "$output" | jq -e '.issues' > /dev/null 2>&1; then
    fail "Missing 'issues' field in output"
  fi

  # Check for schedule field
  if ! echo "$output" | jq -e '.schedule' > /dev/null 2>&1; then
    fail "Missing 'schedule' field in output"
  fi

  # Check schedule has required sub-fields
  if ! echo "$output" | jq -e '.schedule.columns' > /dev/null 2>&1; then
    fail "Missing 'schedule.columns' field"
  fi
  if ! echo "$output" | jq -e '.schedule.rows' > /dev/null 2>&1; then
    fail "Missing 'schedule.rows' field"
  fi
  if ! echo "$output" | jq -e '.schedule.warnings' > /dev/null 2>&1; then
    fail "Missing 'schedule.warnings' field"
  fi

  pass "Returns valid JSON with required structure"
}

# Test 4: Expands parent issues to sub-issues
test_expands_sub_issues() {
  local output issue_count
  # kolibri#13436 has 3 sub-issues
  output=$("$SCRIPT_UNDER_TEST" --start-date 2026-01-27 --weeks 2 learningequality/kolibri#13436 2>&1)

  issue_count=$(echo "$output" | jq '.issues | keys | length')

  if [[ "$issue_count" -ge 3 ]]; then
    pass "Expands parent issues to sub-issues (found $issue_count issues)"
  else
    fail "Expected at least 3 sub-issues, got $issue_count"
  fi
}

# Test 5: Handles multiple issue refs including cross-repo
test_multiple_refs() {
  local output issue_count
  output=$("$SCRIPT_UNDER_TEST" --start-date 2026-01-27 --weeks 2 \
    learningequality/kolibri-design-system#1195 \
    learningequality/kolibri#14099 2>&1)

  # Should have at least 2 issues
  issue_count=$(echo "$output" | jq '.issues | keys | length')

  if [[ "$issue_count" -ge 2 ]]; then
    pass "Handles multiple issue refs including cross-repo (found $issue_count)"
  else
    fail "Expected at least 2 issues, got $issue_count"
  fi

  # Should have kolibri-design-system issue
  if echo "$output" | jq -e '.issues["kolibri-design-system#1195"]' > /dev/null 2>&1; then
    pass "Includes cross-repo issue correctly"
  else
    fail "Missing cross-repo issue kolibri-design-system#1195"
  fi
}

# Test 6: Schedule respects date parameters
test_schedule_dates() {
  local output first_col
  output=$("$SCRIPT_UNDER_TEST" --start-date 2026-02-03 --weeks 1 \
    learningequality/kolibri#14099 2>&1)

  first_col=$(echo "$output" | jq -r '.schedule.columns[0]')

  # Start date is 2026-02-03 which is a Tuesday
  if [[ "$first_col" == "Tue 2/3" ]]; then
    pass "Schedule respects start date parameter"
  else
    fail "Expected first column 'Tue 2/3', got '$first_col'"
  fi

  # 1 week = 5 working days
  local col_count
  col_count=$(echo "$output" | jq '.schedule.columns | length')
  if [[ "$col_count" -eq 5 ]]; then
    pass "Schedule respects weeks parameter (5 days for 1 week)"
  else
    fail "Expected 5 columns for 1 week, got $col_count"
  fi
}

# Run tests
echo "Running tests for gh-plan-iteration..."
echo "Note: These tests use real GitHub API calls"
echo ""

test_script_exists
test_usage_no_args
test_valid_json_structure
test_expands_sub_issues
test_multiple_refs
test_schedule_dates

echo ""
echo -e "${GREEN}All tests passed!${NC}"
