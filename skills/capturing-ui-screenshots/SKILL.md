---
name: capturing-ui-screenshots
description: Use when PR has UI changes and needs screenshots or recordings - automates browser capture via Playwright given a URL and optional interaction sequence
---

# Capturing UI Screenshots

## Scripts Location

This skill uses helper scripts from the le-skills plugin. The scripts are located at `{PLUGIN_ROOT}/scripts/` where `{PLUGIN_ROOT}` is two directories up from this skill's base directory.

When running scripts, use the full path (replace `{PLUGIN_ROOT}` with the actual path shown in "Base directory for this skill").

## Overview

Automate screenshot and video capture of UI changes using Playwright. Invoked by PR creation workflow when UI changes detected.

## Prerequisites

- Dev server running (not managed by this skill)
- Playwright installed: `pip install playwright && playwright install chromium`

## Interface

Caller provides:
- **url** - Starting URL (required)
- **actions** - Interaction sequence (optional, for recordings)
- **output** - Output path (optional, defaults to timestamped file)
- **credentials** - Auth credentials if page requires login (optional)

## Usage

```bash
# Simple screenshot
python {PLUGIN_ROOT}/scripts/capture-ui.py screenshot "http://localhost:8000/admin/conversations/1/"

# Screenshot with custom output
python {PLUGIN_ROOT}/scripts/capture-ui.py screenshot "http://localhost:8000/page" --output ui-change.png

# Screenshot with auth
python {PLUGIN_ROOT}/scripts/capture-ui.py screenshot "http://localhost:8000/admin/" \
  --auth-url "http://localhost:8000/account/login/" \
  --username admin --password secret

# Video recording with interactions
python {PLUGIN_ROOT}/scripts/capture-ui.py video "http://localhost:8000/page" \
  --actions '[{"click": "#play-button"}, {"wait": 2000}, {"click": "#stop-button"}]'
```

## Actions Format

JSON array of interaction objects:

| Action | Format | Example |
|--------|--------|---------|
| Click | `{"click": "selector"}` | `{"click": "#submit-btn"}` |
| Fill | `{"fill": ["selector", "value"]}` | `{"fill": ["#email", "test@example.com"]}` |
| Wait | `{"wait": milliseconds}` | `{"wait": 1000}` |
| Scroll | `{"scroll": "selector"}` | `{"scroll": "#footer"}` |

## Authentication Flow

If page redirects to login:
1. If `--auth-url`, `--username`, `--password` provided: auto-login
2. Otherwise: script exits with error, prompt user for credentials

## Output

- Screenshots: PNG files
- Videos: WebM files
- Returns path to captured file on stdout

## Uploading to GitHub

GitHub's PR comment API doesn't support file uploads. Use imgur via `upload-to-imgur`:

```bash
# Upload and get URL
url=$({PLUGIN_ROOT}/scripts/upload-to-imgur screenshot.png)

# Add to PR comment
gh pr comment 19 --body "![Screenshot]($url)"
```

**Limitations:** Images 20MB, Videos 200MB/60s. Longer recordings require manual upload.

## Integration with PR Creation

The `creating-pull-requests` skill should:
1. Detect UI changes in diff
2. Ask user for dev server URL if not obvious
3. Invoke this skill with appropriate URLs
4. Include captured assets in PR description

## Common Issues

| Issue | Fix |
|-------|-----|
| "Playwright not found" | `pip install playwright && playwright install chromium` |
| "Connection refused" | Dev server not running on specified port |
| "Navigation timeout" | Page slow to load, increase timeout or check URL |
| "Element not found" | Selector incorrect, inspect page to verify |
