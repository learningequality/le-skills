#!/usr/bin/env bash
# Tests for gh-set-issue-field
# Usage: ./test-gh-set-issue-field.sh
#
# Calls the actual script with a mock gh command to avoid network calls.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT_UNDER_TEST="$SCRIPT_DIR/../gh-set-issue-field"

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
MOCK_CALLS="$MOCK_DIR/calls.txt"
trap 'rm -rf "$MOCK_DIR"' EXIT

cat > "$MOCK_DIR/gh" << 'MOCK_SCRIPT'
#!/usr/bin/env bash
# Handles: gh repo view --json owner --jq ...
# Handles: gh api orgs/<org>/issue-fields
# Handles: gh api -X POST repos/<repo>/issues/<n>/issue-field-values --input -
if [[ "$1" == "repo" && "$*" == *viewerPermission* ]]; then
  echo "${MOCK_PERMISSION:-WRITE}"
  exit 0
fi
if [[ "$1" == "repo" ]]; then
  echo "testowner"
  exit 0
fi
if [[ "$*" == *issue-field-values* ]]; then
  echo "$* $(cat)" >> "$MOCK_CALLS"
  echo '[]'
  exit 0
fi
cat << 'JSON'
[
  {"id": 1, "name": "Urgency", "data_type": "single_select", "options": [
    {"id": 11, "name": "Urgent"},
    {"id": 12, "name": "High"}
  ]},
  {"id": 2, "name": "Start date", "data_type": "date"},
  {"id": 3, "name": "Importance", "data_type": "single_select", "options": [
    {"id": 31, "name": "Critical"},
    {"id": 32, "name": "High"}
  ]}
]
JSON
MOCK_SCRIPT
chmod +x "$MOCK_DIR/gh"

run_script() {
  : > "$MOCK_CALLS"
  MOCK_CALLS="$MOCK_CALLS" PATH="$MOCK_DIR:$PATH" "$SCRIPT_UNDER_TEST" "$@"
}

mutation_call() {
  tr -d ' \n' < "$MOCK_CALLS"
}

test_posts_option_of_named_field() {
  if run_script testowner/kolibri#123 Importance High > /dev/null 2>&1 \
    && [[ "$(mutation_call)" == *"-XPOSTrepos/testowner/kolibri/issues/123/issue-field-values"* ]] \
    && [[ "$(mutation_call)" == *'"field_id":3,"value":"High"'* ]]; then
    pass "POSTs High on Importance, not on Urgency"
  else
    fail "POSTs High on Importance -> call was: $(mutation_call)"
  fi
}

test_current_repo_uses_gh_placeholders() {
  if run_script 123 Importance High > /dev/null 2>&1 \
    && [[ "$(mutation_call)" == *"repos/{owner}/{repo}/issues/123/"* ]]; then
    pass "bare number targets the current repo"
  else
    fail "bare number -> call was: $(mutation_call)"
  fi
}

test_names_are_case_insensitive() {
  if run_script 123 urgency URGENT > /dev/null 2>&1 \
    && [[ "$(mutation_call)" == *'"field_id":1,"value":"Urgent"'* ]]; then
    pass "field and option names are case-insensitive"
  else
    fail "case-insensitive names -> call was: $(mutation_call)"
  fi
}

test_unknown_option_lists_options() {
  local err
  if err=$(run_script 123 Importance Medium 2>&1 > /dev/null); then
    fail "unknown option should exit non-zero"
  elif [[ -n "$(mutation_call)" ]]; then
    fail "unknown option should not call the mutation"
  elif [[ "$err" == *Critical* && "$err" == *High* ]]; then
    pass "unknown option exits non-zero and lists the options"
  else
    fail "unknown option -> stderr was: $err"
  fi
}

test_unknown_field_lists_fields() {
  local err
  if err=$(run_script 123 Priority High 2>&1 > /dev/null); then
    fail "unknown field should exit non-zero"
  elif [[ "$err" == *Importance* && "$err" == *Urgency* && "$err" != *"Start date"* ]]; then
    pass "unknown field exits non-zero and lists the fields"
  else
    fail "unknown field -> stderr was: $err"
  fi
}

test_read_only_viewer_is_skipped() {
  local err status=0
  err=$(MOCK_PERMISSION=READ run_script testowner/kolibri#123 Importance High 2>&1 > /dev/null) || status=$?
  if [[ $status -ne 3 ]]; then
    fail "read-only viewer should exit 3, got $status"
  elif [[ -n "$(mutation_call)" ]]; then
    fail "read-only viewer should not call the mutation"
  elif [[ "$err" == Skipped:* ]]; then
    pass "read-only viewer is skipped without a mutation"
  else
    fail "read-only viewer -> stderr was: $err"
  fi
}

test_wrong_arg_count_prints_usage() {
  local err
  if err=$(run_script 123 Importance 2>&1); then
    fail "two args should exit non-zero"
  elif [[ "$err" == *Usage* ]]; then
    pass "wrong argument count prints usage"
  else
    fail "wrong argument count -> output was: $err"
  fi
}

echo "Running tests for gh-set-issue-field..."
echo ""

test_posts_option_of_named_field
test_current_repo_uses_gh_placeholders
test_names_are_case_insensitive
test_unknown_option_lists_options
test_unknown_field_lists_fields
test_read_only_viewer_is_skipped
test_wrong_arg_count_prints_usage

echo ""
echo "========================================="
echo -e "Tests passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Tests failed: ${RED}$TESTS_FAILED${NC}"

if [[ $TESTS_FAILED -gt 0 ]]; then
  exit 1
fi
echo -e "${GREEN}All tests passed!${NC}"
