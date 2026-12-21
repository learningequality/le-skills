#!/usr/bin/env bash
# Tests for gh-set-project-item
# Usage: ./test-gh-set-project-item.sh
#
# Calls the actual script with a mock gh command to avoid network calls.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT_UNDER_TEST="$SCRIPT_DIR/../gh-set-project-item"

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
if [[ "$1" == "repo" && "$*" == *viewerPermission* ]]; then
  echo "${MOCK_PERMISSION:-WRITE}"
  exit 0
fi
if [[ "$1" == "repo" && "$*" == *nameWithOwner* ]]; then
  echo "testowner/kolibri"
  exit 0
fi
if [[ "$1" == "repo" ]]; then
  echo "testowner"
  exit 0
fi
if [[ "$1 $2" == "project view" ]]; then
  echo "PVT_1"
  exit 0
fi
if [[ "$1 $2" == "project field-list" ]]; then
  cat << 'JSON'
{"fields": [
  {"id": "F_TITLE", "name": "Title", "type": "ProjectV2Field"},
  {"id": "F_STATUS", "name": "Status", "type": "ProjectV2SingleSelectField", "options": [
    {"id": "S_CAND", "name": "Candidate"},
    {"id": "S_READY", "name": "Ready"},
    {"id": "S_OPEN", "name": "Open"}
  ]},
  {"id": "F_TRACK", "name": "Track", "type": "ProjectV2SingleSelectField", "options": [
    {"id": "T_GFI", "name": "GFI"},
    {"id": "T_HW", "name": "HW"}
  ]}
]}
JSON
  exit 0
fi
if [[ "$1 $2" == "api graphql" && "$*" == *projectItems* ]]; then
  echo "${MOCK_ANCHOR-PVTI_4}"
  exit 0
fi
echo "$*" >> "$MOCK_CALLS"
if [[ "$1 $2" == "project item-add" ]]; then
  echo "PVTI_9"
fi
exit 0
MOCK_SCRIPT
chmod +x "$MOCK_DIR/gh"

run_script() {
  : > "$MOCK_CALLS"
  MOCK_CALLS="$MOCK_CALLS" PATH="$MOCK_DIR:$PATH" "$SCRIPT_UNDER_TEST" "$@"
}

calls() {
  cat "$MOCK_CALLS"
}

test_adds_item_then_sets_each_field() {
  if run_script testorg/7 testowner/kolibri#123 Status=Open Track=GFI > /dev/null 2>&1 \
    && [[ "$(sed -n 1p "$MOCK_CALLS")" == *"project item-add 7 --owner testorg --url https://github.com/testowner/kolibri/issues/123"* ]] \
    && [[ "$(calls)" == *"--id PVTI_9 --project-id PVT_1 --field-id F_STATUS --single-select-option-id S_OPEN"* ]] \
    && [[ "$(calls)" == *"--id PVTI_9 --project-id PVT_1 --field-id F_TRACK --single-select-option-id T_GFI"* ]]; then
    pass "adds the issue to the named project, then sets Status and Track"
  else
    fail "add then set -> calls were: $(calls)"
  fi
}

test_no_fields_only_adds() {
  if run_script testorg/7 testowner/kolibri#123 > /dev/null 2>&1 \
    && [[ "$(calls)" == *"item-add"* && "$(calls)" != *"item-edit"* ]]; then
    pass "no field arguments only adds the item"
  else
    fail "add only -> calls were: $(calls)"
  fi
}

test_current_repo_resolves_url() {
  if run_script testorg/7 123 Status=Candidate > /dev/null 2>&1 \
    && [[ "$(calls)" == *"--url https://github.com/testowner/kolibri/issues/123"* ]]; then
    pass "bare number resolves to the current repo's issue URL"
  else
    fail "bare number -> calls were: $(calls)"
  fi
}

test_names_are_case_insensitive() {
  if run_script testorg/7 123 track=hw > /dev/null 2>&1 \
    && [[ "$(calls)" == *"--field-id F_TRACK --single-select-option-id T_HW"* ]]; then
    pass "field and option names are case-insensitive"
  else
    fail "case-insensitive names -> calls were: $(calls)"
  fi
}

