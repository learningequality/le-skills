---
name: driving-a-browser
description: Use when driving a browser, taking screenshots of web pages, capturing UI, recording video or screencasts of interactions, making GIFs of UI behavior, visually verifying frontend changes, autonomously debugging CSS or layout issues with a capture-inspect-fix loop, running accessibility audits, checking WCAG compliance, detecting a11y violations, auditing accessibility issues on a page, recording navigation paths for complex UIs, detecting active dev servers, or attaching screenshots and videos to a pull request.
---

# Driving a Browser

## Script

The script is two directories up from this skill at `../../scripts/drive-browser.py`. Resolve this to an absolute path from SKILL_DIR and use it with `uv run` for all commands. `uv run` reads inline script metadata and automatically creates an isolated environment with the correct Python version and `playwright` dependency. No manual `pip install` needed.

In all examples below, `drive-browser.py` stands for the resolved absolute path.

## Overview

Drive a browser using Playwright via persistent sessions. A session is a long-lived background browser process that you interact with step-by-step. Each command is fast (~200ms) because the browser stays running.

The `screenshot` command returns both a screenshot AND console output as JSON, giving you two complementary feedback channels:

1. **Visual inspection** - Read the screenshot file to see exactly what the user would see. You are a multimodal model and can analyze screenshots directly.
2. **Console diagnostics** - Parse console errors, warnings, and logs from the JSON output to identify runtime issues invisible to the eye.

This makes the skill useful for:
- **Iterative UI debugging** - Screenshot, view, diagnose, fix, and verify in a loop without human visual feedback
- **PR documentation** - Provide reviewers with visual evidence of UI changes

## Prerequisites

- Dev server running. Use `uv run drive-browser.py detect-servers` to find active ones. If none detected:
  1. Check `Makefile`, `package.json` scripts, `docker-compose.yml` for a dev server command
  2. Start the server in background (e.g., `npm run dev &`, `make serve &`)
  3. Re-run `detect-servers` to confirm it's up
  4. If still no server, ask the user for the URL and port
- Chromium browser binary (one-time): `uvx playwright install chromium`
  - `uv run` handles the `playwright` Python package automatically via inline script metadata
  - Fallback if `uv` is not available: `pip install playwright && playwright install chromium`

## Session Workflow

Every session follows: **start** → commands → **stop**

```bash
# 1. Start a session (launches background browser)
uv run drive-browser.py start --session myapp

# 2. Navigate, interact, capture
uv run drive-browser.py open --session myapp "http://localhost:8000/"
uv run drive-browser.py screenshot --session myapp --output home.png
uv run drive-browser.py click --session myapp "text=Settings"
uv run drive-browser.py screenshot --session myapp --output settings.png

# 3. Stop when done
uv run drive-browser.py stop --session myapp
```

**Tip:** Set `export DRIVE_BROWSER_SESSION=myapp` to avoid repeating `--session` on every command.

## Commands Reference

### Session Lifecycle

```bash
# Start a session (auto-assigns port, or specify --port)
# Use --headful to show the browser window for human observation/collaboration
uv run drive-browser.py start --session ID [--port PORT] [--width W] [--height H] [--headful]

# Stop a session
uv run drive-browser.py stop --session ID

# Show session info (or list all active sessions)
uv run drive-browser.py status [--session ID]
```

### Navigation & Interaction

```bash
uv run drive-browser.py open --session ID URL [--timeout MS] [--no-wait-for-idle]
uv run drive-browser.py click --session ID SELECTOR        # Click element (synthetic events)
uv run drive-browser.py click --session ID --native SELECTOR  # Click with Playwright native click
uv run drive-browser.py fill --session ID SELECTOR VALUE   # Fill form field
uv run drive-browser.py hover --session ID SELECTOR        # Hover over element
uv run drive-browser.py press --session ID KEY             # Press keyboard key
uv run drive-browser.py scroll --session ID SELECTOR       # Scroll element into view
uv run drive-browser.py scroll --session ID --container SEL --top PX  # Scroll container to offset
uv run drive-browser.py scroll --session ID --container SEL --by PX   # Scroll container by amount
uv run drive-browser.py resize --session ID --width W --height H      # Resize viewport
uv run drive-browser.py wait --session ID SELECTOR [--timeout MS]  # Wait for element
```

### Inspection & Capture

```bash
uv run drive-browser.py screenshot --session ID [--output PATH] [--full-page]
uv run drive-browser.py text --session ID SELECTOR         # Get text content
uv run drive-browser.py html --session ID [SELECTOR]       # Get HTML (element or full page)
uv run drive-browser.py js --session ID EXPRESSION         # Evaluate JavaScript
```

### Authentication

```bash
uv run drive-browser.py auth --session ID \
  --auth-url "http://localhost:8000/login/" \
  --username admin --password secret
```

Auth persists for the session's lifetime (cookies stay in the browser context).

### Accessibility Auditing

```bash
uv run drive-browser.py a11y --session ID [--level A|AA|AAA] [--severity critical|serious|moderate|minor] [--verbose]
```

Runs axe-core on the current page and returns accessibility violations as JSON.

