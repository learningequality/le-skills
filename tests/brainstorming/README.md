# Brainstorming pressure scenarios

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
