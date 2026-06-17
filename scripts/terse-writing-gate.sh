#!/bin/bash
# le-skills terse-writing gate (PreToolUse on Edit|Write|Bash).
#
# Blocks verbose human-prose drafts (markdown, comments, docstrings, commit
# messages, and gh pr/issue/release bodies) before they are written, forcing a
# terse rewrite. A cheap Haiku
# judge evaluates ONLY prose — pure code/config passes untouched. The rules are
# loaded verbatim from the terse-writing skill, never duplicated here.
#
# Contract: ALWAYS exit 0. Blocking is signalled via the JSON payload, not the
# exit code. Any error / missing dependency / timeout falls through to "allow"
# so a broken gate never halts editing.

# Recursion guard: the judge shells out to `claude`, which must not re-enter.
if [ -n "${TERSE_GATE_ACTIVE:-}" ]; then exit 0; fi

input=$(cat)

tool=$(printf '%s' "$input" | jq -r '.tool_name // empty' 2>/dev/null)
[ -n "$tool" ] || exit 0

# --- Extract the human-prose content for this tool call -----------------------
content=""
target=""
case "$tool" in
  Write)
    content=$(printf '%s' "$input" | jq -r '.tool_input.content // empty' 2>/dev/null)
    target=$(printf '%s' "$input" | jq -r '.tool_input.file_path // "file"' 2>/dev/null)
    ;;
  Edit)
    # Single-edit (new_string) and multi-edit (edits[].new_string) shapes.
    content=$(printf '%s' "$input" | jq -r '
      [.tool_input.new_string // empty] + ([.tool_input.edits // []][] | .new_string // empty)
      | map(select(. != "")) | join("\n")' 2>/dev/null)
    target=$(printf '%s' "$input" | jq -r '.tool_input.file_path // "file"' 2>/dev/null)
    ;;
  Bash)
    cmd=$(printf '%s' "$input" | jq -r '.tool_input.command // empty' 2>/dev/null)
    if printf '%s' "$cmd" | grep -qP 'git\s+commit(\s|$)'; then
      # git commit (exclude `git commit-graph`): message(s) from -m/--message=.
      content=$(printf '%s' "$cmd" | grep -oP -- "-m\s+(['\"])(.*?)\1" | grep -oP "(?<=['\"]).*(?=['\"])")
      [ -n "$content" ] || content=$(printf '%s' "$cmd" | grep -oP -- "--message=\K\S.*")
      target="commit message"
    elif printf '%s' "$cmd" | grep -qP 'gh\s+(pr|issue|release)\s+(create|edit|comment|review)(\s|$)'; then
      # gh body/notes: usually a heredoc; fall back to --*-file, then inline quoted.
      target="GitHub $(printf '%s' "$cmd" | grep -oP 'gh\s+\K(pr|issue|release)') body"
      delim=$(printf '%s' "$cmd" | grep -oP "<<-?\K['\"]?[A-Za-z_][A-Za-z0-9_]*" | head -1 | tr -d "\"'")
      if [ -n "$delim" ]; then
        content=$(printf '%s' "$cmd" | awk -v d="$delim" '
          !inhd && $0 ~ ("<<.*" d) { inhd=1; next }
          inhd && $0 ~ ("^[ \t]*" d "[ \t]*$") { inhd=0; next }
          inhd { print }')
      fi
      if [ -z "$content" ]; then
        f=$(printf '%s' "$cmd" | grep -oP -- '--(body|notes)-file[ =]\K\S+')
        [ -n "$f" ] && [ -f "$f" ] && content=$(cat "$f")
      fi
      [ -n "$content" ] || content=$(printf '%s' "$cmd" | grep -oP -- "--(body|notes)\s+(['\"])(.*?)\2" | grep -oP "(?<=['\"]).*(?=['\"])")
    else
      exit 0
    fi
    ;;
  *)
    exit 0
    ;;
esac

[ -n "$content" ] || exit 0

# Skip trivially short content — it cannot be "verbose".
words=$(printf '%s' "$content" | wc -w)
[ "$words" -ge 10 ] || exit 0

# --- Load the rules verbatim from the skill (single source of truth) ----------
skill="${CLAUDE_PLUGIN_ROOT:-}/skills/terse-writing/SKILL.md"
[ -f "$skill" ] || exit 0
rules=$(cat "$skill")

# --- Judge ------------------------------------------------------------------
command -v claude >/dev/null 2>&1 || exit 0

read -r -d '' prompt <<EOF
You enforce the terse-writing rules below on human-readable prose.

${rules}

Judge ONLY the human prose that follows (it is content being written to:
${target}). If it is pure code/config with no meaningful prose, answer PASS. If
the prose obeys the rules, answer PASS. If it breaks any rule, answer FAIL.

Answer with EXACTLY one line: "PASS" or "FAIL: <single specific fix>".

--- CONTENT ---
${content}
EOF

verdict=$(printf '%s' "$prompt" | TERSE_GATE_ACTIVE=1 timeout 45 claude -p --model claude-haiku-4-5-20251001 2>/dev/null) || exit 0

reason=$(printf '%s' "$verdict" | grep -oP '(?<=^FAIL:\s).*' | head -1)
if [ -n "$reason" ]; then
  jq -n --arg r "$reason" '{
    hookSpecificOutput: {
      hookEventName: "PreToolUse",
      permissionDecision: "deny",
      permissionDecisionReason: ("Terse-writing gate — \($r). Rewrite tersely (see le-skills:terse-writing) and retry.")
    }
  }'
fi
exit 0
