---
name: capturing-ui-screenshots
description: Use when developing UI features or when PRs need screenshots - captures screenshots for development feedback (verify changes, check console errors) and for PR documentation
---

# Capturing UI Screenshots

## Scripts Location

This skill uses helper scripts from the le-skills plugin. The scripts are located at `{PLUGIN_ROOT}/scripts/` where `{PLUGIN_ROOT}` is two directories up from this skill's base directory.

When running scripts, use the full path (replace `{PLUGIN_ROOT}` with the actual path shown in "Base directory for this skill").

## Overview

Capture screenshots and recordings using Playwright for two purposes:

1. **Development feedback** - Verify UI changes work correctly, check for console errors, test interactions iteratively
2. **PR documentation** - Provide reviewers with visual evidence of UI changes

The `capture` command returns both a screenshot AND console output, making it useful for debugging during development.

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
{PLUGIN_ROOT}/scripts/capture-ui.py capture "http://localhost:8000/admin/conversations/1/"

# Screenshot with custom output
{PLUGIN_ROOT}/scripts/capture-ui.py capture "http://localhost:8000/page" --output ui-change.png

# Screenshot with auth
{PLUGIN_ROOT}/scripts/capture-ui.py capture "http://localhost:8000/admin/" \
  --auth-url "http://localhost:8000/account/login/" \
  --username admin --password secret

# Screenshot after interactions
{PLUGIN_ROOT}/scripts/capture-ui.py capture "http://localhost:8000/page" \
  --actions '[{"click": "#button"}, {"wait": 1000}]'

# Video recording with interactions
{PLUGIN_ROOT}/scripts/capture-ui.py video "http://localhost:8000/page" \
  --actions '[{"click": "#play-button"}, {"wait": 2000}, {"click": "#stop-button"}]'
```

## Output

By default, `capture` returns JSON with screenshot path, final URL, and console messages:
```json
{
  "screenshot": "capture_20240122_120000.png",
  "console": [{"type": "error", "text": "...", "location": {...}}],
  "url": "http://localhost:8000/page"
}
```

Use `--path-only` to output just the file path (for piping to other tools).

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

## Uploading to GitHub

GitHub's PR comment API doesn't support file uploads. Use imgur via `upload-to-imgur`:

```bash
# Upload and get URL (extract path from JSON output)
path=$({PLUGIN_ROOT}/scripts/capture-ui.py capture "http://localhost:8000/page" | jq -r '.screenshot')
url=$({PLUGIN_ROOT}/scripts/upload-to-imgur "$path")

# Or use --path-only for simpler piping
path=$({PLUGIN_ROOT}/scripts/capture-ui.py capture "http://localhost:8000/page" --path-only)
url=$({PLUGIN_ROOT}/scripts/upload-to-imgur "$path")

# Add to PR comment
gh pr comment 19 --body "![Screenshot]($url)"
```

**Limitations:** Images 20MB, Videos 200MB/60s. Longer recordings require manual upload.

## Development Workflow

Use screenshots iteratively during development:

```
1. Make code change
2. Capture screenshot (check visual result + console errors)
3. If issues → fix and repeat
4. When ready → upload for PR
```

The JSON output includes console messages - check for errors:
```bash
result=$({PLUGIN_ROOT}/scripts/capture-ui.py capture "http://localhost:8000/page")
echo "$result" | jq '.console[] | select(.type == "error")'
```

Then view the screenshot to verify the visual result.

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