test_unknown_option_writes_nothing() {
  local err
  if err=$(run_script testorg/7 123 Status=Open Track=Core 2>&1 > /dev/null); then
    fail "unknown option should exit non-zero"
  elif [[ -n "$(calls)" ]]; then
    fail "unknown option should write nothing -> calls were: $(calls)"
  elif [[ "$err" == *GFI* && "$err" == *HW* ]]; then
    pass "unknown option exits non-zero, lists the options, writes nothing"
  else
    fail "unknown option -> stderr was: $err"
  fi
}

test_unknown_field_lists_single_selects() {
  local err
  if err=$(run_script testorg/7 123 Reason=Mechanical 2>&1 > /dev/null); then
    fail "unknown field should exit non-zero"
  elif [[ "$err" == *Status* && "$err" == *Track* && "$err" != *Title* ]]; then
    pass "unknown field exits non-zero and lists the single-select fields"
  else
    fail "unknown field -> stderr was: $err"
  fi
}

test_malformed_project_prints_usage() {
  local err
  if err=$(run_script 7 123 Status=Open 2>&1); then
    fail "a project without its owner should exit non-zero"
  elif [[ "$err" == *Usage* && -z "$(calls)" ]]; then
    pass "a project without its owner prints usage"
  else
    fail "malformed project -> output was: $err"
  fi
}

test_malformed_pair_prints_usage() {
  local err
  if err=$(run_script testorg/7 123 Status 2>&1); then
    fail "a pair without = should exit non-zero"
  elif [[ "$err" == *Usage* ]]; then
    pass "a pair without = prints usage"
  else
    fail "malformed pair -> output was: $err"
  fi
}

test_after_moves_item_after_anchor() {
  if run_script testorg/7 testowner/kolibri#123 --after testowner/kolibri#100 Status=Ready > /dev/null 2>&1 \
    && [[ "$(sed -n 1p "$MOCK_CALLS")" == *"item-add"* ]] \
    && [[ "$(tail -n 1 "$MOCK_CALLS")" == *updateProjectV2ItemPosition*"project=PVT_1"*"item=PVTI_9"*"after=PVTI_4"* ]]; then
    pass "--after moves the item after the anchor issue's item"
  else
    fail "--after -> calls were: $(calls)"
  fi
}

test_first_moves_item_to_top() {
  if run_script testorg/7 testowner/kolibri#123 --first > /dev/null 2>&1 \
    && [[ "$(calls)" == *updateProjectV2ItemPosition*"item=PVTI_9"* ]] \
    && [[ "$(calls)" != *"after="* ]]; then
    pass "--first moves the item to the top"
  else
    fail "--first -> calls were: $(calls)"
  fi
}

test_anchor_outside_project_writes_nothing() {
  local err
  if err=$(MOCK_ANCHOR="" run_script testorg/7 testowner/kolibri#123 --after testowner/kolibri#100 2>&1 > /dev/null); then
    fail "an anchor outside the project should exit non-zero"
  elif [[ -n "$(calls)" ]]; then
    fail "an anchor outside the project should write nothing -> calls were: $(calls)"
  elif [[ "$err" == *kolibri#100* ]]; then
    pass "an anchor outside the project exits non-zero and writes nothing"
  else
    fail "anchor outside project -> stderr was: $err"
  fi
}

test_read_only_viewer_is_skipped() {
  local err status=0
  err=$(MOCK_PERMISSION=READ run_script testorg/7 testowner/kolibri#123 Status=Open 2>&1 > /dev/null) || status=$?
  if [[ $status -ne 3 ]]; then
    fail "read-only viewer should exit 3, got $status"
  elif [[ -n "$(calls)" ]]; then
    fail "read-only viewer should write nothing"
  elif [[ "$err" == Skipped:* ]]; then
    pass "read-only viewer is skipped without a write"
  else
    fail "read-only viewer -> stderr was: $err"
  fi
}

echo "Running tests for gh-set-project-item..."
echo ""

test_adds_item_then_sets_each_field
test_no_fields_only_adds
test_current_repo_resolves_url
test_names_are_case_insensitive
test_unknown_option_writes_nothing
test_unknown_field_lists_single_selects
test_malformed_project_prints_usage
test_malformed_pair_prints_usage
test_after_moves_item_after_anchor
test_first_moves_item_to_top
test_anchor_outside_project_writes_nothing
test_read_only_viewer_is_skipped

echo ""
echo "========================================="
echo -e "Tests passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Tests failed: ${RED}$TESTS_FAILED${NC}"

if [[ $TESTS_FAILED -gt 0 ]]; then
  exit 1
fi
echo -e "${GREEN}All tests passed!${NC}"
