#!/usr/bin/env bash
# Tests for install-agents.sh
# Usage: ./test-install-agents.sh
#
# Runs the installer from a clone of a fixture origin in a temp HOME, then
# publishes a newer release and an untagged commit and runs it again.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALLER="$SCRIPT_DIR/../install-agents.sh"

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

check() {
  local desc="$1"
  shift
  if "$@"; then pass "$desc"; else fail "$desc"; fi
}

WORK_DIR=$(cd "$(mktemp -d)" && pwd -P)
trap 'rm -rf "$WORK_DIR"' EXIT

export HOME="$WORK_DIR/home"
unset CODEX_HOME PI_CODING_AGENT_DIR VIBE_HOME
# Vibe and agy are detected on PATH; drop any real install so only the dirs
# this test creates decide.
CLEAN_PATH=$(IFS=:; for d in $PATH; do [ -x "$d/agy" ] || [ -x "$d/vibe" ] || printf '%s:' "$d"; done)
export PATH="${CLEAN_PATH%:}"
export GIT_CONFIG_GLOBAL=/dev/null
export GIT_AUTHOR_NAME=test GIT_AUTHOR_EMAIL=test@example.com
export GIT_COMMITTER_NAME=test GIT_COMMITTER_EMAIL=test@example.com
mkdir -p "$HOME"

ORIGIN="$WORK_DIR/origin"
CLONE="$WORK_DIR/clone"
SKILLS="$HOME/.agents/skills"
AGY_SKILLS="$HOME/.gemini/antigravity-cli/skills"
VIBE_HOOKS="$HOME/.vibe/hooks.toml"
AGY_HOOKS="$HOME/.gemini/config/hooks.json"
BIN="$HOME/.local/bin"

add_skill() {
  mkdir -p "$ORIGIN/skills/$1"
  printf -- '---\nname: %s\ndescription: Use when testing\n---\n' "$1" > "$ORIGIN/skills/$1/SKILL.md"
}

add_exec() {
  mkdir -p "$(dirname "$ORIGIN/$1")"
  cat > "$ORIGIN/$1"
  chmod +x "$ORIGIN/$1"
}

commit() {
  git -C "$ORIGIN" add -A
  git -C "$ORIGIN" commit -qm "$1"
}

# v1: skills alpha, beta; helpers gh-lib-user (sources lib), gh-old, gh-other.
git init -q "$ORIGIN"
add_exec scripts/install-agents.sh < "$INSTALLER"
add_skill alpha
add_skill beta
mkdir -p "$ORIGIN/scripts/lib"
echo 'lib_hello() { echo "lib-ok"; }' > "$ORIGIN/scripts/lib/gh-issue-lib.sh"
add_exec scripts/gh-lib-user << 'EOF'
#!/usr/bin/env bash
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/lib/gh-issue-lib.sh"
lib_hello
EOF
add_exec scripts/gh-old <<< '#!/usr/bin/env bash'
add_exec scripts/gh-other <<< '#!/usr/bin/env bash'
add_exec scripts/gh-dangling <<< '#!/usr/bin/env bash'
add_exec scripts/session-init.sh <<< '#!/usr/bin/env bash'
add_exec scripts/terse-writing-gate.sh <<< '#!/usr/bin/env bash'
mkdir -p "$ORIGIN/pi"
echo 'export default function () {}' > "$ORIGIN/pi/terse-writing-gate.js"
add_exec scripts/tests/test-x.sh <<< '#!/usr/bin/env bash'
commit v1
git -C "$ORIGIN" tag v1

git clone -q "$ORIGIN" "$CLONE"
git -C "$CLONE" checkout -q --detach v1

# Foreign entries: a skill link pointing elsewhere, a non-wrapper file and a
# dangling symlink that collide with helper names.
mkdir -p "$SKILLS" "$BIN" "$WORK_DIR/elsewhere/zeta"
ln -s "$WORK_DIR/elsewhere/zeta" "$SKILLS/zeta"
MINE=$'#!/bin/sh\necho mine'
echo "$MINE" > "$BIN/gh-other"
chmod +x "$BIN/gh-other"
ln -s "$WORK_DIR/nowhere" "$BIN/gh-dangling"

# A Pi gate link from an earlier release, which install must remove.
PI_EXT="$HOME/.pi/agent/extensions/le-skills-terse-writing-gate.js"
mkdir -p "${PI_EXT%/*}"
ln -s "$CLONE/pi/terse-writing-gate.js" "$PI_EXT"

