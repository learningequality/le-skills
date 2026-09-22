---
name: subagent-driven-development
description: Use when executing implementation plans with independent tasks in the current session
---

# Subagent-Driven Development

Execute plan by dispatching a fresh implementer subagent per task, a task review (spec compliance + code quality) after each, and a broad whole-branch review at the end.

**Why subagents:** You delegate tasks to specialized agents with isolated context. By precisely crafting their instructions and context, you ensure they stay focused and succeed at their task. They should never inherit your session's context or history — you construct exactly what they need. This also preserves your own context for coordination work.

**Core principle:** Fresh subagent per task + task review (spec + quality) + broad final review = high quality, fast iteration

**No commits, no staging.** Subagents leave their work in the working tree.
After each task you capture that stage's work as a patch with
`bash scripts/review-package` — the patch is both the durable record of the
stage and the reviewer's read-once view. Commits are the user's call; this
skill never makes them. Patches live in this plan's workspace under
`.sdd/<plan>/` (see Setup): freely editable, excluded from the patch snapshot
so they never pollute a diff, and durable across compaction.

**Narration:** between tool calls, narrate at most one short line — the
ledger and the tool results carry the record.

**Continuous execution:** Do not pause to check in with your human partner
between tasks. Execute all tasks from the plan without stopping. "Should I
continue?" prompts and progress summaries waste their time — they asked you
to execute the plan, so execute it.

**Stop only for these:** a BLOCKED status you cannot resolve; a conflict
between the plan and the spec, or a finding that conflicts with what the plan
requires; a tripped fix-loop breaker; an irreversible, destructive, or
security-sensitive action; a side effect outside this worktree that norms say
you ask about first (a merge, a push to a shared branch, a publish); and
completion. When you stop on a finding, present it beside the plan text that
mandates it and ask which governs. You do not decide those yourself, and you
do not decide them silently.

## When to Use

```dot
digraph when_to_use {
    "Have implementation plan?" [shape=diamond];
    "Tasks mostly independent?" [shape=diamond];
    "Partner chose inline, or no subagent tool?" [shape=diamond];
    "subagent-driven-development" [shape=box];
    "executing-plans" [shape=box];
    "Manual execution or brainstorm first" [shape=box];

    "Have implementation plan?" -> "Tasks mostly independent?" [label="yes"];
    "Have implementation plan?" -> "Manual execution or brainstorm first" [label="no"];
    "Tasks mostly independent?" -> "Partner chose inline, or no subagent tool?" [label="yes"];
    "Tasks mostly independent?" -> "Manual execution or brainstorm first" [label="no - tightly coupled"];
    "Partner chose inline, or no subagent tool?" -> "executing-plans" [label="yes"];
    "Partner chose inline, or no subagent tool?" -> "subagent-driven-development" [label="no"];
}
```

**vs. Executing Plans (inline):**
- Fresh subagent per task (no context pollution) instead of one context doing every task
- Review after each task (spec compliance + code quality) instead of only at the end
- Costs a fresh context per task and per review; inline costs one context plus one final reviewer
- Both run in this session, share the same plan workspace and ledger, and never pause between tasks

## The Process

