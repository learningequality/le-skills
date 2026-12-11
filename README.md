# le-skills

GitHub workflow skills for Claude Code, Pi, Codex CLI, Mistral Vibe and Antigravity CLI (agy) by Learning Equality.

Published so contributors to Learning Equality projects can use the skills our team uses. This repository does not accept issues or pull requests from outside the team.

## For contributors

These skills work without Learning Equality org access:

- **github-pull-requests**, **composing-commit-history**, **test-driven-development** and **terse-writing** for the PR itself
- **building-accessible-ui** and **driving-a-browser** for UI changes
- **writing-github-issues** for reporting what you found; setting labels, issue types and relationships needs triage access and is not supported without it, so those steps are skipped

**triaging-sentry-issues** needs membership of our Sentry org.

## Skills Included

- **brainstorming** - Read the code, then ask every open decision in one message before building
- **building-accessible-ui** - Build and review UI to WCAG 2.2 AA: names and roles, keyboard and focus, contrast, live regions
- **composing-commit-history** - Turn uncommitted work or messy history into logical review-sized commits
- **driving-a-browser** - Drive a browser for screenshots, recordings, interaction, and visual verification; enables agents to iteratively validate and debug UI
- **github-pr-review** - Review PRs with full context from linked issues
- **github-pull-requests** - Create PRs with template discovery and CI monitoring
- **reflecting-on-practice** - Facilitate a weekly reflective-practice session (Claude Code `/le-skills:reflecting-on-practice [episode]`, Pi `/skill:reflecting-on-practice [episode]`, Codex `$le-skills:reflecting-on-practice [episode]`, Vibe and agy `/reflecting-on-practice [episode]`); sessions are saved locally to `~/reflections/`, or given as a document in the Claude app
- **terse-writing** - Cut padding, hedging and restated context from PRs, issues, commits and comments
- **test-driven-development** - Write the failing test first, then the code that passes it
- **triaging-sentry-issues** - Rank production Sentry errors, pull event detail, and spot release regressions via the read-only REST API
- **using-worktrees** - Create, check out, remove and prune git worktrees as sibling dirs via worktrunk (`wt`)
- **writing-github-issues** - Write issues iteratively with template and label discovery
- **writing-plans** - Turn a spec into a multi-step implementation plan
- **writing-release-notes** - Edit a draft GitHub release's generated notes into feature or patch release notes
- **writing-skills** - le-skills rules for creating, trimming and testing skills, on top of Anthropic's `skill-creator`

## Installation

### Claude Code

```bash
/plugin marketplace add https://github.com/learningequality/le-skills.git
/plugin install le-skills@le-skills
```

### Pi

```bash
pi install git:https://github.com/learningequality/le-skills
```

Update with `pi update --extensions`. Every merge to `main` is a release; append `@v<version>` to pin one.

The package loads the skills, puts the helper scripts on `PATH` for the session and registers the terse-writing gate as an extension.

If you installed with `install-agents.sh` before, re-run it once to remove the old gate link from `~/.pi/agent/extensions`. If you also use it for Codex, Pi finds the skills in both places and warns about duplicate names; turn off the package's skills with `pi config`.

### Codex CLI, Mistral Vibe and Antigravity CLI (agy)

```bash
git clone https://github.com/learningequality/le-skills.git ~/.local/share/le-skills
bash ~/.local/share/le-skills/scripts/install-agents.sh
```

This checks out the newest release, links each skill into `~/.agents/skills` and writes a wrapper per helper script into `~/.local/bin`, which must be on your `PATH`. Vibe reads `~/.agents/skills` too. If agy is installed, the skills are also linked into `~/.gemini/antigravity-cli/skills`. Re-run the same command to update; it prunes skills and helpers a release removed and leaves entries it did not create alone.

It also registers the terse-writing gate as a PreToolUse hook in `${CODEX_HOME:-~/.codex}/hooks.json` that Codex asks you to trust once under `/hooks`. If `/hooks` lists nothing, also set `codex_hooks = true` under `[features]` in `${CODEX_HOME:-~/.codex}/config.toml`.

If Vibe or agy is installed, the gate is also registered in `${VIBE_HOME:-~/.vibe}/hooks.toml` or `~/.gemini/config/hooks.json`.

Vibe and agy can load this repo as a plugin as well (`~/.vibe/plugins/le-skills`, `agy plugin install`), but a plugin can neither put the helpers on `PATH` nor, under Vibe, run the gate. Use the installer; installing both shows every skill twice, once with a `le_skills:` or `le-skills:` prefix.

Skills reference each other by bare name. Under Claude Code with superpowers also installed, names both ship (`writing-plans`, `brainstorming`, …) can load superpowers' copy; disable one plugin.

## Requirements

- `gh` CLI (GitHub CLI) 2.99.0+, authenticated — `--attach` uploads screenshots and recordings to issues and PRs, and is unavailable on GitHub Enterprise Server
- Python 3 (for drive-browser.py)
- Playwright (for browser testing/screenshots)
- [uv](https://docs.astral.sh/uv/) (runs drive-browser.py, and the archived Playwright releases behind `start --version`)
- [Vale](https://vale.sh) (optional, for the terse-writing gate)

Without Vale the terse-writing gate allows everything silently — it never
blocks a session, but it also stops checking outbound PR and review prose.

```bash
brew install vale        # or: scoop install vale, apt install vale,
                         #     go install github.com/errata-ai/vale/v3@latest
```

## Environment Variables

Add to your `~/.claude/settings.json`:

```json
{
  "env": {
    "GITHUB_TOKEN": "fine_grained_permissions_token",
    "SENTRY_AUTH_TOKEN": "sentry_personal_token",
    "BROWSERSTACK_USERNAME": "browserstack_username",
    "BROWSERSTACK_ACCESS_KEY": "browserstack_access_key"
  }
}
```

GITHUB_TOKEN should be a fine grained personal access token to limit the abilities of the gh CLI when being operated by an agent.

Documentation for this feature is poor, but there is a description of how to do this in this discussion thread: https://github.com/orgs/community/discussions/74701

It needs these permissions:

Organization (Learning Equality members only):
 Read access to issue fields and issue types

Repository:
 Read access to actions, code, commit statuses, and metadata
 Read and Write access to issues and pull requests

Preferably select "selected repositories" to limit access only to repositories that you will be directly working on.

SENTRY_AUTH_TOKEN, for triaging-sentry-issues, should be a [personal token](https://sentry.io/settings/account/api/auth-tokens/) with `org:read`, `project:read` and `event:read` only.

BROWSERSTACK_USERNAME and BROWSERSTACK_ACCESS_KEY, for driving-a-browser on BrowserStack, come from your [BrowserStack account settings](https://www.browserstack.com/accounts/settings). To use an already-running tunnel with proxied auth, set `BROWSERSTACK_LOCAL_IDENTIFIER` instead.

## Scripts

Skills call these helpers by name from `PATH`. Under Claude Code the plugin's SessionStart hook prepends `scripts/` to `PATH`, and under Pi the package's extension does; under Codex CLI, Vibe and agy the installer puts wrappers in `~/.local/bin`.

- `drive-browser.py` - Browser automation with Playwright (sessions, screenshots, recordings, interaction)
- `gh-get-issue-template` - Fetch issue template body by name
- `gh-ci {status,wait,failures,logs}` - CI monitoring
- `gh-add-sub-issue`, `gh-add-blocked-by`, `gh-set-issue-type`, `gh-set-issue-field`, `gh-set-issue-complexity` - Issue management
- `lib/gh-issue-lib.sh` - Shared library for issue operations (flexible reference parsing)

## License

MIT
