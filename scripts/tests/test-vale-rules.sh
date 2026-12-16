#!/usr/bin/env bash
set -uo pipefail

# Rule accuracy, locked against labeled fixtures.
#
# Labels come from the repo's own authorities: terse-writing's ✅/❌ pairs and
# the github-pull-requests at-budget exemplar. Each blocking rule was measured
# at 100% precision before shipping; these cases pin that so a later regex
# "improvement" cannot silently start denying good prose.

RED='\033[0;31m'; GREEN='\033[0;32m'; NC='\033[0m'
pass() { echo -e "${GREEN}PASS${NC}: $1"; }
fail() { echo -e "${RED}FAIL${NC}: $1"; FAILED=1; }
FAILED=0

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
INI="$REPO_ROOT/vale/.vale.ini"
PR_INI="$REPO_ROOT/vale/pr.vale.ini"
PR_BUDGET_INI="$REPO_ROOT/vale/pr-budget.vale.ini"
RV_INI="$REPO_ROOT/vale/review.vale.ini"

command -v vale >/dev/null 2>&1 || { echo "SKIP: vale not installed"; exit 0; }

WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT

# errors_for <config> <file> -> count of error-severity alerts.
# vale exits 1 when it finds alerts, which under `set -o pipefail` would fail
# the whole pipeline — so capture its output first, then count.
errors_for() {
  local json n
  json=$(vale --config "$1" --output=JSON "$2" 2>/dev/null)
  n=$(printf '%s' "$json" | jq '[.[][]? | select(.Severity=="error")] | length' 2>/dev/null)
  printf '%s' "${n:-0}"
}

# assert_case <name> <config> <expect: deny|allow> <content>
assert_case() {
  local name="$1" cfg="$2" expect="$3" body="$4"
  printf '%s\n' "$body" > "$WORK/case.md"
  local n; n=$(errors_for "$cfg" "$WORK/case.md"); n=${n:-0}
  local actual=allow; [ "$n" -gt 0 ] && actual=deny
  if [ "$actual" = "$expect" ]; then pass "$name ($expect)"; else
    fail "$name: expected $expect, got $actual"
    vale --config "$cfg" --output=line "$WORK/case.md" 2>/dev/null | sed 's/^/      /'
  fi
}

# --- must deny ---------------------------------------------------------------

assert_case "unchanged-note (PR body)" "$PR_INI" deny \
'## Summary

Add retry logic to the upload path. The existing auth check is unchanged.'

assert_case "scope note (PR body)" "$PR_INI" deny \
'## Summary

Batch lookups per page instead of per row.

Follow-up: paginate the admin list too.'

assert_case "invented PR section" "$PR_INI" deny \
'## Summary

Clamp chunk ends to the next entry offset.

## Deviations from the issue spec

- Non-overlap is enforced, not just observed.'

# The criterion and the desired behaviour are the same fact, so the criterion
# owns it. Shape taken from kolibri#15299, where the two sentences matched at
# 1.00 overlap.
assert_case "criterion restates the change (issue body)" "$INI" deny \
'## The Change

A wildcard bind host should not become the advertised host — Chrome maps `0.0.0.0` to a name that does not resolve on other devices.

## Acceptance Criteria

- [ ] A wildcard bind host (`0.0.0.0`, `::`, `[::]`) does not become the advertised host.'

# --- must allow --------------------------------------------------------------

# The github-pull-requests at-budget exemplar. This one is load-bearing: its
# Reviewer guidance bullets contain semicolons, which an earlier BundledBullet
# regex flagged. terse-writing says split bundled bullets; this exemplar shows
# a semicolon attaching a check to its context is one idea, not two.
assert_case "at-budget exemplar" "$PR_INI" allow \
'## Summary

- Sync requests against a stale channel cache returned 404 for channels imported after startup.
- Invalidate the cache on channel import and re-read it per sync request.

## References

Fixes #4102. First seen: `org/deploy#88`.

## Reviewer guidance

- `sync/handlers.py:61` — the cache re-read happens per request; check it cannot race a concurrent import.
- `content/import.py:203` — invalidation fires on partial imports too; confirm that is safe for resumed imports.

## AI usage

