---
name: executing-plans
description: Use when executing an implementation plan, such as one from writing-plans
---

# Executing Plans

Build the plan yourself, task by task, in this session. The plan made the decisions; you make the edits, prove each task's behavior with a test you watched fail and then pass, and hand the whole branch to one fresh reviewer at the end.

**Announce at start:** "I'm using the executing-plans skill to implement this plan."

## Setup

1. Work in an isolated worktree (le-skills:gh-worktree). Never start on main/master without the user's explicit consent.
2. Read the plan, and the `**Spec:**` it names if there is one. The spec is the authority the plan argues from.
3. Load le-skills:test-driven-development. It governs every task.
4. Read the plan's checkboxes. A ticked task is done — resume at the first unticked one. After a context compaction, re-read the plan and trust its checkboxes and the working tree over your memory.

## Each Task

1. Read the task in full, even one you remember from setup.
2. Read the file named in `Follows:` before writing anything; it settles the idiom.
3. Write the test for the behavior the `Test:` line names, watch it fail on its assertion, then implement. `Test: none` means run the existing suite instead. Where the task names a slow check (live run, screenshot, manual QA), capture its baseline before implementing.
4. Run the task's tests and read the output. A failure is a cause to find (le-skills:systematic-debugging), never a symptom to patch.
5. Tick the task's checkbox (`- [x]`) in the plan.

**Checkpoints raise, they do not pause.** At each one, raise anything unexpected — an unrelated test gone red, a deviation from the plan — and otherwise continue straight into the next task. Do not ask "should I continue?".

**Stop only for:** a conflict between the plan and the spec or the code; an instruction you do not understand; verification that keeps failing; an irreversible, destructive or security-sensitive action; a side effect outside this worktree (a merge, a push to a shared branch, a publish); and completion. When you stop, present the plan text beside what contradicts it and ask which governs. With no interactive human, a stop is a halt plus a clear report.

## Commits Are User-Gated

The work stays in the working tree, never committed and never staged — not after a task, not to "save progress", not in an isolated worktree. Committing is the user's decision, made later via le-skills:composing-commit-history.

## Final Review

After the last task, dispatch [final-reviewer-prompt.md](final-reviewer-prompt.md) as one subagent on the most capable available model — name it explicitly, since an omitted model inherits the session's. Give it the plan path, the spec path, and the plan's Review Focus verbatim. This is the one fresh context the run buys; your own read of the diff does not replace it.

Without a subagent tool, perform that review yourself as a separate pass and say so in your final message: a self-review is weaker, and the user decides whether it is enough.

Re-grade each finding by its effect on a person using the software, not by whether the spec names its trigger. Then:

- **Critical and Important:** fix in ONE pass, each with a test that reproduces it, fails, then passes, and a green full suite after.
- **Minor:** list in your final message; do not fix.
- **A finding you would not fix:** present it with your reasoning and wait.

## Finish

Your final message lists the deferred minors and the reviewer's Declined to Judge items, one per line. Then hand off in order: le-skills:composing-commit-history, le-skills:requesting-human-review (interactive), le-skills:github-pull-requests.

## Red Flags — STOP

| Thought | Reality |
|---------|---------|
| "I remember what Task N says" | You remember a summary. Read the task. |
| "Skip watching the test fail; the change is obvious" | A test you never saw fail proves nothing. |
| "The plan is wrong here, I'll just do the right thing" | Raise it and wait. A deviation you take alone is a decision made in secret. |
| "I'll commit each task to mark progress" | The checkbox marks progress. Commits are the user's. |
| "I read my own diff; the final reviewer is redundant" | Same author, same blind spots. |
| "I'll fix the minors while I'm in there" | The user decides on minors. List them. |
