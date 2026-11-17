#!/usr/bin/env bash
# Tests for gh-get-issue-template
# Usage: ./test-gh-get-issue-template.sh
#
# Calls the actual script with a mock gh command to avoid network calls.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT_UNDER_TEST="$SCRIPT_DIR/../gh-get-issue-template"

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

MOCK_DIR=$(mktemp -d)
trap 'rm -rf "$MOCK_DIR"' EXIT

cat > "$MOCK_DIR/gh" << 'MOCK_SCRIPT'
#!/usr/bin/env bash
echo "${*//$'\n'/ }" >> "$MOCK_CALL_LOG"
if [[ "$1" == "repo" && "$2" == "view" ]]; then
  echo "learningequality/le-skills"
  exit 0
fi
if [[ "$1" == "api" && "$2" == "graphql" ]]; then
  cat << 'JSON'
{"data":{"repository":{"issueTemplates":[{"name":"Report a bug","about":"Report a bug","title":null,"filename":"bug.md","body":"## Steps","type":{"name":"Bug"},"labels":{"nodes":[]},"assignees":{"nodes":[]}}]}}}
JSON
  exit 0
fi
echo "mock: unexpected gh $*" >&2
exit 1
MOCK_SCRIPT
chmod +x "$MOCK_DIR/gh"

run_script() {
  : > "$MOCK_DIR/calls.log"
  MOCK_CALL_LOG="$MOCK_DIR/calls.log" PATH="$MOCK_DIR:$PATH" \
    "$SCRIPT_UNDER_TEST" "$@" > "$MOCK_DIR/out.log" 2>&1
}

graphql_call() { grep '^api graphql' "$MOCK_DIR/calls.log"; }

test_repo_argument_targets_that_repo() {
  GH_REPO="" run_script "Report a bug" vercel-labs/agent-browser
  local call
  call=$(graphql_call)
  if [[ "$call" == *"owner=vercel-labs"* && "$call" == *"repo=agent-browser"* ]] \
    && ! grep -q '^repo view' "$MOCK_DIR/calls.log"; then
    pass "a repo argument fetches from that repo"
  else
    fail "a repo argument fetches from that repo -- calls: $(< "$MOCK_DIR/calls.log")"
  fi
}

test_gh_repo_targets_that_repo() {
  GH_REPO=vercel-labs/agent-browser run_script "Report a bug"
  local call
  call=$(graphql_call)
  if [[ "$call" == *"owner=vercel-labs"* && "$call" == *"repo=agent-browser"* ]]; then
    pass "GH_REPO fetches from that repo"
  else
    fail "GH_REPO fetches from that repo -- calls: $(< "$MOCK_DIR/calls.log")"
  fi
}

test_no_target_uses_current_repo() {
  GH_REPO="" run_script "Report a bug"
  local call
  call=$(graphql_call)
  if [[ "$call" == *"owner=learningequality"* && "$call" == *"repo=le-skills"* ]] \
    && grep -q '^type: Bug$' "$MOCK_DIR/out.log"; then
    pass "with no argument or GH_REPO, the current repo is used"
  else
    fail "with no argument or GH_REPO, the current repo is used -- calls: $(< "$MOCK_DIR/calls.log")"
  fi
}

echo "Running tests for gh-get-issue-template..."
echo ""

test_repo_argument_targets_that_repo
test_gh_repo_targets_that_repo
test_no_target_uses_current_repo

echo ""
echo "========================================="
echo -e "Tests passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Tests failed: ${RED}$TESTS_FAILED${NC}"

if [[ $TESTS_FAILED -gt 0 ]]; then
  exit 1
fi
echo -e "${GREEN}All tests passed!${NC}"
