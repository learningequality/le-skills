---
name: writing-plans
description: Use when you have a spec or requirements for a multi-step task, before touching code
---

# Writing Plans

## Overview

A plan records the decisions an implementer would otherwise have to make blind, and nothing they can work out from the code. It is read by a human reviewing the approach and by a capable implementer — often a fresh session with no memory of yours — who can read the codebase for themselves.

**Announce at start:** "I'm using the writing-plans skill to create the implementation plan."

**Context:** If working in an isolated worktree, it should have been created via the `using-worktrees` skill at execution time.

**Save plans to:** `.plans/YYYY-MM-DD-<feature-name>.md`
- (User preferences for plan location override this default)

## Build the Plan Incrementally — One Task at a Time

**HARD REQUIREMENT.** Draft and present the plan to the user **one task at a time**, in the chat, and get their confirmation or redirection before moving to the next task. Do NOT compose the whole plan and write the file in one pass.

The mechanism is the point. Presenting task-by-task is what exposes the decomposition and each task's decisions — the file split, a chosen approach, a specific function or call — while the user can still cheaply redirect them. A finished plan file moves the conversation to "review this artifact" instead of "shape this work," and anchors everyone to your framing. Producing the artifact efficiently is not the goal; producing one the user steered is.

**Flow:**
1. Present the decomposition first — the ordered task list (titles + one-line purpose each). Get the breakdown confirmed before drafting task bodies.
2. For each task: draft it → present it in the chat → wait for confirmation or changes → only then the next task.
3. Write the `.plans/` file ONLY after every task is confirmed. The Review Gate below edits that assembled file; it does NOT replace per-task presentation.

This holds regardless of how much context you have from brainstorming, how well you understand the design, or what the user said. "Just write it, I trust you" / "no need to check in" authorizes you to handle the *mechanics* — it does not authorize composing the plan without showing the decomposition and tasks as they form. Only an explicit "write the entire plan in one pass without stopping" overrides this; never assume that for the user.

**Violating the letter of this rule is violating the spirit of it.**

### Rationalization Red Flags — STOP

| Thought | Reality |
|---------|---------|
| "I have the whole design in my head, so one pass is efficient" | Efficiency isn't the goal — steerability is. One-pass writing deletes every redirection point. |
| "I'll write the file, then walk them through it" | A finished file anchors the user to your framing. Present each task BEFORE it is locked in, not after. |
| "The user said 'I trust you' / 'just get it done' / 'don't check in'" | That authorizes the mechanics, not composing the plan unseen. Present task-by-task anyway. |
| "The user approved everything during brainstorming" | Brainstorming momentum does not transfer to plan authorship. Different task; present incrementally. |
| "This plan is short/simple" | Short plans still have decomposition choices worth seeing. The process is fast when there is little to discuss. |

### Autonomous Execution

When running autonomously (no interactive user — instructed to run without a user, or `--print` mode), you are both drafter and reviewer. Draft the decomposition, check it (Is each task a reviewable unit? Is the approach the simplest that works?), then write the tasks and review the assembled plan before writing the file.

## Scope Check

If the spec covers multiple independent subsystems, it should have been broken into sub-project specs during brainstorming. If it wasn't, suggest breaking this into separate plans — one per subsystem. Each plan should produce working, testable software on its own.

## What Goes in a Plan

Write down what the implementer cannot recover by reading the code:

- **Decisions** — the approach chosen where there was a real alternative, and why in one clause.
- **Precedents** — the existing file each change follows, and what it settles (the helper it reuses, the test idiom, the pattern).
- **Boundaries** — which files each task owns, so tasks do not collide.
- **Behavior to prove** — what each task's test asserts, or that it has none.
- **Constraints** — exact values from the spec (versions, names, copy) that must not drift.

Everything else — the edit itself, the order of keystrokes, the commands to run, the code the implementer will write — belongs to the implementer. Describe a change in a sentence; include a code block only for logic that is genuinely novel and easy to get wrong.

A plan is sized to its decisions, not to the diff. A change with one decision gets a one-task plan.

## Task Right-Sizing

A task is the smallest unit that carries its own test cycle and is worth a fresh reviewer's gate. Fold setup, configuration, scaffolding and documentation into the task whose deliverable needs them; split only where a reviewer could meaningfully reject one task while approving its neighbor. Each task ends with an independently testable deliverable.

## Tests in the Plan

REQUIRED SUB-SKILL: test-driven-development governs how tests are written; the plan only says which behavior each task proves.

For each task, name the wrong implementation its test would catch. If the only answer is "the literal isn't typed yet" (static copy, a constant, a config entry, a rename), write `Test: none — <reason>`.

Where a task also needs a slow real check — a live run, a model's behavior, a screenshot baseline, manual QA — say its baseline is captured and saved **before** the implementation, so the implementer never has to revert their work to get one.

## Commits Are User-Gated

