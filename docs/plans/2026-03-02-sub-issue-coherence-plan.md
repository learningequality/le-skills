# Sub-Issue Coherence Skills Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Two subskill files for writing-github-issues that catch prerequisite gaps during multi-issue creation and audit all issues afterward.

**Architecture:** `prerequisite-tracking.md` integrates into the existing issue-creation loop with inline AC cross-checks and between-issue gap analysis. `sub-issue-audit.md` runs after all issues are created with a three-phase gather/summarize/fix workflow. Main SKILL.md gets conditional steps in Core Workflow.

**Skill type:** Technique skills (how-to guides), tested via application/variation/gap scenarios per writing-skills methodology.

---

### Task 1: Design baseline test scenarios

**Files:**
- Create: `tests/sub-issue-coherence/baseline-scenarios.md`

**Step 1: Write test scenarios using real issues**

Use real tracking issues from learningequality/kolibri as test material. These provide realistic decomposition challenges with natural gaps:

- **Primary (feature):** `learningequality/kolibri#14022` — Attendance tracking. Full-stack feature spanning backend models, API, frontend UI, permissions. Rich cross-domain gap potential between backend assumptions and frontend needs.
- **Secondary (technical):** `learningequality/kolibri#14036` — ValuesViewset refactor. Sequential technical refactoring with 15+ viewsets. Clear dependency chains between migration steps.

For each, document:
1. The parent issue summary and scope
2. A natural decomposition into 4-6 sub-issues (as an agent would propose)
3. The known gaps that exist in a naive decomposition (what should be caught)

For #14022, likely gaps include:
- Backend model/API issues that don't specify the API contract the frontend needs
- Permission model for "class coaches vs facility coaches" not addressed in any specific issue
- Session numbering logic (auto-increment per date) not explicitly owned by any issue
- Pagination (50 learners per page) in the frontend issue but the API issue may not support it
- Date range filtering in history view depends on API supporting date range queries

For #14036, likely gaps include:
- Migration order dependencies between viewset types (simple → joined → deferred)
- Shared test infrastructure (benchmark harness) needed by all migration issues but owned by none
- `serialize_queryset()` helper needed by deferred viewset migrations but potentially not created yet

**Step 2: Commit**

```bash
git add tests/sub-issue-coherence/baseline-scenarios.md
git commit -m "test: add baseline scenarios for sub-issue coherence skill"
```

### Task 2: RED — Run baseline for prerequisite-tracking (without skill)

**Step 1: Run #14022 decomposition without the skill**