# A user's own Codex hooks, which install and update must keep.
CODEX_HOOKS="$HOME/.codex/hooks.json"
mkdir -p "$HOME/.codex"
cat > "$CODEX_HOOKS" << 'EOF'
{
  "hooks": {
    "PreToolUse": [
      {"matcher": "Bash", "hooks": [{"type": "command", "command": "my-audit"}]}
    ],
    "Stop": [
      {"hooks": [{"type": "command", "command": "my-stop"}]}
    ]
  }
}
EOF
USER_PRE=$(jq -c '.hooks.PreToolUse[0]' "$CODEX_HOOKS")
USER_STOP=$(jq -c '.hooks.Stop' "$CODEX_HOOKS")
GATE_CMD="bash $(printf %q "$CLONE/scripts/terse-writing-gate.sh")"

gate_entries() {
  jq --arg c "$GATE_CMD" \
    '[.hooks.PreToolUse[] | select(.matcher == "Bash") | .hooks[] | select(.command == $c)] | length' \
    "$CODEX_HOOKS"
}

user_hooks_kept() {
  jq -e --argjson pre "$USER_PRE" --argjson stop "$USER_STOP" \
    '(.hooks.PreToolUse | index([$pre])) != null and .hooks.Stop == $stop' "$CODEX_HOOKS" >/dev/null
}

linked() {
  test "$(readlink "$SKILLS/$1")" = "$CLONE/skills/$1"
}

agy_linked() {
  test "$(readlink "$AGY_SKILLS/$1")" = "$CLONE/skills/$1"
}

# A user's own Vibe hook, which must survive every run.
mkdir -p "$HOME/.vibe"
cat > "$VIBE_HOOKS" << 'EOF'
[[hooks]]
name = "my-audit"
type = "post_tool"
match = "*"
command = "my-audit"
EOF

vibe_gate_count() {
  python3 -c '
import sys, tomllib
hooks = tomllib.load(open(sys.argv[1], "rb"))["hooks"]
names = [h["name"] for h in hooks]
assert "my-audit" in names, names
ours = [h for h in hooks if h["name"] == "le-skills-terse-writing-gate"]
for h in ours:
    assert h["type"] == "pre_tool" and h["match"] == "re:bash|process_start", h
    assert h["command"] == sys.argv[2], (h["command"], sys.argv[2])
print(len(ours))' "$VIBE_HOOKS" "$GATE_CMD"
}

# A user's own agy hook.
mkdir -p "${AGY_HOOKS%/*}"
echo '{"my-lint": {"PostToolUse": [{"matcher": "run_command", "hooks": [{"command": "my-lint"}]}]}}' > "$AGY_HOOKS"

agy_gate_ok() {
  jq -e --arg c "$GATE_CMD" '
    .["my-lint"].PostToolUse[0].hooks[0].command == "my-lint"
    and .["le-skills-terse-writing-gate"].PreToolUse == [{matcher: "run_command", hooks: [{type: "command", command: $c, timeout: 30}]}]
  ' "$AGY_HOOKS" > /dev/null
}

run_installer() {
  PATH="$BIN:$PATH" bash "$CLONE/scripts/install-agents.sh" "$@" > "$WORK_DIR/out" 2>&1
}

# --- Fresh install at v1 ---

run_installer || fail "fresh install exits non-zero: $(<"$WORK_DIR/out")"

check "alpha linked into the clone" linked alpha
check "beta linked into the clone" linked beta
check "helper wrapper sourcing lib runs" test "$(PATH=/usr/bin:/bin "$BIN/gh-lib-user" 2>&1)" = "lib-ok"
check "gh-old wrapper written" test -x "$BIN/gh-old"
check "no wrapper for lib" test ! -e "$BIN/lib"
check "no wrapper for tests" test ! -e "$BIN/tests"
check "no wrapper for .sh scripts" test ! -e "$BIN/session-init.sh" -a ! -e "$BIN/install-agents.sh"
check "foreign gh-other left alone" test "$(<"$BIN/gh-other")" = "$MINE"
check "warns about skipped gh-other" grep -q "gh-other" "$WORK_DIR/out"
check "no wrapper written through a dangling symlink" test ! -e "$WORK_DIR/nowhere"
check "Codex gate registered once" test "$(gate_entries)" = 1
check "user's Codex hooks kept on install" user_hooks_kept
check "earlier release's Pi gate link removed" test ! -L "$PI_EXT"
check "alpha linked into agy's skills dir" agy_linked alpha
check "Vibe gate registered once" test "$(vibe_gate_count)" = 1
check "agy gate registered, user's agy hook kept" agy_gate_ok
check "points Pi users at the package" grep -q "pi install" "$WORK_DIR/out"

# --- Publish v2 (adds gamma, removes beta and gh-old) and an untagged commit ---

add_skill gamma
git -C "$ORIGIN" rm -rq skills/beta scripts/gh-old
commit v2
git -C "$ORIGIN" tag v2
add_skill delta
commit unreleased

