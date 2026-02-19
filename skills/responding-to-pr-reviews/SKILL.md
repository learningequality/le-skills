---
name: responding-to-pr-reviews
description: Use when addressing code review feedback on a pull request, when a reviewer has requested changes or left comments, or when re-pushing after review. Covers scoping changes to the diff, commit strategy, verification, and reply etiquette.
---

# Responding to PR Reviews

## Scripts

Helper scripts are in the top-level `scripts/` directory (two levels up from this skill).
Before running the first script, set PATH:

    export PATH="SKILL_DIR/../../scripts:$PATH"

where SKILL_DIR is this skill file's parent directory.

## Overview

Address reviewer feedback with scoped, verified changes. The core discipline: **stay within the diff, plan before coding, verify before pushing.**

## Workflow

```dot
digraph respond_to_review {
    rankdir=TB;

    "Review received" [shape=doublecircle];
    "Gather context from PR" [shape=box];
    "Classify comments by type" [shape=box];
    "Plan response for each comment" [shape=box];
    "Any blocking bugs?" [shape=diamond];
    "Write failing test first" [shape=box];
    "Implement fix" [shape=box];
    "Implement change" [shape=box];
    "Run checks" [shape=box];
    "Choose commit strategy" [shape=diamond];
    "git commit --fixup=SHA" [shape=plaintext];
    "New commit" [shape=box];
    "More comments?" [shape=diamond];
    "Rebase and verify" [shape=box];
    "Push and reply" [shape=box];
    "Post revision summary" [shape=box];
    "Done" [shape=doublecircle];
    "STOP: Don't push unverified" [shape=octagon, style=filled, fillcolor=red, fontcolor=white];

    "Review received" -> "Gather context from PR";
    "Gather context from PR" -> "Classify comments by type";
    "Classify comments by type" -> "Plan response for each comment";
    "Plan response for each comment" -> "Any blocking bugs?";
    "Any blocking bugs?" -> "Write failing test first" [label="yes"];
    "Any blocking bugs?" -> "Implement change" [label="no"];
    "Write failing test first" -> "Implement fix";
    "Implement fix" -> "Run checks";
    "Implement change" -> "Run checks";
    "Run checks" -> "STOP: Don't push unverified" [label="failing"];
    "Run checks" -> "Choose commit strategy" [label="passing"];
    "Choose commit strategy" -> "git commit --fixup=SHA" [label="fixes existing commit"];
    "Choose commit strategy" -> "New commit" [label="new behavior or\ncross-cutting change"];
    "git commit --fixup=SHA" -> "More comments?";
    "New commit" -> "More comments?";
    "More comments?" -> "Plan response for each comment" [label="yes"];
    "More comments?" -> "Rebase and verify" [label="no"];
    "Rebase and verify" -> "Push and reply";
    "Push and reply" -> "Post revision summary";
    "Post revision summary" -> "Done";
}
```

## Phase 1: Gather Context

**Scope to the PR. Do not explore the broader codebase.**

```bash
# Get PR metadata — especially baseRefName (target branch)
gh pr view <pr-number> --json baseRefName,headRefName,commits

# Checkout the PR branch
gh pr checkout <pr-number>

# Get the diff — this is your primary context, not file reads
gh pr diff <pr-number>

# Get review comments
gh api repos/{owner}/{repo}/pulls/{pr_number}/comments \
  --jq '.[] | {path, line: .original_line, body: .body[0:500], user: .user.login}'
```

**The diff is your primary context source.** Only read full files when a reviewer's comment requires understanding code outside the changed region. When you do read files, read only the specific function or section relevant to the comment — not the whole file.

### Determine the Correct Base

The target branch is `baseRefName` from the PR metadata. **Read the actual value — do not assume or guess it.** It could be `main`, `develop`, `release-v0.19.x`, or anything else.

```bash
# CORRECT: diff against the PR's actual target branch
gh pr diff <pr-number>
# or
git diff origin/<baseRefName>...HEAD

# WRONG: assuming main
git diff main  # Only correct if baseRefName IS main
```

