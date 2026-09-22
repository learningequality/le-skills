#!/usr/bin/env bash
# Tests for sdd-workspace, and for task-brief/review-package writing into the
# workspace it resolves.
# Usage: ./test-sdd-workspace.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SDD_SCRIPTS="$SCRIPT_DIR/../../skills/subagent-driven-development/scripts"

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

# Diff headers and --stat lines only: a patch that adds a .gitignore ignoring
# .sdd/ carries ".sdd/" as content, which is not a path the patch changes.
patch_sdd_paths() {
  grep -nE '^(diff --git |--- |\+\+\+ ).*\.sdd/|^[[:blank:]]+\.sdd/[^|]*\|' "$1" || true
}

run_exclude_pathspecs() {
  (
    eval "$(sed -n '/^exclude_pathspecs() {$/,/^}$/p' "$SDD_SCRIPTS/review-package")"
    cd "$1" && exclude_pathspecs
  )
}

WORK_DIR=$(mktemp -d)
trap 'rm -rf "$WORK_DIR"' EXIT

GIT_ID=(-c user.email=t@example.com -c user.name=t -c commit.gpgsign=false)

git init -q -b main "$WORK_DIR/repo"
# git rev-parse --show-toplevel resolves symlinks; compare against the same
# physical path the scripts print.
REPO="$(cd "$WORK_DIR/repo" && git rev-parse --show-toplevel)"

mkdir -p "$REPO/docs/x" "$REPO/docs/y" "$REPO/src"
printf '# Plan A\n\n## Task 1: First thing\n\nDo the first thing.\n' > "$REPO/plan-a.md"
printf '# Plan X\n\n## Task 1: X work\n\nX only.\n' > "$REPO/docs/x/plan.md"
printf '# Plan Y\n\n## Task 1: Y work\n\nY only.\n' > "$REPO/docs/y/plan.md"
printf 'original\n' > "$REPO/src/tracked.txt"
(cd "$REPO" && git add -A && git "${GIT_ID[@]}" commit -qm init)

test_no_args_exits_2() {
  local rc=0
  (cd "$REPO" && bash "$SDD_SCRIPTS/sdd-workspace") > /dev/null 2>&1 || rc=$?

  if [[ $rc -eq 2 ]]; then
    pass "sdd-workspace with no arguments exits 2"
  else
    fail "sdd-workspace with no arguments exits $rc (expected 2)"
  fi
}

test_missing_plan_exits_2() {
  local rc=0
  (cd "$REPO" && bash "$SDD_SCRIPTS/sdd-workspace" no-such-plan.md) > /dev/null 2>&1 || rc=$?

  if [[ $rc -eq 2 ]]; then
    pass "sdd-workspace with a missing plan file exits 2"
  else
    fail "sdd-workspace with a missing plan file exits $rc (expected 2)"
  fi
}

test_prints_per_plan_dir() {
  local dir
  dir=$(cd "$REPO" && bash "$SDD_SCRIPTS/sdd-workspace" plan-a.md)

  if [[ "$dir" == "$REPO/.sdd/plan-a" && -d "$dir" ]]; then
    pass "sdd-workspace prints and creates <repo-root>/.sdd/<slug>"
  else
    fail "sdd-workspace printed '$dir' (expected '$REPO/.sdd/plan-a', created)"
  fi
}

test_same_plan_same_dir() {
  local first second
  first=$(cd "$REPO" && bash "$SDD_SCRIPTS/sdd-workspace" plan-a.md)
  second=$(cd "$REPO" && bash "$SDD_SCRIPTS/sdd-workspace" plan-a.md)

  if [[ "$first" == "$second" ]]; then
    pass "the same plan resolves to the same workspace twice"
  else
    fail "the same plan resolved to '$first' then '$second'"
  fi
}

test_same_basename_distinct_dirs() {
  local dir_x dir_y
  dir_x=$(cd "$REPO" && bash "$SDD_SCRIPTS/sdd-workspace" docs/x/plan.md)
  dir_y=$(cd "$REPO" && bash "$SDD_SCRIPTS/sdd-workspace" docs/y/plan.md)

  if [[ "$dir_x" != "$dir_y" && -d "$dir_x" && -d "$dir_y" ]]; then
    pass "same-basename plans in different directories get distinct workspaces"
  else
    fail "docs/x/plan.md -> '$dir_x' and docs/y/plan.md -> '$dir_y' (expected distinct dirs)"
  fi
}

