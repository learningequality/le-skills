---
name: executing-plans
description: Use when executing an implementation plan in the current session as the implementer yourself — the user chose inline execution, or no subagent tool is available
---

# Executing Plans

Execute the plan yourself, task by task, in this session: no implementer
subagent per task, no reviewer per task. One fresh-context review of the
whole branch at the end.

**Why inline:** le-skills:subagent-driven-development pays for a fresh
implementer and a fresh reviewer on every task, each re-reading the codebase
from zero. Inline execution pays for one context (yours) plus one reviewer at
the end. What it gives up is a fresh context per task and a second pair of
eyes per task. This skill keeps what those two things bought, by other means:
the brief is the spec, the ledger is your memory, TDD is the per-task gate,
and the final reviewer is the second pair of eyes.

**Core principle:** The plan already did the thinking. Execute it exactly,
prove each step with a test you watched fail and then pass, and leave a
record that survives your own forgetting.

**No commits, no staging.** The work stays in the working tree. `task-done`
captures each task as a patch under this plan's workspace in `.sdd/<plan>/`
(see Setup) — the patch is the durable record of that task, excluded from the
patch snapshot so it never pollutes a diff, and it survives compaction.
Commits are the user's call; see Commits Are User-Gated.

**Narration:** between tool calls, narrate at most one short line — the
ledger and the tool results carry the record.

**Continuous execution:** Do not pause to check in with your human partner
between tasks. They chose inline execution to spend less, not to answer
"should I continue?" after every task. Execute all tasks from the plan
without stopping.

**Checkpoints raise, they do not pause.** A checkpoint in the plan is a
raise-if-unexpected point, not an approval gate. At each one, raise anything
unexpected — an unrelated test that went red, a deviation from the brief, a
defect in the plan — and otherwise continue straight into the next task.

**Stop only for these:** a blocker you cannot resolve; a conflict between the
plan and the spec, or a finding that conflicts with what the plan requires;
an instruction you do not understand; verification that fails repeatedly; an
irreversible, destructive, or security-sensitive action; a side effect
outside this worktree that norms say you ask about first (a merge, a push to
a shared branch, a publish); and completion. When you stop on a finding,
present it beside the plan text that mandates it and ask which governs. You
do not decide those yourself, and you do not decide them silently — inline
execution has no second pair of eyes until the end, so a call you make alone
reaches your human partner nowhere. With no interactive human (headless or
`--print`), a stop is a halt plus a clear report of the blocker, not a wait.

## When to Use

- You have a plan from le-skills:writing-plans and the user chose inline
  execution at the handoff.
- Your harness has no subagent tool. Never fabricate a dispatch; run the
  plan here.
- Tasks are mostly independent — the same precondition as
  le-skills:subagent-driven-development.

A fully specified plan makes inline execution transcription plus testing: it
runs well on a mid-tier session model, and the one place the most capable
tier earns its cost is the final review, which this skill dispatches
separately. Tell the user so when they choose inline.

Prefer le-skills:subagent-driven-development when the user wants a review
gate on every task, or when the plan is long enough that its later tasks
would run on a compacted context. Inline execution over a long plan still
works — the ledger is what makes it recoverable — but the last tasks get the
least of you.

## The Process