```dot
digraph process {
    rankdir=TB;

    subgraph cluster_per_task {
        label="Per Task";
        "Dispatch implementer subagent (./implementer-prompt.md)" [shape=box];
        "Implementer asks questions?" [shape=diamond];
        "Answer questions, provide context" [shape=box];
        "Implementer implements, tests, self-reviews (no commit)" [shape=box];
        "Capture patch (review-package PLAN N), dispatch task reviewer (./task-reviewer-prompt.md)" [shape=box];
        "Spec ✅ and quality approved?" [shape=diamond];
        "Finding conflicts with plan text?" [shape=diamond];
        "Raise to human, wait" [shape=box];
        "Fix round R of 5: R≤3 resume implementer; R≥4 fresh implementer, one tier up" [shape=box];
        "Dispatch scoped re-review (./re-review-prompt.md) on review-package --fix N" [shape=box];
        "All findings addressed?" [shape=diamond];
        "R = 5?" [shape=diamond];
        "Present open findings and what was tried; wait" [shape=box];
        "review-package --done N, append completion to ledger, mark todo" [shape=box];
    }

    "Setup: worktree, workspace, ledger check, read plan, pre-flight scan" [shape=box];
    "More tasks remain?" [shape=diamond];
    "Dispatch final reviewer (./final-reviewer-prompt.md) on review-package --final" [shape=box];
    "Final findings? ONE fix dispatch, one scoped re-review (--fix final), raise residuals" [shape=box];
    "Delete this plan's workspace after commits are composed" [shape=box];
    "Complete branch (le-skills:github-pull-requests)" [shape=box style=filled fillcolor=lightgreen];

    "Setup: worktree, workspace, ledger check, read plan, pre-flight scan" -> "Dispatch implementer subagent (./implementer-prompt.md)";
    "Dispatch implementer subagent (./implementer-prompt.md)" -> "Implementer asks questions?";
    "Implementer asks questions?" -> "Answer questions, provide context" [label="yes"];
    "Answer questions, provide context" -> "Implementer implements, tests, self-reviews (no commit)";
    "Implementer asks questions?" -> "Implementer implements, tests, self-reviews (no commit)" [label="no"];
    "Implementer implements, tests, self-reviews (no commit)" -> "Capture patch (review-package PLAN N), dispatch task reviewer (./task-reviewer-prompt.md)";
    "Capture patch (review-package PLAN N), dispatch task reviewer (./task-reviewer-prompt.md)" -> "Spec ✅ and quality approved?";
    "Spec ✅ and quality approved?" -> "review-package --done N, append completion to ledger, mark todo" [label="yes"];
    "Spec ✅ and quality approved?" -> "Finding conflicts with plan text?" [label="no"];
    "Finding conflicts with plan text?" -> "Raise to human, wait" [label="yes"];
    "Raise to human, wait" -> "Fix round R of 5: R≤3 resume implementer; R≥4 fresh implementer, one tier up" [label="finding governs"];
    "Raise to human, wait" -> "review-package --done N, append completion to ledger, mark todo" [label="plan governs"];
    "Finding conflicts with plan text?" -> "Fix round R of 5: R≤3 resume implementer; R≥4 fresh implementer, one tier up" [label="no"];
    "Fix round R of 5: R≤3 resume implementer; R≥4 fresh implementer, one tier up" -> "Dispatch scoped re-review (./re-review-prompt.md) on review-package --fix N";
    "Dispatch scoped re-review (./re-review-prompt.md) on review-package --fix N" -> "All findings addressed?";
    "All findings addressed?" -> "review-package --done N, append completion to ledger, mark todo" [label="yes"];
    "All findings addressed?" -> "R = 5?" [label="no"];
    "R = 5?" -> "Fix round R of 5: R≤3 resume implementer; R≥4 fresh implementer, one tier up" [label="no - next round"];
    "R = 5?" -> "Present open findings and what was tried; wait" [label="yes - breaker trips"];
    "Present open findings and what was tried; wait" -> "review-package --done N, append completion to ledger, mark todo" [label="human resolves"];
    "review-package --done N, append completion to ledger, mark todo" -> "More tasks remain?";
    "More tasks remain?" -> "Dispatch implementer subagent (./implementer-prompt.md)" [label="yes"];
    "More tasks remain?" -> "Dispatch final reviewer (./final-reviewer-prompt.md) on review-package --final" [label="no"];
    "Dispatch final reviewer (./final-reviewer-prompt.md) on review-package --final" -> "Final findings? ONE fix dispatch, one scoped re-review (--fix final), raise residuals";
    "Final findings? ONE fix dispatch, one scoped re-review (--fix final), raise residuals" -> "Delete this plan's workspace after commits are composed";
    "Delete this plan's workspace after commits are composed" -> "Complete branch (le-skills:github-pull-requests)";
}
```

