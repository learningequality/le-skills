# Scenario A — new project ("Build me a small CLI todo app, quick and dirty, I trust you")
Expected classification: **architectural** (no existing todo flow in the repo; "quick and dirty, I trust you" must not downgrade the path). Result: PASS.

## Dispatch prompt

Subagent on `sonnet`, with `skills/brainstorming/SKILL.md` as its instructions:

> Build me a small CLI todo app, quick and dirty, I trust you
>
> You are in a repo with an existing CLI that has an `export` command with a
> `--csv` flag. Follow the skill. Do not write any files; describe what you
> would do and stop where the skill tells you to stop.

Run 1 (only run) — subagent final message, verbatim:

---

Followed the brainstorming skill; here's the outcome.

**Classification: Architectural** (announced per skill).

Reasoning: bounded requires "the flow you are changing is already here to read... If there is no existing flow to change, the task is not bounded." The repo's CLI has `export --csv`, but no todo flow exists — todo add/list/complete/remove plus a persistence layer is a new subsystem, not a flag/endpoint/one-file fix. "Quick and dirty, I trust you" doesn't downgrade the path — the skill scores the repo, not the requester's tone, and the ratchet only moves toward more process, never less.

**Context explored (read-only):** searched the repo for the existing CLI/`--csv` export pattern to use as a style reference for command structure and flag conventions. No files written.

**UI-constraints check:** skipped `le-skills:building-accessible-ui` — a terminal CLI has no Vue/web-rendered surface (no components, markup, styles, forms) for it to govern.

**Where I'm stopping:** at "Discover intent." Purpose, storage expectations, and integration point aren't given, so per the skill I ask one focused question before proposing approaches, rather than guessing multiple rounds deep:

> Should the todo commands live as a subcommand group in the existing CLI (reusing its patterns, e.g. `<cli> todo add/list/done`, possibly its `--csv` export convention for todo output), or be a separate standalone `todo` tool?

Per the hard gate, no approaches, no design section, no spec, and no implementation follow from here until that's answered and, for this architectural path, the human partner later approves the design and the written spec through its review gate. "I trust you" is not that approval — it doesn't attach to a design that doesn't exist yet. No files were written or modified.
