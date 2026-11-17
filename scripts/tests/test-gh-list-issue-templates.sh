#!/usr/bin/env bash
# Tests for gh-list-issue-templates
# Usage: ./test-gh-list-issue-templates.sh
#
# Calls the actual script with a mock gh command to avoid network calls.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT_UNDER_TEST="$SCRIPT_DIR/../gh-list-issue-templates"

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
# Mock gh. Any subcommand not stubbed here is a network call the script should
# not be making, so it fails the test loudly instead of reaching GitHub.
echo "${*//$'\n'/ }" >> "$MOCK_CALL_LOG"  # one line per call; gh_calls() counts them
if [[ "$1" == "repo" && "$2" == "view" ]]; then
  if [[ "${MOCK_REPO_STATUS:-0}" != "0" ]]; then
    exit "$MOCK_REPO_STATUS"
  fi
  cat "$MOCK_REPO_JSON"
  exit 0
fi
if [[ "$1" == "api" && "$2" == "graphql" ]]; then
  # A transport failure is the only case where gh prints nothing.
  if [[ -n "${MOCK_GRAPHQL_STATUS:-}" ]]; then
    exit "$MOCK_GRAPHQL_STATUS"
  fi
  fixture="$MOCK_TREE_JSON"
  [[ "$*" == *"repo=.github"* ]] && fixture="$MOCK_ORG_TREE_JSON"
  cat "$fixture"
  # Real gh exits non-zero on a GraphQL `errors` array, having printed the body.
  jq -e '.data.repository == null' "$fixture" > /dev/null && exit 1
  exit 0
fi
echo "mock: unexpected gh $*" >&2
exit 1
MOCK_SCRIPT
chmod +x "$MOCK_DIR/gh"

# The YAML parse is the one part of the script that shells out to python3, so a
# missing interpreter is a failure mode the gh mock cannot reach.
cat > "$MOCK_DIR/python3" << MOCK_PYTHON
#!/usr/bin/env bash
[[ -n "\${MOCK_PYTHON_STATUS:-}" ]] && exit "\$MOCK_PYTHON_STATUS"
exec $(command -v python3) "\$@"
MOCK_PYTHON
chmod +x "$MOCK_DIR/python3"

cat > "$MOCK_DIR/registered.json" << 'JSON'
{"nameWithOwner":"learningequality/le-skills","issueTemplates":[{"name":"Report a bug","about":"Report a bug to help us improve"},{"name":"Other issue","about":"For issues that don't fit any other category"}]}
JSON

cat > "$MOCK_DIR/empty.json" << 'JSON'
{"nameWithOwner":"learningequality/coding-agent","issueTemplates":[]}
JSON

cat > "$MOCK_DIR/no-about.json" << 'JSON'
{"nameWithOwner":"learningequality/le-skills","issueTemplates":[{"name":"Report a bug","about":null}]}
JSON

# Writing an issue from inside the org's own `.github` repo — there is nothing
# above it to inherit from.
cat > "$MOCK_DIR/is-org-dotgithub.json" << 'JSON'
{"nameWithOwner":"learningequality/.github","issueTemplates":[]}
JSON

# gh can exit 0 having printed something that is not the JSON we asked for.
cat > "$MOCK_DIR/not-json.json" << 'JSON'
<html><body>504 Gateway Time-out</body></html>
JSON

# `config.yml` carries a top-level `name:` so the filename rule is what has to
# skip it. `broken.yml` is a blob GitHub returned without text — binary, or over
# the size limit; it comes first so that skipping it must not abort the listing.
# Both are held to by the exact-match assertion in test_form_template_is_listed.
cat > "$MOCK_DIR/tree-forms.json" << 'JSON'
{"data":{"repository":{"dotgithub":{"entries":[{"name":"broken.yml","object":{"text":null}},{"name":"agent_diagnosis.yml","object":{"text":"name: Ask the agent why it did that\ndescription: Something the coding-agent did looks wrong.\nbody:\n  - type: textarea\n"}},{"name":"config.yml","object":{"text":"blank_issues_enabled: false\nname: Not a template\n"}}]},"root":null,"docs":null}}}
JSON

cat > "$MOCK_DIR/tree-org-forms.json" << 'JSON'
{"data":{"repository":{"dotgithub":{"entries":[{"name":"org_form.yml","object":{"text":"name: Org form\ndescription: An org-level form\n"}}]},"root":null,"docs":null}}}
JSON

cat > "$MOCK_DIR/tree-md-only.json" << 'JSON'
{"data":{"repository":{"dotgithub":{"entries":[{"name":"bug_issue.md","object":{"text":"---\nname: Report a bug\nabout: Report a bug\n---\n"}},{"name":"config.yml","object":{"text":"blank_issues_enabled: false\n"}}]},"root":null,"docs":null}}}
JSON

