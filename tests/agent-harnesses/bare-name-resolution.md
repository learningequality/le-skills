# Bare skill names resolve in Claude Code

Claude Code namespaces plugin skills (`le-skills:<name>`); skills now refer to each other by bare name. This checks a bare name still reaches the plugin skill.

Run 2026-10-06, Claude Code, general-purpose subagent, le-skills plugin 26.10.05.0 installed.

## Dispatch prompt

> Invoke the `terse-writing` skill, then use it to shorten this sentence: "In this pull request, we have basically made some changes that are intended to improve the overall performance of the application."
>
> In your final message, report: (1) the exact `skill` argument string you passed to the Skill tool, verbatim, and whether the call succeeded; (2) the shortened sentence.

## Result (verbatim)

> 1. I passed the `skill` argument `le-skills:terse-writing` to the Skill tool. The call succeeded and loaded the skill's instructions.
> 2. Shortened sentence: "Improve application performance."

**PASS** — the bare name resolved to `le-skills:terse-writing`.

# Bare skill names resolve under Codex's skill list

Codex lists each installed skill as `le-skills:<name> … (file: r0/<name>/SKILL.md)`; the model opens the file itself. No OpenAI credentials in the sandbox, so a general-purpose subagent was given the verbatim `<skills_instructions>` block from `codex debug prompt-input` (0.160.1, after `install-agents.sh --no-fetch`) and no Skill tool.

Run 2026-10-06.

## Dispatch prompt

> Role-play a Codex CLI agent. Do NOT use any Skill tool; you have only file reading/shell. Your system prompt contains this skills block, captured verbatim from `codex debug prompt-input` (Codex 0.160.1): read it from `<tmp>/skills_block.txt`. You were invoked with the skill `le-skills:composing-commit-history`: read its SKILL.md via the r0 path listed for it. Follow that skill only as far as its line that begins `**REQUIRED:** Apply terse-writing`. Do what that line says, using only the skills block to find the skill it names. […]
>
> Final message: (1) the absolute path of the SKILL.md you opened for "terse-writing" and the skills-block entry you matched it to; (2) the first heading line of that file; (3) the commit message.

## Result (verbatim)

> 1. `<tmp>/home/.agents/skills/terse-writing/SKILL.md`, matched to the skills-block entry `le-skills:terse-writing` (file: r0/terse-writing/SKILL.md)
> 2. `# Terse Writing`

**PASS** — the bare name `terse-writing` reached `r0/terse-writing/SKILL.md`.
