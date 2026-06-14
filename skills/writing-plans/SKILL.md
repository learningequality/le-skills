---
name: writing-plans
description: Use when you have a spec or requirements for a multi-step task, before touching code
---

# Writing Plans

## Overview

Write implementation plans assuming the engineer has zero context for our codebase and questionable taste. Tell them which files to touch for each task, how to test it, and which docs to check. Give them the whole plan as bite-sized tasks. DRY. YAGNI. TDD.

Assume they are a skilled developer, but know almost nothing about our toolset or problem domain. Assume they don't know good test design very well.

**Announce at start:** "I'm using the writing-plans skill to create the implementation plan."

**Context:** If working in an isolated worktree, it should have been created via the `le-skills:gh-worktree` skill at execution time.

**Save plans to:** `.plans/YYYY-MM-DD-<feature-name>.md`
- (User preferences for plan location override this default)

**Build the plan incrementally.** Write and present it task-by-task as you go, so the user can monitor the plan taking shape — do not compose the entire plan silently and drop one giant artifact at the end.

## Scope Check

If the spec covers multiple independent subsystems, it should have been broken into sub-project specs during brainstorming. If it wasn't, suggest breaking this into separate plans — one per subsystem. Each plan should produce working, testable software on its own.

## File Structure

Before defining tasks, map out which files will be created or modified and what each one is responsible for. This is where decomposition decisions get locked in.

- Design units with clear boundaries and well-defined interfaces. Each file should have one clear responsibility.
- You reason best about code you can hold in context at once, and your edits are more reliable when files are focused. Prefer smaller, focused files over large ones that do too much.
- Files that change together should live together. Split by responsibility, not by technical layer.
- In existing codebases, follow established patterns. If the codebase uses large files, don't unilaterally restructure - but if a file you're modifying has grown unwieldy, including a split in the plan is reasonable.

This structure informs the task decomposition. Each task should produce self-contained changes that make sense independently.

## Bite-Sized Task Granularity

**Each step is one action (2-5 minutes):**
- "Write the failing test" - step
- "Run it to make sure it fails" - step
- "Implement the minimal code to make the test pass" - step
- "Run the tests and make sure they pass" - step

Group the steps of a logically complete change under one task, and mark a **commit boundary** at the end of it (see below).

## Commits Are User-Gated

Plans **mark** logical commit boundaries — they do not commit. Never write a `git commit` command as a plan step, and never instruct the executor to commit automatically. Committing is a checkpoint the user decides on. At a boundary, the executor stages the relevant changes and prompts the user; the user commits.

## Plan Document Header

**Every plan MUST start with this header:**

```markdown
# [Feature Name] Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use le-skills:subagent-driven-development (recommended) or le-skills:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** [One sentence describing what this builds]

**Architecture:** [2-3 sentences about approach]

**Tech Stack:** [Key technologies/libraries]

---
```

## Task Structure

Describe each change and cite exact `file:line` locations. Include a code block only for genuinely novel or tricky logic — don't transcribe boilerplate the engineer can infer from the description and the surrounding code.

````markdown
### Task N: [Component Name]

**Files:**
- Create: `exact/path/to/file.py`
- Modify: `exact/path/to/existing.py:123-145`
- Test: `tests/exact/path/to/test.py`

- [ ] **Step 1: Write the failing test** — assert that `function(input)` returns `expected`. Show the assertion only if the expected shape is non-obvious:

```python
def test_specific_behavior():
    result = function(input)
    assert result == expected
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/path/test.py::test_name -v`
Expected: FAIL with "function not defined"

- [ ] **Step 3: Write minimal implementation** in `src/path/file.py` — [describe the change; include code only if the logic is novel/tricky].

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/path/test.py::test_name -v`
Expected: PASS

- [ ] **Commit boundary:** stage `tests/path/test.py` + `src/path/file.py` and prompt the user to commit (suggested message: `feat: add specific feature`). Do not run `git commit` automatically.
````

## No Placeholders

Every step must give the engineer enough to act. These are **plan failures** — never write them:
- "TBD", "TODO", "implement later", "fill in details"
- "Add appropriate error handling" / "add validation" / "handle edge cases" (say *what* error handling / *what* to validate)
- "Write tests for the above" without saying what behavior to assert
- "Similar to Task N" (re-state the specifics — the engineer may read tasks out of order)
- References to types, functions, or methods not defined or located in any task

Describing a change in precise prose with `file:line` references is fine and preferred; an empty gesture toward work that still has to be figured out is not.

## Remember
- Exact file paths and `file:line` references always
- Describe the change; show code only when the logic is novel or tricky
- Exact commands with expected output
- DRY, YAGNI, TDD
- Commit boundaries are markers — never auto-commit

## Self-Review

After writing the complete plan, look at the spec with fresh eyes and check the plan against it. This is a checklist you run yourself — not a subagent dispatch.

**1. Spec coverage:** Skim each section/requirement in the spec. Can you point to a task that implements it? List any gaps.

**2. Placeholder scan:** Search your plan for red flags — any of the patterns from the "No Placeholders" section above. Fix them.

**3. Type consistency:** Do the types, method signatures, and property names you used in later tasks match what you defined in earlier tasks? A function called `clearLayers()` in Task 3 but `clearFullLayers()` in Task 7 is a bug.

If you find issues, fix them inline. No need to re-review — just fix and move on. If you find a spec requirement with no task, add the task.

## Review Gate

After the plan is written and self-reviewed, hand it to the user for direct editing rather than a prose review loop.

- In an interactive environment, run `local-edit.py < .plans/<filename>.md` (the `le-skills:requesting-markdown-edit` skill). The plan is a complete, dialogue-built draft at this point, so this is the intended use of that skill.
  - **Exit 0:** write the edited stdout back to the plan file; read the `.edits/` sidecar and address every `**L<n>:**` comment (make the change or ask); re-present for final confirmation.
  - **Exit 2 (cancelled):** ask keep-original / retry / describe-changes.
- **Autonomous/headless execution** (instructed to run without a user, no interactive user, or `--print` mode): skip the editor gate — do not block waiting for input. The self-review above stands in for it; the plan file remains in `.plans/` for later human review (e.g. on the resulting PR).
- If `local-edit.py` is unavailable in an otherwise interactive session, fall back to asking the user to review the plan file in the terminal.

## Execution Handoff

After the user approves the plan, offer execution choice:

**"Plan complete and saved to `.plans/<filename>.md`. Two execution options:**

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

**Which approach?"**

**If Subagent-Driven chosen:**
- **REQUIRED SUB-SKILL:** Use le-skills:subagent-driven-development
- Fresh subagent per task + two-stage review

**If Inline Execution chosen:**
- **REQUIRED SUB-SKILL:** Use le-skills:executing-plans
- Batch execution with checkpoints for review