test_workspace_invisible_to_git() {
  local dir status
  dir=$(cd "$REPO" && bash "$SDD_SCRIPTS/sdd-workspace" plan-a.md)
  printf 'scratch\n' > "$dir/scratch.md"
  status=$(cd "$REPO" && git status --porcelain)

  if [[ -z "$status" ]]; then
    pass "git status is clean after workspace resolution"
  else
    fail "git status is not clean after workspace resolution — '$status'"
  fi
}

test_task_brief_writes_into_workspace() {
  local out path rc=0
  out=$(cd "$REPO" && bash "$SDD_SCRIPTS/task-brief" plan-a.md 1 2>&1) || rc=$?
  path=$(printf '%s\n' "$out" | sed -n 's/^wrote \(.*\): [0-9][0-9]* lines$/\1/p')

  if [[ $rc -eq 0 && "$path" == "$REPO/.sdd/plan-a/task-1-brief.md" ]] \
    && grep -q "Do the first thing." "$path"; then
    pass "task-brief writes the brief into the plan's workspace"
  else
    fail "task-brief exited $rc and wrote '$path' (expected '$REPO/.sdd/plan-a/task-1-brief.md' with the task text)"
  fi
}

test_review_package_writes_task_patch() {
  local out path rc=0
  printf 'changed by task one\n' > "$REPO/src/tracked.txt"
  out=$(cd "$REPO" && bash "$SDD_SCRIPTS/review-package" plan-a.md 1 2>&1) || rc=$?
  path=$(printf '%s\n' "$out" | sed -n 's/^wrote \(.*\): [0-9][0-9]* bytes$/\1/p')

  if [[ $rc -eq 0 && "$path" == "$REPO/.sdd/plan-a/task-1.patch" ]] \
    && grep -q "src/tracked.txt" "$path"; then
    pass "review-package writes task-N.patch into the plan's workspace"
  else
    fail "review-package exited $rc and wrote '$path' (expected '$REPO/.sdd/plan-a/task-1.patch' listing src/tracked.txt) — output: '$out'"
  fi
}

test_task_patch_excludes_workspace() {
  local path="$REPO/.sdd/plan-a/task-1.patch"

  local found
  if [[ ! -f "$path" ]]; then
    fail "no task patch at '$path' to check for .sdd paths"
    return
  fi
  found=$(patch_sdd_paths "$path")

  if [[ -z "$found" ]]; then
    pass "the task patch lists no .sdd path"
  else
    fail "the task patch lists a .sdd path — $(printf '%s' "$found" | head -3)"
  fi
}

test_done_writes_base_tree() {
  local rc=0
  (cd "$REPO" && bash "$SDD_SCRIPTS/review-package" plan-a.md --done 1) > /dev/null 2>&1 || rc=$?
  local base_tree="$REPO/.sdd/plan-a/base-tree"

  if [[ $rc -eq 0 && -s "$base_tree" ]] \
    && (cd "$REPO" && git rev-parse --verify --quiet "$(cat "$base_tree")^{tree}" > /dev/null); then
    pass "review-package --done stores base-tree in the plan's workspace"
  else
    fail "review-package --done exited $rc and left base-tree '$(cat "$base_tree" 2>/dev/null)'"
  fi
}

test_runs_from_subdirectory() {
  local out rc=0 path
  printf 'changed again\n' > "$REPO/src/tracked.txt"
  out=$(cd "$REPO/src" && bash "$SDD_SCRIPTS/review-package" "$REPO/plan-a.md" 2 2>&1) || rc=$?
  path=$(printf '%s\n' "$out" | sed -n 's/^wrote \(.*\): [0-9][0-9]* bytes$/\1/p')

  if [[ $rc -eq 0 && "$path" == "$REPO/.sdd/plan-a/task-2.patch" ]]; then
    pass "review-package works from a subdirectory of the repo"
  else
    fail "review-package from a subdirectory exited $rc — output: '$out'"
  fi
}

test_exclusion_kept_when_sdd_not_gitignored() {
  local specs
  mkdir -p "$REPO/.plans"
  specs=$(run_exclude_pathspecs "$REPO")

  if printf '%s\n' "$specs" | grep -qxF ':(exclude,top).plans' \
    && printf '%s\n' "$specs" | grep -qxF ':(exclude,top).sdd'; then
    pass "exclude_pathspecs excludes .sdd when no .gitignore covers it"
  else
    fail "exclude_pathspecs did not exclude .sdd — specs: '$specs'"
  fi
}

