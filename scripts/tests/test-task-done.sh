#!/usr/bin/env bash
# Tests for executing-plans' task-done: the test run, the log, the patch
# capture via review-package --done, and the ledger line.
# Usage: ./test-task-done.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TASK_DONE="$SCRIPT_DIR/../../skills/executing-plans/scripts/task-done"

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

GIT_ID=(-c user.email=t@example.com -c user.name=t -c commit.gpgsign=false)

git init -q -b main "$WORK_DIR/repo"
# git rev-parse --show-toplevel resolves symlinks; compare against the same
# physical path the scripts print.
REPO="$(cd "$WORK_DIR/repo" && git rev-parse --show-toplevel)"
WS="$REPO/.sdd/plan"
LEDGER="$WS/progress.md"

mkdir -p "$REPO/src"
printf '# Plan\n\n## Task 1: First thing\n\nDo it.\n\n## Task 2: Second thing\n\nDo it too.\n' > "$REPO/plan.md"
printf 'original\n' > "$REPO/src/tracked.txt"
(cd "$REPO" && git add -A && git "${GIT_ID[@]}" commit -qm init)

run_task_done() {
  (cd "$REPO" && bash "$TASK_DONE" "$@" 2>&1)
}

test_missing_separator_exits_2() {
  local rc=0
  run_task_done plan.md 3 > /dev/null 2>&1 || rc=$?

  if [[ $rc -eq 2 ]]; then
    pass "task-done without -- exits 2"
  else
    fail "task-done without -- exits $rc (expected 2)"
  fi
}

test_no_args_exits_2() {
  local rc=0
  run_task_done > /dev/null 2>&1 || rc=$?

  if [[ $rc -eq 2 ]]; then
    pass "task-done with no arguments exits 2"
  else
    fail "task-done with no arguments exits $rc (expected 2)"
  fi
}

test_passing_command_records_completion() {
  local out rc=0
  printf 'changed by task one\n' > "$REPO/src/tracked.txt"
  out=$(run_task_done plan.md 1 -- true) || rc=$?

  local first_line ledger_line
  first_line=$(head -n 1 "$LEDGER" 2>/dev/null || true)
  ledger_line=$(grep -c '^Task 1: complete (patch task-1\.patch, tests: true → (no output))$' "$LEDGER" 2>/dev/null || true)

  if [[ $rc -eq 0 && "$first_line" == "# SDD ledger — plan: plan.md" && "$ledger_line" == "1" ]]; then
    pass "a passing command appends the completion line, rendering a silent command's result as (no output)"
  else
    fail "task-done exited $rc, ledger first line '$first_line', matching lines $ledger_line — output: '$out'"
  fi
}

test_passing_command_captures_patch_and_base_tree() {
  local patch="$WS/task-1.patch"
  local base_tree="$WS/base-tree"

  if [[ -s "$patch" ]] && grep -q 'src/tracked.txt' "$patch" \
    && [[ -s "$base_tree" ]] \
    && (cd "$REPO" && git rev-parse --verify --quiet "$(cat "$base_tree")^{tree}" > /dev/null); then
    pass "a passing command writes task-N.patch and advances base-tree"
  else
    fail "patch '$patch' ($(stat -c%s "$patch" 2>/dev/null || echo 0) bytes), base-tree '$(cat "$base_tree" 2>/dev/null)'"
  fi
}

test_log_keeps_full_output_and_tail_is_printed() {
  local out rc=0
  printf 'more work\n' > "$REPO/src/second.txt"
  out=$(run_task_done plan.md 2 -- bash -c 'for i in 1 2 3 4 5 6 7; do echo "line$i"; done') || rc=$?

  local log="$WS/task-2-tests.log"
  if [[ $rc -eq 0 ]] \
    && [[ "$(grep -c '' "$log" 2>/dev/null || echo 0)" == "7" ]] \
    && grep -q '^line1$' "$log" \
    && printf '%s\n' "$out" | grep -q '^line3$' \
    && ! printf '%s\n' "$out" | grep -q '^line2$' \
    && grep -q '^Task 2: complete (patch task-2\.patch, tests: .* → line7)$' "$LEDGER"; then
    pass "the full output goes to task-N-tests.log, the last 5 lines are printed, the ledger records the last non-blank line"
  else
    fail "task-done exited $rc, log has $(grep -c '' "$log" 2>/dev/null || echo 0) lines, ledger tail '$(tail -n 1 "$LEDGER" 2>/dev/null)' — output: '$out'"
  fi
}

test_second_task_appends_to_the_existing_ledger() {
  local identity_lines
  identity_lines=$(grep -c '^# SDD ledger' "$LEDGER" 2>/dev/null || true)

  if grep -q '^Task 1: complete' "$LEDGER" && [[ "$identity_lines" == "1" ]]; then
    pass "a second task appends to the ledger, leaving Task 1's line and a single identity line"
  else
    fail "after Task 2 the ledger has $identity_lines identity lines and $(grep -c '^Task 1: complete' "$LEDGER" 2>/dev/null || true) Task 1 lines — ledger: '$(cat "$LEDGER" 2>/dev/null)'"
  fi
}

