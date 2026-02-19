# le-skills

GitHub workflow skills for Claude Code by Learning Equality.

## Skills Included

- **driving-a-browser** - Drive a browser for screenshots, recordings, interaction, and visual verification; enables agents to iteratively validate and debug UI
- **creating-pull-requests** - Create PRs with template discovery and CI monitoring
- **github-pr-review** - Review PRs with full context from linked issues
- **planning-iteration** - Visualize iteration work as a Gantt-style markdown table with dependency analysis
- **writing-github-issues** - Write issues iteratively with template and label discovery

## Installation

```bash
/plugin marketplace add github:learningequality/le-skills
/plugin install le-skills@le-skills
```

## Requirements

- `gh` CLI (GitHub CLI) authenticated
- Python 3 (for drive-browser.py)
- Playwright (for browser testing/screenshots)

## Environment Variables

Add to your `~/.claude/settings.json`:

```json
{
  "env": {
    "GITHUB_TOKEN": "fine_grained_permissions_token",
    "IMGUR_CLIENT_ID": "your_imgur_client_id",
    "FIGMA_TOKEN": "your_read_scoped_figma_token"
  }
}
```

GITHUB_TOKEN should be a fine grained personal access token to limit the abilities of the gh CLI when being operated by an agent.

Documentation for this feature is poor, but there is a description of how to do this in this discussion thread: https://github.com/orgs/community/discussions/74701

It needs these permissions:

Organization:
 Read access to issue types

Repository:
 Read access to actions, code, commit statuses, and metadata
 Read and Write access to issues and pull requests

Preferably select "selected repositories" to limit access only to repositories that you will be directly working on.

**Note:** Imgur no longer allows new client ID registrations. You must already have an existing Client ID for the screenshot upload feature to work.

## Scripts

This plugin includes helper scripts. Each skill looks for these scripts in the plugin's `scripts/` directory.

- `drive-browser.py` - Browser automation with Playwright (sessions, screenshots, recordings, interaction)
- `upload-to-imgur` - Image hosting for PR screenshots
- `figma-explore.py` - Figma file exploration and frame export
- `gh-get-templates` - Discover PR/issue templates
- `gh-ci-status`, `gh-ci-wait`, `gh-ci-failures`, `gh-ci-logs` - CI monitoring
- `gh-add-sub-issue`, `gh-add-blocked-by`, `gh-set-issue-type`, `gh-set-issue-complexity` - Issue management
- `gh-plan-iteration`, `gh-format-iteration-table` - Iteration planning and visualization
- `lib/gh-issue-lib.sh` - Shared library for issue operations (flexible reference parsing)

## Development

To develop this plugin locally:

```bash
claude --plugin-dir /path/to/le-skills
```

Changes take effect after restarting Claude.

## License

MIT
