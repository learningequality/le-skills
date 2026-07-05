#!/bin/bash
# le-skills terse-writing gate (PreToolUse on Bash).
#
# Judges outbound GitHub prose only — gh pr/issue/release bodies and gh api
# PR review submissions — before they are published, forcing a terse rewrite.
# Local writes (Edit/Write, commit messages, markdown files) are not judged:
# the writing skills shape those at draft time, and gating them proved
# disruptive. The rules are loaded verbatim from the terse-writing skill,
# never duplicated here.
#
# Contract: ALWAYS exit 0. Blocking is signalled via the JSON payload, not the
# exit code. Any error / missing dependency / timeout falls through to "allow"
# so a broken gate never halts editing.

# Recursion guard: the judge shells out to `claude`, which must not re-enter.
if [ -n "${TERSE_GATE_ACTIVE:-}" ]; then exit 0; fi

input=$(cat)

tool=$(printf '%s' "$input" | jq -r '.tool_name // empty' 2>/dev/null)
[ -n "$tool" ] || exit 0

# Autonomous run? Then Claude authored the whole body, so the Summary is the gate's to
# judge (not reserved for a human author) and the deny cap is raised to force a tighten.
# Signal: a generic opt-in var, or the coding-agent's preserved workspace var.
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
artifact=""
case "$tool" in
  Bash)
    cmd=$(printf '%s' "$input" | jq -r '.tool_input.command // empty' 2>/dev/null)
    cwd=$(printf '%s' "$input" | jq -r '.cwd // empty' 2>/dev/null)
    # Each branch tries, in order: heredoc body, a referenced file, then an inline
    # literal value — the first non-empty wins. All three return "" on content the
    # gate can't reliably read (variable, command substitution), so it allows.
    if printf '%s' "$cmd" | grep -qP 'gh\s+(pr|issue|release)\s+(create|edit|comment|review)(\s|$)'; then
      # gh pr/issue/release body or notes.
      target="GitHub $(printf '%s' "$cmd" | grep -oP 'gh\s+\K(pr|issue|release)') body"
      # Per-artifact discriminator so the retry counter is scoped to THIS issue/PR/release,
      # not shared across every "GitHub issue body" in the session. Edit → its number;
      # release → its tag; create → its (stable-across-rewrites) title. Empty → falls back
      # to type-level keying.
      artifact=$(printf '%s' "$cmd" | grep -oP 'gh\s+(?:pr|issue)\s+edit\s+\K[0-9]+' | head -1)
      [ -n "$artifact" ] || artifact=$(printf '%s' "$cmd" | grep -oP "gh\s+release\s+(?:edit|create)\s+\K[^ \"']+" | head -1)
      [ -n "$artifact" ] || artifact=$(inline_value "$cmd" '--title')
      content=$(heredoc_body "$cmd")
      [ -n "$content" ] || content=$(flag_file "$cmd" '--body-file|--notes-file' "$cwd")
      [ -n "$content" ] || content=$(inline_value "$cmd" '--body|--notes')
    elif printf '%s' "$cmd" | grep -qP 'gh\s+api\b' && printf '%s' "$cmd" | grep -qP 'pulls/[^ /]+/reviews\b'; then
      # gh api PR review: JSON payload via heredoc to --input -, or --input <file>.
      # Judge the review summary (.body) and each inline comment (.comments[].body).
      target="GitHub PR review"
      artifact=$(printf '%s' "$cmd" | grep -oP 'pulls/\K[^ /]+' | head -1)
      json=$(heredoc_body "$cmd")
      [ -n "$json" ] || json=$(flag_file "$cmd" '--input' "$cwd")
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

# Strip Claude provenance/boilerplate trailers (required by the PR
# conventions) before judging. They are fixed boilerplate, not prose — judging
# them risks a FAIL that pushes the author to drop the very provenance lines
# they must keep.
content=$(printf '%s' "$content" | grep -vP '^\s*(Co-Authored-By:\s*Claude|Claude-Session:|🤖 Generated with|https://claude\.ai/code)' 2>/dev/null)
[ -n "$content" ] || exit 0