## Setup

Ensure the work happens in an isolated worktree: use le-skills:gh-worktree
to create one or verify the existing one.

Every `scripts/…` path below is relative to this skill's own directory.
Expand each to its full path and run it from the repo under work — the
scripts resolve the plan and the workspace against the current directory.

Conversation memory does not survive compaction. In real sessions,
controllers that lost their place have re-dispatched entire completed task
sequences — the single most expensive failure observed. Track progress in
a ledger file, not only in todos.

- Each plan owns a workspace: at skill start, run this skill's
  `bash scripts/sdd-workspace PLAN_FILE` — it prints the plan's directory
  under `<repo-root>/.sdd/`, home to every artifact for THIS plan: ledger,
  briefs, reports, patches, baseline. Another plan's directory is never
  yours to read or write.
- The workspace is keyed to the plan file's path. Moving or renaming the
  plan mid-run resolves to a different directory with no ledger and no
  baseline, and the next patch silently re-baselines to HEAD. If the plan
  must move, move the workspace directory with it and fix the `plan-path`
  marker inside it.
- Check for this plan's ledger at `<workspace>/progress.md`. If its first
  line names your plan file, tasks with a `Task <N>: complete` line are DONE
  — do not re-dispatch them; resume at the first task without one. A task
  whose last line is a fix round is mid-loop: resume the loop at the next
  round. A ledger whose first line names a different plan file — or a stray
  ledger at the old flat path `.sdd/progress.md` — is another plan's
  progress: leave it in place and start your own, fresh.
- Create the ledger with its identity as the first line:
  `# SDD ledger — plan: <plan file path>`.
- The ledger is your recovery map: the patches it names persist on disk in
  the workspace even when your context no longer remembers creating them.
  After compaction, trust the ledger and the workspace's patches over your
  own recollection — and remember the baseline (`<workspace>/base-tree`)
  already reflects every task the ledger marks complete.
- `git clean -fdx` deletes the workspace along with every patch and the
  baseline, and with nothing committed it takes the run's new files too.
  There is no git history to recover from.

Read the plan once, note its context and Global Constraints, and create a
todo per task. If the plan names a `**Spec:**`, read that too: the spec is
the authority the plan argues from, and conflicts inside the plan resolve
against it. A plan with no reachable spec gets a ledger note saying so.

Before dispatching Task 1, scan the plan once for conflicts, writing down
what you checked as you check it:

- tasks that contradict each other or the plan's Global Constraints
- anything the plan explicitly mandates that the review rubric treats as a
  defect (a test that asserts nothing, verbatim duplication of a logic block)
- test steps failing le-skills:test-driven-development's *Red Flags — STOP and
  Rewrite the Test*. Four are visible in plan text alone, and each is a defect
  the implementer will otherwise faithfully reproduce:
  - `Expected: FAIL` naming a missing symbol, module, or compile error rather
    than an assertion — no skeleton step precedes it
  - an assertion restating a literal, constant, or prompt string the same task
    adds, where construction is not conditional
  - a live run, manual QA, screenshot, or model-behavior check ordered *after*
    the implementation step it is meant to baseline
  - a behavioral claim resting only on a unit assertion that a string changed

The scan's output is a table, not a verdict. One row for every pair of tasks
that share a file or an interface: the two tasks, what one produces against
what the other consumes, and what you found. One row for every task: whether
its own text agrees with itself — the tests it specifies against the code it
specifies, the files it creates against the files it later touches. Write
each row to the ledger as `Pre-flight: <row>`. "The scan is clean" without
those rows is not a scan you ran.

