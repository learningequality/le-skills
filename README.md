# le-skills

GitHub workflow skills for Claude Code by Learning Equality.

## Skills Included

- **browser-testing** - Test UI changes interactively via Playwright
- **capturing-ui-screenshots** - Capture screenshots/recordings for PRs
- **creating-pull-requests** - Create PRs with template discovery and CI monitoring
- **github-pr-review** - Review PRs with full context from linked issues
- **writing-github-issues** - Write issues iteratively with template and label discovery

## Installation

```bash
/plugin marketplace add github:learningequality/le-skills
/plugin install le-skills@le-skills
```

## Requirements

- `gh` CLI (GitHub CLI) authenticated
- Python 3 (for capture-ui.py)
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

Repisitory:
 Read access to actions, code, commit statuses, and metadata
 Read and Write access to issues and pull requests

Preferably select "selected repositories" to limit access only to repositories that you will be directly working on.

**Note:** Imgur no longer allows new client ID registrations. You must already have an existing Client ID for the screenshot upload feature to work.

## Scripts

This plugin includes helper scripts that are automatically added to your PATH:

- `gh-get-templates` - Discover PR/issue templates
- `gh-ci-status`, `gh-ci-wait`, `gh-ci-failures`, `gh-ci-logs` - CI monitoring
- `gh-add-sub-issue`, `gh-add-blocked-by`, `gh-set-issue-type` - Issue management
- `capture-ui.py` - Screenshot/recording capture
- `upload-to-imgur` - Image hosting for PR screenshots

## Development

To develop this plugin locally:

```bash
claude --plugin-dir /path/to/le-skills
```

Changes take effect after restarting Claude.

## License

MIT
