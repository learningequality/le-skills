---
name: requesting-human-review
description: Use before pushing, merging, or creating a PR with significant changes. HARD GATE — human review is required, not optional. Also use when a review checkpoint is reached in a plan, or when completing a multi-task implementation. Launches a local web UI for structured human code review with inline comments.
---

# Requesting Human Review

<HARD-GATE>
Before pushing any significant changes, you MUST request human review using this tool. Self-review is not a substitute. Do NOT push, merge, create a PR, or claim work is complete without human review.

**Exception (narrow):** Skip the hard gate ONLY when the user has *explicitly* instructed you to work autonomously — "run without me", "don't wait for review", headless/CI/`--print` mode. Even then you MUST create a PR for async human review instead; never skip review entirely. A user who is busy, said "just get it done," or walked away has NOT given an autonomous instruction. **If you are unsure whether you are autonomous, you are NOT — request review.**
</HARD-GATE>

## Overview

Use `local-review.py` (on the PATH, self-bootstrapping) to launch a GitHub-like diff UI in the browser. The human adds inline comments with severity labels, submits, and the structured review is printed to stdout and saved as a Markdown file. The server exits automatically after submission.

This is not a self-review. This is handing the diff to a human and waiting for their structured feedback.

## When to Use

- **Before pushing, merging, or creating a PR** (mandatory for significant changes)
- Plan says "review checkpoint" or "get review"
- Completing a significant feature or multi-task chunk of work
- After any milestone where the next steps depend on the current work being correct

## When NOT to Use

- Trivial single-line changes the user explicitly approved
- Work the user explicitly said doesn't need review

## How to Invoke

The diff is commits since `merge-base(<git-ref>, HEAD)` plus **staged** changes. Unstaged edits and untracked files are never shown — `git add` exactly the files your work touched before launching, so stray working-tree files stay out of the review.

```bash
git add <files you changed or created>
local-review.py --target <git-ref>

# Examples
local-review.py --target main              # branch commits + staged
local-review.py --target HEAD~5            # last 5 commits + staged
local-review.py --target abc123f           # since a specific commit
local-review.py --target v1.0              # since a tag

# Save review to a specific file
local-review.py --target main -o review.md

# Skip auto-opening browser
local-review.py --target main --no-open
```

### Choosing the Right Target

| Scenario | Target |
|----------|--------|
| Feature branch vs base branch | `--target $(gh-get-target-branch)` |
| Review recent work in a plan | `--target <commit-before-work-started>` |
| Review only staged changes | `--target HEAD` |

**Find the right commit:** `git log --oneline` to identify where the reviewable work begins. For the base branch, use `gh-get-target-branch` (checks issue body for target branch, falls back to repo default).

## What Happens

1. Server starts on an auto-assigned port and opens the browser
2. Human reviews the diff, adds inline comments with severity (blocking, suggestion, nitpick, praise)
3. Human either clicks "Submit Review" OR closes the tab
4. On submit: review is printed to **stdout** and saved to `.reviews/YYYY-MM-DD-HHMMSS.md`; script exits with code 0
5. On cancel (tab closed): stderr says "Review cancelled by user (tab closed)"; script exits with code 2; no `.reviews/` file written
6. Server shuts down

**You must wait for the review to complete and check the exit code.** The process blocks until the human submits or cancels.

**Exit code 2 means the user cancelled.** Do NOT treat absence of comments as approval. Ask the user how to proceed (try again, push without review if they say so explicitly, etc.).

## Processing the Feedback

After the review is submitted, read the output. Comments have severity labels:

| Severity | Meaning | Action |
|----------|---------|--------|
| **blocking** | Must fix before proceeding | Fix immediately, do not continue |
| **suggestion** | Should fix, use judgment | Fix unless you have a strong reason not to |
| **nitpick** | Minor style/preference | Fix if easy, skip if costly |
| **praise** | Positive feedback | No action needed |

### Workflow After Review

1. Read all comments before making any changes
2. Fix **blocking** issues first
3. Address **suggestions** — fix or explain why not
4. Handle **nitpicks** if they're quick
5. Run tests after fixes
6. If there were blocking issues, request another review cycle

## After Review: Addressing Feedback

The submitted review is saved to `.reviews/<timestamp>.md` — `### file:line` (or `file:start-end`) headers with `**[severity]** body` (severities `blocking`/`suggestion`/`nitpick`/`praise`). This artifact is the standard handoff into `responding-to-pr-reviews` (Local-Only Mode), which reads it the same way it reads GitHub PR comments: classify, evaluate before accepting, scope to the diff, fix, verify, then re-surface for another review round.

Use that skill rather than addressing comments ad hoc when there are several items or any blocking ones — its checklist ensures nothing is silently dropped. For a single trivial comment, just fix it.

## Red Flags — You're Skipping Review

- "Tests pass, so it's fine" — tests verify behavior, not design
- "I'll just self-review" — self-review is not human review
- "The user seems busy" — a 2-minute review prevents hours of rework
- "It's obvious what needs to happen next" — obvious to you ≠ obvious to the reviewer
- "I'll get review at the end" — late review means late rework
- "The user said 'just get it done' / walked away, so this is autonomous" — busy or absent ≠ an explicit autonomous instruction; only "run without me" / headless / `--print` counts
- Invoking the autonomous exception but then NOT creating a PR — autonomous means async PR review, never *no* review

If any of these thoughts occur, **stop and run the tool**.
