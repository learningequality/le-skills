---
name: using-worktrees
description: Use when creating, checking out, removing or cleaning up git worktrees, setting up a bare-repo worktree layout, working on multiple branches or PRs side by side, or isolating feature/agent work in its own working directory. Wraps the worktrunk (`wt`) CLI; do not use Claude Code's built-in worktree management.
allowed-tools: Bash(wt:*)
---

# Using worktrees

Manage worktrees with worktrunk (`wt`) as sibling directories of a bare repo (`project/.bare`), where a human can find them. Never use Claude Code's built-in worktree tooling; for anything `wt` lacks, use plain git.

## Rules for every `wt` call

- **Pass `--config <skill-dir>/wt-config.toml`**, where `<skill-dir>` is this skill's base directory. Without it, worktrees land in hidden `project/.bare.<branch>` dirs and no setup hooks run. Don't create a user or project config instead.
- **Run from inside an existing worktree**, not the project root.
- **Pass `--no-cd`** and use absolute paths.

## Install

```bash
command -v wt || uv tool install worktrunk==0.83.0
```

Keep the pin and upgrade on purpose.

## Commands

`wt` below means `wt --config <skill-dir>/wt-config.toml`.

| Task | Command |
|------|---------|
| New branch + worktree | `wt switch --create <branch> --base <ref> --no-cd -y` |
| Existing branch | `wt switch <branch> --no-cd -y` |
| PR | `wt switch pr:<N> --no-cd -y` |
| List | `wt list` |
| Remove | `wt remove <b1> <b2> --foreground` |
| Clean up merged | `wt step prune --dry-run`, then `wt step prune --foreground` |

## Setup hooks

Post-start hooks run in the background. To use the worktree straight away, create it with `--no-hooks`, then run them from inside it:

```bash
wt hook post-start --foreground
```

A failed step prints `✗ ... failed`, but `wt` still exits 0. Read the output.

## Prune

- It also deletes merged local branches that have no worktree, and detached worktrees outside the project, such as agent scratchpads. Check the dry-run list. If anything listed should stay, remove the rest by name.
- Don't lower `--min-age`: a new branch with no commits counts as merged.

## Bare layout setup

```bash
git clone --bare <url> project/.bare
# create project/.git containing: gitdir: ./.bare
cd project
git config remote.origin.fetch '+refs/heads/*:refs/remotes/origin/*'
git fetch origin
git worktree add <default-branch> <default-branch>
```