test_failing_command_records_nothing() {
  local out rc=0 base_before base_after
  base_before=$(cat "$WS/base-tree" 2>/dev/null || true)
  printf 'work that never passed its tests\n' > "$REPO/src/third.txt"
  out=$(run_task_done plan.md 3 -- bash -c 'echo boom; exit 1') || rc=$?
  base_after=$(cat "$WS/base-tree" 2>/dev/null || true)

  if [[ $rc -eq 1 ]] \
    && [[ -s "$WS/base-tree" ]] \
    && ! grep -q '^Task 3: complete' "$LEDGER" \
    && [[ ! -e "$WS/task-3.patch" ]] \
    && [[ "$base_before" == "$base_after" ]]; then
    pass "a failing command exits with its status and records no ledger line, patch, or baseline advance"
  else
    fail "task-done exited $rc (expected 1), ledger tail '$(tail -n 1 "$LEDGER" 2>/dev/null)', patch exists: $([[ -e "$WS/task-3.patch" ]] && echo yes || echo no), base-tree changed: $([[ "$base_before" == "$base_after" ]] && echo no || echo yes) — output: '$out'"
  fi
}

test_failing_command_still_writes_its_log() {
  local log="$WS/task-3-tests.log"

  if [[ -f "$log" ]] && grep -q '^boom$' "$log"; then
    pass "a failing command's output is kept in task-N-tests.log"
  else
    fail "log at '$log' is missing or empty after a failing command — '$(cat "$log" 2>/dev/null)'"
  fi
}

test_failing_command_propagates_its_status() {
  local rc=0
  run_task_done plan.md 4 -- bash -c 'exit 7' > /dev/null 2>&1 || rc=$?

  if [[ $rc -eq 7 ]]; then
    pass "task-done exits with the test command's own status"
  else
    fail "task-done exited $rc for a command exiting 7"
  fi
}

test_rerunning_a_recorded_task_is_refused() {
  local out rc=0 base_before base_after
  base_before=$(cat "$WS/base-tree" 2>/dev/null || true)
  out=$(run_task_done plan.md 1 -- true) || rc=$?
  base_after=$(cat "$WS/base-tree" 2>/dev/null || true)

  local completion_lines
  completion_lines=$(grep -c '^Task 1: complete' "$LEDGER" 2>/dev/null || true)

  if [[ $rc -eq 4 ]] \
    && printf '%s\n' "$out" | grep -q 'Task 1 already recorded' \
    && [[ "$completion_lines" == "1" ]] \
    && [[ "$base_before" == "$base_after" ]]; then
    pass "re-running a recorded task exits 4 and changes nothing"
  else
    fail "task-done exited $rc (expected 4), Task 1 completion lines $completion_lines (expected 1), base-tree changed: $([[ "$base_before" == "$base_after" ]] && echo no || echo yes) — output: '$out'"
  fi
}

# The identity line must come from the workspace's normalised plan-path, not
# from the spelling typed on the command line.
identity_line_for() {
  local spelling=$2 repo="$WORK_DIR/$1"
  git init -q -b main "$repo"
  printf '# Plan\n\n## Task 1: First thing\n\nDo it.\n' > "$repo/plan.md"
  (cd "$repo" && git add -A && git "${GIT_ID[@]}" commit -qm init)
  printf 'work\n' > "$repo/changed.txt"
  (cd "$repo" && bash "$TASK_DONE" "$spelling" 1 -- true > /dev/null 2>&1)
  head -n 1 "$(cd "$repo" && git rev-parse --show-toplevel)/.sdd/plan/progress.md"
}

test_identity_line_is_independent_of_the_plan_spelling() {
  local dotted plain
  dotted=$(identity_line_for id-dotted ./plan.md)
  plain=$(identity_line_for id-plain plan.md)

  if [[ "$dotted" == "$plain" && "$plain" == "# SDD ledger — plan: plan.md" ]]; then
    pass "the ledger identity line uses the workspace's plan-path for either spelling"
  else
    fail "identity lines differ: './plan.md' → '$dotted', 'plan.md' → '$plain'"
  fi
}

echo "Running tests for task-done..."
echo ""

test_missing_separator_exits_2
test_no_args_exits_2
test_passing_command_records_completion
test_passing_command_captures_patch_and_base_tree
test_log_keeps_full_output_and_tail_is_printed
test_second_task_appends_to_the_existing_ledger
test_failing_command_records_nothing
test_failing_command_still_writes_its_log
test_failing_command_propagates_its_status
test_rerunning_a_recorded_task_is_refused
test_identity_line_is_independent_of_the_plan_spelling

echo ""
echo "========================================="
echo -e "Tests passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Tests failed: ${RED}$TESTS_FAILED${NC}"

if [[ $TESTS_FAILED -gt 0 ]]; then
  exit 1
fi
echo -e "${GREEN}All tests passed!${NC}"
