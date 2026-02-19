#!/usr/bin/env bash
# Tests for skills/responding-to-pr-reviews/SKILL.md structural requirements
# Usage: ./test-skill-responding-to-pr-reviews.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_FILE="$SCRIPT_DIR/../../skills/responding-to-pr-reviews/SKILL.md"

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

# --- Phase 1: Acknowledgment Pattern ---

# Test: SKILL.md contains an "Acknowledge the Review" section
if grep -q '### Acknowledge the Review' "$SKILL_FILE"; then
  pass "Contains 'Acknowledge the Review' section"
else
  fail "Missing 'Acknowledge the Review' section"
fi

# Test: Acknowledgment uses gh pr comment
if grep -q 'gh pr comment' "$SKILL_FILE"; then
  pass "Contains 'gh pr comment' instruction"
else
  fail "Missing 'gh pr comment' instruction"
fi

# Test: Acknowledgment appears before any code-change steps (before Phase 2)
# The acknowledgment must be in Phase 1, before Phase 2: Classify and Plan
ack_line=$(grep -n '### Acknowledge the Review' "$SKILL_FILE" | head -1 | cut -d: -f1)
phase2_line=$(grep -n '## Phase 2: Classify and Plan' "$SKILL_FILE" | head -1 | cut -d: -f1)

if [ -n "$ack_line" ] && [ -n "$phase2_line" ] && [ "$ack_line" -lt "$phase2_line" ]; then
  pass "Acknowledgment appears before Phase 2 (Classify and Plan)"
else
  fail "Acknowledgment must appear before Phase 2 (line ${ack_line:-missing} vs ${phase2_line:-missing})"
fi

# Test: Acknowledgment appears within Phase 1 (after Phase 1 heading, before Phase 2)
phase1_line=$(grep -n '## Phase 1: Gather Context' "$SKILL_FILE" | head -1 | cut -d: -f1)

if [ -n "$ack_line" ] && [ -n "$phase1_line" ] && [ "$ack_line" -gt "$phase1_line" ]; then
  pass "Acknowledgment is inside Phase 1 (after Phase 1 heading)"
else
  fail "Acknowledgment must be inside Phase 1 (line ${ack_line:-missing} vs Phase 1 at ${phase1_line:-missing})"
fi

# Test: Acknowledgment appears before the first gh pr view command (existing Phase 1 bash)
first_pr_view=$(grep -n 'gh pr view' "$SKILL_FILE" | head -1 | cut -d: -f1)

if [ -n "$ack_line" ] && [ -n "$first_pr_view" ] && [ "$ack_line" -lt "$first_pr_view" ]; then
  pass "Acknowledgment appears before first 'gh pr view' command"
else
  fail "Acknowledgment must appear before first 'gh pr view' (line ${ack_line:-missing} vs ${first_pr_view:-missing})"
fi

# --- Phase 2a: File-Level Scope Guard ---

# Test: SKILL.md contains a "File-Level Scope Guard" section
if grep -q '### File-Level Scope Guard' "$SKILL_FILE"; then
  pass "Contains 'File-Level Scope Guard' section"
else
  fail "Missing 'File-Level Scope Guard' section"
fi

# Test: File-level scope guard uses gh pr diff --name-only
if grep -q 'gh pr diff.*--name-only' "$SKILL_FILE"; then
  pass "Contains 'gh pr diff --name-only' instruction"
else
  fail "Missing 'gh pr diff --name-only' instruction"
fi

# Test: File-level scope guard is in Phase 3
scope_guard_line=$(grep -n '### File-Level Scope Guard' "$SKILL_FILE" | head -1 | cut -d: -f1)
phase3_line=$(grep -n '## Phase 3: Implement Changes' "$SKILL_FILE" | head -1 | cut -d: -f1)
phase4_line=$(grep -n '## Phase 4: Commit Strategy' "$SKILL_FILE" | head -1 | cut -d: -f1)

if [ -n "$scope_guard_line" ] && [ -n "$phase3_line" ] && [ -n "$phase4_line" ] \
   && [ "$scope_guard_line" -gt "$phase3_line" ] && [ "$scope_guard_line" -lt "$phase4_line" ]; then
  pass "File-Level Scope Guard is inside Phase 3"
else
  fail "File-Level Scope Guard must be inside Phase 3 (line ${scope_guard_line:-missing}, Phase 3 at ${phase3_line:-missing}, Phase 4 at ${phase4_line:-missing})"
fi

# Test: Exception for reviewer-requested out-of-scope changes is documented
if grep -q 'reviewer explicitly requests' "$SKILL_FILE" || grep -q 'reviewer explicitly request' "$SKILL_FILE"; then
  pass "Documents exception for reviewer-requested out-of-scope changes"
else
  fail "Missing exception for reviewer-requested out-of-scope changes"
fi

# --- Phase 2b: Diff Audit ---

# Test: SKILL.md contains a "Diff Audit" section
if grep -q 'Diff Audit' "$SKILL_FILE"; then
  pass "Contains 'Diff Audit' section"
