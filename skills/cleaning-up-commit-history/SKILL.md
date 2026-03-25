---
name: cleaning-up-commit-history
description: Use when implementation is complete and commit history contains TDD workflow artifacts, fixup/lint/cleanup commits that should be folded in, or commits that don't represent logical review units
---

# Cleaning Up Commit History

## Overview

Reorganize granular TDD workflow commits into logical review units using `git reset --soft` — no interactive rebase needed.

**Core principle:** Commits should reflect what a **reviewer** wants to see, not the development process that produced them.

## When to Use

Review `git log --oneline <base>..HEAD` and look for:
- TDD red/green commits that should be merged (e.g., "Add failing test" + "Fix implementation")
- Fixup commits from lint, review cleanup, or `/simplify`
- Mixed concerns that should be separate logical commits

**Skip when:** The commit structure already helps a reviewer understand the change. Ask: "Would a reviewer gain context by seeing these as separate commits, or lose context by reviewing them in isolation?"

## Technique: `git reset --soft` + Selective Re-commit

In all commands below, use `origin/<base>` if the base branch has a remote tracking branch, otherwise use `<base>` directly (e.g., `main`).

### 1. Capture baseline diff

```bash
git diff <base>..HEAD > /tmp/before-cleanup.patch
```

### 2. Analyze what you have

```bash
git log --oneline <base>..HEAD
git diff --stat <base>..HEAD
```

Decide on logical groupings (see Grouping Heuristics below).

### 3. Soft reset — all changes become staged

```bash
git reset --soft <base>
```

### 4. Unstage everything, then re-commit in logical groups

```bash
git reset HEAD .
```

**After this step:** modified files appear as unstaged changes, but **new files appear as untracked**. Both `git add <file>` and `git add -p` work on modified files. For untracked files, only `git add <file>` works (`git add -p` requires tracked files with unstaged changes).

Then selectively add and commit:

```bash
git add path/to/model.py path/to/migration.py tests/test_model.py
git commit -m "Add Widget model with migration and tests"

git add path/to/api.py tests/test_api.py
git commit -m "Add Widget API endpoint"
```

For changes within the same **tracked** file that belong to different logical commits, use `git add -p` (patch mode) to stage hunks selectively. This only works for files that existed on the base branch and have modifications — not for newly created files.

### 5. Verify — CRITICAL

```bash
git diff <base>..HEAD > /tmp/after-cleanup.patch
diff /tmp/before-cleanup.patch /tmp/after-cleanup.patch
```

**Diffs must be identical.** If not, abort: `git reflog` shows the pre-reset HEAD — `git reset --hard <sha>` restores it.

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

- Imperative mood ("Add X", not "Added X")
- Match project conventions (`git log --oneline -10` on base branch)
- Describe **what and why**, not the TDD process
- Don't reference old commits or the cleanup

## Recovery

If verification fails or anything goes wrong:

```bash
# Find the pre-reset commit
git reflog

# Restore it
git reset --hard <sha-before-soft-reset>
```

The reflog is your safety net. `git reset --soft` is safe precisely because the reflog preserves the original HEAD.

## Red Flags

- Skipping the baseline diff capture before reset
- Not verifying diff equality after re-committing
- Preserving TDD workflow artifacts as separate commits ("Add failing test for X")
- Forcing multiple commits when a single commit is clearer
- Commit messages that reference the cleanup process
