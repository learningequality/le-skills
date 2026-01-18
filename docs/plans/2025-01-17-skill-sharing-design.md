# le-skills Plugin Design

## Goal

Share Claude Code skills from personal development with the team and potentially broader community, while maintaining an easy development workflow.

## Key Decisions

1. **Plugin format** - Use Claude's plugin system for one-command installation
2. **Development mode** - Use `--plugin-dir` flag for local development without symlinks
3. **Scripts bundled** - Include helper scripts in the plugin with session-start hook for PATH
4. **5 skills shared** - All except git-worktrees (has local dependencies)

## Structure

```
le-skills/
├── .claude-plugin/
│   └── plugin.json           # Plugin metadata
├── hooks/
│   ├── hooks.json            # Hook configuration
│   └── SessionStart.sh       # Adds scripts/ to PATH
├── scripts/                  # Helper scripts
├── skills/                   # 5 skill directories
├── docs/plans/               # Design documents
├── README.md
└── LICENSE
```

## Development Workflow

Run Claude with local plugin:
```bash
claude --plugin-dir /var/home/richard/github/le-skills
```

Edit skills/scripts directly in repo. Restart Claude to pick up changes.

## User Installation

```bash
/plugin marketplace add github:learningequality/le-skills
/plugin install le-skills@le-skills
```

## Skills Included

- browser-testing
- capturing-ui-screenshots
- creating-pull-requests
- github-pr-review
- writing-github-issues

## Scripts Included

- capture-ui.py
- gh-add-blocked-by
- gh-add-sub-issue
- gh-ci-failures
- gh-ci-logs
- gh-ci-status
- gh-ci-wait
- gh-get-templates
- gh-set-issue-type
- upload-to-imgur

## Requirements

- `gh` CLI authenticated
- Python 3
- Playwright
- Imgur Client ID (existing - new registrations unavailable)