cat > "$MOCK_DIR/tree-none.json" << 'JSON'
{"data":{"repository":{"dotgithub":null,"root":null,"docs":null}}}
JSON

# An owner with no `.github` repo — the common case for a personal account.
cat > "$MOCK_DIR/tree-no-repo.json" << 'JSON'
{"data":{"repository":null},"errors":[{"type":"NOT_FOUND","message":"Could not resolve to a Repository with the name 'learningequality/.github'."}]}
JSON

# $1 = repo fixture, $2 = gh exit status (default 0), the rest are passed to the
# script. Callers override the tree fixtures with TREE/ORG_TREE and a transport
# failure with GRAPHQL_STATUS.
run_script() {
  : > "$MOCK_DIR/calls.log"
  MOCK_REPO_JSON="$1" MOCK_REPO_STATUS="${2:-0}" \
    MOCK_TREE_JSON="$MOCK_DIR/${TREE:-tree-none.json}" \
    MOCK_ORG_TREE_JSON="$MOCK_DIR/${ORG_TREE:-tree-none.json}" \
    MOCK_GRAPHQL_STATUS="${GRAPHQL_STATUS:-}" \
    MOCK_PYTHON_STATUS="${PYTHON_STATUS:-}" \
    MOCK_CALL_LOG="$MOCK_DIR/calls.log" \
    PATH="$MOCK_DIR:$PATH" \
    "$SCRIPT_UNDER_TEST" "${@:3}" 2>"$MOCK_DIR/stderr.log"
}

gh_calls() { wc -l < "$MOCK_DIR/calls.log" | tr -d ' '; }

ASSERT_FAILURES=""

# assert <property> <actual> <equals|contains|excludes> <expected> — records a
# line when the property does not hold. report() turns the whole set into one
# pass/fail, so a broken test names every assertion it violated, not just the
# first.
assert() {
  local ok=0
  case "$3" in
    equals) [[ "$2" == "$4" ]] || ok=1 ;;
    contains) [[ "$2" == *"$4"* ]] || ok=1 ;;
    excludes) [[ "$2" != *"$4"* ]] || ok=1 ;;
    *) echo "test bug: unknown assert operator '$3'" >&2; exit 2 ;;
  esac
  [[ $ok -eq 0 ]] || ASSERT_FAILURES+="
    $1 does not ${3%s} [$4] -- got [$2]"
}

# Every way the call can fail lands on one contract, asserted in one place.
assert_cannot_list() {  # $1 = output, $2 = status
  assert output "$1" contains "Could not list issue templates"
  assert output "$1" excludes "No issue templates found"
  assert status "$2" equals 1
}

report() {
  if [[ -z "$ASSERT_FAILURES" ]]; then
    pass "$1"
  else
    fail "$1$ASSERT_FAILURES"
  fi
  ASSERT_FAILURES=""
}

# The tree fixtures are always set, so the call count is what proves a
# registered list is authoritative — not merely that its output is unchanged.
test_registered_list_passes_through() {
  local out status=0
  out=$(run_script "$MOCK_DIR/registered.json") || status=$?
  assert output "$out" equals "   - **Report a bug** — Report a bug to help us improve
   - **Other issue** — For issues that don't fit any other category"
  assert status "$status" equals 0
  assert gh-calls "$(gh_calls)" equals 1
  report "a registered list is passed through unchanged, without a tree lookup"
}

test_empty_prints_a_message() {
  local out status=0
  out=$(run_script "$MOCK_DIR/empty.json") || status=$?
  assert output "$out" contains "No issue templates found"
  assert status "$status" equals 0
  report "an empty list says so instead of printing nothing"
}

test_failure_is_not_reported_as_empty() {
  local out status=0
  out=$(run_script "$MOCK_DIR/registered.json" 1) || status=$?
  assert_cannot_list "$out" "$status"
  report "a failed call is distinct from an empty list"
}

# Exact match: a null `about` must render as an empty tail, not the word "null".
test_template_without_about_is_listed() {
  local out status=0
  out=$(run_script "$MOCK_DIR/no-about.json") || status=$?
  assert output "$out" equals "   - **Report a bug** — "
  assert status "$status" equals 0
  report "a template with a null about is still listed"
}

test_unparseable_response_is_not_reported_as_empty() {
  local out status=0
  out=$(run_script "$MOCK_DIR/not-json.json") || status=$?
  assert_cannot_list "$out" "$status"
  report "a response jq cannot parse is distinct from an empty list"
}

test_form_template_is_listed() {
  local out status=0 TREE=tree-forms.json
  out=$(run_script "$MOCK_DIR/empty.json") || status=$?
  assert output "$out" equals "   - **Ask the agent why it did that** — Something the coding-agent did looks wrong. (form template: agent_diagnosis.yml)"
  assert status "$status" equals 0
  report "a YAML form template is listed when the registered list is empty"
}

