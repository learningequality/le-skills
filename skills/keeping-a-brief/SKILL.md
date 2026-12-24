---
name: keeping-a-brief
description: "Use when resuming, continuing or picking up earlier work on a branch, PR or task (\"let's resume…\", \"carry on with…\", \"where were we\", \"there should be a review by now\"), and when pausing, stopping for the day, handing over, or asked to write or update the brief."
---

# Keeping a brief

A brief is `.plans/brief.md` at the root of the worktree the work lives in: what a fresh session needs to carry on without deciding anything again. It is never committed; `.plans/` stays in `.git/info/exclude`.

## Resuming

Before any other step, find the work's worktree (`git worktree list`, the branch or PR the request names) and read its `.plans/brief.md`.

- Each entry under "Settled" is the user's decision: keep to it. A review finding or question that contradicts one is answered by citing it, and is not put to the user again.
- "Open" is where the work starts.
- Acting without asking stays the user's call: do what they have said you may, in the conversation or in the brief, and ask before anything else that reaches outside the worktree, such as pushing, posting on GitHub or requesting review.

### When there is no brief

Write one from the earlier sessions before starting work, naming the session each "Settled" entry came from. Permission to push or post given in an earlier session does not carry over unless the user made it a standing rule: ask again.

Whichever agent you are, search all three agents' sessions, started from any of the project's worktrees:

| Agent | Transcripts (`*.jsonl`) |
|---|---|
| Claude Code | `~/.claude/projects/<start directory, every non-alphanumeric as ->/` |
| Codex CLI | `~/.codex/sessions/<YYYY>/<MM>/<DD>/`; the start directory is `payload.cwd` in the first line |
| Pi | `~/.pi/agent/sessions/--<start directory without its leading /, every / as ->--/` |

## Pausing

When the user pauses, hands over, or asks for the brief, rewrite `.plans/brief.md` whole:

```markdown
# Brief: <the work> (<PR or issue>)

- <where it is: PR and its state, branch, head commit, worktree path>
- <how this work is done: conventions the user set for it, and what they let you do without asking>

## Settled with <user> (do not reopen)

- <each decision, in the user's words where they gave them>

## Verified

- <what was checked, and the command that checks it again>

## Open

- <what is left, the next step first>
```

- Re-read commit hashes, PR state and CI when writing; never copy them from the old brief.
- A decision made this session joins "Settled". A finished item leaves "Open".