# --- Dirty clone: update aborts ---

echo dirty >> "$CLONE/skills/alpha/SKILL.md"
check "dirty clone: installer exits non-zero" eval '! run_installer'
check "dirty clone: stays on v1" test "$(git -C "$CLONE" describe --tags)" = v1
check "dirty clone: beta link kept" test -L "$SKILLS/beta"
check "dirty clone: gamma not linked" test ! -e "$SKILLS/gamma"
git -C "$CLONE" checkout -q -- skills/alpha/SKILL.md

# --- Update ---

run_installer || fail "update exits non-zero: $(<"$WORK_DIR/out")"

check "update lands on v2" test "$(git -C "$CLONE" describe --tags)" = v2
check "gamma linked" linked gamma
check "untagged delta not linked" test ! -e "$SKILLS/delta"
check "removed beta link pruned" test ! -L "$SKILLS/beta"
check "removed gh-old wrapper pruned" test ! -e "$BIN/gh-old"
check "foreign zeta link kept" test "$(readlink "$SKILLS/zeta")" = "$WORK_DIR/elsewhere/zeta"
check "foreign gh-other still left alone" test "$(<"$BIN/gh-other")" = "$MINE"
check "Codex gate still registered once after update" test "$(gate_entries)" = 1
check "user's Codex hooks kept on update" user_hooks_kept
check "Pi gate not linked on update" test ! -e "$PI_EXT"
check "gamma linked into agy's skills dir" agy_linked gamma
check "removed beta pruned from agy's skills dir" test ! -L "$AGY_SKILLS/beta"
check "Vibe gate still registered once after update" test "$(vibe_gate_count)" = 1

# --- Vibe and agy re-runs ---

cp "$VIBE_HOOKS" "$WORK_DIR/vibe.before"
cp "$AGY_HOOKS" "$WORK_DIR/agy.before"
run_installer --no-fetch
check "re-run leaves hooks.toml byte-for-byte" cmp -s "$WORK_DIR/vibe.before" "$VIBE_HOOKS"
check "re-run leaves agy hooks.json byte-for-byte" cmp -s "$WORK_DIR/agy.before" "$AGY_HOOKS"

jq '.["le-skills-terse-writing-gate"].enabled = false' "$WORK_DIR/agy.before" > "$AGY_HOOKS"
run_installer --no-fetch
check "user's enabled=false on the agy gate kept" \
  jq -e '.["le-skills-terse-writing-gate"].enabled == false' "$AGY_HOOKS" > /dev/null
cp "$WORK_DIR/agy.before" "$AGY_HOOKS"

printf '\n[[hooks]]\nname = "my-late"\ntype = "post_agent"\ncommand = "my-late"\n' >> "$VIBE_HOOKS"
sed -i 's|^command = "bash .*terse-writing-gate.sh"$|command = "bash /old/scripts/terse-writing-gate.sh"|' "$VIBE_HOOKS"
run_installer --no-fetch
check "moved clone: Vibe gate replaced, one entry" test "$(vibe_gate_count)" = 1
check "user's later Vibe hook kept" grep -q 'name = "my-late"' "$VIBE_HOOKS"

# --- Re-run with a user hook after ours, through a symlinked hooks.json ---

mkdir -p "$WORK_DIR/dotfiles"
jq '.hooks.PreToolUse += [{matcher: "Bash", hooks: [{type: "command", command: "my-late"}]}]' \
  "$CODEX_HOOKS" > "$WORK_DIR/dotfiles/hooks.json"
ln -sf "$WORK_DIR/dotfiles/hooks.json" "$CODEX_HOOKS"
cp "$WORK_DIR/dotfiles/hooks.json" "$WORK_DIR/hooks.before"
run_installer --no-fetch
check "re-run leaves hooks.json byte-for-byte" cmp -s "$WORK_DIR/hooks.before" "$WORK_DIR/dotfiles/hooks.json"
check "re-run does not ask for trust again" eval '! grep -q "trust it" "$WORK_DIR/out"'

jq '(.hooks.PreToolUse[].hooks[] | select(.command | endswith("terse-writing-gate.sh")) | .command) = "bash /old/scripts/terse-writing-gate.sh"' \
  "$WORK_DIR/hooks.before" > "$WORK_DIR/dotfiles/hooks.json"
run_installer --no-fetch
check "moved clone: gate command replaced in place" \
  test "$(jq -r '.hooks.PreToolUse[-1].hooks[0].command' "$CODEX_HOOKS")" = my-late
check "moved clone: gate registered once" test "$(gate_entries)" = 1
check "symlinked hooks.json stays a symlink" test -L "$CODEX_HOOKS"

# --- Same clone reached through a symlinked path ---