test_exclusion_dropped_when_sdd_gitignored() {
  local specs
  specs=$(run_exclude_pathspecs "$REPO")

  if printf '%s\n' "$specs" | grep -qxF ':(exclude,top).plans' \
    && ! printf '%s\n' "$specs" | grep -qxF ':(exclude,top).sdd'; then
    pass "exclude_pathspecs drops .sdd once the repo's .gitignore covers it"
  else
    fail "exclude_pathspecs kept a gitignored .sdd — specs: '$specs'"
  fi
}

test_works_when_repo_gitignores_the_workspace_root() {
  local out rc=0 path
  printf '.sdd/\n' > "$REPO/.gitignore"
  out=$(cd "$REPO" && bash "$SDD_SCRIPTS/review-package" plan-a.md 3 2>&1) || rc=$?
  path=$(printf '%s\n' "$out" | sed -n 's/^wrote \(.*\): [0-9][0-9]* bytes$/\1/p')

  if [[ $rc -eq 0 && "$path" == "$REPO/.sdd/plan-a/task-3.patch" ]] \
    && [[ -z "$(patch_sdd_paths "$path")" ]]; then
    pass "review-package works when the repo's own .gitignore ignores .sdd"
  else
    fail "review-package exited $rc with .sdd gitignored — output: '$out', .sdd paths: '$(patch_sdd_paths "$path" 2>/dev/null)'"
  fi
}

FIX_REPO=""
FIX_WS=""

setup_fix_repo() {
  git init -q -b main "$WORK_DIR/fixrepo"
  FIX_REPO="$(cd "$WORK_DIR/fixrepo" && git rev-parse --show-toplevel)"
  FIX_WS="$FIX_REPO/.sdd/plan-f"
  mkdir -p "$FIX_REPO/src"
  printf '# Plan F\n\n## Task 1: A\n\nA.\n\n## Task 2: D\n\nD.\n' > "$FIX_REPO/plan-f.md"
  printf 'base\n' > "$FIX_REPO/src/base.txt"
  (cd "$FIX_REPO" && git add -A && git "${GIT_ID[@]}" commit -qm init)
}

fix_repo_run() {
  (cd "$FIX_REPO" && bash "$SDD_SCRIPTS/review-package" plan-f.md "$@" 2>&1)
}

wrote_path() {
  printf '%s\n' "$1" | sed -n 's/^wrote \(.*\): [0-9][0-9]* bytes$/\1/p'
}

is_tree() {
  [[ -s "$1" ]] && (cd "$FIX_REPO" && git rev-parse --verify --quiet "$(cat "$1")^{tree}" > /dev/null)
}

test_task_mode_records_reviewed_tree() {
  local out path rc=0
  printf 'a\n' > "$FIX_REPO/src/a.txt"
  out=$(fix_repo_run 1) || rc=$?
  path=$(wrote_path "$out")

  if [[ $rc -eq 0 && "$path" == "$FIX_WS/task-1.patch" ]] \
    && grep -q 'src/a.txt' "$path" && is_tree "$FIX_WS/task-1-reviewed-tree"; then
    pass "review-package N records task-N-reviewed-tree alongside the patch"
  else
    fail "review-package 1 exited $rc, wrote '$path', reviewed-tree '$(cat "$FIX_WS/task-1-reviewed-tree" 2>/dev/null)' — output: '$out'"
  fi
}

test_fix_patch_covers_only_changes_since_review() {
  local out path rc=0
  printf 'b\n' > "$FIX_REPO/src/b.txt"
  out=$(fix_repo_run --fix 1) || rc=$?
  path=$(wrote_path "$out")

  if [[ $rc -eq 0 && "$path" == "$FIX_WS/task-1-fix-1.patch" ]] \
    && grep -q 'src/b.txt' "$path" && ! grep -q 'src/a.txt' "$path"; then
    pass "--fix N diffs from the reviewed tree, not the task baseline"
  else
    fail "--fix 1 exited $rc and wrote '$path' (expected '$FIX_WS/task-1-fix-1.patch' listing src/b.txt only) — output: '$out'"
  fi
}