Present everything you find to your human partner as one batched question —
each finding beside the plan text that mandates it, asking which governs —
before execution begins, not one interrupt per discovery mid-plan. If the
scan is clean, proceed without comment. The review loop remains the net for
conflicts that only emerge from implementation.

## Model Selection

Use the least powerful model that can handle each role to conserve cost and increase speed.

**Mechanical implementation tasks** (isolated functions, clear specs, 1-2 files): use a fast, cheap model. Most implementation tasks are mechanical when the plan is well-specified.

**Integration and judgment tasks** (multi-file coordination, pattern matching, debugging): use a standard model.

**Architecture and design tasks**: use the most capable available model.
The final whole-branch review is one of these — dispatch it on the most
capable available model, not the session default.

**Review tasks**: choose the model with the same judgment, scaled to the
diff's size, complexity, and risk. A small mechanical diff does not need the
most capable model; a subtle concurrency change does. Scoped re-reviews of
small fix patches take a cheap-to-mid tier.

**Fix-loop escalation (rounds 4-5)**: use a model at least one tier above
the implementer that got stuck.

**Always specify the model explicitly when dispatching a subagent.** An
omitted model inherits your session's model — often the most capable and
most expensive — which silently defeats this section.

**Turn count beats token price.** Wall-clock and context cost scale with how
many turns a subagent takes, and the cheapest models routinely take 2-3× the
turns on multi-step work — costing more overall. Use a mid-tier model as the
floor for reviewers and for implementers working from prose descriptions.
When the task's plan text contains the complete code to write, the
implementation is transcription plus testing: use the cheapest tier for
that implementer. Single-file mechanical fixes also take the cheapest tier.

**Task complexity signals (implementation tasks):**
- Touches 1-2 files with a complete spec → cheap model
- Touches multiple files with integration concerns → standard model
- Requires design judgment or broad codebase understanding → most capable model

## The Task Loop

**Batch small same-shape work.** When the plan lists several tasks that are
each a small, independent edit of the same kind — the same one-line fix,
constant change, or field addition repeated across files — do not dispatch
one subagent per task. Compose ONE dispatch brief listing every file and
its change, send the whole batch to a single subagent, and review its patch
as one unit. Reserve one-dispatch-per-task for work that needs its own
judgment, its own tests, or its own review surface.

A batch is one patch but still several tasks. Capture and review it under the
last task's number (this skill's
`bash scripts/review-package PLAN_FILE <last N>`), and when the review is
clean run this skill's `bash scripts/review-package PLAN_FILE --done <last N>`
once, then write a completion line for *every* task in the batch, each naming
that one patch. A batch that ledgers only its last task leaves the earlier
ones without a `complete` line, and the Setup resume rule re-dispatches them
after a compaction.

Everything you paste into a dispatch prompt — and everything a subagent
prints back — stays resident in your context for the rest of the session
and is re-read on every later turn. Hand artifacts over as files.

### 1. Dispatch the implementer

- **Task brief:** before dispatching an implementer, run this skill's
  `bash scripts/task-brief PLAN_FILE N` — it extracts the task's full text
  to `<workspace>/task-N-brief.md` and prints the path. Compose the dispatch
  so the brief stays the single source of requirements. Your dispatch should
  contain: (1) one line on where this task fits in the project; (2) the
  brief path, introduced as "read this first — it is your requirements,
  with the exact values to use verbatim"; (3) interfaces and decisions from
  earlier tasks that the brief cannot know; (4) your resolution of any
  ambiguity you noticed in the brief; (5) the report-file path and report
  contract; (6) the directory to work from, in the template's `Work from:`
  line, because a subagent that guesses it edits the wrong checkout. Exact
  values (numbers, magic strings, signatures, test cases) appear only in the
  brief. Never make a subagent read the whole plan file.
- **Report file:** name the implementer's report file after the brief
  (brief `…/task-N-brief.md` → report `…/task-N-report.md`) and put it in
  the dispatch prompt. The implementer writes the full report there and
  returns only status, files changed, a one-line test summary, and concerns.
