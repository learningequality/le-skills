#!/usr/bin/env bash
# Tests for find-polluter.sh
# Usage: ./test-find-polluter.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT_UNDER_TEST="$SCRIPT_DIR/../../skills/systematic-debugging/find-polluter.sh"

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

WORK_DIR=$(mktemp -d)
trap 'rm -rf "$WORK_DIR"' EXIT

mkdir -p "$WORK_DIR/src/a"
touch "$WORK_DIR/src/top.test.ts"
touch "$WORK_DIR/src/a/deep.test.ts"

BIN_DIR="$WORK_DIR/bin"
mkdir -p "$BIN_DIR"
cat > "$BIN_DIR/npm" << 'STUB'
#!/usr/bin/env bash
exit 0
STUB
chmod +x "$BIN_DIR/npm"

test_counts_files_with_glob_pattern() {
  local output
  output=$(cd "$WORK_DIR" && PATH="$BIN_DIR:$PATH" bash "$SCRIPT_UNDER_TEST" 'nonexistent-pollution-marker' 'src/**/*.test.ts' 2>/dev/null) || true

  if echo "$output" | grep -q "^Found 2 test files$"; then
    pass "counts both files for 'src/**/*.test.ts'"
  else
    fail "wrong count for 'src/**/*.test.ts' — output: '$output'"
  fi
}

test_counts_files_with_dot_slash_prefix() {
  local output
  output=$(cd "$WORK_DIR" && PATH="$BIN_DIR:$PATH" bash "$SCRIPT_UNDER_TEST" 'nonexistent-pollution-marker' './src/**/*.test.ts' 2>/dev/null) || true

  if echo "$output" | grep -q "^Found 2 test files$"; then
    pass "counts both files for './src/**/*.test.ts'"
  else
    fail "wrong count for './src/**/*.test.ts' — output: '$output'"
  fi
}

test_counts_zero_for_no_match() {
  local output
  output=$(cd "$WORK_DIR" && PATH="$BIN_DIR:$PATH" bash "$SCRIPT_UNDER_TEST" 'nonexistent-pollution-marker' 'nothing/**/*.test.ts' 2>/dev/null) || true

  if echo "$output" | grep -q "^Found 0 test files$"; then
    pass "counts zero for 'nothing/**/*.test.ts'"
  else
    fail "wrong count for 'nothing/**/*.test.ts' — output: '$output'"
  fi
}

echo "Running tests for find-polluter.sh..."
echo ""

test_counts_files_with_glob_pattern
test_counts_files_with_dot_slash_prefix
test_counts_zero_for_no_match

echo ""
echo "========================================="
echo -e "Tests passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Tests failed: ${RED}$TESTS_FAILED${NC}"

if [[ $TESTS_FAILED -gt 0 ]]; then
  exit 1
fi
echo -e "${GREEN}All tests passed!${NC}"
