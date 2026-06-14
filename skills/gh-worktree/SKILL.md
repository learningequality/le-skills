---
name: gh-worktree
description: Use when creating, checking out, or removing git worktrees, setting up a bare-repo worktree layout, working on multiple branches or PRs side by side, or isolating feature/agent work in its own working directory. Wraps the gh-worktree CLI; do not use Claude Code's built-in worktree management.
allowed-tools: Bash(gh-worktree:*)
---

# gh-worktree

## Overview

Manage git worktrees through the `gh-worktree` CLI (a `gh` extension by Blaine Jester). It is opinionated toward a **bare-repo layout with worktrees as plain sibling directories** — which keeps every worktree human-discoverable, unlike Claude Code's built-in worktree management (which hides them in an obfuscated subfolder). **Do not use the built-in worktree tooling; use this CLI.**

This skill is a thin command map. Drive the CLI; don't reinvent its behavior with raw `git worktree` plumbing.

## Prerequisite

Requires the `gh-worktree` CLI (Python ≥3.10, depends on `git` and `gh`). Check it's present, install if not:

```bash
command -v gh-worktree || uv tool install gh-worktree
```

(`gh-worktree install --gh-ext` instead registers it as a `gh` extension, invoked as `gh worktree`.)

## On-disk layout

`init` produces:

```
project/
  .bare/          # bare git repository (all git metadata)
  .git            # file: gitdir: ./.bare
  .gh/worktree/   # hooks, templates, config.json
  my-feature/     # worktrees are plain sibling directories
  pr-1234/
```

## Commands

| Task | Command |
|------|---------|
| Set up a project for worktrees | `gh-worktree init <owner/repo> [dest-dir]` |
| New worktree (branch off default, or a base ref) | `gh-worktree create <name> [base_ref]` |
| Worktree from an existing branch or PR | `gh-worktree checkout <branch \| pr-number \| pr-url> [--remote <name>]` |
| Remove a worktree | `gh-worktree remove <name> [--force]` |

Notes:
- `create`/`checkout` normalize the name to alphanumeric-plus-dashes for the directory.
- `checkout` accepts a PR number, a PR URL, or a local branch; `--remote` fetches the latest of a branch.
- `remove` refuses worktrees with unmerged commits unless `--force`.
- `-y/--yes` skips hook-execution prompts (new/modified hooks otherwise ask first).
- Run `gh-worktree <command> -- --help` for full flags.

## When to use vs. not

- **Use** for any worktree lifecycle operation — isolating feature work, reviewing a PR locally, running parallel branches.
- **Do not** fall back to Claude Code's built-in worktree creation; its placement is not human-discoverable.
- For a repo not yet set up with the bare layout, run `init` first (it clones fresh or adapts an existing GitHub repo).

### Red Flags — STOP

| Thought | Reality |
|---------|---------|
| "gh-worktree isn't installed; the built-in worktree tool is right here" | Install it (`uv tool install gh-worktree`) — one command. The built-in's hidden placement is the whole problem we're avoiding. |
| "The built-in EnterWorktree/ExitWorktree is faster / more native" | Speed isn't the tradeoff — discoverability is. Built-in worktrees land in an obfuscated subfolder a human can't find. |
| "The CLI doesn't cover this operation, so I'll use the built-in tool" | The bare-repo + sibling layout is plain git; for anything the CLI doesn't cover, use ordinary git in the worktree directory — never the built-in worktree tooling. |
