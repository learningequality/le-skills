#!/usr/bin/env bash
set -euo pipefail

# One padded `gh pr create` body through each harness's entry point: Claude
# Code, Codex, Vibe and agy call the gate script directly (Claude is covered by
# the Codex payload, which has no CLAUDE_PLUGIN_ROOT), Pi through
# pi/terse-writing-gate.js.
# A fake `vale` on PATH always alerts, so each entry point must deny.

RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m'

pass() { echo -e "${GREEN}PASS${NC}: $1"; }
fail() { echo -e "${RED}FAIL${NC}: $1"; exit 1; }

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
GATE="$REPO_ROOT/scripts/terse-writing-gate.sh"

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

ALERT_MSG='Body runs 400 words — over the section budget (~150).'
ALERT_JSON=$(jq -cn --arg m "$ALERT_MSG" '{"stdin.md":[{Check:"LeSkills.BodyBudget",Message:$m,Line:1,Severity:"error"}]}')

mkdir -p "$WORK/bin"
cat > "$WORK/bin/vale" <<EOF
#!/usr/bin/env bash
cat >/dev/null
echo '$ALERT_JSON'
EOF
chmod +x "$WORK/bin/vale"

export PATH="$WORK/bin:$PATH" XDG_CACHE_HOME="$WORK/cache"
export LE_TERSE_GATE_AUTONOMOUS="" GITHUB_AGENT_WORKSPACE=""
unset CLAUDE_PLUGIN_ROOT

CMD="gh pr create --draft --body \"\$(cat <<'EOF'
This pull request description goes on at great length about a very small change.
EOF
)\""

denied_with_alert() {
  jq -e --arg m "$ALERT_MSG" \
    '.hookSpecificOutput.permissionDecision == "deny" and (.hookSpecificOutput.permissionDecisionReason | contains($m))' \
    >/dev/null 2>&1
}

# Codex sets no CLAUDE_PLUGIN_ROOT, so the gate must find vale/ from its own path.
test_codex_payload_denies() {
  jq -n --arg c "$CMD" '{tool_name:"Bash", tool_input:{command:$c}, cwd:"/tmp", session_id:"s2",
      hook_event_name:"PreToolUse", turn_id:"t1", model:"gpt-5"}' \
    | bash "$GATE" | denied_with_alert \
    || fail "Codex payload was not denied"
  pass "Codex payload denied"
}

# Codex fails a hook that returns any permissionDecision but deny.
test_codex_notice_has_no_decision() {
  out=$(jq -n --arg c "$CMD" '{tool_name:"Bash", tool_input:{command:$c}, cwd:"/tmp", session_id:"s3"}' \
    | PATH="/usr/bin:/bin" XDG_CACHE_HOME="$WORK/cache-codex-novale" bash "$GATE")
  printf '%s' "$out" | jq -e '(.systemMessage | contains("vale is not installed")) and .hookSpecificOutput == null' >/dev/null \
    || fail "Codex notice was not a bare systemMessage: $out"
  pass "Codex notice carries no permissionDecision"
}

# --- Vibe and Antigravity CLI (agy) -------------------------------------------

vendor_denied_with_alert() {
  jq -e --arg m "$ALERT_MSG" '.decision == "deny" and (.reason | contains($m)) and .hookSpecificOutput == null' \
    >/dev/null 2>&1
}

# Payload shapes from Vibe 3.0.1's _foreign_hooks.py and a live agy 1.2.14 run.
vibe_payload() {  # $1 = tool name, $2 = command
  jq -n --arg t "$1" --arg c "$2" '{session_id:"v1", parent_session_id:null, transcript_path:"",
    cwd:"/tmp", hook_event_name:"pre_tool", tool_name:$t, tool_call_id:"c1", tool_input:{command:$c}}'
}

agy_payload() {  # $1 = tool name, $2 = command
  jq -n --arg t "$1" --arg c "$2" '{toolCall:{name:$t, args:{CommandLine:$c, Cwd:"/tmp", WaitMsBeforeAsync:5000}},
    stepIdx:3, conversationId:"a1", workspacePaths:["/tmp"], transcriptPath:"", artifactDirectoryPath:"",
    modelName:"gemini-3.8-flash-low"}'
}

