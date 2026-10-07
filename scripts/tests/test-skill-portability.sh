#!/usr/bin/env bash
# Skills must load under Pi and Codex CLI as well as Claude Code.
# Usage: ./test-skill-portability.sh [skills-dir]

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_DIR="${1:-$SCRIPT_DIR/../../skills}"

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

# Only Claude Code namespaces plugin skills; elsewhere `le-skills:<name>` names nothing.
test_no_plugin_prefixed_skill_refs() {
  local hits
  hits=$(grep -rnE 'le-skills:[a-z]' "$SKILLS_DIR" || true)
  if [[ -z "$hits" ]]; then
    pass "no le-skills:<name> references"
  else
    fail "le-skills:<name> references remain:"$'\n'"$hits"
  fi
}

# Pi and Codex drop a skill whose frontmatter is not valid YAML; Pi warns on
# the rules in its src/core/skills.ts.
test_frontmatter_valid() {
  local problems
  local py=(python3)
  python3 -c 'import yaml' 2> /dev/null || py=(uv run --quiet --no-project --with pyyaml python)
  problems=$("${py[@]}" - "$SKILLS_DIR"/*/SKILL.md << 'EOF'
import os, re, sys, yaml
for path in sys.argv[1:]:
    text = open(path, encoding="utf-8").read()
    try:
        if not text.startswith("---\n"):
            raise ValueError("no frontmatter")
        meta = yaml.safe_load(text[4:text.index("\n---", 3)])
        if not isinstance(meta, dict):
            raise ValueError("frontmatter is not a mapping")
    except Exception as e:
        print(f"{path}: invalid YAML: {str(e).splitlines()[0]}")
        continue
    d = os.path.basename(os.path.dirname(path))
    name = str(meta.get("name") or "")
    description = str(meta.get("description") or "")
    if name != d:
        print(f"{d}: name '{name}' differs from dir")
    if not re.fullmatch(r"[a-z0-9-]+", name):
        print(f"{d}: name has chars outside a-z0-9-")
    if "--" in name:
        print(f"{d}: name contains --")
    if len(name) > 64:
        print(f"{d}: name over 64 chars")
    if not description.strip():
        print(f"{d}: description empty")
    if len(description) > 1024:
        print(f"{d}: description over 1024 chars ({len(description)})")
EOF
)
  if [[ -z "$problems" ]]; then
    pass "every SKILL.md frontmatter is valid YAML and passes Pi's rules"
  else
    fail "SKILL.md frontmatter problems:"$'\n'"$problems"
  fi
}

# Only Claude Code runs !`cmd` injections; elsewhere the agent sees the bare command.
RUN_IT_YOURSELF='If the next line shows a command in backticks instead of its output, run that command and use its output.'

test_injections_tell_agent_to_run_them() {
  local problems
  problems=$(find "$SKILLS_DIR" -name '*.md' -exec awk -v want="$RUN_IT_YOURSELF" '
    FNR == 1 { prev = "" }
    /^!`/ && index(prev, want) == 0 { print FILENAME ":" FNR }
    NF { prev = $0 }' {} +)
  if [[ -z "$problems" ]]; then
    pass "every injection is preceded by the run-it-yourself sentence"
  else
    fail "injections without the run-it-yourself sentence on the line before:"$'\n'"$problems"
  fi
}

test_no_plugin_prefixed_skill_refs
test_frontmatter_valid
test_injections_tell_agent_to_run_them

echo ""
echo "========================================="
echo -e "Tests passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Tests failed: ${RED}$TESTS_FAILED${NC}"

if [[ $TESTS_FAILED -gt 0 ]]; then
  exit 1
fi
echo -e "${GREEN}All tests passed!${NC}"
