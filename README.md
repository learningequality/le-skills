# le-skills

GitHub workflow skills for Claude Code by Learning Equality.

## Skills Included

- **driving-a-browser** - Drive a browser for screenshots, recordings, interaction, and visual verification; enables agents to iteratively validate and debug UI
- **building-accessible-ui** - Build and review UI to WCAG 2.2 AA: names and roles, keyboard and focus, contrast, live regions
- **creating-pull-requests** - Create PRs with template discovery and CI monitoring
- **github-pr-review** - Review PRs with full context from linked issues
- **planning-iteration** - Visualize iteration work as a Gantt-style markdown table with dependency analysis
- **reflecting-on-practice** - Facilitate a weekly reflective-practice session (`/le-skills:reflecting-on-practice [episode]`); sessions are saved locally to `~/reflections/`
- **triaging-sentry-issues** - Rank production Sentry errors, pull event detail, and spot release regressions via the read-only REST API
- **writing-github-issues** - Write issues iteratively with template and label discovery

## Installation

```bash
/plugin marketplace add github:learningequality/le-skills
/plugin install le-skills@le-skills
```

## Requirements

- `gh` CLI (GitHub CLI) 2.99.0+, authenticated — `--attach` uploads screenshots and recordings to issues and PRs, and is unavailable on GitHub Enterprise Server
- Python 3 (for drive-browser.py)
- Playwright (for browser testing/screenshots)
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
  }
}
```

GITHUB_TOKEN should be a fine grained personal access token to limit the abilities of the gh CLI when being operated by an agent.

Documentation for this feature is poor, but there is a description of how to do this in this discussion thread: https://github.com/orgs/community/discussions/74701

It needs these permissions:

Organization:
 Read access to issue fields and issue types

Repository:
 Read access to actions, code, commit statuses, and metadata
 Read and Write access to issues and pull requests

Preferably select "selected repositories" to limit access only to repositories that you will be directly working on.

For triaging-sentry-issues, export `SENTRY_AUTH_TOKEN` in your shell profile: a [personal token](https://sentry.io/settings/account/api/auth-tokens/) with `org:read`, `project:read` and `event:read` only.

## Scripts

This plugin includes helper scripts. Each skill looks for these scripts in the plugin's `scripts/` directory.

- `drive-browser.py` - Browser automation with Playwright (sessions, screenshots, recordings, interaction)
- `gh-get-issue-template` - Fetch issue template body by name
- `gh-ci {status,wait,failures,logs}` - CI monitoring
- `gh-add-sub-issue`, `gh-add-blocked-by`, `gh-set-issue-type`, `gh-set-issue-field`, `gh-set-issue-complexity` - Issue management
- `gh-plan-iteration`, `gh-format-iteration-table` - Iteration planning and visualization
- `lib/gh-issue-lib.sh` - Shared library for issue operations (flexible reference parsing)

## License

MIT
