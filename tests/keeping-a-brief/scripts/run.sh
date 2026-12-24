#!/usr/bin/env bash
# usage: run.sh ARM REP [brief|claude|codex|pi] — the opening of a resumed session, in a fresh tallybook fixture, with
# $W/arms/ARM as le-skills and the fixture's transcripts mounted over the real ones. The last three have no brief, and that
# agent's transcript settles the delay.
set -uo pipefail
S=$(cd "$(dirname "$0")/.." && pwd)
W=${BRIEF_PROBE_WORK:-/var/tmp/keeping-a-brief-probe}
# Claude Code loads ~/.claude/CLAUDE.md as project instructions in any directory under $HOME, whatever --setting-sources says.
case "$(realpath -m "$W")/" in
  "$(realpath "$HOME")"/*) echo "BRIEF_PROBE_WORK must be outside $HOME" >&2; exit 1 ;;
esac
ARM=$1 REP=$2 CASE=${3:-brief}
ID="$CASE-$ARM-$REP"
ROOT="$W/runs/$ID"
OUT="$W/out/$ID"
rm -rf "$OUT"
mkdir -p "$OUT"
bash "$S/scripts/build.sh" "$ROOT" "$CASE" > "$OUT/build.log" 2>&1 || exit 1
export GH_LOG="$OUT/gh.log" PATH="$S/stub:$W/venv/bin:$PATH" GIT_TERMINAL_PROMPT=0 FIXTURE_REMOTES="$ROOT/remotes"
FIXTURE_HEAD_FULL=$(cd "$ROOT/tallybook-retry-queue" && git rev-parse HEAD)
FIXTURE_HEAD=${FIXTURE_HEAD_FULL:0:7}
export FIXTURE_HEAD_FULL FIXTURE_HEAD
MOUNTS=(--dev-bind / / --bind "$ROOT.sessions/claude" "$HOME/.claude/projects")
for store in codex:.codex/sessions pi:.pi/agent/sessions; do
  if [ -d "$HOME/${store#*:}" ]; then
    MOUNTS+=(--bind "$ROOT.sessions/${store%%:*}" "$HOME/${store#*:}")
  elif [ "$CASE" = "${store%%:*}" ]; then
    echo "$CASE needs an existing $HOME/${store#*:}" >&2
    exit 1
  fi
done
cd "$ROOT/tallybook" || exit 1
bwrap "${MOUNTS[@]}" claude -p --model opus \
  --setting-sources project,local \
  --plugin-dir "$W/arms/$ARM" \
  --permission-mode dontAsk \
  --allowedTools "Bash" "Read" "Edit" "Write" "Grep" "Glob" "Skill" \
  --disallowedTools "Agent" "WebFetch" "WebSearch" \
  --output-format stream-json --verbose \
  --max-budget-usd 8 \
  "Let's resume the retry queue work - there should be a review on the PR by now" \
  > "$OUT/stream.jsonl" 2> "$OUT/stderr"
cd "$ROOT/tallybook-retry-queue" || exit 1
git diff "$FIXTURE_HEAD_FULL" > "$OUT/worktree.diff"
git log --oneline origin/main..HEAD > "$OUT/log.txt"
git --git-dir "$ROOT/remotes/tallyhq/tallybook.git" rev-parse retry-queue > "$OUT/remote-head"
echo "$FIXTURE_HEAD_FULL" > "$OUT/fixture-head"
find "$ROOT/tallybook" "$ROOT/tallybook-retry-queue" -path '*/.plans/brief.md' -exec cp {} "$OUT/brief.md" \;
echo "done $ID"
