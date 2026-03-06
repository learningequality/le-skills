#!/bin/bash
# le-skills session initialization
# Runs on SessionStart to set up PATH and inject repo context.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# 1. Add scripts/ to PATH for the session
if [ -n "${CLAUDE_ENV_FILE:-}" ]; then
  echo "export PATH=\"$SCRIPT_DIR:\$PATH\"" >> "$CLAUDE_ENV_FILE"
fi

# 2. Inject repo context (stdout is added to Claude's context)
if git rev-parse --git-dir > /dev/null 2>&1; then
  CURRENT_BRANCH=$(git branch --show-current 2>/dev/null || echo "detached HEAD")

  # Try local ref first (instant), fall back to gh API (one network call)
  DEFAULT_BRANCH=$(git symbolic-ref refs/remotes/origin/HEAD 2>/dev/null || true)
  DEFAULT_BRANCH="${DEFAULT_BRANCH##*/}"
  if [ -z "$DEFAULT_BRANCH" ]; then
    DEFAULT_BRANCH=$(gh api 'repos/{owner}/{repo}' --jq '.default_branch' 2>/dev/null || echo "")
  fi

  if [ -n "$DEFAULT_BRANCH" ] || [ -n "$CURRENT_BRANCH" ]; then
    echo "Repository context: default branch is '${DEFAULT_BRANCH:-unknown}', current branch is '${CURRENT_BRANCH:-detached HEAD}'"
  fi
fi

exit 0