## Phase 2: Classify and Plan

Before making any changes, classify every review comment and plan your response.

### Comment Classification

| Type | Example | Action |
|------|---------|--------|
| **Blocking bug** | "license is None here" | Write test, then fix |
| **Blocking docs/config** | "should be pnpm, not yarn" | Direct fix |
| **Suggestion (agree)** | "document this limitation" | Implement |
| **Suggestion (disagree)** | "extract this into a helper" | Reply with reasoning |
| **Nitpick** | "could split on colon edge case" | Fix or acknowledge |
| **Question** | "why did you choose X?" | Reply with context |

### Write a Plan

State your plan before implementing. For each comment:
1. What you'll change (or why you won't)
2. Which existing commit it relates to (for commit strategy)
3. What verification you'll run

**For blocking bugs:** Use TDD. Write a failing test that reproduces the bug, then fix it. **REQUIRED SUB-SKILL:** Use `superpowers:test-driven-development` for blocking bugs with testable behavior.

## Phase 3: Implement Changes

Work through comments in priority order: blocking first, then suggestions, then nitpicks.

### Scoping Discipline

For each comment, limit your investigation to:
1. The diff hunk containing the comment
2. The immediate function/method around the commented line
3. Only read additional context if the reviewer explicitly references code outside the diff

**Do NOT:**
- Read all files in the PR to "get oriented"
- Explore the class hierarchy or project structure
- Read test files "to understand patterns"
- Load files that weren't mentioned in the review

### After Each Change: Run Checks

Before moving to the next comment, verify the current change doesn't break anything.

```bash
# Run the project's test suite (scoped if possible)
# Run pre-commit hooks / linting / formatting
# Run type checks if applicable
```

Discover the project's check commands from:
- `package.json` scripts, `Makefile`, `tox.ini`, `pyproject.toml`
- CI config (`.github/workflows/`, `.circleci/`)
- Pre-commit config (`.pre-commit-config.yaml`)

**Run these checks after each logical change, not just once at the end.**

## Phase 4: Commit Strategy

Every change needs a deliberate commit strategy. The question is: **does this fix belong in an existing commit, or is it new work?**

### When to Fixup/Absorb into Existing Commits

Use `--fixup` when the change **corrects something introduced in a specific commit in this PR**:
- Typo in code/docs you wrote in this PR
- Bug in logic you introduced in this PR
- Missing validation in a function you added in this PR
- Reviewer caught an error in your implementation

```bash
# Find which commit introduced the line the reviewer flagged
git log --oneline <baseRefName>..HEAD -- <file>

# Create a fixup commit targeting that commit
git add <files>
git commit --fixup=<sha>
```

### When to Create a New Commit

Use a new commit when the change is:
- New behavior not present in any existing commit (e.g., documenting a limitation)
- Cross-cutting changes spanning multiple existing commits
- Separating concerns the reviewer asked to split out
- Responding to a suggestion that adds something new

```bash
git add <files>
git commit -m "Description of what this adds/changes"
```

### When a Reviewer Asks to Split/Reorganize Commits

If a reviewer asks you to separate some changes into a different commit (e.g., "split the auto-fix changes out"), evaluate the cost:

- **If the files to split are all in one commit**: Use `git reset HEAD~1`, stage in two groups, re-commit. Straightforward.
- **If the files span multiple commits**: This requires a risky full-branch restructure. Decline with reasoning: "Splitting N files across M commits in an N-file PR risks introducing errors. Happy to do it if you feel strongly."
- **Never soft-reset the entire branch** to re-stage everything from scratch.

The guiding principle: **targeted surgery, not full reconstruction.**

### When to Use git absorb

When you have multiple fixups across different commits, `git absorb` can automatically match changes to their correct parent commits:

```bash
git add <files>
git absorb --and-rebase
# Fallback if absorb fails:
GIT_SEQUENCE_EDITOR=: git rebase --autosquash <baseRefName>
```