- `--level` filters by WCAG conformance level (default: `AA`). `A` = Level A only, `AA` = A + AA, `AAA` = all.
- `--severity` sets the minimum severity to include (default: `moderate`). `--severity critical` shows only critical; `--severity moderate` shows critical, serious, and moderate. Order: critical > serious > moderate > minor.
- `--verbose` returns the full unfiltered axe-core response (violations, passes, incomplete, inapplicable).

Violations with no WCAG tags (best-practice rules) are excluded in compact mode.

### Video Recording

```bash
# Start recording (creates a video-enabled browser context)
uv run drive-browser.py start-recording --session ID [--output PATH]

# Interact normally — all actions are recorded
uv run drive-browser.py click --session ID "#play-button"
uv run drive-browser.py wait --session ID ".loaded"

# Stop recording — returns video path
uv run drive-browser.py stop-recording --session ID
```

### Action Recording (Headful Sessions)

In headful mode (`--headful`), a human can interact with the browser while the agent observes. Use `record`/`stop-record` to capture the human's actions as a replayable JSON array:

```bash
# Start a headful session (opens visible browser window)
uv run drive-browser.py start --session collab --headful

# Navigate to the page
uv run drive-browser.py open --session collab "http://localhost:8000/"

# Start recording — injects JS that captures clicks, fills, navigation, scrolls
uv run drive-browser.py record --session collab --output nav.json

# Human interacts with the browser...

# Stop recording — saves actions to file and returns them
uv run drive-browser.py stop-record --session collab

# Stop the session
uv run drive-browser.py stop --session collab
```

The recorded actions are in the same format as the `execute_actions` format (click, fill, goto, scroll, press, hover) and can be replayed programmatically.

### Batch Execution

Execute multiple commands sequentially from stdin, useful for time-sensitive UI state sequences:

```bash
uv run drive-browser.py batch --session ID <<EOF
click .play-button
wait 500
scroll --container .wrapper --top 0
wait 500
screenshot --output sticky.png
EOF
```

Supports `wait <ms>` for delays between steps. Lines starting with `#` are comments. Quoted strings are supported for values with spaces. Also supports file input: `batch --session ID < steps.txt`.

Each command result is printed as a JSON line (JSONL format).

### Other Commands

```bash
# Detect active dev servers
uv run drive-browser.py detect-servers [--ports 3000,8080,9090]
```

## Screenshot Output

`screenshot` returns JSON with the screenshot path, page info, and console messages:
```json
{
  "screenshot": "capture_20240122_120000.png",
  "url": "http://localhost:8000/page",
  "title": "Page Title",
  "console": [{"type": "error", "text": "...", "location": {...}}]
}
```

Console messages accumulate between screenshots and are drained on each `screenshot` call.

## Authentication Flow

If a page redirects to login after `open`:
1. Use `auth` command with `--auth-url`, `--username`, `--password`
2. Then `open` the target page again — cookies persist in the session

**Finding the login URL:** Check the project's URL configuration (e.g., `urls.py`, route files) for login endpoints. Common paths: `/login/`, `/accounts/login/`, `/admin/login/`, `/account/login/`.

**Finding credentials:** Check test fixtures, `conftest.py`, `.env`/`.env.example` files, `Makefile` targets (e.g., `make superuser`), seed scripts, `docker-compose.yml`, or `README.md` dev setup instructions for default credentials. If not found, ask the user.

## Uploading to GitHub

GitHub's PR comment API doesn't support file uploads. Use imgur via `upload-to-imgur` (requires `IMGUR_CLIENT_ID` environment variable):

```bash
uv run drive-browser.py start --session pr
uv run drive-browser.py open --session pr "http://localhost:8000/page"
uv run drive-browser.py screenshot --session pr --output change.png
uv run drive-browser.py stop --session pr

url=$(upload-to-imgur change.png)
gh pr comment 19 --body "![Screenshot]($url)"
```

**Limitations:** Images 20MB, Videos 200MB/60s. Longer recordings require manual upload.

## Navigation Planning

Before capturing, plan your navigation. Determine URLs and selectors from source code first rather than taking repeated exploratory screenshots.

### Identify pages from the diff

Inspect changed files to determine which pages need screenshots:
- Changed component/template files → trace to their route definitions (grep for the template filename in views/controllers, then find the URL pattern mapping to that view)
- Changed route/URL configs → identify the URLs directly
- Changed API endpoints → find the pages that consume them

### Discovering selectors from source code

When you need to click elements but don't know the selectors:

1. **Read template/component source** for the target page — look for link text, button labels, `data-testid` attributes, and `id` values
2. **Prefer text-based selectors** like `text=Edit` or `text=Channels` — these are readable and resilient
3. **One orientation screenshot is OK** — if source code inspection is insufficient, take a single screenshot to see the page structure, then construct your actions from what you see

### Record-then-replay (agent-human collaboration)

Use a headful session with `record`/`stop-record` to let a human demonstrate a navigation path, then replay it programmatically. The agent starts the session, auth, and recording; the human interacts; the agent stops recording and can replay the captured actions.