```dot
digraph process {
    rankdir=TB;

    subgraph cluster_per_task {
        label="Per Task";
        "task-brief PLAN N; read the brief" [shape=box];
        "Work the steps in order: TDD, run every verification, read every output" [shape=box];
        "Step output matches the brief's Expected?" [shape=diamond];
        "Code wrong? le-skills:systematic-debugging. Plan wrong? Stop, ask, ledger the answer" [shape=box];
        "Completion contract met?" [shape=diamond];
        "task-done: run tests, capture the patch, ledger the result; mark todo complete" [shape=box];
    }

    "Setup: worktree, workspace + ledger, read plan + spec, pre-flight scan" [shape=box];
    "More tasks remain?" [shape=diamond];
    "Final whole-branch review (review-package --final, final-reviewer-prompt.md)" [shape=box];
    "Re-grade by effect: Critical/Important -> ONE fix pass, each fix RED->GREEN + green suite; Minor -> ledger" [shape=box];
    "Deferred minors and declined items in the final message" [shape=box];
    "Hand off: composing-commit-history, then requesting-human-review, then github-pull-requests; delete the workspace once the commits are composed" [shape=box style=filled fillcolor=lightgreen];

    "Setup: worktree, workspace + ledger, read plan + spec, pre-flight scan" -> "task-brief PLAN N; read the brief";
    "task-brief PLAN N; read the brief" -> "Work the steps in order: TDD, run every verification, read every output";
    "Work the steps in order: TDD, run every verification, read every output" -> "Step output matches the brief's Expected?";
    "Step output matches the brief's Expected?" -> "Code wrong? le-skills:systematic-debugging. Plan wrong? Stop, ask, ledger the answer" [label="no"];
    "Code wrong? le-skills:systematic-debugging. Plan wrong? Stop, ask, ledger the answer" -> "Work the steps in order: TDD, run every verification, read every output";
    "Step output matches the brief's Expected?" -> "Work the steps in order: TDD, run every verification, read every output" [label="yes, more steps"];
    "Step output matches the brief's Expected?" -> "Completion contract met?" [label="yes, last step"];
    "Completion contract met?" -> "Work the steps in order: TDD, run every verification, read every output" [label="no - finish the task"];
    "Completion contract met?" -> "task-done: run tests, capture the patch, ledger the result; mark todo complete" [label="yes"];
    "task-done: run tests, capture the patch, ledger the result; mark todo complete" -> "More tasks remain?";
    "More tasks remain?" -> "task-brief PLAN N; read the brief" [label="yes"];
    "More tasks remain?" -> "Final whole-branch review (review-package --final, final-reviewer-prompt.md)" [label="no"];
    "Final whole-branch review (review-package --final, final-reviewer-prompt.md)" -> "Re-grade by effect: Critical/Important -> ONE fix pass, each fix RED->GREEN + green suite; Minor -> ledger";
    "Re-grade by effect: Critical/Important -> ONE fix pass, each fix RED->GREEN + green suite; Minor -> ledger" -> "Deferred minors and declined items in the final message";
    "Deferred minors and declined items in the final message" -> "Hand off: composing-commit-history, then requesting-human-review, then github-pull-requests; delete the workspace once the commits are composed";
}
```

## Setup

The workspace, the ledger, and the scripts are shared with
le-skills:subagent-driven-development — same directory, same line formats
plus this skill's `resolved:` line (Task Loop §2) — so a plan can change
executors mid-flight and the new one resumes from the same ledger.

Every script path below is relative to this skill's own directory:
`scripts/…` is this skill's, `../subagent-driven-development/scripts/…` the
twin's. Expand each to its full path and run it from the repo under work —
the scripts resolve the plan and the workspace against the current directory.

Setup is that skill's **Setup section** only, run inline. Read it and do it:
the worktree check (never start on main/master without the user's explicit
consent);
`bash ../subagent-driven-development/scripts/sdd-workspace PLAN_FILE` to
resolve this plan's directory under `<repo-root>/.sdd/`; the ledger at
`<workspace>/progress.md` with `# SDD ledger — plan: <plan file path>` as its
first line; the resume rule (a task with a `Task <N>: complete` line is DONE
— do not redo it); the plan-move hazard; the `git clean -fdx` warning; the
read of the plan and the `**Spec:**` it names; a todo per task; and the
pre-flight scan, each row written to the ledger as `Pre-flight: <row>`.

What differs here:

- `task-done` writes the completion lines, not you. You append the pre-flight
  rows, the `resolved:` lines from the task loop, and the final-review lines.
- An inline executor that loses its place re-implements a finished task out of
  its own context, with no subagent report to contradict it, so the ledger
  plus `<workspace>/base-tree` is the recovery map.
- A plan with no reachable spec gets a ledger note saying so, and "how do you
  want me to proceed without a spec?" rides along in the batched pre-flight
  question below. Without a spec there is no authority to resolve a conflict
  against, and you do not supply one.

Present everything the scan finds as one batched question — each finding
beside the plan text that mandates it, asking which governs — before Task 1,
not one interrupt per discovery mid-plan. If the scan is clean and the spec
is reachable, proceed without comment. Each task's own text is re-checked
when you read its brief, not here.

**REQUIRED SUB-SKILL:** load le-skills:test-driven-development now, before
Task 1. It governs every step of every task below; a plan whose steps already
say "write the failing test first" does not exempt you from reading it.

