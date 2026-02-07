#!/bin/bash
PLUGIN_DIR="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="$PLUGIN_DIR/scripts:$PATH"

# Allow non-interactive git rebase (e.g. git absorb --and-rebase)
# TUI sequence editors like interactive-rebase-tool don't work in Claude Code's terminal
export GIT_SEQUENCE_EDITOR=:
