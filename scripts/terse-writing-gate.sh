#!/bin/bash
# le-skills terse-writing gate (PreToolUse on Bash).
#
# Judges outbound GitHub prose only — gh pr/issue/release bodies and gh api
# PR review submissions — before they are published, forcing a terse rewrite.
# Local writes (Edit/Write, commit messages, markdown files) are not judged:
# the writing skills shape those at draft time, and gating them proved
# disruptive.
#
# The verdict comes from Vale, not an LLM. Each surface has its own config,
# calibrated separately against human-authored content — see the header of
# each vale/*.vale.ini for its measured false-positive rate, and the rule
# files for what evidence promoted them. Because the verdict is
# deterministic, the old retry cap is gone: a denial can always be cleared by
# actually cutting the prose, so releasing after N tries would only let padded
# bodies through.
#
# Contract: ALWAYS exit 0. Blocking is signalled via the JSON payload, not the
# exit code. Any error / missing dependency falls through to "allow" so a
# broken gate never halts editing.

input=$(cat)

# Vibe and Antigravity CLI (agy) send their own payloads. Rewrite each into
# the Claude/Codex shape the rest of the gate reads; deny() and notice_once()
# answer in the caller's own format. Both treat empty stdout as allow.
protocol=claude
if printf '%s' "$input" | jq -e '.toolCall.name? | type == "string"' >/dev/null 2>&1; then
  protocol=agy
  input=$(printf '%s' "$input" | jq -c '{
    tool_name: (if .toolCall.name == "run_command" then "Bash" else .toolCall.name end),
    tool_input: {command: (.toolCall.args.CommandLine // "")},
    cwd: (.toolCall.args.Cwd // .workspacePaths[0]? // ""),
    session_id: (.conversationId // "")
  }' 2>/dev/null) || exit 0
elif printf '%s' "$input" | jq -e '.tool_name | test("^(file_system\\.bash|process\\.start)$")' >/dev/null 2>&1; then
  protocol=vibe
  input=$(printf '%s' "$input" | jq -c '.tool_name = "Bash"' 2>/dev/null) || exit 0
fi

tool=$(printf '%s' "$input" | jq -r '.tool_name // empty' 2>/dev/null)
[ -n "$tool" ] || exit 0

# Autonomous run? Then Claude authored the whole body, so the Summary is the
# gate's to judge rather than reserved for a human author.
autonomous=0
if [ -n "${LE_TERSE_GATE_AUTONOMOUS:-}" ] || [ -n "${GITHUB_AGENT_WORKSPACE:-}" ]; then
  autonomous=1
fi

# --- Content extraction for gh-body commands ----------------------------------
# The gate sees only the STATIC command text, pre shell-expansion. So a heredoc
# body is present verbatim; a -F/--*-file path is usable only when literal; an
# inline -m/--body value is usable only when not a variable or command
# substitution. Each helper echoes "" when its strategy can't read real content,
# and the caller falls through to allow — the gate never judges a fragment the
# shell will rewrite, nor denies content it cannot reliably see.

# Body of the first heredoc in $1 — e.g. gh pr create --body "$(cat <<EOF … EOF)".
# This is the common multi-line path and must be tried first; the naive quote
# parse truncates it.
heredoc_body() {
  local delim
  delim=$(printf '%s' "$1" | grep -oP "<<-?\K['\"]?[A-Za-z_][A-Za-z0-9_]*" | head -1 | tr -d "\"'")
  [ -n "$delim" ] || return 0
  printf '%s' "$1" | awk -v d="$delim" '
    !inhd && $0 ~ ("<<.*" d) { inhd=1; next }
    inhd && $0 ~ ("^[ \t]*" d "[ \t]*$") { inhd=0; next }
    inhd { print }'
}

# Literal value assigned to shell variable $1 earlier in command $2, or empty.
#
# Worth doing because shell state does NOT persist between Bash tool calls: a
# variable a gh command references must have been assigned in that same
# command, or it would expand to nothing and the command would fail. So the
# assignment is always right there in the text the gate can see.
var_value() {
  local v
  v=$(VN="$1" perl -0777 -ne '
    my $n = $ENV{VN};
    # LAST assignment before use wins, matching shell semantics.
    my $val;
    while (/(?:^|[;&|]|\s)\Q$n\E=(\x27([^\x27]*)\x27|"([^"]*)"|([^\s;&|]+))/g) {
      $val = defined($2) ? $2 : defined($3) ? $3 : $4;
    }
    print $val if defined $val;
  ' <<<"$2" 2>/dev/null)
  # A value that is itself dynamic cannot be resolved statically.
  case "$v" in *'$'* | *'`'*) return 0 ;; esac
  printf '%s' "$v"
}

# Contents of the file named by flag-alternation $2 in command $1, resolved
# against cwd $3. A "$VAR" path is resolved from its assignment in the same
# command. Empty when the path is still unresolvable (command substitution,
# glob, ~) or absent — both mean "can't judge → allow". This is the path that
# closes the -F / --body-file bypass.
flag_file() {
  local token path
  token=$(printf '%s' "$1" | grep -oP -- "(?:$2)[ =]\K\S+" | head -1 | tr -d "\"'")
  [ -n "$token" ] || return 0
  # "$VAR" / "${VAR}" -> look up its literal assignment in this same command.
  case "$token" in
    '$'*)
      local name
      name=$(printf '%s' "$token" | sed -e 's/^\${\{0,1\}//' -e 's/}$//')
      case "$name" in *[!A-Za-z0-9_]*) return 0 ;; esac
      token=$(var_value "$name" "$1")
      [ -n "$token" ] || return 0
      ;;
  esac
  case "$token" in *'$'* | *'`'* | '~'* | *'*'*) return 0 ;; esac
  path="$token"
  case "$path" in /*) : ;; *) [ -n "$3" ] && path="$3/$path" ;; esac
  [ -f "$path" ] && cat "$path"
}

# Drop the blocks a publishing pipeline mandates verbatim, which the author
# may not cut. Same rationale as the provenance trailers below: words the
# author cannot remove must not consume the budget they are judged against, or
# the budget is spent before the first sentence of their own.
#
# The list is closed on purpose. A generic "skip every <details>" would turn
# collapsed blocks into a place to hide prose, so each entry names a block the
# autonomous reviewer is *required* to emit:
#
#   - the LLM disclaimer + "How was this generated?" disclosure, appended to
#     every bot review and issue comment (94 prose words, fixed text);
#   - the per-finding ledger a delta review must carry, one status line per
#     prior finding. Only ledger-shaped lines are dropped, so prose written
#     inside that block is still judged.
strip_mandated_blocks() {
  awk '
    # <details> whose summary is a mandated disclosure: drop through </details>.
    /^[[:space:]]*<details><summary>(How was this generated\?|Prior-finding status)<\/summary>/ {
      indetails = 1
      ledger = ($0 ~ /Prior-finding status/)
      next
    }
    indetails && /^[[:space:]]*<\/details>/ { indetails = 0; ledger = 0; next }
    # Inside the ledger only the status lines are boilerplate; anything else
    # is prose the author chose to put there and answers for.
    indetails && ledger && !/^[[:space:]]*(RESOLVED|UNADDRESSED|ACKNOWLEDGED|CONTESTED)([[:space:]]|$)/ { print; next }
    indetails { next }
    # The one-line LLM disclaimer that accompanies the disclosure block.
    /^[[:space:]]*_@[A-Za-z0-9_-]+.s comments are generated by an LLM/ { next }
    { print }
  '
}

# Inline quoted value(s) of flag-alternation $2 in command $1.
#
# A "$VAR" is resolved from its assignment in the same command (shell state
# does not survive between tool calls, so that is the only place it can come
# from). A value carrying command substitution, or a variable with no visible
# assignment, yields nothing so the caller allows rather than judging a
# pre-expansion fragment — the bug that false-denied `-m "$(cat <<EOF …)"`
# mid-sentence.
inline_value() {
  TG_FLAGS="$2" perl -0777 -ne '
    my $f = $ENV{TG_FLAGS};
    my $src = $_;

    # Assignments visible in this same command; last one wins, as in the shell.
    my %var;
    while ($src =~ /(?:^|[;&|]|\s)([A-Za-z_]\w*)=(?:\x27([^\x27]*)\x27|"([^"]*)"|([^\s;&|]+))/g) {
      my $v = defined($2) ? $2 : defined($3) ? $3 : $4;
      $var{$1} = $v;
    }

    my @m;
    while ($src =~ /(?:^|\s)(?:$f)[ =]*(?:\x27([^\x27]*)\x27|"((?:\\.|[^"\\])*)")/sg) {
      my $v = defined($1) ? $1 : $2;
      next if $v =~ /\$\(|`/;              # dynamic — unknowable statically
      # Substitute ${NAME} and $NAME from the assignments above.
      my $ok = 1;
      $v =~ s/\$\{([A-Za-z_]\w*)\}|\$([A-Za-z_]\w*)/
                my $n = defined($1) ? $1 : $2;
                if (exists $var{$n}) { $var{$n} } else { $ok = 0; "" }
              /ge;
      next unless $ok;
      next if $v =~ /\$\(|`/;              # a resolved value that is itself dynamic
      push @m, $v;
    }
    print join("\n\n", @m);
  ' <<<"$1" 2>/dev/null
}

# --- Emit a denial ------------------------------------------------------------
# $1 = surface name, $2 = the "- …" lines telling the author what to fix.
deny() {
  local filter='{hookSpecificOutput: {hookEventName: "PreToolUse", permissionDecision: "deny", permissionDecisionReason: $reason}}'
  [ "$protocol" = claude ] || filter='{decision: "deny", reason: $reason}'
  jq -n --arg r "$2" --arg t "$1" \
    '("Terse-writing gate (see the terse-writing skill) — " + $t + ". Fix every item, then retry:\n" + $r + "\nThis check is deterministic: it clears when the prose is actually cut.") as $reason | '"$filter"
  exit 0
}

# --- Extract the human-prose content for this tool call -----------------------
content=""
comment_b64=""
target=""
unreadable_payload=0
case "$tool" in
  Bash)
    cmd=$(printf '%s' "$input" | jq -r '.tool_input.command // empty' 2>/dev/null)
    cwd=$(printf '%s' "$input" | jq -r '.cwd // empty' 2>/dev/null)
    # Each branch tries, in order: heredoc body, a referenced file, then an inline
    # literal value — the first non-empty wins. All three return "" on content the
    # gate can't reliably read (variable, command substitution), so it allows.
    # `gh pr review` must be tested BEFORE the body branch: it is a review, and
    # matching it as a "pr body" would apply the body budget (350) instead of
    # the review budget (200) and run the PR-template section check, which a
    # review has no sections for.
    if printf '%s' "$cmd" | grep -qP 'gh\s+pr\s+review(\s|$)'; then
      target="GitHub PR review"
      content=$(heredoc_body "$cmd")
      [ -n "$content" ] || content=$(flag_file "$cmd" '--body-file' "$cwd")
      [ -n "$content" ] || content=$(inline_value "$cmd" '--body')
    # A standalone comment is neither a body nor a review submission, and no
    # rule has been calibrated against human-authored comments — so it routes
    # to the default config, which cannot deny.
    elif printf '%s' "$cmd" | grep -qP 'gh\s+(pr|issue)\s+comment(\s|$)'; then
      target="GitHub comment"
      content=$(heredoc_body "$cmd")
      [ -n "$content" ] || content=$(flag_file "$cmd" '--body-file' "$cwd")
      [ -n "$content" ] || content=$(inline_value "$cmd" '--body')
    elif printf '%s' "$cmd" | grep -qP 'gh\s+(pr|issue|release)\s+(create|edit)(\s|$)'; then
      target="GitHub $(printf '%s' "$cmd" | grep -oP 'gh\s+\K(pr|issue|release)') body"
      content=$(heredoc_body "$cmd")
      [ -n "$content" ] || content=$(flag_file "$cmd" '--body-file|--notes-file' "$cwd")
      [ -n "$content" ] || content=$(inline_value "$cmd" '--body|--notes')
    elif printf '%s' "$cmd" | grep -qP 'gh\s+api\b' && printf '%s' "$cmd" | grep -qP 'pulls/[^ /]+/reviews\b'; then
      # gh api PR review: JSON payload via heredoc to --input -, or --input <file>.
      target="GitHub PR review"
      json=$(heredoc_body "$cmd")
      [ -n "$json" ] || json=$(flag_file "$cmd" '--input' "$cwd")
      # The summary and each inline comment are judged separately, against
      # their own configs. Pooling them into one budget made anchoring a
      # finding to its line cost summary words, so the cheapest way past this
      # gate was to stop anchoring and fold the findings into the body — the
      # opposite of a good review. A comment is judged by the writing rules;
      # only the summary carries a length budget (see review-comment.vale.ini).
      #
      # One base64 line per comment, so each is measured on its own and a
      # multi-line body survives the loop intact.
      content=$(printf '%s' "$json" | jq -r '.body // empty' 2>/dev/null)
      comment_b64=$(printf '%s' "$json" | jq -r '.comments[]?.body // empty | @base64' 2>/dev/null)
      # A submission whose payload the gate could not read is not "content we
      # cannot judge" — it is the one surface where that reliably means the
      # file was written by the same command, so the gate read the previous
      # contents (or nothing) and the review ships unjudged. 40 of 84 bot
      # submissions took that path. Denying is recoverable in one step, and
      # the message says which step. Deferred to the judging section: an
      # unreadable payload must not block when the gate is inactive anyway.
      if [ -z "$json" ] && printf '%s' "$cmd" | grep -qP '(--method|-X)\s+POST|--input\b'; then
        unreadable_payload=1
      fi
    else
      exit 0
    fi
    ;;
  *)
    exit 0
    ;;
esac

[ -n "$content" ] || [ -n "$comment_b64" ] || [ "$unreadable_payload" = "1" ] || exit 0

# Strip Claude provenance/boilerplate trailers (required by the PR
# conventions) before judging. They are fixed boilerplate, not prose — judging
# them risks a denial that pushes the author to drop the very provenance lines
# they must keep, and their words would count against the body budget.
strip_boilerplate() {
  grep -vP '^\s*(Co-Authored-By:\s*Claude|Claude-Session:|🤖 Generated with|https://claude\.ai/code)' 2>/dev/null \
    | strip_mandated_blocks
}
content=$(printf '%s' "$content" | strip_boilerplate)
[ -n "$content" ] || [ -n "$comment_b64" ] || [ "$unreadable_payload" = "1" ] || exit 0

# Interactively, the Summary is the human author's own words (the
# github-pull-requests skill forbids Claude from writing it), so it is not the
# agent's to trim and its length is not the agent's to answer for. Drop it
# before measuring. Autonomously Claude wrote it, so it counts like any section.
if [ "$autonomous" != "1" ]; then
  case "$target" in
    *body)
      content=$(printf '%s' "$content" | awk '
        /^##[[:space:]]+[Ss]ummary[[:space:]]*$/ { skip=1; next }
        /^##[[:space:]]+/ { skip=0 }
        !skip')
      ;;
  esac
fi

# Skip trivially short content — it cannot be "verbose". Comments are sized
# the same way after decoding, in the judging loop below.
too_short() { [ "$(printf '%s' "$1" | wc -w)" -lt 10 ]; }
too_short "$content" && content=""
[ -n "$content" ] || [ -n "$comment_b64" ] || [ "$unreadable_payload" = "1" ] || exit 0

# --- Judge ------------------------------------------------------------------
# Vale is an external binary, and a plugin manifest cannot declare one — its
# `dependencies` field covers other plugins only. So say so at the moment it
# matters instead of degrading silently: without it the gate allows everything,
# and a user who believed their prose was being checked would never find out.
#
# Once per session, and only when there is prose we would actually have judged,
# so a session that never touches GitHub prose stays quiet. `defer` leaves the
# user's normal permission flow untouched — this warns, it never blocks.
notice_once() {
  local session state_dir marker
  session=$(printf '%s' "$input" | jq -r '.session_id // empty' 2>/dev/null)
  state_dir="${XDG_CACHE_HOME:-$HOME/.cache}/le-skills-terse-gate"
  marker="$state_dir/notice-${session:-nosession}"
  [ -e "$marker" ] && exit 0
  mkdir -p "$state_dir" 2>/dev/null && : > "$marker" 2>/dev/null
  case "$protocol" in
    vibe) jq -n --arg m "$1" '{system_message: $m}'; exit 0 ;;
    # agy's PreToolUse output has no user-facing message field.
    agy) printf 'le-skills: %s\n' "$1" >&2; exit 0 ;;
  esac
  # Codex fails a hook on any permissionDecision but deny; only a Claude Code plugin sets CLAUDE_PLUGIN_ROOT.
  if [ -z "${CLAUDE_PLUGIN_ROOT:-}" ]; then
    jq -n --arg m "$1" '{systemMessage: $m}'
    exit 0
  fi
  jq -n --arg m "$1" '{
    systemMessage: $m,
    hookSpecificOutput: {
      hookEventName: "PreToolUse",
      permissionDecision: "defer"
    }
  }'
  exit 0
}

command -v vale >/dev/null 2>&1 || notice_once \
  "le-skills terse-writing gate is inactive: vale is not installed, so outbound PR and review prose is not being checked. Install it (brew/scoop/apt install vale) or ignore this — nothing is blocked either way."

# One config per surface, because each was calibrated separately against
# human-authored content. PR bodies and reviews have their own length budgets
# and blocking rules; the default config blocks nothing, since no rule has
# been validated for issue or release bodies (see vale/.vale.ini).
ROOT="${CLAUDE_PLUGIN_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." 2>/dev/null && pwd)}"
budget_config=""
case "$target" in
  "GitHub pr body")   config="$ROOT/vale/pr.vale.ini"
                      budget_config="$ROOT/vale/pr-budget.vale.ini" ;;
  "GitHub PR review") config="$ROOT/vale/review.vale.ini" ;;
  *)                  config="$ROOT/vale/.vale.ini" ;;
esac
[ -f "$config" ] || notice_once \
  "le-skills terse-writing gate is inactive: its Vale config is missing from the le-skills install, so outbound prose is not being checked. Nothing is blocked."

# The gate is active from here, so an unjudgeable submission can be refused
# without breaking the "a broken gate never blocks" contract above.
[ "$unreadable_payload" = "1" ] && deny "$target" \
  "- The gate cannot read this review payload, so it cannot judge it. Write the JSON to a literal relative path inside the worktree in one Bash call, then POST it with \`--input <that path>\` in a SEPARATE call. A file written by the same command is read before the command runs, so the gate would judge the wrong bytes."

# Each inline comment is judged on its own config: the writing rules, with no
# length budget. Absent (an older install), comments go unjudged
# rather than falling back to the summary's budget.
comment_config="$ROOT/vale/review-comment.vale.ini"

# --ext=.md so stdin is parsed as Markdown (scopes, headings, lists).
judge() {  # $1 = config; content on stdin
  vale --config "$1" --ext=.md --output=JSON 2>/dev/null \
    | jq -r '[.[][]?] | map("- \(.Message)") | join("\n")' 2>/dev/null
}

alerts=""
[ -n "$content" ] && alerts=$(printf '%s' "$content" | judge "$config")
if [ -n "$content" ] && [ -f "$budget_config" ]; then
  alerts=$(printf '%s\n%s' "$alerts" "$(printf '%s' "$content" | judge "$budget_config")")
fi

if [ -n "$comment_b64" ] && [ -f "$comment_config" ]; then
  while IFS= read -r line; do
    [ -n "$line" ] || continue
    body=$(printf '%s' "$line" | base64 -d 2>/dev/null | strip_boilerplate)
    too_short "$body" && continue
    one=$(printf '%s' "$body" | judge "$comment_config")
    [ -n "$one" ] && alerts=$(printf '%s\n%s' "$alerts" "$one")
  done <<< "$comment_b64"
fi

alerts=$(printf '%s' "$alerts" | grep -v '^[[:space:]]*$' | sort -u)
[ -n "$alerts" ] && [ "$alerts" != "null" ] || exit 0

deny "$target" "$alerts"
