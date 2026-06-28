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

# --- Content extraction for Bash git-commit / gh-body commands ----------------
# The gate sees only the STATIC command text, pre shell-expansion. So a heredoc
# body is present verbatim; a -F/--*-file path is usable only when literal; an
# inline -m/--body value is usable only when not a variable or command
# substitution. Each helper echoes "" when its strategy can't read real content,
# and the caller falls through to allow — the gate never judges a fragment the
# shell will rewrite, nor denies content it cannot reliably see.

# Body of the first heredoc in $1 — e.g. git commit -m "$(cat <<'EOF' … EOF)"
# or gh pr create --body "$(cat <<EOF … EOF)". This is the common multi-line
# path and must be tried first; the naive -m quote parse truncates it.
heredoc_body() {
  local delim
  delim=$(printf '%s' "$1" | grep -oP "<<-?\K['\"]?[A-Za-z_][A-Za-z0-9_]*" | head -1 | tr -d "\"'")
  [ -n "$delim" ] || return 0
  printf '%s' "$1" | awk -v d="$delim" '
    !inhd && $0 ~ ("<<.*" d) { inhd=1; next }
    inhd && $0 ~ ("^[ \t]*" d "[ \t]*$") { inhd=0; next }
    inhd { print }'
}

# Contents of the file named by flag-alternation $2 in command $1, resolved
# against cwd $3. Empty when the path is non-literal (variable, command
# substitution, glob, ~) or absent — both mean "can't judge → allow". This is
# the path that closes the -F / --body-file bypass.
flag_file() {
  local token path
  token=$(printf '%s' "$1" | grep -oP -- "(?:$2)[ =]\K\S+" | head -1 | tr -d "\"'")
  [ -n "$token" ] || return 0
  case "$token" in *'$'* | *'`'* | '~'* | *'*'*) return 0 ;; esac
  path="$token"
  case "$path" in /*) : ;; *) [ -n "$3" ] && path="$3/$path" ;; esac
  [ -f "$path" ] && cat "$path"
}

# Inline quoted value(s) of flag-alternation $2 in command $1, but only when the
# value is a plain literal. A value carrying a variable or command substitution
# returns empty so the caller allows rather than judging a pre-expansion
# fragment — the bug that false-denied `-m "$(cat <<EOF …)"` mid-sentence.
inline_value() {
  TG_FLAGS="$2" perl -0777 -ne '
    my $f = $ENV{TG_FLAGS};
    my @m;
    while (/(?:^|\s)(?:$f)[ =]*(?:\x27([^\x27]*)\x27|"((?:\\.|[^"\\])*)")/sg) {
      my $v = defined($1) ? $1 : $2;
      next if $v =~ /\$\(|`|\$\{|\$[A-Za-z_]/;
      push @m, $v;
    }
    print join("\n\n", @m);
  ' <<<"$1" 2>/dev/null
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
    cwd=$(printf '%s' "$input" | jq -r '.cwd // empty' 2>/dev/null)
    # Each branch tries, in order: heredoc body, a referenced file, then an inline
    # literal value — the first non-empty wins. All three return "" on content the
    # gate can't reliably read (variable, command substitution), so it allows.
    if printf '%s' "$cmd" | grep -qP 'git\s+commit(\s|$)'; then
      # git commit (excludes `git commit-graph`): message from -m/--message, -F/--file.
      target="commit message"
      content=$(heredoc_body "$cmd")
      [ -n "$content" ] || content=$(flag_file "$cmd" '-F|--file' "$cwd")
      [ -n "$content" ] || content=$(inline_value "$cmd" '-m|--message')
    elif printf '%s' "$cmd" | grep -qP 'gh\s+(pr|issue|release)\s+(create|edit|comment|review)(\s|$)'; then
      # gh pr/issue/release body or notes.
      target="GitHub $(printf '%s' "$cmd" | grep -oP 'gh\s+\K(pr|issue|release)') body"
      content=$(heredoc_body "$cmd")
      [ -n "$content" ] || content=$(flag_file "$cmd" '--body-file|--notes-file' "$cwd")
      [ -n "$content" ] || content=$(inline_value "$cmd" '--body|--notes')
    elif printf '%s' "$cmd" | grep -qP 'gh\s+api\b' && printf '%s' "$cmd" | grep -qP 'pulls/[^ /]+/reviews\b'; then
      # gh api PR review: JSON payload via heredoc to --input -, or --input <file>.
      # Judge the review summary (.body) and each inline comment (.comments[].body).
      target="GitHub PR review"
      json=$(heredoc_body "$cmd")
      [ -n "$json" ] || json=$(flag_file "$cmd" '--input' "$cwd")
      content=$(printf '%s' "$json" | jq -r '[.body // empty, (.comments[]?.body // empty)] | join("\n\n")' 2>/dev/null)
    else
      # Heredoc/redirect writing durable prose to a file (e.g. cat <<EOF > NOTES.md).
      # Gate on the DESTINATION, not the command — a markdown or commit-message
      # file is a human-read artifact; a script/data heredoc (`> x.py`, python -c)
      # is not. Closes the `cat <<EOF > msg.md && git commit -F msg.md` bypass.
      dest=$(printf '%s' "$cmd" | grep -oP '(?:>>?|(?:^|\s)tee(?:\s+-a)?\s)\s*\K[^\s|&;<>]+' \
        | tr -d "\"'" | grep -iP '\.(md|markdown|mdx)$|commit[._-]?msg|COMMIT_EDITMSG' | head -1)
      [ -n "$dest" ] || exit 0
      target=$(basename "$dest")
      content=$(heredoc_body "$cmd")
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
