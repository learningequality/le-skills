---
name: capturing-ui-screenshots
description: Use when developing UI features, validating UI changes, or when PRs need screenshots - enables agents to visually inspect pages, diagnose issues from console errors, and iteratively debug frontend interfaces
---

# Capturing UI Screenshots

## Scripts Location

This skill uses helper scripts from the le-skills plugin. The scripts are located at `{PLUGIN_ROOT}/scripts/` where `{PLUGIN_ROOT}` is two directories up from this skill's base directory.

When running scripts, use the full path (replace `{PLUGIN_ROOT}` with the actual path shown in "Base directory for this skill").

## Overview

Capture screenshots and recordings using Playwright. The `capture` command returns both a screenshot AND console output as JSON, giving you two complementary feedback channels:

1. **Visual inspection** - Read the screenshot file to see exactly what the user would see. You are a multimodal model and can analyze screenshots directly.
2. **Console diagnostics** - Parse console errors, warnings, and logs from the JSON output to identify runtime issues invisible to the eye.

This makes the skill useful for:
- **Iterative UI debugging** - Capture, view, diagnose, fix, and verify in a loop without human visual feedback
- **PR documentation** - Provide reviewers with visual evidence of UI changes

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

# Custom viewport size (default: 1280x720)
{PLUGIN_ROOT}/scripts/capture-ui.py capture "http://localhost:8000/page" --width 375 --height 812

# Video recording with interactions
{PLUGIN_ROOT}/scripts/capture-ui.py video "http://localhost:8000/page" \
  --actions '[{"click": "#play-button"}, {"wait": 2000}, {"click": "#stop-button"}]'
```

**Note:** Screenshots are captured as full-page (scrolling the entire page height). Videos use the specified viewport dimensions.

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
| Hover | `{"hover": "selector"}` | `{"hover": ".tooltip-trigger"}` |
| Key press | `{"press": "key"}` | `{"press": "Escape"}` |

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

## Agentic UI Development Workflow

You are a multimodal model. When you capture a screenshot, **read the image file** to see what the page looks like. Combined with console output, this gives you full feedback on the state of the UI without needing a human to describe what they see.

### The Core Loop

```
1. Capture screenshot → get JSON result
2. Read the screenshot file → visually inspect the rendered page
3. Check console output → identify errors, warnings, failed requests
4. Diagnose issues from visual + console evidence
5. Make code fixes
6. Recapture → verify the fix worked
7. Repeat until correct
```

This loop lets you autonomously debug and refine frontend interfaces. Use it whenever you make UI changes.

### Checking Console Errors

```bash
result=$({PLUGIN_ROOT}/scripts/capture-ui.py capture "http://localhost:8000/page")
echo "$result" | jq '.console[] | select(.type == "error")'
```

Then read the screenshot path from the result to visually verify.

### Before/After Comparison

When modifying existing UI, capture a baseline before making changes:

```bash
# Before changes
{PLUGIN_ROOT}/scripts/capture-ui.py capture "http://localhost:8000/page" --output before.png

# ... make code changes ...

# After changes
{PLUGIN_ROOT}/scripts/capture-ui.py capture "http://localhost:8000/page" --output after.png
```

Read both images to confirm your changes had the intended visual effect and didn't introduce regressions elsewhere on the page.

### Viewport Testing

Test responsive layouts by capturing at different viewport sizes:

```bash
# Desktop (default)
{PLUGIN_ROOT}/scripts/capture-ui.py capture "http://localhost:8000/page" --output desktop.png

# Tablet
{PLUGIN_ROOT}/scripts/capture-ui.py capture "http://localhost:8000/page" --width 768 --height 1024 --output tablet.png

# Mobile
{PLUGIN_ROOT}/scripts/capture-ui.py capture "http://localhost:8000/page" --width 375 --height 812 --output mobile.png
```

Read all three to check layout, overflow, and readability at each breakpoint.

### Interactive State Verification

Use actions to reach specific UI states before capturing:

```bash
# Verify error state renders correctly
{PLUGIN_ROOT}/scripts/capture-ui.py capture "http://localhost:8000/form" \
  --actions '[{"click": "#submit-btn"}, {"wait": 500}]' \
  --output error-state.png

# Verify dropdown menu appearance
{PLUGIN_ROOT}/scripts/capture-ui.py capture "http://localhost:8000/page" \
  --actions '[{"click": ".menu-trigger"}, {"wait": 300}]' \
  --output menu-open.png

# Verify tooltip on hover
{PLUGIN_ROOT}/scripts/capture-ui.py capture "http://localhost:8000/page" \
  --actions '[{"hover": ".info-icon"}, {"wait": 300}]' \
  --output tooltip.png
```

### When to Use This Workflow

- **After any UI code change** - Capture and verify visually instead of assuming correctness
- **When debugging CSS/layout issues** - The screenshot shows you exactly what's wrong
- **When console errors appear** - Cross-reference the visual state with error messages
- **Before creating a PR** - Capture final state for PR documentation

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
