#!/usr/bin/env bash
# usage: snap.sh WORKTREE ARM — copy a le-skills worktree's tracked files to $REPLAY_WORK/arms/ARM.
set -euo pipefail
A=${REPLAY_WORK:-$HOME/.cache/pr-review-replay}/arms/$2
rm -rf "$A"
mkdir -p "$A"
cd "$1"
git ls-files -z | xargs -0 cp --parents -t "$A"