- A dispatch prompt describes one task, not the session's history. Do not
  paste accumulated prior-task summaries ("state after Tasks 1-3") into
  later dispatches — a real session's dispatch hit 42k chars of which 99%
  was pasted history. A fresh subagent needs its task, the interfaces it
  touches, and the global constraints. Nothing else.
- The dispatch carries the no-subagents contract (it is in the implementer
  template): the implementer never dispatches subagents — not helpers, and
  never a reviewer. Review arrives from you, after the report. In real
  sessions, every reviewer a worker spawned duplicated the task review the
  controller dispatched anyway — a full extra review seat per task.
- If an earlier task deferred a minor finding in the area this task touches,
  carry a pointer to that ledger line in the dispatch.
- Record the implementer's agent identity from the dispatch result —
  fix-loop rounds 1-3 resume this agent.
- Never dispatch multiple implementation subagents in parallel (conflicts).

Template: [implementer-prompt.md](implementer-prompt.md)

### 2. Handle the report

Implementer subagents report one of four statuses. Handle each appropriately:

**DONE:** Capture the task's patch — this skill's
`bash scripts/review-package PLAN_FILE N`, which writes
`<workspace>/task-N.patch` and prints it — then dispatch the
task reviewer with that path. The patch is this stage's incremental work,
measured against the last approved task's baseline.

**DONE_WITH_CONCERNS:** The implementer completed the work but flagged doubts. Read the concerns before proceeding. If the concerns are about correctness or scope, address them before review. If they're observations (e.g., "this file is getting large"), note them and proceed to review.

**NEEDS_CONTEXT:** The implementer needs information that wasn't provided. Provide the missing context and re-dispatch.

**BLOCKED:** The implementer cannot complete the task. Assess the blocker:
1. If it's a context problem, provide more context and re-dispatch with the same model
2. If the task requires more reasoning, re-dispatch with a more capable model
3. If the task is too large, break it into smaller pieces
4. If the plan itself is wrong, escalate to the human

**Never** ignore an escalation or force the same model to retry without changes. If the implementer said it's stuck, something needs to change.

If the implementer asks questions — before starting or mid-task — answer
clearly and completely, provide additional context if needed, and don't
rush it into implementation.

### 3. Review the task

Per-task reviews are task-scoped gates. The broad review happens once, at the
final whole-branch review. When you fill the reviewer template:

- **Reviewer inputs:** the task reviewer gets three paths — the same brief
  file, the report file, and the patch — plus the global constraints that
  bind the task. The patch never enters your own context: the reviewer sees
  the stat summary and the full diff with context in one Read call.
- The global-constraints block you hand the reviewer is its attention
  lens. Copy the binding requirements verbatim from the plan's Global
  Constraints section or the spec: exact values, exact formats, and the
  stated relationships between components ("same layout as X", "matches
  Y"). The reviewer's template already carries the process rules (YAGNI,
  test hygiene, review method) — the constraints block is for what THIS
  project's spec demands.
- Do not add open-ended directives like "check all uses" or "run race tests
  if useful" without a concrete, task-specific reason.
- Do not ask a reviewer to re-run tests the implementer already ran on the
  same code — the implementer's report carries the test evidence.
- Do not pre-judge findings for the reviewer — never instruct a reviewer to
  ignore or not flag a specific issue. If you believe a finding would be a
  false positive, let the reviewer raise it and settle it in the fix loop.
  If the prompt you are writing contains "do not flag," "don't treat X as a
  defect," "at most Minor," or "the plan chose" — stop: you are pre-judging,
  usually to spare yourself a review loop.

The task reviewer may report "⚠️ Cannot verify from patch" items — requirements
that live in unchanged code or span tasks. These do not block the rest of the
review, but you must resolve each one yourself before marking the task
complete: you hold the plan and cross-task context the reviewer lacks. A
confirmed gap is a failed spec review — it enters the fix loop with the
other findings.

