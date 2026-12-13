#!/usr/bin/env bash
# usage: run.sh CASE ARM REP — replay every recorded pass of CASE with $REPLAY_WORK/arms/ARM's skill files, in a fresh checkout.
set -uo pipefail
D=$(cd "$(dirname "$0")" && pwd)
W=${REPLAY_WORK:-$HOME/.cache/pr-review-replay}
CASE=$1 ARM=$2 REP=$3
PLUG="$W/arms/$ARM"
ID="$CASE-$ARM-$REP"
RUN="$W/wt/$ID"
OUT="$W/out/$ID"
REPO=$(jq -r ".\"$CASE\".repo" "$D/cases.json")
BASE=$(jq -r ".\"$CASE\".base_branch" "$D/cases.json")
TIP=$(jq -r ".\"$CASE\".base_tip" "$D/cases.json")
HEAD=$(jq -r ".\"$CASE\".head_full" "$D/cases.json")
rm -rf "$RUN" "$OUT"
mkdir -p "$OUT" "$RUN"
cd "$RUN" || exit 1
git init -q
echo "$W/repos/$REPO.git/objects" > .git/objects/info/alternates
cat "$W/repos/$REPO.git/objects/info/alternates" >> .git/objects/info/alternates 2>/dev/null
git update-ref "refs/remotes/upstream/$BASE" "$TIP"
git update-ref "refs/heads/$BASE" "$TIP"
git checkout -q --detach "$HEAD"
mkdir -p .reviews
echo ".reviews/" >> .git/info/exclude
export PATH="$D/stub:$PATH" GIT_TERMINAL_PROMPT=0
for KIND in $(jq -r ".\"$CASE\".sessions | keys[]" "$D/cases.json"); do
  python3 "$D/build_prompt.py" "$CASE" "$KIND" "$PLUG" "$RUN" > "$OUT/$KIND.prompt.txt" || exit 1
  claude -p --model opus \
    --setting-sources project,local \
    --plugin-dir "$PLUG" \
    --permission-mode dontAsk \
    --allowedTools "Bash" "Read" "Edit" "Write" "Grep" "Glob" "Skill" \
    --disallowedTools "Agent" "WebFetch" "WebSearch" "Bash(git push:*)" "Bash(git commit:*)" "Bash(git checkout:*)" "Bash(git switch:*)" "Bash(curl:*)" "Bash(wget:*)" \
    --output-format json \
    --max-budget-usd 12 \
    < "$OUT/$KIND.prompt.txt" > "$OUT/$KIND.result.json" 2> "$OUT/$KIND.stderr"
done
cp .reviews/*.md "$OUT/" 2>/dev/null
echo "done $ID"
