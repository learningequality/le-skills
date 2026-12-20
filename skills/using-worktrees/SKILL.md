---
name: using-worktrees
description: Use when creating, checking out, removing or cleaning up git worktrees, setting up a bare-repo worktree layout, working on multiple branches or PRs side by side, or isolating feature/agent work in its own working directory. Wraps the worktrunk (`wt`) CLI; do not use Claude Code's built-in worktree management.
allowed-tools: Bash(wt:*)
---

# Using worktrees

Manage worktrees with worktrunk (`wt`). Never use Claude Code's built-in worktree tooling or `git worktree add`; for anything else `wt` lacks, use plain git.

**Recommend the bare layout.** In a bare layout (`project/.bare`), every worktree is a directory inside `project/`. In a normal checkout, worktrees go beside it as `project.<branch>`, which clutters the parent directory. Never nest them inside a normal checkout: the checkout's linters, test runners and bundlers then scan the nested worktree too. If `project/.git` is a directory, suggest converting once ([below](#bare-layout)); it moves the user's directories, so ask first, and carry on in the normal checkout if they decline. When suggesting it, tell the user why worktrees go in sibling directories and not inside the checkout.

## Rules for every `wt` call

- **Pass `--config <skill-dir>/wt-config.toml`**, where `<skill-dir>` is this skill's base directory. Without it, worktrees land in hidden `project/.bare.<branch>` dirs and no setup hooks run. Don't create a user or project config instead.
- **Run from inside an existing worktree**, not the bare project root.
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

## Bare layout

Convert an existing checkout, with its worktrees:

```bash
python3 <skill-dir>/convert-to-bare.py <project> --dry-run
python3 <skill-dir>/convert-to-bare.py <project> [--keep <worktree>]...
```

- The checkout moves to `project/<branch>`; worktrees beside or inside the project move to `project/<branch>`; others stay put. It then adds a default-branch worktree (`wt switch ^`) if there isn't one.
- It refuses while any process runs inside a directory it would move. Another Claude session working there may not show up, so check with the user. `--keep` leaves a worktree where it is; `--force` converts anyway, and open shells follow their directory.
- Recreate the virtualenvs it lists.

Set up from scratch:

```bash
git clone --bare <url> project/.bare
# create project/.git containing: gitdir: ./.bare
cd project
git config remote.origin.fetch '+refs/heads/*:refs/remotes/origin/*'
git fetch origin
wt switch ^ --no-cd -y
```
