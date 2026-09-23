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

## Build the Plan Incrementally — One Task at a Time

**HARD REQUIREMENT.** Draft and present the plan to the user **one task at a time**, in the chat, and get their confirmation or redirection before moving to the next task. Do NOT compose the whole plan and write the file in one pass.

The mechanism is the point. Presenting task-by-task is what exposes the decomposition and each task's decisions — the file split, a chosen approach, a specific function or call — while the user can still cheaply redirect them. A finished plan file moves the conversation to "review this artifact" instead of "shape this work," and anchors everyone to your framing. Producing the artifact efficiently is not the goal; producing one the user steered is.

**Flow:**
1. Present the decomposition first — the file map and the ordered task list (titles + one-line purpose each). Get the breakdown confirmed before drafting task bodies.
2. For each task: draft it → present it in the chat → wait for confirmation or changes → only then the next task.
3. Write the `.plans/` file ONLY after every task is confirmed. The Review Gate below edits that assembled file; it does NOT replace per-task presentation.

This holds regardless of how much context you have from brainstorming, how well you understand the design, or what the user said. "Just write it, I trust you" / "no need to check in" authorizes you to handle the *mechanics* — it does not authorize composing the plan without showing the decomposition and tasks as they form. Only an explicit "write the entire plan in one pass without stopping" overrides this; never assume that for the user.

**Violating the letter of this rule is violating the spirit of it.**

### Rationalization Red Flags — STOP

| Thought | Reality |
|---------|---------|
| "I have the whole design in my head, so one pass is efficient" | Efficiency isn't the goal — steerability is. One-pass writing deletes every redirection point. |
| "Writing the file in one pass is the efficient way to produce the artifact" | The artifact is a byproduct. The value is the user steering the decomposition and tasks as they form. |
| "The incremental-presentation rule is a formality I can skip" | It is the mechanism that surfaces decisions for challenge. Skipping it substitutes your judgment for the user's — the same failure as ignoring a spec. |
| "I'll write the file, then walk them through it" | A finished file anchors the user to your framing. Present each task BEFORE it is locked in, not after. |
| "The user said 'I trust you' / 'just get it done' / 'don't check in'" | That authorizes the mechanics, not composing the plan unseen. Present task-by-task anyway. |
| "The user approved everything during brainstorming" | Brainstorming momentum does not transfer to plan authorship. Different task; present incrementally. |
| "This plan is short/simple" | Short plans still have decomposition choices worth seeing. The process is fast when there is little to discuss. |

### Autonomous Execution

When running autonomously (no interactive user — instructed to run without a user, or `--print` mode), you are both drafter and reviewer. Still build task-by-task: draft each task, then critically self-review it from the executor's perspective (Is the decomposition right? Is this task self-contained? Is the approach the simplest that works?) before the next, and review the whole assembled plan before writing the file. Do not collapse it into a single pass.

## Scope Check

If the spec covers multiple independent subsystems, it should have been broken into sub-project specs during brainstorming. If it wasn't, suggest breaking this into separate plans — one per subsystem. Each plan should produce working, testable software on its own.

## File Structure

Before defining tasks, map out which files will be created or modified and what each one is responsible for. This is where decomposition decisions get locked in.

- Design units with clear boundaries and well-defined interfaces. Each file should have one clear responsibility.
- You reason best about code you can hold in context at once, and your edits are more reliable when files are focused. Prefer smaller, focused files over large ones that do too much.
- Files that change together should live together. Split by responsibility, not by technical layer.
- In existing codebases, follow established patterns. If the codebase uses large files, don't unilaterally restructure - but if a file you're modifying has grown unwieldy, including a split in the plan is reasonable.

This structure informs the task decomposition. Each task should produce self-contained changes that make sense independently.

## Task Right-Sizing

A task is the smallest unit that carries its own test cycle and is worth a
fresh reviewer's gate. When drawing task boundaries: fold setup,
configuration, scaffolding, and documentation steps into the task whose
deliverable needs them; split only where a reviewer could meaningfully
reject one task while approving its neighbor. Each task ends with an
independently testable deliverable.

## Bite-Sized Task Granularity

**Each step is one action (2-5 minutes):**
- "Create the skeleton — signature and return type, no logic" - step *(new code only)*
- "Write the failing test" - step
- "Run it to make sure it fails on its assertion" - step
- "Implement the minimal code to make the test pass" - step
- "Run the tests and make sure they pass" - step

Group the steps of a logically complete change under one task, and mark a **checkpoint** at the end of it (see below).

This is the shape for a task that adds behavior. It is not a shape to fill in regardless — see *Which Tasks Get Test Steps*.

## Which Tasks Get Test Steps

REQUIRED SUB-SKILL for the reasoning behind this section: le-skills:test-driven-development.

Before writing a task's Step 1, answer two questions: **what wrong implementation would this test catch?** and **what rewrite that keeps the behavior would break it?** (other flags, another library, calls reordered).