test_fix_round_counter_increments() {
  local out path rc=0
  printf 'c\n' > "$FIX_REPO/src/c.txt"
  out=$(fix_repo_run --fix 1) || rc=$?
  path=$(wrote_path "$out")

  if [[ $rc -eq 0 && "$path" == "$FIX_WS/task-1-fix-2.patch" ]] \
    && grep -q 'src/c.txt' "$path" \
    && ! grep -q 'src/b.txt' "$path" && ! grep -q 'src/a.txt' "$path"; then
    pass "a second --fix N writes round 2 and starts from the first round's snapshot"
  else
    fail "second --fix 1 exited $rc and wrote '$path' (expected '$FIX_WS/task-1-fix-2.patch' listing src/c.txt only) — output: '$out'"
  fi
}

test_done_after_fix_advances_base() {
  local out path rc=0
  fix_repo_run --done 1 > /dev/null || rc=$?
  printf 'd\n' > "$FIX_REPO/src/d.txt"
  out=$(fix_repo_run 2) || rc=$?
  path=$(wrote_path "$out")

  if [[ $rc -eq 0 && "$path" == "$FIX_WS/task-2.patch" ]] \
    && grep -q 'src/d.txt' "$path" \
    && ! grep -q 'src/c.txt' "$path" && ! grep -q 'src/a.txt' "$path"; then
    pass "--done still advances the baseline past the fix rounds"
  else
    fail "task 2 after --done 1 exited $rc and wrote '$path' (expected '$FIX_WS/task-2.patch' listing src/d.txt only) — output: '$out'"
  fi
}

test_fix_counter_is_per_target() {
  local out path rc=0
  printf 'f\n' > "$FIX_REPO/src/f.txt"
  out=$(fix_repo_run --fix 2) || rc=$?
  path=$(wrote_path "$out")

  if [[ $rc -eq 0 && "$path" == "$FIX_WS/task-2-fix-1.patch" ]] \
    && grep -q 'src/f.txt' "$path" && ! grep -q 'src/d.txt' "$path"; then
    pass "the fix round counter restarts for each target"
  else
    fail "--fix 2 exited $rc and wrote '$path' (expected '$FIX_WS/task-2-fix-1.patch' listing src/f.txt only) — output: '$out'"
  fi
}

test_fix_leaves_the_baseline_alone() {
  local before after rc=0
  before=$(cat "$FIX_WS/base-tree")
  printf 'g\n' > "$FIX_REPO/src/g.txt"
  fix_repo_run --fix 2 > /dev/null || rc=$?
  after=$(cat "$FIX_WS/base-tree" 2>/dev/null || true)

  if [[ $rc -eq 0 && -n "$before" && "$after" == "$before" ]]; then
    pass "--fix N leaves base-tree where --done left it"
  else
    fail "--fix 2 exited $rc and moved base-tree from '$before' to '$after'"
  fi
}

test_final_fix_covers_only_changes_since_final_review() {
  local out path rc=0
  out=$(fix_repo_run --final) || rc=$?
  path=$(wrote_path "$out")

  if [[ $rc -ne 0 || "$path" != "$FIX_WS/final-review.patch" ]] \
    || ! is_tree "$FIX_WS/final-reviewed-tree"; then
    fail "--final exited $rc, wrote '$path', reviewed-tree '$(cat "$FIX_WS/final-reviewed-tree" 2>/dev/null)' — output: '$out'"
    return
  fi

  printf 'e\n' > "$FIX_REPO/src/e.txt"
  rc=0
  out=$(fix_repo_run --fix final) || rc=$?
  path=$(wrote_path "$out")

  if [[ $rc -eq 0 && "$path" == "$FIX_WS/final-fix-1.patch" ]] \
    && grep -q 'src/e.txt' "$path" \
    && ! grep -q 'src/f.txt' "$path" && ! grep -q 'src/a.txt' "$path"; then
    pass "--fix final diffs from the recorded final review snapshot"
  else
    fail "--fix final exited $rc and wrote '$path' (expected '$FIX_WS/final-fix-1.patch' listing src/e.txt only) — output: '$out'"
  fi
}

test_fix_without_reviewed_tree_exits_3() {
  local out rc=0
  out=$(fix_repo_run --fix 3) || rc=$?

  if [[ $rc -eq 3 ]] && printf '%s\n' "$out" | grep -q 'task-3-reviewed-tree'; then
    pass "--fix with no recorded review exits 3 naming the missing file"
  else
    fail "--fix 3 exited $rc — output: '$out'"
  fi
}

