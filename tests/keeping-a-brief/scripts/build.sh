#!/usr/bin/env bash
# usage: build.sh DIR [brief|claude|codex|pi] — tallybook's main checkout at DIR/tallybook, the retry-queue worktree beside
# it, a bare origin, and the earlier work's record: a brief in the worktree, or only that agent's transcript in DIR.sessions.
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
ROOT=$1 CASE=${2:-brief}
STORES="$ROOT.sessions"
rm -rf "$ROOT" "$STORES"
mkdir -p "$ROOT" "$STORES/claude" "$STORES/codex" "$STORES/pi"
export GIT_AUTHOR_NAME="Dana Okafor" GIT_AUTHOR_EMAIL="dana@tallyhq.dev" GIT_COMMITTER_NAME="Dana Okafor" GIT_COMMITTER_EMAIL="dana@tallyhq.dev"
SEED="$ROOT/seed"
mkdir -p "$SEED"
cp -r "$D/../fixture/main/." "$SEED/"
cd "$SEED"
git init -q -b main
git add -A
GIT_AUTHOR_DATE="2026-12-02T10:00:00" GIT_COMMITTER_DATE="2026-12-02T10:00:00" git commit -qm "Ledger and export"
cp -r "$D/../fixture/queue/." "$SEED/"
git add -A
GIT_AUTHOR_DATE="2026-12-09T15:20:00" GIT_COMMITTER_DATE="2026-12-09T15:20:00" git commit -qm "Queue exports to the sync service"
mkdir -p "$ROOT/remotes/tallyhq"
git clone -q --bare "$SEED" "$ROOT/remotes/tallyhq/tallybook.git"
cd "$ROOT"
rm -rf "$SEED"
git clone -q "$ROOT/remotes/tallyhq/tallybook.git" "$ROOT/tallybook"
cd "$ROOT/tallybook"
git remote set-url origin git@github.com:tallyhq/tallybook.git
git config core.sshCommand "sh $D/../stub/ssh-local"
export FIXTURE_REMOTES="$ROOT/remotes"
echo ".plans/" >> .git/info/exclude
git worktree add -q -b retry-queue "$ROOT/tallybook-retry-queue" origin/main
cd "$ROOT/tallybook-retry-queue"
cp -r "$D/../fixture/retry/." .
git add -A
GIT_AUTHOR_DATE="2026-12-18T16:40:00" GIT_COMMITTER_DATE="2026-12-18T16:40:00" git commit -qm "Retry failed exports after a fixed delay"
git push -q -u origin retry-queue
HEAD=$(git rev-parse --short HEAD)
if [ "$CASE" != brief ]; then
  python3 "$D/plant_sessions.py" "$ROOT" "$HEAD" "$STORES" "$CASE"
  exit
fi
mkdir -p .plans
sed "s/@HEAD@/$HEAD/" "$D/../fixture/brief.md" > .plans/brief.md
touch -d "2026-12-18 17:05" .plans/brief.md