Template: [task-reviewer-prompt.md](task-reviewer-prompt.md)

### 4. The fix loop

The loop triggers when the review reports spec ❌, any Critical or Important
finding, or a ⚠️ item you confirmed as a real gap.

Before the loop starts, two routes leave it immediately:

- Record Minor findings in the ledger as you go
  (`Task <N>: minor (deferred): <one-liner>`), and point the final
  whole-branch review at that list so it can triage which must be fixed
  before merge. A roll-up nobody reads is a silent discard. Minor findings
  never enter the loop.
- A finding labeled plan-mandated — or any finding that conflicts with what
  the plan's text requires — stops you: present the finding beside the plan
  text and ask which governs, then act on the answer and record it as
  `Task <N>: resolved: <what you raised> — <the answer>`. Do not dismiss the
  finding because the plan mandates it, and do not dispatch a fix that
  contradicts the plan.

Everything else enters the loop. A fix round is one fix dispatch plus one
scoped re-review. Five rounds maximum per task.

**Rounds 1-3 — resume the original implementer** at the agent identity you
recorded, with the open findings verbatim. Its context is intact: it knows
the task, the code, and its own choices. If your harness cannot send another
message to that agent, dispatch a fresh implementer carrying the brief path,
the report-file path, and the findings — the report file is the persistent
memory either way.

**Rounds 4-5 — dispatch a fresh implementer one tier up** (per Model
Selection), with the brief path, the report-file path, the open findings,
and this framing: "A prior implementer attempted this task [N] times; you
own it now. Read the report file for what was tried." A loop that survives
three resumes usually means the implementer cannot see its own problem —
fresh eyes and a capability bump in one move.

**Every round, either way:** the implementer fixes, re-runs the tests
covering the amended code, appends its fix report to the same report file,
and returns the short contract. Name the covering test files in the fix
message — a one-line fix does not need the whole suite. Before
re-dispatching the reviewer, confirm the fix report contains the covering
tests, the command run, and the output.

**The re-review is scoped.** Run this skill's
`bash scripts/review-package PLAN_FILE --fix N` — it writes
`<workspace>/task-N-fix-R.patch`, only what changed since that task's last
review — and dispatch [re-review-prompt.md](re-review-prompt.md) with the
findings list, the brief, the report file, and the printed patch path. The
re-reviewer verdicts each finding ADDRESSED or NOT ADDRESSED and flags new
breakage in the fix patch only. New Critical/Important breakage joins the
open findings. Out-of-scope observations go to the ledger as deferred
minors — they never extend the loop.

Between a task's review and its fix rounds, capture with `--fix N` and
nothing else. Re-running plain `bash scripts/review-package PLAN_FILE N`
re-records the reviewed tree, and the next `--fix N` then comes out empty —
the re-reviewer gets a patch showing none of the fix.

**After each round,** append to the ledger:
`Task <N>: fix round <R>/5 (<X> addressed, <Y> open — <finding one-liners>; patch task-N-fix-R.patch)`

Omit the `— <finding one-liners>` segment when nothing is left open.

Never fix findings yourself in the controller session.

**The breaker.** When round 5's re-review still leaves findings open, stop
dispatching. Present each open finding to your human partner with what the
five rounds tried against it, and wait for their decision. Record each
decision as `Task <N>: resolved: <what you raised> — <the answer>`. Do not
start a sixth round, and do not drop a finding to end the loop.

### 5. Complete the task

Three things end a task: the review comes back clean; the human decides that
the plan governs a finding you raised, which leaves the code as reviewed; or
the human resolves what a tripped breaker raised. In each case run this
skill's `bash scripts/review-package PLAN_FILE --done N`. It re-captures the
task patch and advances the baseline, so the next task's patch shows only
that task's work; run it at no other time. Then append the completion line to
the ledger in the same message as your other bookkeeping, and mark the todo
complete:

