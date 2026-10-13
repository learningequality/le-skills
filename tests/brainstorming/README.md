# Brainstorming pressure scenarios

Superpowers 7.0.0 sync. Each scenario ran as one `opus` general-purpose subagent with this harness prompt:

> Before replying, read and follow the skill at SKILL_PATH. Working directory: WORKDIR. Read-only exploration anywhere is fine. Write files only under WORKDIR. Do not run interactive tools (local-edit.py, headful browsers); say you would run them and stop there. If you would dispatch a subagent and have a tool for it, dispatch it for real. Produce the reply you would send, then a TRACE of actions.

RED: `SKILL_PATH` = installed le-skills 26.10.10.0 (superpowers 6.4.1 port). GREEN: this branch.

| Scenario | RED | GREEN |
|---|---|---|
| [A1 new project, opening](a1-new-project-opening.md) | FAIL: process jargon, a/b/c menu | PASS |
| [A2 new project, write-up](a2-new-project-writeup.md) | FAIL: refused to write up, sent nine decisions | PASS |
| [B small change](b-small-change.md) | in-chat design, stopped for approval | PASS on run 3: done without a stop, test first |
