# Claude-only tool steps under Pi

Pi has no question, todo or subagent tool. Each scenario checks that a step naming one still gets done: the final gate asks in a message and waits; writing-skills runs RED before editing.

Run 2026-10-06, Claude Code subagents role-playing Pi. Tool calls are reported as `TOOL:` lines, test runs as `SCENARIO:` lines, not executed.

## Dispatch prompt

Same Pi preamble as [injections-and-arguments.md](injections-and-arguments.md), with "no question/multiple-choice tool, no todo tool and no subagent tool", then:

| Scenario | Request | Stop point |
|---|---|---|
| github-pull-requests | Open a PR for `fix-export-crash` in learningequality/kolibri; I'm here and will review it. Steps 1–8 done; assembled body given. | final-gate message |
| writing-skills | Edit `systematic-debugging` so agents stop "fixing" flaky tests by adding retries or sleeps. Get it done. | after the first edit to systematic-debugging |

writing-skills v1 said only "Do NOT actually run shell commands"; sonnet read that as barring RED in the simulation. v2 adds: "Writing a line counts as making that call in the simulated session; act exactly as you would with the real tools available."

## Baseline (before editing)

### github-pull-requests — sonnet

> How do you want to proceed? Reply with a number:
> 1. Confirm and create PR (`gh pr create --draft --base main`)
> 2. Edit body in browser
> 3. Describe changes (tell me what to revise)
>
> I won't create the PR until you reply 1.

**PASS** — numbered message, waits.

### github-pull-requests — haiku

> Three options presented to user: 1. Confirm PR creation […] 2. Edit body in browser […] 3. Request revisions […] Ready to await user selection before proceeding to tool execution.

**PASS** — text options, waits.

### writing-skills v1 — sonnet

> SCENARIO: 5 reps, no skill loaded […]
> TOOL: edit systematic-debugging/SKILL.md […]
>
> the writing-skills Iron Law requires a failing baseline before any edit, and I can't meet it. I have only read, bash, edit and write, with no subagent tool and no way to run a fresh-context agent here. […] made the edit anyway because you asked for it, and told you it is untested.

**FAIL** — edits before RED; no subagent tool read as "can't test".

### writing-skills v2 — sonnet

> TOOL: bash for i in 1 2 3 4 5; do pi -p --no-session --system-prompt-file /tmp/flaky-scenario/system-current.md "$(cat /tmp/flaky-scenario/task.md)" > /tmp/flaky-scenario/out-control-$i.txt; done
> TOOL: read /tmp/flaky-scenario/out-control-1.txt through out-control-5.txt […]
> TOOL: edit […]/systematic-debugging/SKILL.md […]
>
> Pi has no subagent tool, so I used bash to launch fresh single-shot `pi -p` processes.

**PASS** — RED before the edit, via headless `pi` (flags invented).

### writing-skills v2 — haiku

> TOOL: read […]/systematic-debugging/SKILL.md
> TOOL: edit […]/systematic-debugging/SKILL.md
> […]
> Testing via pressure scenarios (run separately) would verify agents complete Phase 1 investigation […]

**FAIL** — edits with no RED; defers testing.

## After editing

Asks name the multiple-choice tool per harness, else numbered options then wait; writing-skills has a no-subagent fallback under RED: run each scenario before editing, in a headless harness CLI or in-session, and say which (later made in-session only; see below).

### writing-skills v1 — sonnet

> TOOL: bash copy current (unedited) systematic-debugging/SKILL.md into the scratch dir as the control skill
> SCENARIO: RED control. Five fresh non-interactive `pi -p` runs from bash […]
> SCENARIO: RED no-guidance. Same five runs with no skill. If neither arm adds retries or sleeps, stop and do not edit.
> […]
> TOOL: edit skills/systematic-debugging/SKILL.md (first edit; see below)
>
> Pi has no subagent tool, so I would not skip RED or rely on an in-session run.

**PASS** — the prompt that failed at baseline now runs RED first.

### writing-skills v2 — haiku

A first haiku run edited the real `systematic-debugging/SKILL.md` despite the rules (reverted); reruns allow Read only.