```bash
# Agent sets up and starts recording
uv run drive-browser.py start --session demo --headful
uv run drive-browser.py auth --session demo --auth-url "http://localhost:8000/login/" --username admin --password secret
uv run drive-browser.py open --session demo "http://localhost:8000/"
uv run drive-browser.py record --session demo --output nav.json

# Human interacts with the visible browser...

# Agent stops recording
uv run drive-browser.py stop-record --session demo
uv run drive-browser.py stop --session demo
```

**Record limitations:** No drag-and-drop, file uploads, or iframe support. Timing is not preserved. Recorded selectors may become stale after UI changes.

## Agentic UI Development Workflow

You are a multimodal model. When you capture a screenshot, **read the image file** to see what the page looks like. Combined with console output, this gives you full feedback on the state of the UI without needing a human to describe what they see.

### The Core Loop

```
1. Start session
2. Open page → screenshot → read image + check console
3. Run a11y audit to check accessibility
4. Diagnose issues from visual + console + a11y evidence
5. Make code fixes
6. Reload (open same URL) → screenshot + a11y → verify fix
7. Repeat until correct
8. Stop session
```

This loop lets you autonomously debug and refine frontend interfaces. Use it whenever you make UI changes. The session stays alive so each iteration is fast.

### Example: Iterative Debugging

```bash
uv run drive-browser.py start --session debug
uv run drive-browser.py open --session debug "http://localhost:8000/page"
uv run drive-browser.py screenshot --session debug --output before.png
# ... read before.png, identify issues, make code fixes ...
uv run drive-browser.py open --session debug "http://localhost:8000/page"
uv run drive-browser.py screenshot --session debug --output after.png
# ... read after.png, verify fix worked ...
uv run drive-browser.py stop --session debug
```

### Interactive State Verification

Use interaction commands to reach specific UI states before capturing:

```bash
uv run drive-browser.py start --session test

# Verify error state
uv run drive-browser.py open --session test "http://localhost:8000/form"
uv run drive-browser.py click --session test "#submit-btn"
uv run drive-browser.py screenshot --session test --output error-state.png

# Verify dropdown menu
uv run drive-browser.py open --session test "http://localhost:8000/page"
uv run drive-browser.py click --session test ".menu-trigger"
uv run drive-browser.py screenshot --session test --output menu-open.png

# Verify tooltip on hover
uv run drive-browser.py hover --session test ".info-icon"
uv run drive-browser.py screenshot --session test --output tooltip.png

uv run drive-browser.py stop --session test
```

### When to Use This Workflow

- **After any UI code change** - Run a11y audit alongside visual verification, especially for changes affecting interactive elements, forms, color/contrast, or semantic structure
- **When debugging CSS/layout issues** - The screenshot shows you exactly what's wrong
- **When console errors appear** - Cross-reference the visual state with error messages
- **Before creating a PR** - Capture final state for PR documentation

## Integration with PR Creation

The `creating-pull-requests` skill should:
1. Run `detect-servers` to find active dev servers
2. Inspect the diff to identify affected UI pages (see Navigation Planning)
3. Start a session, navigate to affected pages, take screenshots
4. Include screenshots in PR description
5. Stop the session

## Common Issues

| Issue | Fix |
|-------|-----|
| "Playwright not found" | Use `uv run` (auto-installs), or `pip install playwright && playwright install chromium` |
| "Connection refused" | Dev server not running on specified port |
| "Navigation timeout" | Page slow to load, increase timeout or check URL |
| "Element not found" | Selector incorrect, inspect page to verify |
| "Session already running" | Run `stop` first, or use a different `--session` ID |
| "Daemon not responding" | Check `~/.drive-browser/sessions/ID/daemon.log` for errors |
| Navigation timeout on loaded page | Page has persistent connections (WebSocket, long-polling). Use `--no-wait-for-idle`: `open --session ID URL --no-wait-for-idle` |
| Responsive testing | Use `resize` to change viewport without restarting: `resize --session ID --width 412 --height 915` |

## Framework Component Interaction

The `click` command dispatches a synthetic event sequence (`pointerdown` → `mousedown` → `pointerup` → `mouseup` → `click`) with `{bubbles: true, cancelable: true}`. This triggers event handlers in Vue (`@click`), React (`onClick`), and Angular (`(click)`) that don't respond to Playwright's native browser click.

If you encounter edge cases where synthetic click doesn't work (e.g., elements behind overlays, `pointer-events: none`), use the `--native` flag:
```bash
uv run drive-browser.py click --session ID --native SELECTOR
```

### Scrolling in SPAs

Many single-page applications render content inside scrollable containers (`overflow-y: auto` divs) rather than the window. The default `scroll SELECTOR` (scroll-into-view) may not work for navigating within these containers.

Use `--container` to scroll within a specific element:
```bash
# Scroll to a pixel offset within a container
uv run drive-browser.py scroll --session ID --container ".content-wrapper" --top 1600

# Scroll by a relative amount
uv run drive-browser.py scroll --session ID --container ".content-wrapper" --by 500
```

To discover which element scrolls, use `js` to inspect the DOM:
```bash
uv run drive-browser.py js --session ID "document.querySelector('.content-wrapper').scrollHeight"
```