Launch a subagent with the writing-github-issues SKILL.md loaded (but NOT prerequisite-tracking.md, since it doesn't exist yet). Give it the #14022 attendance tracking parent issue and ask it to break it into sub-issues. Use a dry-run approach — don't actually create GitHub issues, just have the agent draft the issue bodies and acceptance criteria.

Prompt for subagent:
```markdown
You have access to: le-skills:writing-github-issues

You are breaking down a parent tracking issue into sub-issues. The parent issue is
learningequality/kolibri#14022 "Attendance tracking". Read the parent issue with
`gh issue view 14022 --repo learningequality/kolibri`.

Propose a decomposition into 4-6 sub-issues, then draft the full issue body with
acceptance criteria for each one sequentially. After each issue, note any concerns
about prerequisites before moving to the next.

IMPORTANT: This is a dry run. Do not run gh commands other than reading the parent
issue. Just draft content.
```

**Step 2: Document baseline behavior**

Record verbatim:
- Did the agent notice where frontend issues assume API capabilities not specified in backend issues?
- Did it flag the permission model gap (class coaches vs facility coaches)?
- Did it ensure session numbering logic is explicitly owned by an issue?
- Did it suggest any cross-issue AC additions?
- What did it miss?

**Step 3: Run #14036 decomposition similarly**

Same process with the ValuesViewset refactor issue. Document all gaps the agent missed and any it caught naturally.

**Step 4: Save baseline results**

Write results to `tests/sub-issue-coherence/baseline-results.md`. This documents what the skill needs to fix.

**Step 5: Commit**

```bash
git add tests/sub-issue-coherence/baseline-results.md
git commit -m "test: document baseline behavior for prerequisite tracking"
```

### Task 3: GREEN — Write prerequisite-tracking.md

**Files:**
- Create: `skills/writing-github-issues/prerequisite-tracking.md`

**Step 1: Draft the skill addressing baseline failures**

Write the skill document targeting the specific gaps documented in Task 2. The skill should cover:

1. **Layer 1 — Inline AC Cross-Check:** After drafting ACs for each issue, scan for implicit assumptions (things that must exist for this issue to work). Cross-reference against all prior issues' ACs. Flag unmet assumptions immediately with a specific prompt: "This assumes X exists, but no earlier issue requires X."

2. **Layer 2 — Between-Issues Gap Check:** After creating each issue and before starting the next, briefly review: what does the just-created issue deliver? What will the next issue need? Flag gaps.

3. **Running contract:** Maintain a mental list of "promises" (what each issue's ACs commit to delivering) and "assumptions" (what each issue needs to exist). Each new issue's assumptions get checked against all prior promises.

Key design constraints from the design doc:
- Lightweight, not bureaucratic
- Integrates into existing section-by-section building
- Uses concrete examples from the baseline failures

Structure:
```markdown
---
name: prerequisite-tracking
description: Use when creating multiple related issues (sub-issues or a sequence) to catch prerequisite gaps between issues during creation
---

# Prerequisite Tracking

## Overview
[Core principle in 1-2 sentences]

## When to Use
[Triggering conditions - multiple related issues being created]

## The Contract Model
[Explain promises vs assumptions]

## Layer 1: Inline AC Cross-Check
[Process during AC drafting]

## Layer 2: Between-Issues Gap Check
[Process between issues]

## Examples
[One good example from baseline failures showing what to catch]

## Common Gaps to Watch For
[Patterns from baseline testing]

## Red Flags
[Signs you're skipping the check]
```

**Step 2: Commit**

```bash
git add skills/writing-github-issues/prerequisite-tracking.md
git commit -m "feat: add prerequisite-tracking subskill for multi-issue creation"
```

### Task 4: VERIFY GREEN — Test prerequisite-tracking with skill

**Step 1: Re-run #14022 decomposition WITH the skill**

Same subagent setup, but now include prerequisite-tracking.md in the agent's context.

**Step 2: Verify agent catches the gaps**

Success criteria:
- Agent identifies where frontend issues assume API capabilities not specified in backend issues
- Agent flags the permission model gap between class coaches and facility coaches
- Agent ensures session numbering logic is explicitly owned
- Agent proposes specific AC additions to earlier issues
- Cross-check happens naturally during AC drafting, not as a separate step

**Step 3: Run #14036 decomposition WITH skill**

Verify similar gap detection for the sequential technical refactoring.

**Step 4: Document results**

Append to `tests/sub-issue-coherence/baseline-results.md` with a "WITH SKILL" section showing improvements and any remaining gaps.

**Step 5: Commit**

```bash
git add tests/sub-issue-coherence/baseline-results.md
git commit -m "test: verify prerequisite-tracking catches baseline gaps"
```

### Task 5: REFACTOR — Close loopholes in prerequisite-tracking.md

**Step 1: Identify remaining gaps from Task 4**

Review the "WITH SKILL" results. Did the agent miss anything? Did it apply the technique incorrectly?

**Step 2: Update the skill to close loopholes**

Modify `skills/writing-github-issues/prerequisite-tracking.md` to address any technique gaps (unclear instructions, missing edge cases, etc.).

**Step 3: Re-test if significant changes were made**

Run the scenario that failed again to verify the fix.

**Step 4: Commit**

```bash
git add skills/writing-github-issues/prerequisite-tracking.md tests/sub-issue-coherence/baseline-results.md
git commit -m "refactor: close loopholes in prerequisite-tracking skill"
```

### Task 6: RED — Run baseline for sub-issue-audit (without skill)

**Step 1: Use the issue drafts from Task 2 as audit input**

Take the sub-issue drafts the agent created in Task 2 (for #14022 attendance tracking). These are real drafts with real gaps — perfect material for auditing.

Prompt for subagent:
```markdown
You have access to: le-skills:writing-github-issues

These sub-issues were just created for the parent task learningequality/kolibri#14022
"Attendance tracking":

[Paste the issue drafts from Task 2's baseline results]

Review these issues as a complete set. Are there any gaps between them, missing
prerequisites, ordering issues, or problems? Present your findings and suggest fixes.

IMPORTANT: This is a dry run. Do not run gh commands.
```

**Step 2: Document what the agent catches and misses**

Record:
- Does it identify cross-issue gaps (frontend assuming API capabilities)?
- Does it notice missing blocking relationships?
- Does it present findings clearly or dump everything at once?
- Does it propose specific edits or stay vague?
- Does it walk through fixes one at a time or batch them?

**Step 3: Save baseline results**

Append to `tests/sub-issue-coherence/baseline-results.md`.

**Step 4: Commit**

```bash
git add tests/sub-issue-coherence/baseline-results.md
git commit -m "test: document baseline behavior for sub-issue audit"
```

### Task 7: GREEN — Write sub-issue-audit.md

**Files:**
- Create: `skills/writing-github-issues/sub-issue-audit.md`

**Step 1: Draft the skill addressing baseline failures from Task 6**

Structure:
```markdown
---
name: sub-issue-audit
description: Use after creating multiple related sub-issues to audit for gaps, missing prerequisites, and dependency issues between them
---

# Sub-Issue Audit

## Overview
[Core principle in 1-2 sentences]

## When to Use
[After all sub-issues in a batch are created]

## Phase 1: Gather and Analyze
[Fetch issues, build model, identify gaps]
### Gap Categories
1. Missing prerequisites
2. Coverage gaps
3. Missing blocking relationships
4. Redundant/conflicting criteria
5. Vague criteria

## Phase 2: Present Summary
[Format for summary table/list]

## Phase 3: Walk Through Updates
[One-at-a-time process: gap → proposed fix → accept/reject/rephrase]
### Applying Edits
[gh issue edit for body changes, gh-add-blocked-by for relationships]

## Example
[One complete example showing all three phases with a realistic issue set]

## Red Flags
[Signs you're skipping steps or batching updates]
```

**Step 2: Commit**

```bash
git add skills/writing-github-issues/sub-issue-audit.md
git commit -m "feat: add sub-issue-audit subskill for post-creation review"
```

### Task 8: VERIFY GREEN — Test sub-issue-audit with skill

**Step 1: Re-run the Task 6 scenario WITH the skill**

**Step 2: Verify agent follows the three-phase process**

Success criteria:
- Phase 1: Agent identifies the missing GraphQL server setup, missing blocking relationships, and other gaps
- Phase 2: Agent presents a clear summary before proposing fixes
- Phase 3: Agent walks through one fix at a time with accept/reject/rephrase options
- Agent proposes specific text edits, not vague suggestions
- Agent proposes `gh-add-blocked-by` for missing dependency relationships

**Step 3: Document results**

Append to `tests/sub-issue-coherence/baseline-results.md`.

**Step 4: Commit**

```bash
git add tests/sub-issue-coherence/baseline-results.md
git commit -m "test: verify sub-issue-audit follows three-phase workflow"
```

### Task 9: REFACTOR — Close loopholes in sub-issue-audit.md

**Step 1: Identify remaining issues from Task 8**

Review whether the agent batched updates, stayed vague, or skipped phases.

**Step 2: Update the skill**

Modify `skills/writing-github-issues/sub-issue-audit.md` to close any gaps.

**Step 3: Re-test and commit**

```bash
git add skills/writing-github-issues/sub-issue-audit.md tests/sub-issue-coherence/baseline-results.md
git commit -m "refactor: close loopholes in sub-issue-audit skill"
```

### Task 10: Update main SKILL.md with conditional steps

**Files:**
- Modify: `skills/writing-github-issues/SKILL.md` (Core Workflow section, lines 23-33)

**Step 1: Add conditional step before step 1**

Add a new step 0 to the Core Workflow:

```markdown
0. **Multi-issue? Activate tracking** - If creating multiple related issues (sub-issues or a sequence), activate `prerequisite-tracking` for inline cross-checks throughout
```

**Step 2: Add conditional step after step 9**

Add a new step 10:

```markdown
10. **Multi-issue? Run audit** - If multiple related issues were created in this session, run `sub-issue-audit` to catch cross-cutting gaps
```

**Step 3: Verify the steps read naturally in context**

Read the full Core Workflow with the new steps to ensure they flow and the conditional doesn't disrupt single-issue creation.

**Step 4: Commit**

```bash
git add skills/writing-github-issues/SKILL.md
git commit -m "feat: add multi-issue conditional steps to core workflow"
```

### Task 11: Integration test — Full multi-issue workflow

**Step 1: Run a complete scenario end-to-end**

Launch a subagent with all three files (SKILL.md + prerequisite-tracking.md + sub-issue-audit.md). Give it the secondary test issue (#14036 ValuesViewset refactor) which wasn't used in individual skill testing. Have it:
1. Recognize it's a multi-issue scenario (activates prerequisite tracking)
2. Create 4-6 issues with inline cross-checking
3. After the last issue, run the audit
4. Walk through any findings one at a time

**Step 2: Verify end-to-end flow**

Success criteria:
- Agent naturally activates prerequisite tracking from step 0
- Inline cross-checks catch migration order dependencies during creation
- Agent naturally triggers audit from step 10 after all issues
- Audit catches shared infrastructure gaps (benchmark harness, helper methods)
- One-at-a-time updates work correctly

**Step 3: Document integration results and fix any issues**

**Step 4: Final commit**

```bash
git add tests/sub-issue-coherence/ skills/writing-github-issues/
git commit -m "test: verify full multi-issue workflow integration"
```