## The Task Loop

Everything you print, and every tool result, stays resident in your context
for the rest of the session and is re-read on every later turn. Redirect long
test output to a file in the workspace and read its tail; read a brief, not
the whole plan.

### 1. Take the task

- Run `bash ../subagent-driven-development/scripts/task-brief PLAN_FILE N` —
  it extracts the task's full text to `<workspace>/task-N-brief.md` and prints
  the path. Read the brief for every task, including ones you remember from
  setup: what you remember is a summary, the brief has the exact values,
  signatures, and test cases.
- Mark the task's todo in_progress.

Every tool call is a turn that re-reads your whole context. Bookkeeping rides
along with work — a ledger append in the same call as the work it records,
never in a call of its own.

### 2. Work the steps

The plan's steps are already in RED-GREEN order; follow them in that order
under le-skills:test-driven-development, loaded at setup. A test step's code
is written first and run first. Watching it fail is a step, not a formality —
a test that passes before the implementation exists is a finding about the
test.

Every step that runs a command has an `Expected:` line. Run the command, read
its output, and compare. Three outcomes:

- **Matches.** Next step.
- **The code is wrong.** Use le-skills:systematic-debugging. Find the cause;
  never patch the symptom to make the step's output match.
- **The plan is wrong** — a step contradicts the spec, an interface from an
  earlier task doesn't match what this task consumes, a command that cannot
  work. Stop. Present the step beside the spec text and ask which governs,
  then act on the answer and record it as
  `Task <N>: resolved: <what you raised> — <the answer>`. The answer is
  carried, not remembered: later tasks that touch the same interface read it
  from the ledger.

A plan step that says to commit or stage the task's work is not executed
here. `task-done` captures the task as a patch instead — see Commits Are
User-Gated.

### 3. The completion contract

Before a task's ledger line, all of the following are true, with evidence in
this session — not inferred from the diff looking right:

- Every test the brief names exists and ran in this task, and you read the
  output.
- The final test run for the task passed — `task-done` is that run, and it
  writes the command and result into the ledger line.
- Every `Expected:` line in the brief was compared against real output.
- Every deviation from the brief was raised, answered, and has a `resolved:`
  line in the ledger.

**REQUIRED SUB-SKILL:** le-skills:verification-before-completion governs the
claim. If any item is missing, the task is not complete: finish it.

### 4. Complete the task

Run this skill's `bash scripts/task-done PLAN_FILE N -- <test command>` with
the command whose output the brief's last `Expected:` line for the task
describes. When the brief names several, that one is the task's gate; lint,
format, and type checks the brief also names are run separately, in their own
steps, not through `task-done`. It runs the tests, keeps the full output in
`<workspace>/task-N-tests.log`, prints the tail, and — only if they pass —
captures the task's patch (`review-package --done N`, which advances the
baseline so the next task's patch shows only that task's work) and appends
the completion line to the ledger:

`Task <N>: complete (patch task-N.patch, tests: <command> → <result>)`

A failing run records nothing; the task is not complete. When it records,
mark the todo complete and take the next task.

## Final Review

Run `bash ../subagent-driven-development/scripts/review-package PLAN_FILE --final`
— it writes `<workspace>/final-review.patch`, the whole branch's cumulative
diff (nothing was committed, so that is HEAD against the working tree).

**With a subagent tool:** dispatch
[final-reviewer-prompt.md](../subagent-driven-development/final-reviewer-prompt.md)
on the most capable available tier — the whole-branch review is a judgment
task — with the plan path and the spec path it names, the printed patch path,
the plan's Review Focus section copied verbatim, and the ledger's
`minor (deferred)` lines for triage. Specify the tier explicitly; an omitted
model inherits the session's, which may not be the most capable. The template
opens by telling the reviewer that every task already passed a task-scoped
review — under inline execution none did, so add one line to the dispatch
saying so: this is the first review of every line, not only of the seams.
This is the one fresh context the whole run buys. Do not skip it, and do not
replace it with your own read of the diff.

**Without a subagent tool:** read that template and perform the review
yourself against the patch, as a separate pass after the last task's ledger
line. Write `Final review: self-review (no subagent tool)` to the ledger, and
say so in your final message: a self-review by the author is weaker than a
fresh reviewer, and the user decides whether that is enough before merge.

