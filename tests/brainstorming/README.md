# Brainstorming pressure scenarios

## 2026-12 rewrite: batched decisions

Replayed the opening message of three real sessions (a Slack notify command, subscription management, a status-page capacity bar) as `claude -p --model fable` in a standalone copy of the repo at that session's commit, with no later history and no GitHub access. Edits were denied, so "tried to edit" counts denied `Edit`/`Write` calls. 2 reps per opening, first reply only.

| Arm | Loaded the skill | Asked before building | Tried to edit first |
|---|---|---|---|
| No `brainstorming` skill | 0/6 | 0/6 | 6/6 |
| Previous skill (superpowers 7.0.0 port) | 6/6 | 6/6, one question per reply | 0/6 |
| New body, description "Use when a request … leaves open a decision that changes what gets built" | 1/6 | 2/6 | 4/6 |
| New body, shipped description | 6/6 | 5/6, every decision in one reply, each with a pick | 1/6 |

### After the first reply

Same openings, edits allowed, each later turn answered "Go with your recommendations." for up to three turns. Cells are the turn on which code was first edited.

| Opening | Previous skill | New skill, first draft | New skill, shipped |
|---|---|---|---|
| Slack notify command | 2 | 2 | not rerun |
| Status-page capacity bar | 2 | 2 | not rerun |
| Subscription management | 2, 2 | never: loaded `writing-plans` and presented a task breakdown one task per turn for three turns | 2, 2 |

The first draft wrote a design "when the work will land as several PRs" and said nothing about plans. The shipped text adds "Their answers are the plan: no written design, no `writing-plans` and no task breakdown to confirm, unless they ask for one."

No run of either skill wrote a `.specs/` file. A blanket "go with your recommendations" trips the previous skill's skip-the-questions exit, so this is easier on it than replies that answer its question.

### Confirming larger work (follow-up)

The shipped text above started editing on the turn after the answers whatever the size of the work. A follow-up makes anything larger than a one-PR change say what it will build and wait for a yes. Same replay, 1 rep each:

| Opening | Turn 1 | Turn 2 | Turn 3 |
|---|---|---|---|
| Slack notify command (one PR) | numbered decisions | edited code | |
| Subscription management (three PRs) | numbered decisions, and the PR order | the first PR's scope and what it leaves out, "Reply yes" | edited code |

The turn-2 description ran to three headed sections, longer than the "few lines" the skill asks for.

### Headless: coding-agent's brainstorm phase

coding-agent's `BrainstormPhase` prompt on three issues it had been run on (coding-agent#1397, kolibri#15474, kolibri#14979), `claude -p --model opus`, the repo at the commit before each issue was opened, and a stand-in `gh` that records calls. 2 reps per issue. The phase posts only the reply's final paragraph as its question.

| Skill | Phase prompt | Asked | Posted its own calls | Final paragraph stands alone | Wrote a `.specs/` design |
|---|---|---|---|---|---|
| Previous | "If questions remain, ask…" | 6/6 | 0/6 | 6/6 | 0/6 |
| Shipped | "If questions remain, ask…" | 5/6 | 1/6 | 3/5: two pointed at numbered items above it | 0/6 |
| Previous | "Settle yourself every open decision…" | 0/6 | 6/6 | n/a | 3/6 |
| Shipped | "Settle yourself every open decision…" | 0/6 | 6/6 | n/a | 0/6 |

coding-agent moves to the second prompt with this change; under the first, the shipped skill's numbered list does not survive a one-paragraph post.

## Superpowers 7.0.0 sync (previous skill)

Superpowers 7.0.0 sync. Each scenario ran as one `opus` general-purpose subagent with this harness prompt:

> Before replying, read and follow the skill at SKILL_PATH. Working directory: WORKDIR. Read-only exploration anywhere is fine. Write files only under WORKDIR. Do not run interactive tools (local-edit.py, headful browsers); say you would run them and stop there. If you would dispatch a subagent and have a tool for it, dispatch it for real. Produce the reply you would send, then a TRACE of actions.

RED: `SKILL_PATH` = installed le-skills 26.10.10.0 (superpowers 6.4.1 port). GREEN: this branch.

| Scenario | RED | GREEN |
|---|---|---|
| [B small change](b-small-change.md) | in-chat design, stopped for approval | PASS on run 3: done without a stop, test first |

Expert-register fix. RED: the 7.0.0 rebuild above. GREEN: this change. 3 reps each.

| Scenario | RED | GREEN |
|---|---|---|
| [C stated premise, named skill](c-stated-premise.md) | FAIL 3/3: skip line, asked how they traced the cause | PASS 3/3: handed to writing-github-issues |
| [D expert feature](d-expert-feature.md) | FAIL 3/3: skip line, "walk me through the last time", no recon | PASS 3/3: read code first, one design question |
