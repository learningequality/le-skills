---
name: executing-plans
description: Use when you have a written implementation plan to execute in a separate session with review checkpoints
---

# Executing Plans

## Overview

Load plan, review critically, execute all tasks, report when complete.

**Announce at start:** "I'm using the executing-plans skill to implement this plan."

**Note:** This workflow is significantly higher quality on a platform with subagent support (such as Claude Code). If subagents are available, use le-skills:subagent-driven-development instead of this skill.

## The Process

### Step 1: Load and Review Plan
1. Read plan file
2. Review critically - identify any questions or concerns about the plan
3. If concerns: Raise them with your human partner before starting
4. If no concerns: Create TodoWrite and proceed

### Step 2: Execute Tasks

For each task:
1. Mark as in_progress
2. Follow each step exactly (plan has bite-sized steps)
3. Run verifications as specified
4. Stage the task's changes (`git add`) so they are reviewable — do NOT commit (see Commits Are User-Gated)
5. Mark as completed

### Step 3: Complete Development

After all tasks complete and verified, complete the branch:
- Tidy history with le-skills:composing-commit-history
- In an interactive environment, run le-skills:requesting-human-review before opening a PR
- Open the PR with le-skills:github-pull-requests

## Commits Are User-Gated

**HARD REQUIREMENT.** Executing a plan means **staging** each task's work (`git add`) — never committing it. Do not run `git commit` after a task, between tasks, or to "save progress" or "keep history clean." Committing is the user's decision, made later via le-skills:composing-commit-history (or by the user directly). This holds even in an isolated worktree, and even when you are sure the user will want it committed — staging creates the boundary between tasks; authorizing the commit is theirs.

Do not rely on the user having a personal "no auto-commit" preference — this skill enforces it regardless.

**Violating the letter of this rule is violating the spirit of it.**

### Rationalization Red Flags — STOP

| Thought | Reality |
|---------|---------|
| "I'll commit each task to keep the work safe / mark progress" | `git add` keeps it safe and reviewable. Commits are the user's to make. |
| "One commit per task gives cleaner history" | History is composed later via le-skills:composing-commit-history, with the user. Per-task commits pre-empt that decision. |
| "I need a rollback point before the next task" | Staging is your boundary between tasks; you don't need a commit for safety. |
| "The user obviously wants this committed" | An obvious want is not an explicit ask. Stage and let them decide. |
| "It's an isolated worktree, so committing is harmless" | The rule holds everywhere; the worktree doesn't change who authorizes the commit. |

## When to Stop and Ask for Help

**STOP executing immediately when:**
- Hit a blocker (missing dependency, test fails, instruction unclear)
- Plan has critical gaps preventing starting
- You don't understand an instruction
- Verification fails repeatedly

**Ask for clarification rather than guessing.**

**Autonomous/headless execution** (instructed to run without a user, no interactive user, or `--print` mode): there's no human to ask mid-run. Stop and report the blocker clearly rather than guessing or hanging — surface it in your final report (or, if dispatched as a subagent, return a BLOCKED / NEEDS_CONTEXT status). Concerns raised at Step 1 are documented in the report, not used to wait for an answer.

## When to Revisit Earlier Steps

**Return to Review (Step 1) when:**
- Partner updates the plan based on your feedback
- Fundamental approach needs rethinking

**Don't force through blockers** - stop and ask.

## Remember
- Review plan critically first
- Follow plan steps exactly
- Don't skip verifications
- Reference skills when plan says to
- Stop when blocked, don't guess
- Never start implementation on main/master branch without explicit user consent

## Integration

**Required workflow skills:**
- **le-skills:gh-worktree** - Ensures an isolated worktree (via the gh-worktree CLI)
- **le-skills:writing-plans** - Creates the plan this skill executes
- **le-skills:composing-commit-history**, **le-skills:requesting-human-review** (interactive), **le-skills:github-pull-requests** - Complete development after all tasks