# Section-aware handling for GitHub bodies (pr/issue/release). AI usage shares process
# (the DEEP framework's Process step), so process description is allowed there. The Summary,
# interactively, is the human author's own words (the github-pull-requests skill forbids
# Claude from writing it): pass it as READ-ONLY context the judge uses to spot restatement
# but never trims. Autonomously, Claude wrote it, so it is judged like any other section.
ai_usage_note=""
summary_context=""
case "$target" in
  *body)
    # AI-usage disclosure is protected on every body, but its REQUIRED shape differs by artifact.
    # A PR body accompanies a code change, so its disclosure carries a verification sentence. An
    # issue or release body has nothing to verify — tool + role alone is the complete disclosure,
    # so the gate must NOT demand a verification sentence there (doing so churned honest role-only
    # disclosures and pressured authors to fabricate a verification step).
    ai_usage_common='The "## AI usage" section is REQUIRED DISCLOSURE (the DEEP framework Process step): never flag it for removal, never call its presence padding, and never propose a fix that would drop it. Ordinary process description there is expected, not a violation; design rationale or re-justified decisions there are still padding. '
    case "$target" in
      "GitHub pr body")
        ai_usage_note="${ai_usage_common}If it is loose, the only fix you may propose is reshaping it to two sentences: tool + role, then verification methods. "
        ;;
      *)
        ai_usage_note="${ai_usage_common}Here its complete shape is ONE sentence naming the tool and its role; a second sentence naming verification methods is OPTIONAL and belongs only when the author actually verified something. NEVER flag this section for lacking a verification sentence, and never require a second sentence — a single tool+role sentence is complete. "
        ;;
    esac
    if [ "$autonomous" != "1" ]; then
      # Lift the Summary (heading to next ## heading) out of judged content into context.
      summary=$(printf '%s' "$content" | awk '
        /^##[[:space:]]+[Ss]ummary[[:space:]]*$/ { grab=1; next }
        /^##[[:space:]]+/ { grab=0 }
        grab')
      content=$(printf '%s' "$content" | awk '
        /^##[[:space:]]+[Ss]ummary[[:space:]]*$/ { skip=1; next }
        /^##[[:space:]]+/ { skip=0 }
        !skip')
      [ -n "$summary" ] && summary_context="A human wrote this Summary — treat it as READ-ONLY context. Do NOT propose changes to it. Use it ONLY to detect when a section below restates what the Summary already says:
--- AUTHOR SUMMARY (context only) ---
${summary}
--- END AUTHOR SUMMARY ---
"
    fi
    ;;
esac

# Sonnet, not Haiku: Haiku over-denies clean prose at this bar. Tier alias
# (not a pinned id) so a minor model release does not strand the gate.
model=sonnet
judge_timeout=90
threshold_block='THRESHOLD — judge strictly; every section must be tight. Scan EACH section for padding — restating another section, design rationale that belongs elsewhere, a paragraph cramming multiple points, a bullet bundling multiple checks, "just so you know" context, hedging, or test-count noise. FAIL if ANY section restates another or crams multiple points into one block, OR if two or more sections carry padding. PASS only when every section is tight.'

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

${summary_context}Judge the human prose that follows (content being written to: ${target}).
${ai_usage_note}Code comments and docstrings ARE prose — judge their wording even when the
surrounding code is fine; a verbose comment block inside otherwise-clean code is a FAIL on
that comment.

The test is NOT length. A short draft that makes its point is fine; a long section that is all
signal is fine. Apply one test to every line: does the reader gain information they must act
on, or that they did not already have?

${threshold_block}

PASS prose that earns its place:
- Concrete, new information: measurements, a specific failure mode, a non-obvious consequence.
- Provenance the reader could not infer: how the change arose or was chosen. A brief
  "None — <such a reason>" in References is NEW information — PASS it.
- A WHY the reader needs and cannot get from the diff.
- Reviewer guidance that SYNTHESIZES the diff into a non-obvious invariant, risk, or
  interaction. Naming an invariant or failure mode to check is NOT diff-restatement, even
  though the code is visible.

FAIL prose that pads, by the profile above. The padding patterns:
- A line restates the SAME motivation or facts another section (including the author Summary
  above, if shown) already gave. Topical adjacency is NOT restatement — a note that adds a fact
  the other section lacks still passes.
- Rationale offered where the reader has nothing to act on — "just so you know" detail.
- READABILITY: a paragraph cramming several distinct points behind semicolons/clauses, or a
  bullet bundling several independent checks. This fails even when every point is signal — a
  dense block is hard to read. The fix is to REFORMAT into one terse bullet per idea, not to
  cut; flag it as "split into bullets, one idea each".
- Re-justifying a design decision in a section meant for something else (an AI-usage or
  References section re-arguing an approach whose WHY already appears above).
- Hedging, completeness-signaling, or noise like pasting passing-test counts.

Do NOT fail reversible style choices: bullets vs prose for a short list, a single parenthetical,
clause ordering, a terse "None — <one genuinely-new reason>". When your only objection is a
style preference whose opposite you would also accept, PASS.

Two of these failures are WHOLE-DOCUMENT patterns, not isolated lines: bundled bullets (a
bullet or paragraph packing 2+ ideas) and cross-section restatement (one section repeating
another). You will miss instances of them, and if the author fixes only the ones you name, the
next draft trips on the siblings you skipped — a deny-per-instance loop. So report each such
pattern ONCE as a sweep directive that names it and tells the author to fix every instance,
citing the ones you found as examples — never one bullet per instance:
- Split every bullet OR sentence that bundles 2+ ideas — including a run-on prose sentence and a "X, Y, and Z" list crammed on one line — e.g. «...», «...». Scan the whole draft for the rest.
- Cut cross-section restatement — «Section A» repeats «Section B». Check every section pair.
Report each OTHER issue as its own "- " bullet with a specific fix.

Answer "PASS" on a line by itself when every section is tight. Otherwise answer "FAIL" on the
first line, then the "- " bullets above, covering EVERY issue so the author clears them in one pass.

--- CONTENT ---
${content}
EOF

verdict=$(printf '%s' "$prompt" | TERSE_GATE_ACTIVE=1 timeout "$judge_timeout" claude -p --model "$model" 2>/dev/null) || exit 0

# A FAIL verdict lists every issue as its own "- " bullet; collect them all so the author
# fixes them in one pass. Fall back to a one-line "FAIL: <fix>" judge that skipped the bullets.
if printf '%s' "$verdict" | grep -qiE '^[[:space:]]*FAIL\b'; then
  reason=$(printf '%s' "$verdict" | grep -E '^[[:space:]]*-[[:space:]]+\S')
  [ -n "$reason" ] || reason=$(printf '%s' "$verdict" | grep -oP '(?<=^FAIL:?\s).*' | head -1)
else
  reason=""
fi

# --- Bounded retries --------------------------------------------------------
# The judge is a non-deterministic LLM: it can FAIL an already-terse draft and
# contradict its own prior fix, which (re-run on each retry) traps the author in
# an unwinnable deny loop. The terseness win is captured by the FIRST deny — the
# author rewrites once — so cap denies per (session, target, artifact) and then
# allow. Interactive default is 1: one deny, one rewrite, ship — no single
# artifact is ever rewritten more than once. The first-pass bar stays hard; only
# the repeat on the same artifact is cut. Autonomous runs get a higher cap: no
# human to free, and the agent can iterate to terse.
cap=${TERSE_GATE_MAX_DENIES:-1}
[ "$autonomous" = "1" ] && cap=${TERSE_GATE_MAX_DENIES_AUTONOMOUS:-5}
session=$(printf '%s' "$input" | jq -r '.session_id // empty' 2>/dev/null)
state_dir="${XDG_CACHE_HOME:-$HOME/.cache}/le-skills-terse-gate"
key=$(printf '%s\037%s\037%s' "$session" "$target" "$artifact" | sha1sum 2>/dev/null | cut -d' ' -f1)
state_file="$state_dir/$key"

if [ -z "$reason" ]; then
  # PASS: clear the counter so a later verbose draft gets full denies again.
  [ -n "$key" ] && rm -f "$state_file" 2>/dev/null
  exit 0
fi

# The key is now per-artifact, so a lingering counter can only belong to THIS same
# artifact — no need for a short window to tell artifacts apart. Keep it across a working
# session: retries in bulk work are many minutes apart, and the old 15-min window expired
# mid-session, handing the same issue a fresh deny round. Expire only after it is certainly
# a different sitting.
count=0
if [ -n "$key" ] && [ -n "$(find "$state_file" -mmin -720 2>/dev/null)" ]; then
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
    permissionDecisionReason: ("Terse-writing gate (see le-skills:terse-writing) — fix ALL items below in one pass; an item that says \"every\" / \"whole draft\" means sweep the entire draft for that pattern, not just the cited examples, then retry:\n" + $r)
  }
}'
exit 0
