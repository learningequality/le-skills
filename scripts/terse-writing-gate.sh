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
      [.tool_input.new_string // empty] + [(.tool_input.edits // [])[] | .new_string // empty]
      | map(select(. != "")) | join("\n")' 2>/dev/null)
    target=$(printf '%s' "$input" | jq -r '.tool_input.file_path // "file"' 2>/dev/null)
    ;;
  Bash)
    cmd=$(printf '%s' "$input" | jq -r '.tool_input.command // empty' 2>/dev/null)
    if printf '%s' "$cmd" | grep -qP 'git\s+commit(\s|$)'; then
      # git commit (exclude `git commit-graph`): message(s) from -m/--message=.
      # perl slurp (-0777, /s) so a quoted -m value spanning multiple lines —
      # subject + body + trailers — is captured whole, not just its first line.
      content=$(printf '%s' "$cmd" | perl -0777 -ne '
        my @m;
        while (/(?:^|\s)(?:-m|--message=?)\s*(["\x27])(.*?)\1/sg) { push @m, $2 }
        print join("\n\n", @m);
      ' 2>/dev/null)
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

# Strip Claude provenance/boilerplate trailers (required by the commit and PR
# conventions) before judging. They are fixed boilerplate, not prose — judging
# them risks a FAIL that pushes the author to drop the very provenance lines
# they must keep.
content=$(printf '%s' "$content" | grep -vP '^\s*(Co-Authored-By:\s*Claude|Claude-Session:|🤖 Generated with|https://claude\.ai/code)' 2>/dev/null)
[ -n "$content" ] || exit 0

# Section-aware exemptions for GitHub bodies (pr/issue/release). The PR template's
# Summary is the author's own words — the github-pull-requests skill forbids Claude
# from writing it — so it is never the gate's to trim. AI usage exists to share
# process (the DEEP framework's Process step), so process description is allowed
# there; only genuine bloat is not.
ai_usage_note=""
case "$target" in
  *body)
    # Drop the Summary section entirely (from its heading to the next ## heading).
    content=$(printf '%s' "$content" | awk '
      /^##[[:space:]]+[Ss]ummary[[:space:]]*$/ { skip=1; next }
      /^##[[:space:]]+/ { skip=0 }
      !skip
    ')
    ai_usage_note='The "## AI usage" section shares how AI was used (the DEEP framework Process step); treat process description there as expected, not a violation, while still flagging genuine padding or repetition. '
    ;;
esac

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
${target}). ${ai_usage_note}Code comments and docstrings ARE prose — judge their wording
even when the surrounding code is fine; a verbose comment block inside otherwise-clean code
is a FAIL on that comment. Answer PASS only when there is no prose at all, or when every
piece of prose (body text, comments, docstrings) obeys the rules. If any of it breaks a
rule, answer FAIL.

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