test_vibe_bash_denies() {
  vibe_payload file_system.bash "$CMD" | bash "$GATE" | vendor_denied_with_alert \
    || fail "Vibe file_system.bash payload was not denied"
  pass "Vibe file_system.bash payload denied"
}

test_vibe_process_start_denies() {
  vibe_payload process.start "$CMD" | bash "$GATE" | vendor_denied_with_alert \
    || fail "Vibe process.start payload was not denied"
  pass "Vibe process.start payload denied"
}

test_vibe_other_tool_allows() {
  out=$(vibe_payload file_system.write_file "$CMD" | bash "$GATE")
  [ -z "$out" ] || fail "Vibe non-shell tool was judged: $out"
  pass "Vibe non-shell tool allowed silently"
}

test_vibe_notice_is_system_message() {
  out=$(vibe_payload file_system.bash "$CMD" | PATH="/usr/bin:/bin" XDG_CACHE_HOME="$WORK/cache-vibe-novale" bash "$GATE")
  printf '%s' "$out" | jq -e '(.system_message | contains("vale is not installed")) and .decision == null' >/dev/null \
    || fail "Vibe notice was not a system_message: $out"
  pass "Vibe notice is a system_message and allows"
}

test_agy_run_command_denies() {
  agy_payload run_command "$CMD" | bash "$GATE" | vendor_denied_with_alert \
    || fail "agy run_command payload was not denied"
  pass "agy run_command payload denied"
}

test_agy_other_tool_allows() {
  out=$(agy_payload write_to_file "$CMD" | bash "$GATE")
  [ -z "$out" ] || fail "agy non-shell tool was judged: $out"
  pass "agy non-shell tool allowed silently"
}

test_agy_notice_allows_silently() {
  out=$(agy_payload run_command "$CMD" | PATH="/usr/bin:/bin" XDG_CACHE_HOME="$WORK/cache-agy-novale" bash "$GATE" 2>"$WORK/agy-err")
  [ -z "$out" ] || fail "agy notice wrote to stdout: $out"
  grep -q "vale is not installed" "$WORK/agy-err" || fail "agy notice not on stderr"
  pass "agy notice goes to stderr and allows"
}

# --- Pi ---------------------------------------------------------------------

# Node 18 loads .js as CommonJS unless a package.json says module, so the
# extension runs from a copy inside a fake clone. Pi installs it as a symlink.
CLONE="$WORK/clone"
mkdir -p "$CLONE/pi" "$WORK/extensions"
cp "$REPO_ROOT/pi/terse-writing-gate.js" "$CLONE/pi/"
echo '{"type":"module"}' > "$CLONE/pi/package.json"
ln -s "$REPO_ROOT/scripts" "$CLONE/scripts"
ln -s "$REPO_ROOT/vale" "$CLONE/vale"
ln -s "$CLONE/pi/terse-writing-gate.js" "$WORK/extensions/gate.js"

NOGATE="$WORK/nogate"
mkdir -p "$NOGATE/pi"
cp "$CLONE/pi/terse-writing-gate.js" "$CLONE/pi/package.json" "$NOGATE/pi/"

# A gate whose grandchild hangs holding stdout, as a stuck `vale` would.
HUNG="$WORK/hung"
mkdir -p "$HUNG/pi" "$HUNG/scripts"
cp "$CLONE/pi/terse-writing-gate.js" "$CLONE/pi/package.json" "$HUNG/pi/"
printf 'cat >/dev/null\nsleep 20\n' > "$HUNG/scripts/terse-writing-gate.sh"

# Loads the extension with a fake `pi`, fires one tool_call, prints
# {result, notes}. A handler that throws exits non-zero: Pi would block.
cat > "$WORK/drive.mjs" <<'EOF'
const [ext, toolName, command] = process.argv.slice(2);
const { default: factory } = await import(ext);
let handler;
factory({ on: (name, fn) => { if (name === "tool_call") handler = fn; } });
const notes = [];
const ctx = {
  cwd: "/tmp",
  hasUI: true,
  ui: { notify: (m, t) => notes.push({ m, t }) },
  sessionManager: { getSessionId: () => "pi-session" },
};
if (process.env.NO_SESSION) delete ctx.sessionManager;
const result = await handler({ type: "tool_call", toolCallId: "c1", toolName, input: { command } }, ctx);
console.log(JSON.stringify({ result: result ?? null, notes }));
EOF