ln -s "$CLONE" "$WORK_DIR/clone-link"
PATH="$BIN:$PATH" bash "$WORK_DIR/clone-link/scripts/install-agents.sh" --no-fetch > "$WORK_DIR/out" 2>&1
check "symlinked clone path: no skill skipped" eval '! grep -q "skipping skill" "$WORK_DIR/out"'
check "symlinked clone path: links resolve to the clone" linked gamma

# --- PATH warning ---

PATH="/usr/bin:/bin" bash "$CLONE/scripts/install-agents.sh" --no-fetch > "$WORK_DIR/out" 2>&1
check "warns when ~/.local/bin is not on PATH" grep -q "PATH" "$WORK_DIR/out"
run_installer --no-fetch
check "no PATH warning when ~/.local/bin is on PATH" eval '! grep -q "PATH" "$WORK_DIR/out"'

# --- Argument and hooks.json errors ---

check "unknown argument rejected" eval '! run_installer --nofetch'
cp "$CODEX_HOOKS" "$WORK_DIR/hooks.good"
echo '[]' > "$CODEX_HOOKS"
run_installer --no-fetch
check "wrong-shape hooks.json reported as such" grep -q "unexpected shape" "$WORK_DIR/out"
cp "$WORK_DIR/hooks.good" "$CODEX_HOOKS"

# --- Pi gate links: under a relocated agent dir, and someone else's ---

mkdir -p "$WORK_DIR/pi-agent/extensions"
ln -s "$CLONE/pi/terse-writing-gate.js" "$WORK_DIR/pi-agent/extensions/le-skills-terse-writing-gate.js"
PI_CODING_AGENT_DIR="$WORK_DIR/pi-agent" run_installer --no-fetch
check "Pi gate link removed under PI_CODING_AGENT_DIR" \
  test ! -L "$WORK_DIR/pi-agent/extensions/le-skills-terse-writing-gate.js"
ln -s "$WORK_DIR/elsewhere/gate.js" "$PI_EXT"
run_installer --no-fetch
check "foreign Pi gate link kept" test "$(readlink "$PI_EXT")" = "$WORK_DIR/elsewhere/gate.js"
rm "$PI_EXT"

# --- Another collection's dangling link to a same-named skill ---

rm "$SKILLS/alpha"
ln -s "$WORK_DIR/unmounted/skills/alpha" "$SKILLS/alpha"
run_installer --no-fetch
check "foreign dangling alpha kept" test "$(readlink "$SKILLS/alpha")" = "$WORK_DIR/unmounted/skills/alpha"
check "warns about skipped alpha" grep -q "skipping skill alpha" "$WORK_DIR/out"
rm "$SKILLS/alpha"
run_installer --no-fetch

# --- Moved clone ---

mv "$CLONE" "$WORK_DIR/clone-moved"
CLONE="$WORK_DIR/clone-moved"
ln -s "$WORK_DIR/unmounted/skills/my-skill" "$SKILLS/my-skill"
run_installer --no-fetch
check "moved clone: no skill skipped" eval '! grep -q "skipping skill" "$WORK_DIR/out"'
check "moved clone: links follow the clone" linked gamma
check "moved clone: alpha relinked" linked alpha
check "moved clone: foreign zeta kept" test "$(readlink "$SKILLS/zeta")" = "$WORK_DIR/elsewhere/zeta"
check "moved clone: foreign dangling my-skill kept" test -L "$SKILLS/my-skill"

# --- Harnesses absent: nothing created for them ---

FRESH="$WORK_DIR/fresh-home"
mkdir -p "$FRESH"
HOME="$FRESH" PATH="$BIN:$PATH" bash "$CLONE/scripts/install-agents.sh" --no-fetch > "$WORK_DIR/out" 2>&1
check "no Vibe: ~/.vibe not created" test ! -e "$FRESH/.vibe"
check "no agy: ~/.gemini not created" test ! -e "$FRESH/.gemini"

# --- Newest tag predates the installer ---

git -C "$ORIGIN" rm -q scripts/install-agents.sh
commit v3
git -C "$ORIGIN" tag v3
run_installer || fail "tag without installer: exits non-zero: $(<"$WORK_DIR/out")"
check "tag without installer: clone stays on v2" test "$(git -C "$CLONE" describe --tags)" = v2
check "tag without installer: warns" grep -q "v3" "$WORK_DIR/out"
check "tag without installer: skills still linked" linked gamma

echo ""
echo "========================================="
echo -e "Tests passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Tests failed: ${RED}$TESTS_FAILED${NC}"

if [[ $TESTS_FAILED -gt 0 ]]; then
  exit 1
fi
echo -e "${GREEN}All tests passed!${NC}"