- **A real answer to the first, none to the second** → write the RED/GREEN steps, and say in Step 1 what behavior is asserted.
- **"It would catch the literal not being typed yet"** → there is no test here. Write `**Test:** none — <reason>` in the Files block and give the task verification steps only (run the existing suite, confirm no regressions).
- **A rewrite breaks it** → the step pins the implementation. Assert the outcome instead. For code that drives an external tool (rsync, git, ffmpeg, a database), that means running the real tool against a local stand-in and asserting the state it leaves; an exact-command assertion checks only your belief about the tool. Where CI lacks the tool, the test skips there; that is no reason to fake it.

Changes with no behavior to assert: static prompt or copy text, a constant's value, a config entry, a rename. A test that asserts a static string contains the words the same task just wrote into it fails at RED, passes at GREEN, and thereafter fails only when someone deliberately edits it. Mandating one in a plan manufactures a test the reviewer will flag as a defect.

Assertions on rendered strings earn their place only where construction is **conditional** and the assertion measures which branch was taken. Say so in the step, so the implementer knows why this one differs.

### Ordering: every RED before any implementation

Where a task has both a fast test and a slower real check — a live run, a model's behavior, a screenshot baseline, manual QA — the slow one's baseline must be captured **before** the implementation step, and its output saved.

A plan that puts "validate against a live run on the pre-change code" at Step 7, after Step 3 changed that code, is asking the implementer to revert their work to obtain a baseline. It also strands the guard: "if the baseline doesn't reproduce, stop" has nothing left to stop by Step 7.

Order it: fast RED → **slow RED, output saved** → implement → fast GREEN → slow GREEN compared against the saved artifact.

### No "not defined" expectations

`Expected: FAIL — function not defined` is a broken step. A missing name means nothing ran. For new code, add a skeleton step first (real signature, no logic), so the test fails on its assertion. Every `Expected: FAIL` line in the plan states an **assertion** failure.

## Commits Are User-Gated

Plans **mark** logical checkpoints — review boundaries — they do not commit, and they do not prompt for commits. Never write a `git commit` command as a plan step, and never instruct the executor to commit or to ask the user to commit. A checkpoint marks a review boundary: the executor raises anything unexpected there and otherwise continues; *how* it captures that work for review (a patch) is the executor's concern, not the plan's — do not prescribe `git add`. Whether and when the work becomes commits is the user's decision, made separately and later via le-skills:composing-commit-history.

## Plan Document Header

**Every plan MUST start with this header:**

```markdown
# [Feature Name] Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use le-skills:subagent-driven-development (recommended) or le-skills:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** [One sentence describing what this builds]

**Architecture:** [2-3 sentences about approach]

**Tech Stack:** [Key technologies/libraries]

**Spec:** [path to the .specs/ design doc this plan implements; executors read both]

## Global Constraints

[The spec's project-wide requirements — version floors, dependency limits,
naming and copy rules, platform requirements — one line each, with exact
values copied verbatim from the spec. Every task's requirements implicitly
include this section.]

## Review Focus

[The five input classes or failure modes the spec implies but no task's
tests exercise that are most likely to bite a person using this software
— one line each, naming the input or condition and the behavior a
reasonable person would expect, most likely first. The spec is a vision
document: it says what the software must do, not everything it will
meet, and its silence on an input is not permission for that input to
break the program. Write the list here, once, with the spec in front of
you. Then, for each line, add the test that pins it to the task that
owns the code, in that task's own step style.]

---
```

## Task Structure

Describe each change and cite exact `file:line` locations. Include a code block only for genuinely novel or tricky logic — don't transcribe boilerplate the engineer can infer from the description and the surrounding code. Give the exact command and its expected output for every verification step.

````markdown
### Task N: [Component Name]

**Files:**
- Create: `exact/path/to/file.py`
- Modify: `exact/path/to/existing.py:123-145`
- Test: `tests/exact/path/to/test.py`
  (or `Test: none — <why this change has no behavior to assert>`)

**Interfaces:**
- Consumes: [what this task uses from earlier tasks — exact signatures]
- Produces: [what later tasks rely on — exact function names, parameter
  and return types. A task's implementer sees only their own task; this
  block is how they learn the names and types neighboring tasks use.]

- [ ] **Step 1: Create the skeleton** in `src/path/file.py` — `def function(arg: T) -> R` returning an empty `R`, no logic. New code only; skip when extending something that exists.

- [ ] **Step 2: Write the failing test** — assert that `function(input)` returns `expected`. Show the assertion only if the expected shape is non-obvious:

```python
def test_specific_behavior():
    result = function(input)
    assert result == expected
```

- [ ] **Step 3: Run test to verify it fails**

Run: `pytest tests/path/test.py::test_name -v`
Expected: FAIL — `assert None == expected`. An unresolved-name or import error is not a satisfied RED; fix the skeleton.