NODE="$(command -v node || true)"
drive_pi() {  # $1 = extension path, $2 = tool name
  "$NODE" "$WORK/drive.mjs" "$1" "$2" "$CMD"
}

test_pi_denies() {
  out=$(drive_pi "$WORK/extensions/gate.js" bash) || fail "Pi handler threw"
  printf '%s' "$out" | jq -e --arg m "$ALERT_MSG" \
    '.result.block == true and (.result.reason | contains($m))' >/dev/null \
    || fail "Pi extension did not block: $out"
  pass "Pi extension blocks with the vale message"
}

test_pi_denies_without_session_id() {
  out=$(NO_SESSION=1 drive_pi "$WORK/extensions/gate.js" bash) || fail "Pi handler threw"
  printf '%s' "$out" | jq -e '.result.block == true' >/dev/null \
    || fail "Pi extension allowed without a session id: $out"
  pass "Pi extension blocks without a session id"
}

test_pi_ignores_other_tools() {
  out=$(drive_pi "$WORK/extensions/gate.js" write) || fail "Pi handler threw"
  printf '%s' "$out" | jq -e '.result == null' >/dev/null \
    || fail "Pi extension judged a non-bash tool call: $out"
  pass "Pi extension ignores non-bash tool calls"
}

test_pi_allows_when_gate_missing() {
  out=$(drive_pi "$NOGATE/pi/terse-writing-gate.js" bash) || fail "Pi handler threw with the gate missing"
  printf '%s' "$out" | jq -e '.result == null' >/dev/null \
    || fail "Pi extension blocked with the gate missing: $out"
  pass "Pi extension allows when the gate script is missing"
}

test_pi_allows_when_spawn_fails() {
  out=$(PATH="$WORK/empty" drive_pi "$WORK/extensions/gate.js" bash) \
    || fail "Pi handler threw when bash could not be spawned"
  printf '%s' "$out" | jq -e '.result == null' >/dev/null \
    || fail "Pi extension blocked when bash could not be spawned: $out"
  pass "Pi extension allows when the spawn fails"
}

test_pi_notifies_system_message() {
  out=$(PATH="/usr/bin:/bin" XDG_CACHE_HOME="$WORK/cache-novale" drive_pi "$WORK/extensions/gate.js" bash) \
    || fail "Pi handler threw without vale"
  printf '%s' "$out" | jq -e '.result == null and (.notes[0].m | contains("vale is not installed"))' >/dev/null \
    || fail "Pi extension did not surface the gate's systemMessage: $out"
  pass "Pi extension shows the gate's systemMessage and allows"
}

test_pi_allows_when_gate_hangs() {
  local start elapsed
  start=$SECONDS
  out=$(LE_TERSE_GATE_TIMEOUT_MS=1000 drive_pi "$HUNG/pi/terse-writing-gate.js" bash) \
    || fail "Pi handler threw when the gate hung"
  elapsed=$((SECONDS - start))
  [ "$elapsed" -lt 10 ] || fail "Pi extension waited ${elapsed}s on a hung gate"
  printf '%s' "$out" | jq -e '.result == null' >/dev/null \
    || fail "Pi extension blocked when the gate hung: $out"
  pass "Pi extension allows when the gate hangs past the timeout"
}

TESTS=(test_codex_payload_denies test_codex_notice_has_no_decision
  test_vibe_bash_denies test_vibe_process_start_denies test_vibe_other_tool_allows test_vibe_notice_is_system_message
  test_agy_run_command_denies test_agy_other_tool_allows test_agy_notice_allows_silently)
if [ -n "$NODE" ]; then
  TESTS+=(test_pi_denies test_pi_denies_without_session_id test_pi_ignores_other_tools test_pi_allows_when_gate_missing
    test_pi_allows_when_spawn_fails test_pi_allows_when_gate_hangs test_pi_notifies_system_message)
else
  echo "SKIP: node not installed; Pi tests not run"
fi

status=0
for t in "${TESTS[@]}"; do
  ( "$t" ) || status=1
done
[ "$status" = 0 ] || exit 1

echo ""
echo -e "${GREEN}All tests passed!${NC}"