else
  fail "Missing 'Diff Audit' section"
fi

# Test: Diff audit is in Phase 5
audit_line=$(grep -n 'Diff Audit' "$SKILL_FILE" | head -1 | cut -d: -f1)
phase5_line=$(grep -n '## Phase 5: Final Verification' "$SKILL_FILE" | head -1 | cut -d: -f1)
phase6_line=$(grep -n '## Phase 6: Reply to Review Comments' "$SKILL_FILE" | head -1 | cut -d: -f1)

if [ -n "$audit_line" ] && [ -n "$phase5_line" ] && [ -n "$phase6_line" ] \
   && [ "$audit_line" -gt "$phase5_line" ] && [ "$audit_line" -lt "$phase6_line" ]; then
  pass "Diff Audit is inside Phase 5"
else
  fail "Diff Audit must be inside Phase 5 (line ${audit_line:-missing}, Phase 5 at ${phase5_line:-missing}, Phase 6 at ${phase6_line:-missing})"
fi

# Test: Diff audit uses comm to compare file sets
if grep -q 'comm' "$SKILL_FILE"; then
  pass "Diff audit uses 'comm' for file set comparison"
else
  fail "Missing 'comm' command in diff audit"
fi

# --- Phase 3: Replace Phantom Verification Sub-Skill ---

# Test: No phantom superpowers:verification-before-completion reference
if grep -q 'superpowers:verification-before-completion' "$SKILL_FILE"; then
  fail "Still contains phantom 'superpowers:verification-before-completion' reference"
else
  pass "No phantom 'superpowers:verification-before-completion' reference"
fi

# Test: No phantom superpowers:test-driven-development reference
if grep -q 'superpowers:test-driven-development' "$SKILL_FILE"; then
  fail "Still contains phantom 'superpowers:test-driven-development' reference"
else
  pass "No phantom 'superpowers:test-driven-development' reference"
fi

# Test: Phase 5 contains CI discovery step
if grep -q 'Discover and Run CI Checks' "$SKILL_FILE" || grep -q 'CI config' "$SKILL_FILE"; then
  pass "Phase 5 contains CI discovery guidance"
else
  fail "Missing CI discovery guidance in Phase 5"
fi

# Test: Phase 5 contains commit history check
if grep -q 'Commit History Check' "$SKILL_FILE"; then
  pass "Phase 5 contains 'Commit History Check' section"
else
  fail "Missing 'Commit History Check' section in Phase 5"
fi

# Test: Commit history check warns against merge commits and WIP messages
if grep -q 'merge commit' "$SKILL_FILE" && grep -q 'WIP' "$SKILL_FILE"; then
  pass "Commit history check warns about merge commits and WIP messages"
else
  fail "Missing merge commit or WIP warning in commit history check"
fi

# --- Phase 4: Iteration Guardrail ---

# Test: SKILL.md contains an "Iteration Guardrail" section
if grep -q '## Iteration Guardrail' "$SKILL_FILE"; then
  pass "Contains 'Iteration Guardrail' section"
else
  fail "Missing 'Iteration Guardrail' section"
fi

# Test: Iteration guardrail specifies a threshold (3 rounds)
if grep -q '3 or more times' "$SKILL_FILE" && grep -q 'NEEDS_HELP' "$SKILL_FILE"; then
  pass "Iteration guardrail specifies threshold and NEEDS_HELP escalation"
else
  fail "Missing threshold or NEEDS_HELP escalation in iteration guardrail"
fi

# Test: Iteration guardrail appears before Red Flags section
guardrail_line=$(grep -n '## Iteration Guardrail' "$SKILL_FILE" | head -1 | cut -d: -f1)
redflags_line=$(grep -n '## Red Flags' "$SKILL_FILE" | head -1 | cut -d: -f1)

if [ -n "$guardrail_line" ] && [ -n "$redflags_line" ] && [ "$guardrail_line" -lt "$redflags_line" ]; then
  pass "Iteration Guardrail appears before Red Flags"
else
  fail "Iteration Guardrail must appear before Red Flags (line ${guardrail_line:-missing} vs ${redflags_line:-missing})"
fi

# Test: Red Flags section mentions iteration limit
if grep -A 20 '## Red Flags' "$SKILL_FILE" | grep -q 'CHANGES_REQUESTED'; then
  pass "Red Flags references CHANGES_REQUESTED iteration"
else
  fail "Red Flags missing CHANGES_REQUESTED iteration warning"
fi

# Test: Common Mistakes table references iteration limit
if grep -A 20 '## Common Mistakes' "$SKILL_FILE" | grep -q 'NEEDS_HELP'; then
  pass "Common Mistakes references NEEDS_HELP for repeated reviews"
else
  fail "Common Mistakes missing NEEDS_HELP for repeated reviews"
fi

# --- Summary ---
echo ""
echo "Results: $TESTS_PASSED passed, $TESTS_FAILED failed"
if [ "$TESTS_FAILED" -gt 0 ]; then
  exit 1
fi