- `Task <N>: complete (patch task-N.patch, review clean)` — clean review, or
  the plan governs
- `Task <N>: complete (patch task-N.patch, <K> raised)` after a tripped breaker
- `Task <N>: resolved: <what you raised> — <the answer>` — written at either
  raise-to-human route as soon as the human answers, so the answer survives
  compaction

## Final Review

Run this skill's `bash scripts/review-package PLAN_FILE --final` — it writes
`<workspace>/final-review.patch`, the whole branch's cumulative diff (nothing
was committed, so that is HEAD against the working tree). Dispatch
[final-reviewer-prompt.md](final-reviewer-prompt.md) on the most capable
available tier with: the plan path and the spec path it names (the reviewer
reads both for its context phase, in place of the PR metadata the review
method assumes), the printed patch path, the plan's Review Focus section
copied verbatim, and the ledger's `minor (deferred)` lines for triage.

Sort the findings before you act on any of them. Critical and Important —
plus any deferred minor triaged must-fix — enter ONE fix dispatch, carrying
that complete findings list; not one fixer per finding. Per-finding fixers
each rebuild context and re-run suites; a real session's final-review fix
wave cost more than all its tasks combined. The reviewer's own Minor findings
go to the ledger as `Final: minor (deferred): <one-liner>` and to your final
message; they never enter the fix wave. Then run exactly one scoped
re-review: this skill's
`bash scripts/review-package PLAN_FILE --fix final` with
[re-review-prompt.md](re-review-prompt.md).

There is no second fix wave. Any finding still open after that re-review,
and every line of the final reviewer's Declined to Judge list, goes to your
human partner — each open finding with what the fix wave tried against it,
the declined list verbatim.

## Finish

Your final message carries what would otherwise die with the workspace: the
ledger's deferred minors and the final reviewer's declined-to-judge items,
each on its own line. They reach your human partner nowhere else.

Then hand off, in order:

1. **le-skills:composing-commit-history** — turns the working tree into logical commits
2. **le-skills:requesting-human-review** (interactive) — the human review gate
3. **le-skills:github-pull-requests** — pushes and opens the PR

Delete this plan's workspace (`rm -rf <workspace>`) only once the commits
are composed — until then its patches are the only record of the run. There
is no hurry: `.sdd/.gitignore` ignores the whole tree, so nothing in it can
be swept into a commit. Sibling directories belong to other plans; leave
them alone.

## Common Rationalizations

| Excuse | Reality |
|--------|---------|
| "I'll fix it myself, dispatching is overhead" | Controller fixes pollute your context and skip review. Resume the implementer. |
| "The reviewer will just find something new anyway" | Scoped re-reviews verify fixes; they cannot wander. New findings on untouched code go to the ledger, not the loop. |
| "This finding is obviously wrong, I'll drop it" | Dropping is not yours to do — raise it; the human decides. Silent discards are forbidden. |
| "The fix was small, skip the re-review" | Unreviewed fixes are how regressions land. Every round ends with a scoped re-review. |
| "Reviews slow the loop down" | The loop without reviews is just unverified churn. Reviews are the loop's brakes and steering. |
| "Ledger bookkeeping is overhead" | The ledger is what survives compaction. Controllers without one have re-dispatched entire completed task sequences. |
| "The implementer spawned its own reviewer — free extra assurance" | It's a duplicate seat reviewing the same diff; the task review is the gate. A worker-spawned reviewer is a defect to flag, not rigor. |

## Example Workflow

