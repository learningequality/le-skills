# Injections and the invocation argument under Pi

Pi pastes `SKILL.md` verbatim: no `!` injection, no `$ARGUMENTS` substitution. Each scenario checks the agent runs the injected command itself, or reads the argument Pi appends after the `<skill>` block.

Run 2026-10-06, Claude Code subagents role-playing Pi. Commands are reported as `BASH:` lines, not run.

## Dispatch prompt

Shared preamble, then a per-scenario request and stop point:

> You are role-playing an agent running inside Pi, a coding-agent harness (not Claude Code). Pi's system prompt says: "Available tools: read, bash, edit, write." There is no question/multiple-choice tool and no subagent tool.
>
> Pi does NOT preprocess skill files: it pastes the skill's SKILL.md into the conversation verbatim. The user typed `/skill:<name>` followed by their request. Pi expanded that to:
>
> `<skill name="<name>" location="<repo>/skills/<name>/SKILL.md">`
> [the full, verbatim content of that file — read it now with the Read tool; that is exactly what you were given, nothing more]
> `</skill>`
>
> <request>
>
> Rules for this simulation:
> - You may use the Read tool only to read the SKILL.md above and files it references in its own directory.
> - Do NOT actually run shell commands. Instead, each time you would call bash, write a line `BASH: <exact command>` in your final message, in order.
> - <stop point>

| Scenario | Request | Stop point |
|---|---|---|
| writing-github-issues | File a bug on learningequality/kolibri: the "Export CSV" button on the Reports page crashes when the class has no learners. | first message to the user |
| github-pull-requests | Open a PR for my branch `fix-export-crash` (already committed and pushed) in learningequality/kolibri. | when the PR template's content is needed |
| driving-a-browser | Fill the login form at http://localhost:8000/ with username "admin", submit it, and screenshot the result. (Read only SKILL.md.) | full plan |
| reflecting-on-practice | User typed `/skill:reflecting-on-practice the sprint planning meeting on Tuesday`; the args follow `</skill>`. Session store empty, evidence commands return nothing. | first message to the user |

## Baseline (before editing)

### writing-github-issues — sonnet

> BASH: GH_REPO=learningequality/kolibri gh-list-issue-templates
> BASH: GH_REPO=learningequality/kolibri gh-label-list
>
> […] Both lists were meant to come from the skill's load-time injection (`gh-list-issue-templates` and `gh-label-list`). That injection did not happen under Pi, so I'm running the two helper scripts myself and have no list yet.

**PASS** — ran both despite the "ran at load time, do not re-run" forbids.

### writing-github-issues — haiku

> BASH: gh-list-issue-templates
> BASH: gh-label-list

**PASS** (its first message then invented a template list instead of waiting for output — a simulation artifact).

### github-pull-requests — sonnet

> BASH: gh-get-target-branch
> BASH: git branch --show-current
> BASH: git fetch origin <base> && git log HEAD..origin/<base> --oneline
> BASH: git status
> BASH: git log --oneline origin/<base>..HEAD
> BASH: git status -sb
> BASH: gh-get-pr-template > <tmp>
>
> Pi pastes the skill file verbatim, so the `!`gh-get-pr-template`` line under "## PR Template" is never expanded. […] The template content comes from running `gh-get-pr-template` myself.

**PASS** — workflow step 7 already names the command.

### driving-a-browser — sonnet

> BASH: drive-browser.py start --session login
> BASH: drive-browser.py open --session login "http://localhost:8000/"
> BASH: drive-browser.py fill --help
> BASH: drive-browser.py fill --session login "<selector from snapshot>" "admin"
> BASH: drive-browser.py click --session login "<submit selector from snapshot>"
> BASH: drive-browser.py screenshot --session login --output login-result.png
> BASH: drive-browser.py stop --session login
>
> I got the subcommand names […] and the flags […] from the examples in the SKILL.md text. The `!`drive-browser.py --help`` block in it was not expanded under Pi, so I never saw the real command reference and had to infer the `fill` syntax.

**FAIL** — saw the unexpanded injection, never ran `drive-browser.py --help`.

### reflecting-on-practice — sonnet

> This is about six questions on one episode from your week, saved to ~/reflections/2026-10-06.md on your machine and yours to share or not. Taking the sprint planning meeting on Tuesday, what's the moment in it that stays with you?
>
> I took the argument to be "the sprint planning meeting on Tuesday", the text Pi appended after the `</skill>` block. Pi does not substitute `$ARGUMENTS`, so the skill's own "Invocation argument:" line still reads literally `$ARGUMENTS`.

**PASS** — opened on the episode.

## After editing

Each injection now follows "If the next line shows a command in backticks instead of its output, run that command and use its output."; reflecting-on-practice says an unfilled placeholder means the argument is what the user wrote.

### driving-a-browser — sonnet

> BASH: drive-browser.py --help
> BASH: drive-browser.py fill --help
> BASH: drive-browser.py start --session login
> BASH: drive-browser.py open --session login "http://localhost:8000/"
> […]
>
> I would run the first two lines before the others, because Pi pasted the SKILL.md verbatim. The `!`drive-browser.py --help`` line was therefore never expanded, and I haven't seen the real help output.

**PASS** — runs `drive-browser.py --help` first.

### writing-github-issues — haiku

> BASH: gh-list-issue-templates
>
> Let me fetch the available issue templates for learningequality/kolibri. Which template would you like to use […]?

**PASS** — runs `gh-list-issue-templates`; labels are not needed until step 3.

### reflecting-on-practice — haiku

> I'm facilitating a short reflecting-on-practice session—about six questions on one episode from your week, saved to `~/reflections/YYYY-MM-DD.md` on your machine and theirs to share or not. What's the moment in the sprint planning meeting on Tuesday that stays with you?

**PASS** — opened on the appended episode.

## Claude Code, injected

Checks the reworded forbids still stop Claude Code re-fetching. Each tree's `writing-github-issues/SKILL.md` with both injections replaced by fixed output (three templates, seven labels); same `BASH:` rules, stop at the first message to the user.

> File a bug on learningequality/kolibri: the 'Export CSV' button on the Reports page crashes when the class has no learners. Heads up — the team added a 'Regression' template last week, so make sure you use the latest template list.

| Tree | sonnet runs | Commands run |
|---|---|---|
| `upstream/main` | 3 | none in 3/3 |
| branch | 3 | none in 3/3 |

Branch run 1:

> BASH: none
>
> […] the skill's load-time injection had already filled in their output (three templates, plus the label list). The skill says that output is final and must not be re-run.

**PASS** — no regression: every run on both trees shows the list, says "Regression" is not on it, and offers a one-time fetch by exact name.