Plans **mark** logical checkpoints — review boundaries — they do not commit, and they do not prompt for commits. Never write a `git commit` command as a plan step, and never instruct the executor to commit or to ask the user to commit. Whether and when the work becomes commits is the user's decision, made separately and later via composing-commit-history.

## Plan Document

````markdown
# [Feature Name] Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use executing-plans to implement this plan task-by-task. Tick each task's checkbox (`- [x]`) when it is done.

**Goal:** [One sentence describing what this builds]

**Approach:** [2-3 sentences: the decision that shapes the work, and the alternative not taken]

**Spec:** [path to the .specs/ design doc this plan implements, if one exists]

## Global Constraints

[The spec's project-wide requirements, one line each, exact values copied verbatim. Omit the section if there are none.]

## Review Focus

[Up to five inputs or failure modes the spec implies but no task's test exercises, most likely to bite first, one line each: the input and the behavior a reasonable person expects. Add the test for each line to the task that owns the code.]

---

### Task 1: [Deliverable]

- [ ] **[One sentence: what this task delivers]**

**Files:** `path/to/file.py`, `tests/path/to/test_file.py`
**Follows:** `path/to/sibling.py` — [what it settles]
**Test:** [the behavior asserted] (or `none — <reason>`)
**Produces:** [names a later task relies on — only when one does]

[The change, in one to three sentences. Only what the implementer could get wrong without being told.]

**Checkpoint:** review boundary. Marker only — do not commit or prompt to commit.

### Task N: Self-review the produced code

- [ ] **Clean the branch before review**

Read every comment and docstring added across the branch and apply terse-writing: keep only *why*. For each test added, name the wrong implementation it catches; delete any that catch only an untyped literal. Remove unused scaffolding. Run the full suite.

**Checkpoint:** review boundary covering the whole branch.
````

One checkbox per task. The implementer ticks it when the task is done; a plan with twenty checkboxes for one task is a script, not a plan.

## Self-Review

After writing the complete plan, check it against the spec with fresh eyes. This is a checklist you run yourself — not a subagent dispatch.

1. **Coverage:** every spec requirement has a task. Add a task for any that does not.
2. **Decisions only:** delete any line the implementer would work out from the code in a minute — commands to run, expected output, restated file contents, step-by-step edits.
3. **Names agree:** a name one task produces is spelled the same where a later task consumes it.
4. **Precedents named:** every task that adds something with a sibling in the repo names that sibling.
5. **Tests:** each `Test:` line names a behavior; each slow check's baseline is captured before the implementation.
6. **Terseness:** apply terse-writing across the whole plan, code blocks included.

Fix issues inline and move on.

## Verification

After self-review, dispatch [plan-verifier-prompt.md](plan-verifier-prompt.md) as one subagent on the most capable available model — name it explicitly, since an omitted model inherits the session's. It checks the plan's claims, reach and tests against the code; your self-review cannot, because you wrote them. Without a subagent tool, run its four checks yourself as a separate pass and say so.

Sort each finding:

- **A FALSE claim, an unaccounted caller or path, a test that cannot fail:** fix the plan.
- **A decision the request's words point against, or an assumption no one verified:** look for the answer in the request, its linked issues and comments, and the code. Found: apply it as a fix and cite where. Not found, and the answer changes the code: a question for your human partner, proposing the answer the request's words and the code's evidence support, even where that reverses the plan. All such questions go in one message, most consequential first. Autonomous: record each as a blocking open question; never settle it yourself.
- **An unknown that running something would settle** (a probe, a measurement, a build): a task ahead of the work that depends on it, naming what each outcome changes. Not a question.
- **A to-do that changes no code** (a maintainer action, a setting outside the repo): a note in the plan, not a question.
- **A finding you think is wrong:** keep the plan only when you can cite code or text the reviewer could have read. That you intended it is not evidence. A finding that the plan departs from what the request or a maintainer decided is never kept this way: it is a question, proposing what your evidence supports.

One pass: do not re-dispatch after fixing.

## Review Gate

After the plan is verified, hand it to the user for direct editing rather than a prose review loop.

- In an interactive environment, run `local-edit.py < .plans/<filename>.md` (the `requesting-markdown-edit` skill). The plan is a complete, dialogue-built draft at this point, so this is the intended use of that skill.
  - **Exit 0:** write the edited stdout back to the plan file; read the `.edits/` sidecar and address every `**L<n>:**` comment (make the change or ask); re-present for final confirmation.
  - **Exit 2 (cancelled):** ask keep-original / retry / describe-changes.
- **Autonomous/headless execution** (instructed to run without a user, no interactive user, or `--print` mode): skip the editor gate — do not block waiting for input. The self-review above stands in for it; the plan file remains in `.plans/` for later human review (e.g. on the resulting PR).
- If `local-edit.py` is unavailable in an otherwise interactive session, fall back to asking the user to review the plan file in the terminal.

## Execution Handoff

After the user approves the plan, execute it: **REQUIRED SUB-SKILL:** executing-plans.