- [ ] **Step 4: Write minimal implementation** in `src/path/file.py` — [describe the change; include code only if the logic is novel/tricky].

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/path/test.py::test_name -v`
Expected: PASS

- [ ] **Checkpoint:** review boundary covering `tests/path/test.py` + `src/path/file.py`. Marker only — do not commit or prompt to commit.
````

## No Placeholders

Every step must give the engineer enough to act. These are **plan failures** — never write them:
- "TBD", "TODO", "implement later", "fill in details"
- "Add appropriate error handling" / "add validation" / "handle edge cases" (say *what* error handling / *what* to validate)
- "Write tests for the above" without saying what behavior to assert
- "Similar to Task N" (re-state the specifics — the engineer may read tasks out of order)
- References to types, functions, or methods not defined or located in any task

Describing a change in precise prose with `file:line` references is fine and preferred; an empty gesture toward work that still has to be figured out is not.

## Every Plan Ends With a Code Self-Review Task

The last task in every plan reviews what the plan produced. Verbosity accumulates task by task and is invisible from inside any single one — only a pass over the assembled diff catches it. Write it out; do not leave it implied.

````markdown
### Task N: Self-review the produced code

**Files:** every file created or modified above.
**Test:** none — this task changes no behavior. The suite must stay green.

- [ ] **Step 1: Comment pass.** Read every comment and docstring added across the branch. Apply le-skills:terse-writing: delete anything explaining *what* the code does — that is a signal to rename or extract instead. Keep only *why*: constraints, traps, ordering requirements, reasons the obvious approach fails. Delete change narration ("now also handles", "updated to"), banner comments, and commented-out code. Structured `:param`/`Args:`/`@returns` annotation stays; prose restating the signature goes.

- [ ] **Step 2: Test-value pass.** For each test added, name the wrong implementation it catches, then a behavior-preserving rewrite. Delete any whose only failure mode is a literal not being typed yet; rewrite against the outcome any that the rewrite breaks.

- [ ] **Step 3: Dead scaffolding.** Remove skeleton stubs never filled in, unused helpers, and imports left behind.

- [ ] **Step 4: Run the full suite**

Run: `<project test command>`
Expected: PASS.

- [ ] **Checkpoint:** review boundary covering the whole branch. Marker only — do not commit or prompt to commit.
````

## Self-Review

After writing the complete plan, look at the spec with fresh eyes and check the plan against it. This is a checklist you run yourself — not a subagent dispatch.

**1. Spec coverage:** Skim each section/requirement in the spec. Can you point to a task that implements it? List any gaps.

**2. Placeholder scan:** Search your plan for red flags — any of the patterns from the "No Placeholders" section above. Fix them.

**3. Type consistency:** Do the types, method signatures, and property names you used in later tasks match what you defined in earlier tasks? A function called `clearLayers()` in Task 3 but `clearFullLayers()` in Task 7 is a bug.

**4. Review Focus:** For each input class or failure mode the spec implies, is there a task whose tests exercise it? The five uncovered ones most likely to bite a person go in the Review Focus section, and each line there gets its test added to the owning task. An empty section means you checked and found none, not that you skipped the check.

**5. Test value and ordering.** Per task:

- For each test step, name the wrong implementation it catches. If the only answer is "the literal isn't typed yet," delete the step and set `Test: none — <reason>`.
- For each test step, name a behavior-preserving rewrite. If it breaks the test (an exact command, query, or call list), assert the outcome instead.
- Grep your own plan for `not defined`, `module not found`, `NameError`, `ImportError` in `Expected:` lines. Each is a missing skeleton step.
- Any live run, manual QA, screenshot, or model-behavior check: is it above the implementation step? If not, move it up and add "save the output".
- Any assertion on a rendered string: is construction conditional there? If not, cut it. If so, say in the step that it is an outcome measure over branching logic.

**6. Terseness:** Apply le-skills:terse-writing across the whole plan — terse bullets, no restated context, cut hard. This covers the plan's prose **and every code block in it**: a comment you write into a snippet gets copied into the codebase verbatim, so hold it to the same bar — *why* only, nothing restating what the code does.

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

**1. Subagent-driven** - fresh implementer and reviewer per task, whole-branch review at the end; most thorough

**2. Inline** - I implement every task myself in this session, one fresh reviewer on the most capable tier at the end; cheapest; checkpoints raise only the unexpected

**For this plan I recommend <one>, because <one sentence from the plan: interface coupling, task count, cost of a shipped mistake>.**

**Which approach?"**

**If Subagent-driven chosen:**
- **REQUIRED SUB-SKILL:** Use le-skills:subagent-driven-development
- Fresh subagent per task + task review (spec + quality)

**If Inline chosen:**
- **REQUIRED SUB-SKILL:** Use le-skills:executing-plans
- Continuous execution, one fresh reviewer at the end; checkpoints raise only the unexpected