fresh_repo() {
  local repo="$WORK_DIR/$1"
  git init -q -b main "$repo"
  (cd "$repo" && git rev-parse --show-toplevel)
}

test_existing_sdd_gitignore_is_left_alone() {
  local repo content
  repo=$(fresh_repo ignorerepo)
  printf '# Plan G\n\n## Task 1: G\n\nG.\n' > "$repo/plan-g.md"
  mkdir -p "$repo/.sdd"
  printf '*\n# keep\n' > "$repo/.sdd/.gitignore"

  (cd "$repo" && bash "$SDD_SCRIPTS/sdd-workspace" plan-g.md) > /dev/null
  content=$(cat "$repo/.sdd/.gitignore")

  if [[ "$content" == "$(printf '*\n# keep')" ]]; then
    pass "sdd-workspace leaves an existing .sdd/.gitignore untouched"
  else
    fail "sdd-workspace rewrote .sdd/.gitignore — now '$content'"
  fi
}

test_missing_sdd_gitignore_is_created() {
  local repo content
  repo=$(fresh_repo ignorerepo2)
  printf '# Plan H\n\n## Task 1: H\n\nH.\n' > "$repo/plan-h.md"

  (cd "$repo" && bash "$SDD_SCRIPTS/sdd-workspace" plan-h.md) > /dev/null
  content=$(cat "$repo/.sdd/.gitignore" 2>/dev/null || true)

  if [[ "$content" == "*" ]]; then
    pass "sdd-workspace writes .sdd/.gitignore when it is absent"
  else
    fail "sdd-workspace left .sdd/.gitignore as '$content' (expected '*')"
  fi
}

test_third_level_collision_gets_a_counter() {
  local repo one two three
  repo=$(fresh_repo colliderepo)
  local gp
  for gp in gp1 gp2 gp3; do
    mkdir -p "$repo/$gp/deep"
    printf '# Plan %s\n\n## Task 1: C\n\nC.\n' "$gp" > "$repo/$gp/deep/plan.md"
  done

  one=$(cd "$repo" && bash "$SDD_SCRIPTS/sdd-workspace" gp1/deep/plan.md)
  two=$(cd "$repo" && bash "$SDD_SCRIPTS/sdd-workspace" gp2/deep/plan.md)
  three=$(cd "$repo" && bash "$SDD_SCRIPTS/sdd-workspace" gp3/deep/plan.md)

  if [[ "$one" == "$repo/.sdd/plan" && "$two" == "$repo/.sdd/plan-deep" \
    && "$three" == "$repo/.sdd/plan-deep-2" ]] \
    && [[ "$(cat "$three/plan-path")" == "gp3/deep/plan.md" ]]; then
    pass "a third plan sharing basename and parent name falls through to <slug>-<parent>-2"
  else
    fail "collision workspaces resolved to '$one', '$two', '$three'"
  fi
}

echo "Running tests for sdd-workspace..."
echo ""

test_no_args_exits_2
test_missing_plan_exits_2
test_prints_per_plan_dir
test_same_plan_same_dir
test_same_basename_distinct_dirs
test_workspace_invisible_to_git
test_task_brief_writes_into_workspace
test_review_package_writes_task_patch
test_task_patch_excludes_workspace
test_done_writes_base_tree
test_runs_from_subdirectory
test_exclusion_kept_when_sdd_not_gitignored
test_works_when_repo_gitignores_the_workspace_root
test_exclusion_dropped_when_sdd_gitignored
test_existing_sdd_gitignore_is_left_alone
test_missing_sdd_gitignore_is_created
test_third_level_collision_gets_a_counter

setup_fix_repo
test_task_mode_records_reviewed_tree
test_fix_patch_covers_only_changes_since_review
test_fix_round_counter_increments
test_done_after_fix_advances_base
test_fix_counter_is_per_target
test_fix_leaves_the_baseline_alone
test_final_fix_covers_only_changes_since_final_review
test_fix_without_reviewed_tree_exits_3

echo ""
echo "========================================="
echo -e "Tests passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Tests failed: ${RED}$TESTS_FAILED${NC}"

if [[ $TESTS_FAILED -gt 0 ]]; then
  exit 1
fi
echo -e "${GREEN}All tests passed!${NC}"