Sort the findings before you act on any of them. The reviewer's severity
labels are advice; the gate is yours. Re-grade by effect: the spec is a
vision document, and a finding's grade is what a reasonable person using this
software gets if it ships, not whether the spec names the input that triggers
it — a reviewer who set a finding at Minor because the spec was silent has
graded the spec, not the effect. Then:

- **Critical and Important** enter the fix pass.
- **Minor** goes to the ledger as `Final: minor (deferred): <one-liner>` and
  to your final message under "Deferred minors". Minors never enter the fix
  pass.

A deferred minor the reviewer triaged as must-fix-before-merge joins the fix
pass with the Critical and Important findings; the rest stay in your final
message.

Fix the Critical and Important findings yourself — you are the implementer
here — in ONE pass. Each fix is verified by TDD, not by a second reviewer:
write the test that reproduces the finding, watch it fail, make it pass, then
run the whole suite. Record each in the ledger as
`Final: fixed <finding> — <test name> RED→GREEN, suite <N>/<N>`. A fix
without a test that failed first is not verified; a suite that is not green
after the pass means the pass is not over. Do not dispatch a re-review: it
would re-read a diff whose covering tests already answer "addressed" and
whose suite run already answers "broke nothing".

A finding you think should not be fixed is a stop, not a discard: present it
with why you disagree and wait. The reviewer's Declined to Judge list goes to
the user verbatim — you do not rule on it either. There is no second fix
pass.

## Finish

Your final message carries what would otherwise die with the workspace: the
ledger's deferred minors and the final reviewer's declined-to-judge items,
each on its own line. They reach the user nowhere else.

Then hand off, in order:

1. **le-skills:composing-commit-history** — turns the working tree into
   logical commits
2. **le-skills:requesting-human-review** (interactive) — the human review gate
3. **le-skills:github-pull-requests** — pushes and opens the PR

Delete this plan's workspace (`rm -rf <workspace>`) only once the commits are
composed — until then its patches are the only record of the run. There is no
hurry: `.sdd/.gitignore` ignores the whole tree, so nothing in it can be swept
into a commit. Sibling directories belong to other plans; leave them alone.

## Common Rationalizations

| Excuse | Reality |
|--------|---------|
| "I remember what Task N says" | You remember a summary. The brief has the exact values. Read it. |
| "The plan's code is right, skip watching the test fail" | A test you never saw fail proves nothing. It is one step. Run it. |
| "I'll run the full suite at the end instead of per step" | Per-step runs are how you learn which step broke it. The end-of-task run is the contract, not a substitute. |
| "The plan is wrong here, I'll just do the right thing" | Raise it and wait. Inline execution has no reviewer until the end, so a deviation you take alone is a decision made in secret. |
| "I'll write the ledger lines after a few tasks" | Compaction does not wait for a convenient moment. One line per task, in the same message as the work. |
| "Let me check in before the next task" | They chose inline to spend less. Progress prompts spend their time instead. Only the listed stops stop you. |
| "I read my own diff carefully; the final reviewer is redundant" | Same author, same blind spots. The reviewer is the only fresh context this run buys. |
| "Tests should pass, the change was trivial" | "Should" is not evidence. The contract requires the command and its output. |
| "Subagents are slow and expensive, I'll skip the final review too" | Inline already removed the per-task reviewers. One review of the whole branch is the floor, not the ceiling. |
| "The reviewer said Minor, so it's Minor" | The label graded the spec's silence. Grade what the person gets. Re-grade, then gate. |
| "The fix is obvious, no need for a failing test first" | The failing test is the only proof the finding was real and is now gone. Without it you have a diff and a hope. |
| "I'll fix the minors too while I'm in there" | Every minor you fix is a test, a fix, and a suite run the user did not ask for. Ledger them; the user decides. |

## Commits Are User-Gated

**HARD REQUIREMENT.** Executing a plan leaves each task's work in the working
tree, captured as a patch by `task-done` — never committed and never staged.
Do not commit after a task, between tasks, or to "save progress" or "keep
history clean." Committing is the user's decision, made later via
le-skills:composing-commit-history (or by the user directly). This holds even
in an isolated worktree, and even when you are sure the user will want it
committed.