Used Claude Code to diagnose the stale cache from server logs and write the fix. Verified with the full test suite and manual QA against a local server.'

# An ISSUE body legitimately carries "## Acceptance criteria" — the
# template-section rule must not reach it.
assert_case "issue body keeps acceptance criteria" "$INI" allow \
'## Problem

Learners on slow connections see the channel list flash empty before content loads.

## Acceptance criteria

- [ ] The list renders a skeleton state until the first page resolves.
- [ ] No layout shift once real rows replace the skeleton.

## AI usage

Used Claude Code to draft this issue.'

# In an ISSUE, "unchanged" states a regression guard the implementer must
# honor — an acceptance criterion, not padding. Measured: this rule denied
# 4/32 human-authored issues, all of them acceptance criteria. The default
# config must not block on it.
assert_case "issue may require unchanged behavior" "$INI" allow \
'## Problem

The password row opens the wrong modal.

## Acceptance criteria

- [ ] The username sign-in page is visually unchanged in both orientations.
- [ ] The existing "Change password" row behavior is unchanged.'

# Observed owns "what happens now" and the criterion owns the check, so a
# criterion that reads as the inverse of an observation is the division of
# labour working. Shape from kolibri#15216, which an earlier form of
# RestatedCriterion flagged.
assert_case "criterion inverts an observation" "$INI" allow \
'## Observed behavior

A device on 0.19.4+ never lists a peer running an older Kolibri in any facility import flow.

## Acceptance criteria

- [ ] A peer running below 0.19.4 has its facilities listed by `networklocation_facilities`.'

# A criterion may name the file a References section cites without that being
# one fact in two places. Shape from kolibri#15108.
assert_case "criterion names a cited file" "$INI" allow \
'## References

- `kolibri/core/sqlite/test/test_utils.py` — characterization tests from #15096.

## Acceptance criteria

- [ ] Tests cover a recoverable database and an unrecoverable one, replacing the characterization tests.'

# Release notes are changelogs — human ones run to 3040 prose words. No
# length budget applies, so the default config must not block them.
assert_case "long release body allowed" "$INI" allow \
"## Added
$(for i in $(seq 1 120); do echo "- Some genuinely shipped change number $i that a reader of the changelog needs listed here in full."; done)"

# --- reviews: their own budget ------------------------------------------------

# Human reviews measured 9-148 prose words; the bot 274-1519, no overlap.
assert_case "terse review allowed" "$RV_INI" allow \
'`sync/handlers.py:61` — **blocking:** this re-reads the cache per request; it can race a concurrent import. Move the read inside the lock.'

assert_case "narrated review denied" "$RV_INI" deny \
"Reviewed the diff across all changed files and traced each call path.
$(for i in $(seq 1 40); do echo "Considering the next hunk in turn, I examined how this interacts with the surrounding module and concluded that the behaviour is most likely acceptable, though it is worth restating the reasoning here at length."; done)"

# A terse body that names a test count. TestCounts is a warning, not an error:
# it fired on 10/12 terse bodies vs 5/12 padded ones, so blocking on it would
# deny the best drafts.
assert_case "test count does not block" "$PR_INI" allow \
'## Summary

`welcome_banner` crashed on an unknown uid; it now returns an empty string.

## AI usage

Claude Code wrote the guard. Verified by `pytest` (3 passed).'

LONG_PROSE="$(for i in $(seq 1 40); do printf 'the quick brown fox jumps over a lazy dog and keeps going '; done)"

assert_case "over-budget PR body" "$PR_BUDGET_INI" deny \
"## Summary

$LONG_PROSE"

assert_case "prose collapsed in <details> skipped by budget (PR body)" "$PR_BUDGET_INI" allow \
"## Summary

One.

<details><summary>Evidence</summary>

$LONG_PROSE

</details>"

assert_case "other PR rules still read <details>" "$PR_INI" deny \
'## Summary

One.

<details><summary>Evidence</summary>

The existing auth check is unchanged.

</details>'

echo ""
if [ "$FAILED" = "0" ]; then
  echo -e "${GREEN}All tests passed!${NC}"
else
  echo -e "${RED}Some tests failed${NC}"; exit 1
fi
