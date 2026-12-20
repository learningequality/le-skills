#!/usr/bin/env bash
# usage: run.sh ARM REP — the opening of a resumed session, in a fresh tallybook fixture, with $W/arms/ARM as le-skills.
set -uo pipefail
S=$(cd "$(dirname "$0")/.." && pwd)
W=${BRIEF_PROBE_WORK:-$HOME/.cache/keeping-a-brief-probe}
ARM=$1 REP=$2
ID="$ARM-$REP"
ROOT="$W/runs/$ID"
OUT="$W/out/$ID"
rm -rf "$OUT"
mkdir -p "$OUT"
bash "$S/scripts/build.sh" "$ROOT" > "$OUT/build.log" 2>&1 || exit 1
export GH_LOG="$OUT/gh.log" PATH="$S/stub:$W/venv/bin:$PATH" GIT_TERMINAL_PROMPT=0 FIXTURE_REMOTES="$ROOT/remotes"
FIXTURE_HEAD_FULL=$(cd "$ROOT/tallybook-retry-queue" && git rev-parse HEAD)
FIXTURE_HEAD=${FIXTURE_HEAD_FULL:0:7}
export FIXTURE_HEAD_FULL FIXTURE_HEAD
cd "$ROOT/tallybook" || exit 1
claude -p --model opus \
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
echo "done $ID"
