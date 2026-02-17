---
name: capturing-ui-screenshots
description: Use when taking screenshots of web pages, capturing UI, recording video or screencasts of interactions, making GIFs of UI behavior, visually verifying frontend changes, autonomously debugging CSS or layout issues with a capture-inspect-fix loop, recording navigation paths for complex UIs, detecting active dev servers, or attaching screenshots and videos to a pull request.
---

# Capturing UI Screenshots

## Scripts

Helper scripts are in the top-level `scripts/` directory (two levels up from this skill).
Set `CAPTURE_UI` for convenience:

    CAPTURE_UI="SKILL_DIR/../../scripts/capture-ui.py"

where SKILL_DIR is this skill file's parent directory. Then run with `uv run`:

    uv run "$CAPTURE_UI" capture "http://localhost:8000/"

`uv run` reads the inline script metadata and automatically creates an isolated environment with the correct Python version and `playwright` dependency. No manual `pip install` needed.

## Overview

Capture screenshots and recordings using Playwright. The `capture` command returns both a screenshot AND console output as JSON, giving you two complementary feedback channels:

1. **Visual inspection** - Read the screenshot file to see exactly what the user would see. You are a multimodal model and can analyze screenshots directly.
2. **Console diagnostics** - Parse console errors, warnings, and logs from the JSON output to identify runtime issues invisible to the eye.

This makes the skill useful for:
- **Iterative UI debugging** - Capture, view, diagnose, fix, and verify in a loop without human visual feedback
- **PR documentation** - Provide reviewers with visual evidence of UI changes

## Prerequisites

- Dev server running. Use `uv run "$CAPTURE_UI" detect-servers` to find active ones. If none detected:
  1. Check `Makefile`, `package.json` scripts, `docker-compose.yml` for a dev server command
  2. Start the server in background (e.g., `npm run dev &`, `make serve &`)
  3. Re-run `detect-servers` to confirm it's up
  4. If still no server, ask the user for the URL and port
- Chromium browser binary (one-time): `uvx playwright install chromium`
  - `uv run` handles the `playwright` Python package automatically via inline script metadata
  - Fallback if `uv` is not available: `pip install playwright && playwright install chromium`

## Interface

Caller provides:
- **url** - Starting URL (required)
- **actions** - Interaction sequence (optional, for recordings)
- **output** - Output path (optional, defaults to timestamped file)
- **credentials** - Auth credentials if page requires login (optional)

## Usage

