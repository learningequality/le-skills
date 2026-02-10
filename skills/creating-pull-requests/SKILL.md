---
name: creating-pull-requests
description: This skill should be used when the user asks to create a pull request, open a PR, submit changes for review, push and create a PR, or monitor CI status after pushing. Covers the full lifecycle: discovering and applying PR templates, building the description section by section, creating the PR via gh CLI, monitoring CI to completion, and diagnosing/fixing CI failures.
---

# Creating Pull Requests

## Scripts

Helper scripts are in `../scripts/` relative to this skill's base directory.
Before running the first script, set PATH:

    export PATH="<base-directory>/../scripts:$PATH"

where `<base-directory>` is the base directory shown when this skill loaded.

## Overview

Create PRs using repository templates and monitor CI to completion. Uses helper scripts for template discovery and CI monitoring.

## Core Workflow

1. **Discover templates** - `gh-get-templates pr`
2. **Fetch template** - `gh-get-templates pr <name>`
3. **Determine base branch** - `gh-get-target-branch <issue>`
4. **Build iteratively** - Section by section following template
5. **Create PR** - `gh pr create --base <branch> --body "$(cat <<'EOF' ... EOF)"`
6. **Monitor CI** - `gh-ci-wait`
7. **Fix failures** - `gh-ci-failures`, `gh-ci-logs`, fix, push, re-monitor

## Template Discovery

```bash
# List available PR templates
gh-get-templates pr

# Fetch template content
gh-get-templates pr default
gh-get-templates pr some_template.md
```

Checks repo first, falls back to org `.github` repo.

**If no template found:** Use minimal Summary + Test plan structure.

## Determine Base Branch

If the PR fixes a specific issue, check whether the issue specifies a target branch:

```bash
# Returns branch name (exit 0) or exits 1 if not specified
gh-get-target-branch <issue-ref>
```

Use the result as `--base` when creating the PR. If no target branch is found, fall back to the repo's default branch.

## Section-by-Section Building

Build the PR body one section at a time. Never compose the entire body in a single pass.

For each template section:
1. Gather context: `git log --oneline main..HEAD`
2. Draft section following template guidance
3. Ask for input if needed, confirm, move to next

## Reviewer-Aware Content

**Help reviewers by anticipating what they check for.**

### UI Changes → Screenshots Required

Detect UI changes by scanning diff for:
- Template files (`.html`, `.jsx`, `.tsx`, `.vue`)
- CSS/styling changes
- Frontend component modifications

**If UI changes detected:**
1. Start dev server if detectable (package.json, manage.py, etc.) OR ask user to start it and provide URL
2. Use `capturing-ui-screenshots` skill to automate capture
3. Include captured assets in PR description using table format (see below)

Don't create PR without screenshots for UI work.

### Screenshot Formatting

Never include screenshots as raw images in the PR body — they render too large. Always use a table to constrain their size.

**Updates to existing UI** — two-column before/after table:

```markdown
| Before | After |
|--------|-------|
| ![Before](url) | ![After](url) |
```

**Updates with multiple states** (e.g. empty, loaded, error) — three-column table with description:

```markdown
| State | Before | After |
|-------|--------|-------|
| Empty list | ![Before empty](url) | ![After empty](url) |
| With items | ![Before items](url) | ![After items](url) |
| Error | ![Before error](url) | ![After error](url) |
```

**Novel UI features** (no prior state to compare) — omit the Before column:

```markdown
| Screenshot |
|------------|
| ![Feature](url) |
```

Or with multiple states:

```markdown
| State | Screenshot |
|-------|------------|
| Default | ![Default](url) |
| Active | ![Active](url) |
```

### Screen Recordings for Interactive Elements

Prefer a video recording over static screenshots when the change involves animations, transitions, drag-and-drop, or multi-step interactions that are hard to convey in a single image.

Use the `capturing-ui-screenshots` skill's `video` command to record, then upload via `upload-to-imgur`.

Include recordings as an embedded video alongside a representative screenshot:

```markdown
| Screenshot | Recording |
|------------|-----------|
| ![Feature](screenshot_url) | <video src="video_url" controls width="400"></video> |
```

### Identifying Risky Areas

Scan the diff and flag areas needing extra review attention:

| Change Type | Why Risky | Flag As |
|-------------|-----------|---------|
| Error handling added/changed | Edge cases, user-facing messages | "Error handling changes in X" |
| Auth/permissions logic | Security implications | "Auth logic modified in X" |
| Database migrations | Data integrity, rollback | "Migration adds/modifies X" |
| API changes | Breaking changes, versioning | "API signature changed in X" |
| External service calls | Failure modes, timeouts | "New external dependency on X" |
| Concurrency/async code | Race conditions | "Async handling in X" |
| Input validation | Security, edge cases | "Validation logic in X" |

**In "Reviewer guidance" section:** List 2-3 specific areas from the diff that warrant careful review, with file:line references.

### What NOT to Include

Keep descriptions focused. Reviewers check code for:
- DRY violations, premature abstraction (they'll see it)
- Code style, readability (they'll see it)
- Test coverage gaps (they'll check)

**Don't duplicate what's visible in the diff.** Focus on context reviewers can't infer: why decisions were made, what was considered and rejected, what's intentionally deferred.

## Creating the PR

```bash
# With target branch from issue (if found)
gh pr create --base <target-branch> --title "Short descriptive title" --body "$(cat <<'EOF'
[Composed body from template sections]
EOF
)"

# Without target branch (uses repo default)
gh pr create --title "Short descriptive title" --body "$(cat <<'EOF'
[Composed body from template sections]
EOF
)"
```

## CI Monitoring

**`gh pr checks` is broken with fine-grained PATs.** Use helper scripts instead.

| Script | Purpose |
|--------|---------|
| `gh-ci-status [branch]` | Check current CI status |
| `gh-ci-wait [branch]` | Poll until CI completes |
| `gh-ci-failures [branch]` | Get failed job details |
| `gh-ci-logs [branch] [lines]` | Get failure logs |

All default to current branch.

```bash
# After push, wait for CI
gh-ci-wait

# If failed
gh-ci-failures
gh-ci-logs
```

## Fixing Failures

```bash
# Simple fix to HEAD
git add . && git commit --amend --no-edit

# Fix for earlier commit
git add {files} && git commit --fixup={sha}
GIT_SEQUENCE_EDITOR=: git rebase --autosquash {base}

# Push and re-monitor
git push --force-with-lease
gh-ci-wait
```

## Common Failures

| Failure | Fix |
|---------|-----|
| Lint/format | Run formatters locally, commit |
| Test failure | Read logs, fix code/test |
| Wrong URL/path | Check actual vs expected in logs |

## Red Flags

- Writing PR body without checking templates first
- Using `gh pr checks` (broken with fine-grained PATs)
- Not linking to related issue
- Not checking issue for target branch before creating PR
- Force pushing without `--force-with-lease`
- Creating PR with UI changes but no screenshots
- Not flagging risky areas (auth, migrations, API changes)
- Describing what's obvious from the diff instead of why