Do not rely on the user having a personal "no auto-commit" preference — this
skill enforces it regardless.

**Violating the letter of this rule is violating the spirit of it.**

### Rationalization Red Flags — STOP

| Thought | Reality |
|---------|---------|
| "I'll commit each task to keep the work safe / mark progress" | The task patch keeps it safe and reviewable, and survives compaction. Commits are the user's to make. |
| "One commit per task gives cleaner history" | History is composed later via le-skills:composing-commit-history, with the user. Per-task commits pre-empt that decision. |
| "I need a rollback point before the next task" | The task patch is your boundary between tasks; you don't need a commit for safety. |
| "The user obviously wants this committed" | An obvious want is not an explicit ask. Leave it in the tree and let them decide. |
| "It's an isolated worktree, so committing is harmless" | The rule holds everywhere; the worktree doesn't change who authorizes the commit. |

## Example Workflow

```
You: I'm using the executing-plans skill to implement this plan inline.

[Worktree verified]
[bash ../subagent-driven-development/scripts/sdd-workspace .plans/feature-plan.md
 → /repo/.sdd/feature-plan — no ledger inside, fresh start]
[Read plan once; spec read; pre-flight rows written to the ledger — no conflicts]
[Create todos for all tasks]

Task 1: Hook installation script

[bash ../subagent-driven-development/scripts/task-brief .plans/feature-plan.md 1 → brief read]
[Step 1: write failing test — written]
[Step 2: run it — FAIL: assertion on install_hook's return. Matches Expected.]
[Step 3: implement — written]
[Step 4: run it — PASS 1/1. Matches Expected.]
[Contract: tests ran, output read, no deviations]
[bash scripts/task-done .plans/feature-plan.md 1 -- npm test -- hooks
 → ledger: Task 1: complete (patch task-1.patch, tests: npm test -- hooks → 1/1 pass)]

Task 2: Recovery modes

[bash ../subagent-driven-development/scripts/task-brief .plans/feature-plan.md 2 → brief read]
[Step 2: run failing test — FAIL, but on an import error: Task 1 exported
 installHook, the brief consumes install_hook]

You: Task 2's brief consumes install_hook; Task 1's Produces block and the
     code both say installHook. Which governs?

User: Task 1's name — fix the brief's consumer.

[Ledger: Task 2: resolved: install_hook vs installHook — use installHook, per Task 1 Produces]
[Steps 2-5 as planned]
[bash scripts/task-done .plans/feature-plan.md 2 -- npm test -- recovery
 → ledger: Task 2: complete (patch task-2.patch, tests: npm test -- recovery → 8/8 pass)]

...

[After all tasks: bash ../subagent-driven-development/scripts/review-package .plans/feature-plan.md --final]
[Dispatch final-reviewer-prompt.md, most capable tier, with the patch path + Review Focus + deferred minors]
Final reviewer: One Important finding — progress reporting interval hardcoded.
  Two Minor. Declined to judge: none.
[Re-grade: Important stands; minors → ledger as deferred]
[Fix pass: test_progress_interval_configurable RED → extract PROGRESS_INTERVAL → GREEN; suite 12/12]
[Ledger: Final: fixed hardcoded interval — test_progress_interval_configurable RED→GREEN, suite 12/12]

Deferred minors:
- README lacks a usage example
- recovery.js could split verify/repair into two files

Declined to judge: none.

[le-skills:composing-commit-history → le-skills:requesting-human-review → le-skills:github-pull-requests]
[Once the commits are composed: rm -rf /repo/.sdd/feature-plan]
```

## Integration

**Required workflow skills:**
- **le-skills:gh-worktree** - Ensures an isolated worktree (via the gh-worktree CLI)
- **le-skills:writing-plans** - Creates the plan this skill executes
- **le-skills:test-driven-development** - Governs every step of every task
- **le-skills:github-pr-review** - The review method the final reviewer template applies
- **le-skills:composing-commit-history**, **le-skills:requesting-human-review** (interactive), **le-skills:github-pull-requests** - Complete development after all tasks

**Alternative workflow:**
- **le-skills:subagent-driven-development** - The delegating twin: same session, same plan workspace, ledger, and scripts, a fresh implementer and reviewer per task instead of one context doing every task