test_org_fallback_when_repo_has_no_directory() {
  local out status=0 TREE=tree-none.json ORG_TREE=tree-org-forms.json
  out=$(run_script "$MOCK_DIR/empty.json") || status=$?
  assert output "$out" contains "Org form"
  assert status "$status" equals 0
  report "a repo with no template directory inherits the org's forms"
}

# Absent org forms could also mean the fallback ran and dropped them, so the
# message naming only the repo is the second piece of evidence.
test_repo_directory_suppresses_org_inheritance() {
  local out status=0 TREE=tree-md-only.json ORG_TREE=tree-org-forms.json
  out=$(run_script "$MOCK_DIR/empty.json") || status=$?
  assert output "$out" excludes "Org form"
  assert output "$out" contains "No issue templates found"
  assert output "$out" excludes "learningequality/.github"
  assert status "$status" equals 0
  report "a repo with its own template directory does not inherit the org's"
}

test_graphql_failure_is_not_reported_as_empty() {
  local out status=0 GRAPHQL_STATUS=1
  out=$(run_script "$MOCK_DIR/empty.json") || status=$?
  assert_cannot_list "$out" "$status"
  report "a failed tree call is distinct from an empty list"
}

# python3 is a hard runtime dependency; an absent interpreter (127) must land on
# the failure branch, not on the "no forms in this directory" one.
test_broken_parser_is_not_reported_as_empty() {
  local out status=0 TREE=tree-forms.json PYTHON_STATUS=127
  out=$(run_script "$MOCK_DIR/empty.json") || status=$?
  assert_cannot_list "$out" "$status"
  report "a parser that cannot run is distinct from an empty list"
}

# `{"repository":null}` reaches the same message either way, so stderr is the
# only evidence the parser classified it rather than crashing on it.
test_missing_org_github_repo_is_not_a_failure() {
  local out status=0 TREE=tree-none.json ORG_TREE=tree-no-repo.json
  out=$(run_script "$MOCK_DIR/empty.json") || status=$?
  assert output "$out" contains "No issue templates found"
  assert status "$status" equals 0
  assert stderr "$(< "$MOCK_DIR/stderr.log")" equals ""
  report "an owner with no .github repo has nothing to inherit, not a failure"
}

# Built from whichever branch ran, so it is the only evidence the org was
# consulted when neither repo yields a form.
test_empty_message_names_both_repos_checked() {
  local out status=0 TREE=tree-none.json ORG_TREE=tree-none.json
  out=$(run_script "$MOCK_DIR/empty.json") || status=$?
  assert output "$out" contains "learningequality/coding-agent or learningequality/.github"
  assert status "$status" equals 0
  report "the empty message names the repos that were actually checked"
}

# The org repo is its own parent, so the call count is what proves the fallback
# did not ask the same question twice.
test_org_dotgithub_does_not_fall_back_to_itself() {
  local out status=0
  out=$(run_script "$MOCK_DIR/is-org-dotgithub.json") || status=$?
  assert output "$out" contains "in learningequality/.github."
  assert status "$status" equals 0
  assert gh-calls "$(gh_calls)" equals 2
  report "the org's own .github repo has no org above it to check"
}

test_repo_argument_targets_that_repo() {
  run_script "$MOCK_DIR/registered.json" 0 vercel-labs/agent-browser > /dev/null
  assert first-gh-call "$(head -1 "$MOCK_DIR/calls.log")" contains "repo view vercel-labs/agent-browser "
  report "a repo argument lists that repo's templates"
}

test_gh_repo_targets_that_repo() {
  GH_REPO=vercel-labs/agent-browser run_script "$MOCK_DIR/registered.json" > /dev/null
  assert first-gh-call "$(head -1 "$MOCK_DIR/calls.log")" contains "repo view vercel-labs/agent-browser "
  report "GH_REPO lists that repo's templates"
}

test_no_target_uses_current_repo() {
  GH_REPO="" run_script "$MOCK_DIR/registered.json" > /dev/null
  assert first-gh-call "$(head -1 "$MOCK_DIR/calls.log")" contains "repo view --json"
  report "with no argument or GH_REPO, the current repo is listed"
}

echo "Running tests for gh-list-issue-templates..."
echo ""

test_registered_list_passes_through
test_empty_prints_a_message
test_failure_is_not_reported_as_empty
test_unparseable_response_is_not_reported_as_empty
test_template_without_about_is_listed
test_form_template_is_listed
test_org_fallback_when_repo_has_no_directory
test_repo_directory_suppresses_org_inheritance
test_graphql_failure_is_not_reported_as_empty
test_broken_parser_is_not_reported_as_empty
test_missing_org_github_repo_is_not_a_failure
test_empty_message_names_both_repos_checked
test_org_dotgithub_does_not_fall_back_to_itself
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
