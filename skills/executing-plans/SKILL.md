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
4. Mark as completed

### Step 3: Complete Development

After all tasks complete and verified, complete the branch:
- Tidy history with le-skills:cleaning-up-commit-history
- In an interactive environment, run le-skills:requesting-human-review before opening a PR
- Open the PR with le-skills:github-pull-requests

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
- **le-skills:cleaning-up-commit-history**, **le-skills:requesting-human-review** (interactive), **le-skills:github-pull-requests** - Complete development after all tasks
