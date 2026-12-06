---
name: writing-plans
description: Use when you have a spec or requirements for a multi-step task, before touching code
---

# Writing plans

A plan records the decisions an implementer would otherwise make blind, and nothing they can work out from the code. Its reader is a capable implementer in a fresh session who can read the codebase.

Save to `.plans/YYYY-MM-DD-<feature-name>.md` unless told where.

## One task per message

With a person present, build the plan in the chat one task at a time. Never compose the whole plan and present the file.

The person reads a small amount each time, so nothing is skimmed, and each decision (the split, an approach, a file boundary) is still cheap to redirect when they see it. A finished plan file anchors them to your framing and turns shaping the work into reviewing an artifact.

1. Show the decomposition first: the ordered task titles with one line of purpose each. Wait for it to be confirmed.
2. For each task: draft it, show only that task, wait for their answer, revise if they ask, then the next.
3. Write the file only after every task is confirmed.

"Just write it" or a run of approvals does not change this. Only an explicit instruction to write the whole plan in one pass does, and so does running headless: then draft the decomposition, check it, and write the plan.

## What goes in a plan

- **Decisions.** The approach chosen where there was a real alternative, and why in one clause.
- **Precedents.** The existing file each change follows, and what it settles: the helper it reuses, the test idiom, the pattern.
- **Boundaries.** Which files each task owns, so tasks do not collide.
- **Behaviour to prove.** What each task's test asserts, naming the wrong implementation it would catch, or `none — <reason>` for a change with no behaviour. A slow or manual check says its baseline is captured before the implementation.
- **Constraints.** Exact values from the spec (versions, names, copy) that must not drift.

The plan opens with its goal, the approach and the alternative not taken and a `**Spec:**` path when a design doc exists. Each task is one checkbox:

```markdown
### Task 1: [Deliverable]

- [ ] **[One sentence: what this task delivers]**

**Files:** `path/to/file.py`, `tests/path/to/test_file.py`
**Follows:** `path/to/sibling.py` — [what it settles]
**Test:** [the behaviour asserted] (or `none — <reason>`)

[The change, in one to three sentences. Only what the implementer could get wrong without being told.]
```

A task is the smallest unit with its own test and worth its own review; fold setup, scaffolding and docs into the task that needs them. A code block only for logic that is novel and easy to get wrong. A plan is sized to its decisions, not to the diff.

Never write a commit step: commits are the user's.

## Verification

Once the plan is written, dispatch [plan-verifier-prompt.md](plan-verifier-prompt.md) as one subagent on the most capable available model — name it explicitly, since an omitted model inherits the session's. It checks the plan's claims, reach and tests against the code; your own read cannot, because you wrote them. Without a subagent tool, run its four checks yourself as a separate pass and say so.

Sort each finding:

- **A FALSE claim, an unaccounted caller or path, a test that cannot fail:** fix the plan.
- **A decision the request's words point against, or an assumption no one verified:** look for the answer in the request, its linked issues and comments, and the code. Found: apply it as a fix and cite where. Not found, and the answer changes the code: a question for your human partner, proposing the answer the request's words and the code's evidence support, even where that reverses the plan. All such questions go in one message, most consequential first. Autonomous: record each as a blocking open question; never settle it yourself.
- **An unknown that running something would settle** (a probe, a measurement, a build): a task ahead of the work that depends on it, naming what each outcome changes. Not a question.
- **A to-do that changes no code** (a maintainer action, a setting outside the repo): a note in the plan, not a question.
- **A finding you think is wrong:** keep the plan only when you can cite code or text the reviewer could have read. That you intended it is not evidence. A finding that the plan departs from what the request or a maintainer decided is never kept this way: it is a question, proposing what your evidence supports.

One pass: do not re-dispatch after fixing.

## Review

With a person present, offer to open the verified plan for them to edit: `local-edit.py < .plans/<filename>.md`. Exit 0: write the returned text back to the file and address every `**L<n>:**` comment in the `.edits/` sidecar. Exit 2: they cancelled; ask whether to keep it, retry or describe changes. Headless, skip this.

Once they approve, build it task by task. Tick each task's checkbox (`- [x]`) as it is done; after a context compaction, re-read the plan and trust its checkboxes and the working tree over memory.