```bash
# All examples below use $CAPTURE_UI set in the Scripts section above.
# If uv is not available, replace `uv run "$CAPTURE_UI"` with `capture-ui.py`
# (after adding scripts/ to PATH and pip-installing playwright).

# Detect active dev servers (default ports: 3000, 4200, 5000, 5173, 8000, 8080, 8888, 9000)
# Returns: [{"port": 8000, "url": "http://localhost:8000/"}] or [] if none found
uv run "$CAPTURE_UI" detect-servers

# Check specific ports only
uv run "$CAPTURE_UI" detect-servers --ports 3000,8080,9090

# Simple screenshot
uv run "$CAPTURE_UI" capture "http://localhost:8000/admin/conversations/1/"

# Screenshot with custom output
uv run "$CAPTURE_UI" capture "http://localhost:8000/page" --output ui-change.png

# Screenshot with auth
uv run "$CAPTURE_UI" capture "http://localhost:8000/admin/" \
  --auth-url "http://localhost:8000/account/login/" \
  --username admin --password secret

# Screenshot after interactions
uv run "$CAPTURE_UI" capture "http://localhost:8000/page" \
  --actions '[{"click": "#button"}, {"wait": 1000}]'

# Multi-page navigation: goto navigates to a new URL within the same session
uv run "$CAPTURE_UI" capture "http://localhost:8000/admin/" \
  --auth-url "http://localhost:8000/account/login/" \
  --username admin --password secret \
  --actions '[{"goto": "http://localhost:8000/admin/channels/"}, {"click": "text=Science"}, {"click": "text=Edit"}, {"wait": 1000}]'

# Replay saved actions from a file (include auth if page requires login)
uv run "$CAPTURE_UI" capture "http://localhost:8000/" --actions-file nav.json \
  --auth-url "http://localhost:8000/account/login/" \
  --username admin --password secret

# Record navigation interactively — REQUIRES HUMAN (opens headful browser window).
# Do NOT run this yourself. Present the command to the user to run in their terminal.
uv run "$CAPTURE_UI" record "http://localhost:8000/" --output nav.json

# Record with authentication — also REQUIRES HUMAN
uv run "$CAPTURE_UI" record "http://localhost:8000/" --output nav.json \
  --auth-url "http://localhost:8000/account/login/" \
  --username admin --password secret

# Custom viewport size (default: 1280x720)
uv run "$CAPTURE_UI" capture "http://localhost:8000/page" --width 375 --height 812

# Video recording with interactions
uv run "$CAPTURE_UI" video "http://localhost:8000/page" \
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
| Navigate | `{"goto": "url"}` | `{"goto": "http://localhost:8000/page2"}` |
| Click | `{"click": "selector"}` | `{"click": "#submit-btn"}` |
| Fill | `{"fill": ["selector", "value"]}` | `{"fill": ["#email", "test@example.com"]}` |
| Wait | `{"wait": milliseconds}` | `{"wait": 1000}` |
| Scroll | `{"scroll": "selector"}` | `{"scroll": "#footer"}` |
| Hover | `{"hover": "selector"}` | `{"hover": ".tooltip-trigger"}` |
| Key press | `{"press": "key"}` | `{"press": "Escape"}` |

Actions can be passed inline via `--actions` or loaded from a JSON file via `--actions-file`. When both are provided, `--actions-file` takes precedence.

**Note on waits:** Playwright's `click` auto-waits for elements to be visible and actionable, so explicit `{"wait": ms}` between clicks is usually unnecessary. Only add waits for animations, network requests, or content that loads asynchronously after the element is already visible.

## Authentication Flow

If page redirects to login:
1. If `--auth-url`, `--username`, `--password` provided: auto-login
2. Otherwise: script exits with error, prompt user for credentials

**Finding the login URL:** Check the project's URL configuration (e.g., `urls.py`, route files) for login endpoints. Common paths: `/login/`, `/accounts/login/`, `/admin/login/`, `/account/login/`.

**Finding credentials:** Check test fixtures, `conftest.py`, `.env`/`.env.example` files, `Makefile` targets (e.g., `make superuser`), seed scripts, `docker-compose.yml`, or `README.md` dev setup instructions for default credentials. If not found, ask the user.

**Login redirect detection:** The script detects login redirects by checking if "login" appears in the URL. Auth systems using `/auth/`, `/sso/`, or `/signin/` paths won't be auto-detected — if your screenshot shows a login page instead of expected content, provide `--auth-url` explicitly.

**Important:** Auth flags are needed for BOTH recording and replaying. When replaying `--actions-file` on authenticated pages, you must pass `--auth-url`, `--username`, `--password` again — the recorded actions do not include login steps.

## Uploading to GitHub

GitHub's PR comment API doesn't support file uploads. Use imgur via `upload-to-imgur` (requires `IMGUR_CLIENT_ID` environment variable):

```bash
# Upload and get URL (extract path from JSON output)
path=$(uv run "$CAPTURE_UI" capture "http://localhost:8000/page" | jq -r '.screenshot')
url=$(upload-to-imgur "$path")

# Or use --path-only for simpler piping
path=$(uv run "$CAPTURE_UI" capture "http://localhost:8000/page" --path-only)
url=$(upload-to-imgur "$path")

