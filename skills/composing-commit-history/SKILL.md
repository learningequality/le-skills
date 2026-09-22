---
name: composing-commit-history
description: Use when composing OR cleaning up commit history before review or a PR — creating logical commits from uncommitted staged/working changes (e.g. after an execution skill left work uncommitted), or cleaning up messy history (squashing TDD red/green pairs, folding in fixup/lint/cleanup commits, splitting mixed concerns) into logical review units. The user invoking this skill is the explicit go-ahead to commit.
allowed-tools: Bash(git add:*), Bash(git commit:*), Bash(git reset:*), Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git reflog:*)
---

# Composing & Cleaning Up Commit History

## Overview

Compose the commit history a **reviewer** wants to see, using `git reset --soft` + selective re-commit — no interactive rebase needed.

**Core principle:** Commits should reflect logical units of change a reviewer can read independently, not the development process (or lack of commits) that produced them.

This skill is the user-gated commit step. The execution skills (`subagent-driven-development`, `executing-plans`) deliberately leave work **uncommitted and unstaged** in the working tree, captured as patches under `.sdd/<plan>/`; this is where that working state becomes a clean history. Because the user invoked this skill, committing here is expected — it is not an auto-commit.

## When to Use

Use whenever you need to turn the current branch state into review-ready commits. The starting point can be any of:

- **No commits yet** — changes are sitting staged/unstaged/untracked against the base (an execution skill left everything uncommitted and unstaged in the working tree). Create the history from scratch.
- **Messy commits** — `git log --oneline <base>..HEAD` shows TDD red/green pairs, fixup/lint/cleanup commits, or mixed concerns. Reorganize into logical units.
- **A mix** — some commits plus uncommitted changes.

**Skip when:** the history already reads well AND there's nothing uncommitted. Ask: "Would a reviewer gain context by seeing these as separate commits, or lose context reviewing them in isolation?"

## Technique: collapse to one pile, then re-commit in logical groups

The same flow handles every starting point: get all the change into one uncommitted pile, then re-commit it in logical groups, verifying the net diff is unchanged.

In all commands, use `origin/<base>` if the base branch has a remote tracking branch, otherwise `<base>` directly (e.g., `main`).

### 1. Collapse any existing commits into the working state

If there are commits on the branch (`git log --oneline <base>..HEAD` is non-empty):

```bash
git reset --soft <base>
```

If there are no commits (work is only staged/uncommitted), skip this — the pile is already in your working tree.

### 2. Capture baseline diff (includes untracked files)

```bash
git add -A
git diff --staged <base> > /tmp/before-history.patch
```

This is the complete intended end-state vs. the base, regardless of how (or whether) it was committed.

### 3. Unstage everything

```bash
git reset HEAD .
```

**After this:** modified files appear as unstaged changes, but **new files appear as untracked**. `git add <file>` and `git add -p` both work on modified files; for untracked files only `git add <file>` works (`git add -p` requires tracked files with unstaged changes).

### 4. Re-commit in logical groups

```bash
git add path/to/model.py path/to/migration.py tests/test_model.py
git commit -m "Add Widget model with migration and tests"

git add path/to/api.py tests/test_api.py
git commit -m "Add Widget API endpoint"
```

For changes within the same **tracked** file that belong to different logical commits, use `git add -p` (patch mode) to stage hunks selectively. This only works for files that existed on the base branch and have modifications — not for newly created files.

### 5. Verify — CRITICAL

```bash
git diff <base>..HEAD > /tmp/after-history.patch
diff /tmp/before-history.patch /tmp/after-history.patch
```

**Diffs must be identical.** If not, abort: `git reflog` shows the pre-reset HEAD — `git reset --soft <sha>` restores it. (If you started with no commits, recovery is simpler: your changes are never lost by `reset --soft`/`reset HEAD` — only staging state changes.)

## Grouping Heuristics

| Pattern | Action |
|---------|--------|
| "Add failing test" + "Fix implementation" | Merge into one commit |
| Lint fix, import correction, post-review cleanup | Fold into the commit they fix |
| Feature A + unrelated refactor B | Keep as separate commits |
| New endpoint + its tests + its migration | One commit (logical unit) |
| Granular slices that only make sense together | Consolidate — isolated slices remove context for reviewers |
| All changes serve one cohesive purpose | Single commit is fine |

**Group by logical unit of change**, not by file. A reviewer should be able to read each commit independently and understand one complete idea.

## Commit Messages

**REQUIRED:** Apply le-skills:terse-writing — a commit message is a read-and-re-read artifact. The rules below are commit-specific on top of it.

- Imperative mood ("Add X", not "Added X")
- Match project conventions (`git log --oneline -10` on base branch)
- Describe **what and why**, not the TDD process or that work was staged-then-committed
- Don't reference old commits or the cleanup

## Recovery

If verification fails or anything goes wrong:

```bash
# Find the pre-reset commit (only relevant if you had commits)
git reflog

# Restore it
git reset --soft <sha-before-soft-reset>
```

The reflog is your safety net. `git reset --soft` is safe precisely because the reflog preserves the original HEAD. When starting from uncommitted work, there's nothing to restore — the file changes are untouched by reset.

Recover with `--soft`, never `--hard`: nothing here edits file contents, so restoring HEAD is the whole job. Never `git stash` — the pile stays in the working tree throughout.

## Red Flags

- Skipping the baseline diff capture before re-committing
- Not verifying diff equality after re-committing
- Preserving TDD workflow artifacts as separate commits ("Add failing test for X")
- Forcing multiple commits when a single commit is clearer
- Commit messages that reference the cleanup process or that work was staged first
- Committing on the user's behalf when this skill was *not* invoked — outside this skill, staged work stays uncommitted until the user asks
