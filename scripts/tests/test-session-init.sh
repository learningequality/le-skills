#!/usr/bin/env bash
# Tests for session-init.sh
# Usage: ./test-session-init.sh
#
# Verifies session-init.sh handles missing origin/HEAD gracefully.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT_UNDER_TEST="$SCRIPT_DIR/../session-init.sh"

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

# Create a temp directory for test repos
WORK_DIR=$(mktemp -d)
trap 'rm -rf "$WORK_DIR"' EXIT

# Mock gh to avoid network calls — returns a default branch name
MOCK_DIR="$WORK_DIR/mocks"
mkdir -p "$MOCK_DIR"
cat > "$MOCK_DIR/gh" << 'MOCK_SCRIPT'
#!/usr/bin/env bash
# Mock gh: returns "main" for repo API calls
echo "main"
MOCK_SCRIPT
chmod +x "$MOCK_DIR/gh"

# --- Tests ---

test_exits_zero_without_origin_head() {
  local repo_dir="$WORK_DIR/no-origin-head"
  git init "$repo_dir" > /dev/null 2>&1
  # Create a commit so the repo is not empty
  git -C "$repo_dir" commit --allow-empty -m "init" > /dev/null 2>&1
  # Add a remote but do NOT set origin/HEAD
  git -C "$repo_dir" remote add origin https://example.com/fake.git 2>/dev/null || true

  local exit_code=0
  (cd "$repo_dir" && PATH="$MOCK_DIR:$PATH" bash "$SCRIPT_UNDER_TEST") > /dev/null 2>&1 || exit_code=$?

  if [[ $exit_code -eq 0 ]]; then
    pass "exits 0 when origin/HEAD is missing"
  else
    fail "exits $exit_code when origin/HEAD is missing (expected 0)"
  fi
}

test_fallback_reached_without_origin_head() {
  local repo_dir="$WORK_DIR/no-origin-head-fallback"
  git init "$repo_dir" > /dev/null 2>&1
  git -C "$repo_dir" commit --allow-empty -m "init" > /dev/null 2>&1
  git -C "$repo_dir" remote add origin https://example.com/fake.git 2>/dev/null || true

  local output
  output=$(cd "$repo_dir" && PATH="$MOCK_DIR:$PATH" bash "$SCRIPT_UNDER_TEST" 2>/dev/null) || true

  if echo "$output" | grep -q "default branch is 'main'"; then
    pass "gh api fallback reached — default branch is 'main' from mock"
  else
    fail "gh api fallback not reached or wrong value — output: '$output'"
  fi
}

test_exits_zero_with_origin_head() {
  local repo_dir="$WORK_DIR/with-origin-head"
  git init "$repo_dir" > /dev/null 2>&1
  git -C "$repo_dir" commit --allow-empty -m "init" > /dev/null 2>&1
  git -C "$repo_dir" remote add origin https://example.com/fake.git 2>/dev/null || true
  # Manually create the symbolic ref that origin/HEAD would be
  git -C "$repo_dir" symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/main 2>/dev/null || true

  local output exit_code=0
  output=$( (cd "$repo_dir" && PATH="$MOCK_DIR:$PATH" bash "$SCRIPT_UNDER_TEST") 2>/dev/null) || exit_code=$?

  if [[ $exit_code -ne 0 ]]; then
    fail "exits $exit_code when origin/HEAD exists (expected 0)"
  elif echo "$output" | grep -q "default branch is 'main'"; then
    pass "exits 0 and uses local ref when origin/HEAD exists"
  else
    fail "origin/HEAD exists but output missing default branch — output: '$output'"
  fi
}

test_exits_zero_when_both_fallbacks_fail() {
  local repo_dir="$WORK_DIR/no-fallbacks"
  git init "$repo_dir" > /dev/null 2>&1
  git -C "$repo_dir" commit --allow-empty -m "init" > /dev/null 2>&1
  git -C "$repo_dir" remote add origin https://example.com/fake.git 2>/dev/null || true

  # Mock gh that always fails
  local failing_mock_dir="$WORK_DIR/failing-mocks"
  mkdir -p "$failing_mock_dir"
  cat > "$failing_mock_dir/gh" << 'FAILING_MOCK'
#!/usr/bin/env bash
exit 1
FAILING_MOCK
  chmod +x "$failing_mock_dir/gh"

  local output exit_code=0
  output=$( (cd "$repo_dir" && PATH="$failing_mock_dir:$PATH" bash "$SCRIPT_UNDER_TEST") 2>/dev/null) || exit_code=$?

  if [[ $exit_code -ne 0 ]]; then
    fail "exits $exit_code when both fallbacks fail (expected 0)"
  elif echo "$output" | grep -q "'unknown'"; then
    pass "exits 0 with 'unknown' default branch when both fallbacks fail"
  else
    fail "both fallbacks fail but output missing 'unknown' — output: '$output'"
  fi
}

# Run tests
echo "Running tests for session-init.sh..."
echo ""

test_exits_zero_without_origin_head
test_fallback_reached_without_origin_head
test_exits_zero_with_origin_head
test_exits_zero_when_both_fallbacks_fail

echo ""
echo "========================================="
echo -e "Tests passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Tests failed: ${RED}$TESTS_FAILED${NC}"

if [[ $TESTS_FAILED -gt 0 ]]; then
  exit 1
fi
echo -e "${GREEN}All tests passed!${NC}"