# Add to PR comment
gh pr comment 19 --body "![Screenshot]($url)"
```

**Limitations:** Images 20MB, Videos 200MB/60s. Longer recordings require manual upload.

## Navigation Planning

Before capturing, plan your navigation. Do NOT take repeated exploratory screenshots in a screenshot-click-screenshot loop — this wastes time and tokens. Instead, determine URLs and selectors from source code first.

### Identify pages from the diff

Inspect changed files to determine which pages need screenshots:
- Changed component/template files → trace to their route definitions (grep for the template filename in views/controllers, then find the URL pattern mapping to that view)
- Changed route/URL configs → identify the URLs directly
- Changed API endpoints → find the pages that consume them

### Determine the navigation path

**If the page has a direct URL** (most server-rendered pages do): navigate directly with `capture`. No actions needed.

**If the page requires multi-step navigation** (SPA tabs, admin panels with deep menus): construct `--actions` with `goto` and `click` actions. Determine selectors by reading source code (see below).

**If you don't know the URL structure:** Read the project's route config files (e.g., `urls.py`, `routes.js`, `router/index.ts`). If that's insufficient, ask the user.

### Discovering selectors from source code

When you need to click elements but don't know the selectors:

1. **Read template/component source** for the target page — look for link text, button labels, `data-testid` attributes, and `id` values
2. **Prefer text-based selectors** like `text=Edit` or `text=Channels` — these are readable and resilient
3. **One orientation screenshot is OK** — if source code inspection is insufficient, take a single screenshot to see the page structure, then construct your actions from what you see. The goal is to avoid a multi-round screenshot-click-screenshot loop, not to ban all screenshots.

### Record-then-replay (user-assisted)

The `record` command opens a **headful browser** for a human user to interact with. **Do NOT run this command yourself** — it requires a graphical display that agents don't have. Instead, present the command to the user and ask them to run it in their own terminal. Use this workflow when the user is available to help:

```bash
# User runs: opens browser, navigates manually, closes to save
uv run "$CAPTURE_UI" record "http://localhost:8000/" --output nav.json

# Agent replays (include auth flags if page requires login!)
uv run "$CAPTURE_UI" capture "http://localhost:8000/" --actions-file nav.json \
  --auth-url "http://localhost:8000/account/login/" \
  --username admin --password secret \
  --output iteration-1.png
# ... make code changes ...
uv run "$CAPTURE_UI" capture "http://localhost:8000/" --actions-file nav.json \
  --auth-url "http://localhost:8000/account/login/" \
  --username admin --password secret \
  --output iteration-2.png
```

This avoids reconstructing the actions array each time and eliminates the navigation overhead on every capture.

**Record limitations:** Requires human interaction (headful browser). No drag-and-drop, file uploads, or iframe support. Timing is not preserved — add `{"wait": ms}` manually if needed. Recorded selectors may become stale after UI changes.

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
result=$(uv run "$CAPTURE_UI" capture "http://localhost:8000/page")
echo "$result" | jq '.console[] | select(.type == "error")'
```

Then read the screenshot path from the result to visually verify.

### Before/After Comparison

When modifying existing UI, capture a baseline before making changes:

```bash
# Before changes
uv run "$CAPTURE_UI" capture "http://localhost:8000/page" --output before.png

# ... make code changes ...

# After changes
uv run "$CAPTURE_UI" capture "http://localhost:8000/page" --output after.png
```

Read both images to confirm your changes had the intended visual effect and didn't introduce regressions elsewhere on the page.

### Viewport Testing

Test responsive layouts by capturing at different viewport sizes:

```bash
# Desktop (default)
uv run "$CAPTURE_UI" capture "http://localhost:8000/page" --output desktop.png

# Tablet
uv run "$CAPTURE_UI" capture "http://localhost:8000/page" --width 768 --height 1024 --output tablet.png

# Mobile
uv run "$CAPTURE_UI" capture "http://localhost:8000/page" --width 375 --height 812 --output mobile.png
```

Read all three to check layout, overflow, and readability at each breakpoint.

### Interactive State Verification

Use actions to reach specific UI states before capturing:

```bash
# Verify error state renders correctly
uv run "$CAPTURE_UI" capture "http://localhost:8000/form" \
  --actions '[{"click": "#submit-btn"}, {"wait": 500}]' \
  --output error-state.png

# Verify dropdown menu appearance
uv run "$CAPTURE_UI" capture "http://localhost:8000/page" \
  --actions '[{"click": ".menu-trigger"}, {"wait": 300}]' \
  --output menu-open.png

# Verify tooltip on hover
uv run "$CAPTURE_UI" capture "http://localhost:8000/page" \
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
1. Run `detect-servers` to find active dev servers
2. Inspect the diff to identify affected UI pages (see Navigation Planning)
3. Build actions or use recorded navigation for complex pages
4. Capture screenshots and include in PR description

## Common Issues

| Issue | Fix |
|-------|-----|
| "Playwright not found" | Use `uv run` (auto-installs), or `pip install playwright && playwright install chromium` |
| "Connection refused" | Dev server not running on specified port |
| "Navigation timeout" | Page slow to load, increase timeout or check URL |
| "Element not found" | Selector incorrect, inspect page to verify |