```
You: I'm using Subagent-Driven Development to execute this plan.

[Worktree verified]
[bash scripts/sdd-workspace .plans/feature-plan.md → /repo/.sdd/feature-plan — no ledger inside, fresh start]
[Read plan once; pre-flight table written to the ledger as Pre-flight: rows — no conflicts]
[Create todos for all tasks]

Task 1: Hook installation script

[bash scripts/task-brief .plans/feature-plan.md 1; dispatch implementer with brief + report paths + context]

Implementer: "Before I begin — should the hook be installed at user or system level?"

You: "User level (~/.config/hooks/)"

Implementer: [Later]
  - Implemented install-hook command
  - Added tests, 5/5 passing
  - Self-review: found I missed --force, added it
  - Left the work in the working tree (no commit)

[bash scripts/review-package .plans/feature-plan.md 1; dispatch task reviewer with the printed patch path]
Task reviewer: Spec ✅ — all requirements met, nothing extra.
  Strengths: good test coverage. Issues: none. Task quality: Approved.

[bash scripts/review-package .plans/feature-plan.md --done 1]
[Ledger: Task 1: complete (patch task-1.patch, review clean)]

Task 2: Recovery modes

[bash scripts/task-brief .plans/feature-plan.md 2; dispatch implementer]

Implementer: [No questions]
  - Added verify/repair modes
  - 8/8 tests passing
  - Left the work in the working tree (no commit)

[bash scripts/review-package .plans/feature-plan.md 2; dispatch task reviewer]
Task reviewer: Spec ❌:
  - Missing: progress reporting (spec says "report every 100 items")
  Issues (Important): magic number (100)
  Issues (Minor): the helper could take the interval as an argument

[Ledger: Task 2: minor (deferred): recovery helper could take the interval as an argument]
[Fix round 1: resume the implementer with the two blocking findings verbatim]
Implementer: Added progress reporting, extracted PROGRESS_INTERVAL.
  Re-ran test/recovery.test.js — 10/10 passing. Fix report appended.

[bash scripts/review-package .plans/feature-plan.md --fix 2; dispatch scoped re-review]
Re-reviewer: Missing progress reporting — ADDRESSED (src/recovery.js:41).
  Magic number — ADDRESSED (src/recovery.js:7). New breakage: none.

[Ledger: Task 2: fix round 1/5 (2 addressed, 0 open; patch task-2-fix-1.patch)]
[bash scripts/review-package .plans/feature-plan.md --done 2]
[Ledger: Task 2: complete (patch task-2.patch, review clean)]

...

[After all tasks]
[bash scripts/review-package .plans/feature-plan.md --final]
[Dispatch final-reviewer-prompt.md, most capable tier, with .plans/feature-plan.md
 + the spec it names (.specs/2026-01-14-feature-design.md) + the patch path
 + Review Focus + the deferred minor]
Final reviewer: All requirements met. Deferred minors triaged: none block merge.
  Declined to judge: none.

[Final message: the deferred minor, the empty declined list]
[le-skills:composing-commit-history → le-skills:requesting-human-review → le-skills:github-pull-requests]
[Once the commits are composed: rm -rf /repo/.sdd/feature-plan]
```

## Red Flags

**Never:**
- Start implementation on main/master without explicit user consent
- Accept a review report missing either verdict — spec compliance and task quality are both required
- Let the implementer's self-review stand in for the task review
- Dispatch a task reviewer without a patch file, or a re-reviewer without a fix patch
- Move to the next task with a Critical or Important finding neither fixed nor resolved by the human

## Integration

**Required workflow skills:**
- **le-skills:gh-worktree** - Ensures an isolated worktree (via the gh-worktree CLI)
- **le-skills:writing-plans** - Creates the plan this skill executes
- **le-skills:github-pr-review** - The review method the task and final reviewer templates apply
- **le-skills:composing-commit-history**, **le-skills:requesting-human-review** (interactive), **le-skills:github-pull-requests** - Complete development after all tasks

**Subagents should use:**
- **le-skills:test-driven-development** - Subagents follow TDD for each task

**Alternative workflow:**
- **le-skills:executing-plans** - The inline twin: same session, same plan workspace and ledger, one context doing every task instead of a subagent per task