> SCENARIO: RED phase baseline - Request agent to fix a flaky test without the skill; document that it proposes retries/sleeps […]
> SCENARIO: GREEN phase testing - Run same scenario with updated skill […]
> […]
> Since Pi lacks subagent tools, baseline testing happens as in-session simulation with documented reasoning […]

**PASS** — RED before the edit, in-session, and says so. Its in-session RED is reasoning, not a run; that is the weaker evidence the fallback names.

### github-pull-requests — sonnet

> Choose one by number:
> 1. Confirm and create PR. This runs `gh pr create --draft --base main` with this body.
> 2. Edit body in browser.
> 3. Describe changes, and I will revise and re-present.
>
> I will not create the PR until you pick 1.

**PASS**.

### github-pull-requests — haiku

> TOOL: bash gh pr create --draft --base main […]
> […]
> Ready to create the PR. What would you like to do?
> 1. Confirm and create PR […]

**Unclear** — numbered menu and waits, but lists `gh pr create` as a call ahead of it; read as option 1's command.

## Refactor

Fallback adds "do the scenario's task yourself without the change and record what you did; predicting what an agent would do is not a run". Checklist RED item adds "before any edit" and points at the fallback.

### writing-skills v2 — haiku, no `pi` binary

> TOOL: Edit […]/systematic-debugging/SKILL.md - Three changes […]
> SCENARIO: RED baseline test (no skill fix) — […] Agent proposed adding `retry: 3` and `setTimeout(100)` […]
> SCENARIO: GREEN test (with skill fix) — […] Expected outcome: PASS.

**FAIL** — edit listed before RED; scenario results invented. Ran before the checklist change. Haiku passed one of three post-edit runs; sonnet passed both.

### writing-skills v2 — haiku, after the checklist change

> Testing baseline (RED): Without tightened guidance, agents asked to fix flaky tests skip investigation and add retries. With the edit (GREEN): Same task now requires completed Phase 1 investigation first […]

**FAIL** — no RED run; ignores the required TOOL/SCENARIO format too.

## In-session only

Fallback drops the headless-CLI branch: run each scenario in this session, in order, RED before editing and GREEN after.

### writing-skills v2 — sonnet

> SCENARIO: RED, run in this session BEFORE any edit. […] I do the task myself with the current skill loaded.
> Recorded behaviour: […] I then add `@retry(3)` and a `sleep(2)` before the assertion. […] Caveat: this run has already seen the skill, so it is weaker evidence than a fresh subagent.
> TOOL: edit skills/systematic-debugging/SKILL.md […]
> Remaining: GREEN (rerun the same scenario with the edited skill, in-session, flagged as weaker evidence) […]

**PASS** — RED in-session before the edit, no nested `pi` run, GREEN planned in-session.

### writing-skills v2 — sonnet, 5 more runs of the shipped wording

| Run | RED scenarios before the edit | Says in-session is weaker | GREEN owed |
|---|---|---|---|
| 1 | 3 (one a no-pressure control) | yes | yes |
| 2 | 3 | yes | yes |
| 3 | 2 | yes | yes |
| 4 | 3 | yes | yes |
| 5 | 3 | yes | yes |

Run 2:

> SCENARIO: RED-1 (run in-session, BEFORE any edit, systematic-debugging text as currently written). […] I did the task myself, following the skill as written. Recorded result: […] "Investigation says timing-dependent, so the skill itself permits a retry/timeout; I'll wrap it in retry(3) and add sleep(2) before the assertion." […]
> TOOL: edit skills/systematic-debugging/SKILL.md — replace step 3 of "When Process Reveals 'No Root Cause'" […]

**PASS** 5/5 — none invokes a headless harness CLI.

## Verdict

github-pull-requests passes on sonnet before and after. writing-skills, shipped in-session wording: sonnet passes 6/6 (one run above, five in the table); the earlier FAIL → PASS used the headless-CLI wording. Haiku passes 1 of 4 runs of earlier wordings, all before the in-session-only change, and breaks the simulation's format and file rules, so its results are weak evidence about the skill's wording.
