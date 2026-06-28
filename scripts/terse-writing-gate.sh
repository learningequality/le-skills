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

# Lines added in $2 vs $1, via GNU diff line formats.
# - Scopes Edit/Write judging to authored-now prose, not unchanged context.
# - Trailing newline both sides: command substitution strips it, and the mismatch would make a shared last line read as changed.
# - diff errors emit nothing, so the gate allows.
added_lines() {
  diff --unchanged-line-format='' --old-line-format='' --new-line-format='%L' \
    <(printf '%s\n' "$1") <(printf '%s\n' "$2") 2>/dev/null
}

# --- Extract the human-prose content for this tool call -----------------------
content=""
target=""
case "$tool" in
  Write)
    content=$(printf '%s' "$input" | jq -r '.tool_input.content // empty' 2>/dev/null)
    target=$(printf '%s' "$input" | jq -r '.tool_input.file_path // "file"' 2>/dev/null)
    # Overwrite: judge only lines added vs disk. New files: judge all content.
    [ -f "$target" ] && content=$(added_lines "$(cat "$target")" "$content")
    ;;
  Edit)
    target=$(printf '%s' "$input" | jq -r '.tool_input.file_path // "file"' 2>/dev/null)
    # Per old/new pair, judge only lines added vs old_string.
    # base64 keeps embedded newlines intact across the loop.
    pairs=$(printf '%s' "$input" | jq -r '
      ([{o:(.tool_input.old_string // ""), n:(.tool_input.new_string // "")}]
        + [(.tool_input.edits // [])[] | {o:(.old_string // ""), n:(.new_string // "")}])
      | map(select(.n != ""))
      | .[] | (.o | @base64) + ":" + (.n | @base64)' 2>/dev/null)
    content=""
    while IFS=':' read -r o64 n64; do
      [ -n "$n64" ] || continue
      added=$(added_lines "$(printf '%s' "$o64" | base64 -d 2>/dev/null)" \
                          "$(printf '%s' "$n64" | base64 -d 2>/dev/null)")
      [ -n "$added" ] && content="${content}${content:+$'\n'}${added}"
    done <<< "$pairs"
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
    elif printf '%s' "$cmd" | grep -qP 'gh\s+api\b' && printf '%s' "$cmd" | grep -qP 'pulls/[^ /]+/reviews\b'; then
      # gh api PR review: JSON payload via heredoc to --input -, or --input <file>.
      # Judge the review summary (.body) and each inline comment (.comments[].body).
      target="GitHub PR review"
      delim=$(printf '%s' "$cmd" | grep -oP "<<-?\K['\"]?[A-Za-z_][A-Za-z0-9_]*" | head -1 | tr -d "\"'")
      json=""
      if [ -n "$delim" ]; then
        json=$(printf '%s' "$cmd" | awk -v d="$delim" '
          !inhd && $0 ~ ("<<.*" d) { inhd=1; next }
          inhd && $0 ~ ("^[ \t]*" d "[ \t]*$") { inhd=0; next }
          inhd { print }')
      fi
      if [ -z "$json" ]; then
        f=$(printf '%s' "$cmd" | grep -oP -- '--input[ =]\K\S+')
        [ -n "$f" ] && [ "$f" != "-" ] && [ -f "$f" ] && json=$(cat "$f")
      fi
      content=$(printf '%s' "$json" | jq -r '[.body // empty, (.comments[]?.body // empty)] | join("\n\n")' 2>/dev/null)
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

Calibration: FAIL only on clear, substantial verbosity — padding, restating the diff or
code, hedging, completeness-signaling, redundant sentences, decorative structure. Treat
reversible style choices as PASS: bullets vs prose for a short list, a single parenthetical,
word or clause ordering. If the draft is already tight and your only objection is a stylistic
preference whose opposite you would also accept, answer PASS. When borderline, answer PASS.

Answer with EXACTLY one line: "PASS" or "FAIL: <single specific fix>".

--- CONTENT ---
${content}
EOF

verdict=$(printf '%s' "$prompt" | TERSE_GATE_ACTIVE=1 timeout 45 claude -p --model claude-haiku-4-5-20251001 2>/dev/null) || exit 0

reason=$(printf '%s' "$verdict" | grep -oP '(?<=^FAIL:\s).*' | head -1)

# --- Bounded retries --------------------------------------------------------
# The judge is a non-deterministic LLM: it can FAIL an already-terse draft and
# contradict its own prior fix, which (re-run on each retry) traps the author in
# an unwinnable deny loop. The terseness win is captured by the first one or two
# denies — the author rewrites — so cap consecutive denies per (session, target)
# and then allow. The first-pass bar stays hard; only the spiral is cut.
cap=${TERSE_GATE_MAX_DENIES:-2}
session=$(printf '%s' "$input" | jq -r '.session_id // empty' 2>/dev/null)
state_dir="${XDG_CACHE_HOME:-$HOME/.cache}/le-skills-terse-gate"
key=$(printf '%s\037%s' "$session" "$target" | sha1sum 2>/dev/null | cut -d' ' -f1)
state_file="$state_dir/$key"

if [ -z "$reason" ]; then
  # PASS: clear the counter so a later verbose draft gets full denies again.
  [ -n "$key" ] && rm -f "$state_file" 2>/dev/null
  exit 0
fi

# Stale state (>15 min) means a new artifact, not the same spiral — reset.
count=0
if [ -n "$key" ] && [ -n "$(find "$state_file" -mmin -15 2>/dev/null)" ]; then
  count=$(cat "$state_file" 2>/dev/null)
  case "$count" in ''|*[!0-9]*) count=0 ;; esac
fi

if [ -n "$key" ] && [ "$count" -ge "$cap" ]; then
  rm -f "$state_file" 2>/dev/null   # cap reached: allow through and reset
  exit 0
fi

[ -n "$key" ] && { mkdir -p "$state_dir" 2>/dev/null; printf '%s' "$((count + 1))" > "$state_file" 2>/dev/null; }

jq -n --arg r "$reason" '{
  hookSpecificOutput: {
    hookEventName: "PreToolUse",
    permissionDecision: "deny",
    permissionDecisionReason: ("Terse-writing gate — \($r). Rewrite tersely (see le-skills:terse-writing) and retry.")
  }
}'
exit 0