## Phase 5: Final Verification

Before pushing, verify everything together.

```bash
# Squash fixups into their targets
GIT_SEQUENCE_EDITOR=: git rebase --autosquash <baseRefName>

# Verify the full test suite passes after rebase
# Run the SAME checks CI will run

# Verify the diff is what you expect
git diff <baseRefName>...HEAD --stat

# Verify commit history is clean
git log --oneline <baseRefName>..HEAD
```

**REQUIRED SUB-SKILL:** Use `superpowers:verification-before-completion` — run verification commands and confirm output before claiming work is done.

### Push

```bash
# If you rebased/amended: force-push safely
git push --force-with-lease

# If you only added new commits: regular push
git push
```

### CI Monitoring

```bash
gh-ci-wait
# If failures:
gh-ci-failures
gh-ci-logs
```

## Phase 6: Reply to Review Comments

After pushing, reply to each review comment. Keep replies concise.

| Comment type | Reply format |
|-------------|--------------|
| Blocking (fixed) | "Fixed in `<sha-short>`." or "Fixed — [brief description]." |
| Suggestion (implemented) | "Done — [what you did]." |
| Suggestion (declined) | "[Why not, with technical reasoning]." |
| Nitpick (fixed) | "Fixed." |
| Nitpick (acknowledged) | "Acknowledged — [why leaving as-is]." |
| Question | "[Direct answer with context]." |

### Reply API Endpoint

Use `gh api repos/{owner}/{repo}/pulls/{pr}/comments/{comment_id}/replies -f body="..."` to reply within existing review comment threads.

**Do NOT** use `gh api repos/{owner}/{repo}/pulls/{pr}/reviews` to post replies — this creates separate review events and floods the PR with notifications.

**Don't over-explain.** The commit diff shows what changed. The reply explains _why_ or confirms _done_.

**Too verbose:** "Fixed — added a guard to skip license assignment on nodes where `license` is `None` (i.e., `TopicNode`s). Added test covering the recursive case."
**Right:** "Fixed — guard for None license on TopicNodes. Added test."

## Phase 7: Post Revision Summary

After replying to individual comment threads, post a single summary comment on the PR that gives the reviewer a cohesive overview of all changes made.

**When to post:** Only when you addressed 2 or more review comments. For a single comment, the individual reply is sufficient.

Use `gh pr comment <pr-number> --body "..."` to post the summary as a regular PR comment (not a review event).

### Template

```markdown
## Revision Summary

### Blocking items fixed
- <description> (`<sha-short>`)

### Suggestions addressed
- <description> (`<sha-short>`)

### Declined (with reasoning)
- <description> — <rationale>
```

Omit any section that has no items. Every fixed or addressed item must reference the commit SHA where the change was made.

## Red Flags — STOP and Reconsider

- Reading files not mentioned in the review or diff
- `git diff main` when target branch is not main
- Making changes without running checks after
- Pushing without running the full verification suite
- Creating a new commit for something that should be a fixup
- "I'll run tests at the end" — run them after each change
- Soft-resetting to restructure the entire branch history
- Reading "all affected files" before scoping to specific comments
- Creating new review events (`pulls/{pr}/reviews`) when replying to existing comment threads — use `pulls/{pr}/comments/{comment_id}/replies` instead

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| Diff against `main` instead of target branch | Always read `baseRefName` first |
| Read every file in the PR to "understand context" | Start with `gh pr diff`, read files only as needed per comment |
| All changes in one big new commit | Use `--fixup` for corrections, new commits for new work |
| Verify only at the end | Run checks after each logical change |
| Skip pre-commit/lint/format | Discover and run project checks — not just tests |
| Restructure entire branch to split commits | Use targeted `--fixup` or `git absorb`, not soft-reset |
| Reply with paragraphs | "Fixed in `abc1234`." is usually enough |
| Reply to each comment with a new review event | Use `pulls/{pr}/comments/{comment_id}/replies` to reply within existing threads |
