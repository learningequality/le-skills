---
name: driving-a-browser
description: Use when driving a browser, taking screenshots of web pages, capturing UI, recording video or screencasts of interactions, making GIFs of UI behavior, visually verifying frontend changes, autonomously debugging CSS or layout issues with a capture-inspect-fix loop, running accessibility audits, checking WCAG compliance, detecting a11y violations, auditing accessibility issues on a page, recording navigation paths for complex UIs, detecting active dev servers, or attaching screenshots and videos to a pull request.
allowed-tools: Bash(drive-browser.py:*)
---

# Driving a Browser

## Overview

All commands use `drive-browser.py`, which is on the PATH and self-bootstrapping — no manual install needed.

Drive a browser using Playwright via persistent sessions. A session is a long-lived background browser process that you interact with step-by-step. Each command is fast (~200ms) because the browser stays running.

Every interaction command (`open`, `reload`, `click`, `fill`, `hover`, `press`, `scroll`, `drag`, `tap`, `resize`, `wait`, `auth`) returns a **page snapshot** — a compact text tree of all visible, on-screen elements with their roles, labels, states, and actionable selectors. This lets you navigate pages rapidly without needing a screenshot at every step.

Three independent feedback channels, each with its own command — reach for the narrowest one that answers your question:

1. **Structure** - the page snapshot above, free with every interaction. Answers "did the click work", "is the row gone", "is the button disabled".
2. **Console diagnostics** - `console` drains errors, warnings and logs to identify runtime issues invisible to the eye. `screenshot` returns the same array, so use that instead when you were capturing anyway.
3. **Visual inspection** - Read a `screenshot` file to see exactly what the user would see. You are a multimodal model and can analyze screenshots directly. This is the expensive channel; use it when *appearance* is the question.

This makes the skill useful for:
- **Rapid page navigation** - Use the snapshot to identify elements and selectors, only taking screenshots when you need visual verification
- **Iterative UI debugging** - Screenshot, view, diagnose, fix, and verify in a loop without human visual feedback
- **PR documentation** - Provide reviewers with visual evidence of UI changes

## Prerequisites

- Dev server running. Use `drive-browser.py detect-servers` to find active ones. If none detected:
  1. Check `Makefile`, `package.json` scripts, `docker-compose.yml` for a dev server command
  2. Start the server in background (e.g., `npm run dev &`, `make serve &`)
  3. Re-run `detect-servers` to confirm it's up
  4. If still no server, ask the user for the URL and port
- The browser binary is auto-installed on first run if missing

## Session Workflow

Every session follows: **start** → commands → **stop**

```bash
# 1. Start a session (launches background browser)
drive-browser.py start --session myapp

# 2. Navigate using snapshots, capture when needed
drive-browser.py open --session myapp "http://localhost:8000/"
# snapshot shows: [link] "Settings" -> text="Settings"
drive-browser.py click --session myapp 'text="Settings"'
# snapshot shows the settings page structure
drive-browser.py screenshot --session myapp --output settings.png

# 3. Stop when done
drive-browser.py stop --session myapp
```

- Session names are scoped to the caller's git worktree, else its directory: two worktrees can each run `--session test` without touching the other's browser.
- `--session` defaults to `DRIVE_BROWSER_SESSION`, else the worktree's directory name.
- A relative `--output` resolves against your directory; replies print the absolute path.

## Commands Reference

If the next line shows a command in backticks instead of its output, run that command and use its output.
!`drive-browser.py --help`

Use `drive-browser.py <command> --help` for detailed options on any subcommand.

### Key behavioral notes

- **click** dispatches synthetic events (`pointerdown` → `mousedown` → `pointerup` → `mouseup` → `click`) with `{bubbles: true, cancelable: true}`; `--native` is Playwright's trusted click.
- A click that fires no handler hit the wrong element, not the wrong mode: on KDS controls `click`, `--native` and `js "el.click()"` all fire when the selector matches one element. Check with `js "document.querySelectorAll(SEL).length"`; `--native` takes the first match, hidden or under an overlay.
- `--native` on a KSwitch or KCheckbox input times out, because its thumb or icon covers the transparent input. Click the label.
- `js` takes CSS only: `document.querySelector` throws on `:has-text`.
- **click** does not move focus, so a modal that restores focus on close returns it to the wrong element. Test focus with `press` or `click --native`.
- **drag SOURCE TARGET** presses the mouse on SOURCE, moves to TARGET in steps, and releases: trusted pointer and mouse events, which SortableJS lists need.
- **scroll --wheel DY** turns the mouse wheel over `--container`, else SELECTOR, else the viewport's centre. Other `scroll` forms fire no `wheel` event.
- **tap SELECTOR** touches the element; it needs `start --touch`, which also makes the page report a touchscreen.
- **start --show-scrollbars** keeps Chromium's scrollbars, which headless Chromium hides: without it they measure 0 wide and are missing from screenshots.
- **open** to a URL that matches the current one up to its `#fragment` does not reload: DOM edits and app state survive. Use **reload**.
- **auth** cookies persist for the session's lifetime. It waits up to 10 s for each field, errors naming one it cannot find, and errors when the sign-in form is still shown after submitting.
- **a11y** `--level` filters by WCAG conformance (default: `AA`). `--severity` sets minimum threshold (default: `moderate`). Order: critical > serious > moderate > minor. Best-practice rules (no WCAG tags) excluded in compact mode.
- **wait** returns once any match is visible, or with `--hidden` once none is (e.g., a loading spinner). It waits up to 30 s.
- **click**, **fill**, **hover** and **tap** wait up to 5 s for their selector; `--timeout MS` changes it.
- A selector command that fails prints the whole page snapshot after the error, whatever `--snapshot` or `--scope` says. Take the next selector from it. BrowserStack sessions print the error alone.
- **batch** supports `wait <ms>` delays between steps, `#` comments, quoted strings. Example: `click .btn` / `wait 500` / `screenshot --output result.png`. Output is JSONL.
- **start-recording** and **stop-recording** re-open the page: cookies, `localStorage` and `sessionStorage` carry over; DOM state, form input, open popovers and focus do not. Start recording before building the state to show.
- **stop-recording** cuts every stretch without visual change to 5 s and prints `seconds` and `recorded_seconds`. A focused text field's blinking caret counts as change. It uses `ffmpeg` on PATH, else fetches `imageio-ffmpeg` (65 MB, once); without either it keeps the raw video and prints a `warning`. `--raw` keeps it uncut, so its times match the wall clock from `video_started` (epoch ms).
- **start-recording --audio** records the microphone to the output path with `.wav`; `stop-recording` prints `audio` and `audio_started`. It refuses a microphone whose signal is flat (muted or dead). `--audio-only` records just the microphone and leaves the page alone. macOS asks the terminal for microphone access on first use.
- **record/stop-record** captures human actions in headful sessions as replayable JSON (click, fill, goto, scroll, press, hover), each with `t` in epoch ms. No drag-and-drop, file uploads, or iframe support.
- **record --snapshots** also saves the page snapshot at each action and whenever the page, scroll position or focus settles, to `OUTPUT.snapshots.json` as `{t, url, focus, tree}`, only when it changed.
- **press** takes a key sequence (`press Tab Tab Enter`) and prints one `KEY -> <focused element>` line per key — the main signal for keyboard a11y QA. Add `--snapshot none` to get only those lines.
- **start** and **resize** print the measured viewport and DPR, with the requested size when they differ.
- **screenshot** returns JSON with path, URL, title, viewport, and accumulated console messages (drained on each call).
- **console** drains the same messages with no image. Use it for every console check that isn't paired with a visual one — a JS error is not a visual question, and routing the check through `screenshot` costs a PNG you then have to read.
- **start --cdp-port N** exposes the session's browser for an ad-hoc Playwright script: `chromium.connect_over_cdp("http://127.0.0.1:N")`. `--port` is the daemon's own control port, not CDP.

## Iframes

Commands act on the main frame unless given `--frame`. Cross-origin and out-of-process iframes are reachable.

- `frames` lists every frame's `index`, `name`, `url` and `parent` index.
- `--frame F` on `click`, `fill`, `hover`, `scroll`, `drag`, `tap`, `wait`, `text`, `html`, `js` picks the frame whose name is `F`, else whose URL contains `F`. It errors if the URL match is ambiguous. The returned snapshot is of that frame.
- `js --all-frames EXPR` evaluates in every frame and returns `[{name, url, value|error}]`.
- Console messages from iframes land in the same buffer; `location.url` names the script that logged them.

```bash
drive-browser.py frames --session ID
drive-browser.py js --session ID --frame /content/ "typeof window.API"
drive-browser.py click --session ID --frame content "text=Next"
```

## Targeted Browser Versions

Reproduce on the engine and version a bug report or the project's support floor names.

```bash
drive-browser.py start --session old --browser firefox --version 91
# Browser: firefox 91.0 (Playwright 1.14.1)
```

- `--browser chromium|firefox|webkit` alone runs the current build of that engine.
- `--version` needs `--browser`. It takes a Chromium or Firefox major, or a WebKit `major.minor`, and runs the archived build under the Playwright release that shipped it. Needs `uv` and a Linux x86_64 host; the first start downloads ~170 MB.
- Find the project's floor in its browserslist config: `browserslist` in `package.json`, `.browserslistrc`, or a shared `browserslist-config-*` package.
- The oldest local builds are Chromium 94, Firefox 91 and WebKit 15.0 (2021). Older versions are not available locally; `start` names the nearest ones.
- WebKit builds need Ubuntu's system libraries. Elsewhere `start` fails with Playwright's missing-dependencies message.
- `start` fails if the browser reports a different version than requested.
- All commands work on Chromium 94 and Firefox 91, except `scroll --wheel`, which needs Chromium 96 or Firefox 92. `--cdp-port` and `--show-scrollbars` are Chromium-only.
- Playwright's Chromium builds lack H.264: `canPlayType('video/mp4; codecs="avc1.42E01E"')` returns `''`. An MP4 that won't play there is the build, not the app.
- An ad-hoc Playwright script against an old build must run under that build's Playwright release. Wait with `page.wait_for_timeout`, not `time.sleep`: sleeping starves the event loop and iframes never appear in `page.frames`.

### BrowserStack

Branded browsers, and versions older than the local builds, run on BrowserStack Automate.

```bash
drive-browser.py start --session old --browser safari --version 11.1
# Browser: safari 11.1.2 on OS X High Sierra (BrowserStack)
# BrowserStack session: https://automate.browserstack.com/...
```

- `--browser chrome|edge|safari` always runs there. `firefox` goes there when no local build has the version, or with `--remote browserstack`.
- `--version` is the branded version; omit it for the newest. `--os`/`--os-version` pin the platform; otherwise `start` picks the newest platform offering the version, and errors with the nearest versions when none does.
- Needs `BROWSERSTACK_USERNAME` and `BROWSERSTACK_ACCESS_KEY`. A tunnel makes `localhost` reachable from the remote browser; Safari and iOS devices report it as `bs-local.com`.
- `http://bs-local.com` is not a secure context, so `crypto.subtle` and `navigator.locks` are missing. When a page fails only there, compare it on an HTTPS deployment before blaming the app. A self-signed HTTPS certificate is refused, even with `acceptInsecureCerts`.
- With `BROWSERSTACK_LOCAL_IDENTIFIER` set, `start` uses that already-running tunnel and sends no credentials, leaving authentication to a proxy.
- Commands: `open`, `reload`, `click`, `fill`, `press`, `screenshot`, `console`, `js`, `status`, `stop`, and `swipe` on a device. No `--frame`, `--scope` or `--full-page`.
- No page snapshot; interactions print the page title and URL. `press` still prints the focused element after each key.
- Selectors are CSS only: `#save`, not `text=Save`.
- `console` on Chrome, Edge and Android devices includes errors thrown during page load. Firefox, Safari and iOS devices only see messages logged after `open` or a click returns.
- The window fits a 1920x1080 screen; a larger `--width`/`--height` is clipped, and `start` prints the size it got.
- With `--headful`, give the user the session URL from `start`. It streams the browser live, and they can turn on BrowserStack's interactive debugging there to control it.
- Tell them BrowserStack ends the session after about 6 minutes without a command.
- A command sent after that timeout starts a new session, reopens the last URL, and prints the new session URL; pass it on. Page state such as login or form input is lost.
- `stop` prints the session URL with BrowserStack's video and logs.

Phones and tablets run on BrowserStack's real devices:

```bash
drive-browser.py start --session phone --device "Google Pixel 7"
# Browser: chrome 152.0.0.0 on Google Pixel 7, android 13.0 (BrowserStack)
drive-browser.py swipe --session phone "#pane" --dy -200
# {"from": [206, 263], "to": [206, 63]}
```

- `--device` takes a device name; an unknown one errors with every device offered. `--os-version` pins the OS; otherwise the newest.
- `--browser chrome|samsung|safari` picks the device's browser: Chrome by default on Android, Safari on iOS. Each device runs the browser version installed on it; `--version` is refused.
- The viewport is the device's screen; `--width`/`--height` are ignored.
- `swipe [SELECTOR] --dx PX --dy PX` drags a finger from the element's centre, or the viewport's, by that many CSS pixels; a negative `--dy` scrolls content down. It is a real touch, so it honours `touch-action` where `scroll` and `js` would not. Read the result back with `js`.

## Console Output

Console messages accumulate as the page runs. Both `console` and `screenshot` return them and drain the buffer:

```json
{"url": "http://localhost:8000/page", "console": [{"type": "error", "text": "...", "location": {...}}]}
```

`console --keep` leaves the buffer intact for a later drain.

`--level` filters by message type (`error,warning`, `log`, …, or `all`). `console` defaults to `all`; `screenshot` defaults to `error,warning`. Filtered-out messages are still drained and counted in `console_omitted`, e.g. `{"log": 40, "info": 12}`.

**Check the console after each significant interaction.** Console errors in your own code are bugs — investigate them before moving to the next page. Don't rationalize errors as "pre-existing" or "dev environment" without evidence; check whether the error references code you changed. Unexamined console errors are unverified work.

Reach for `console`, not `screenshot`, unless you also need to look at the page. Both drain the buffer, so a `screenshot` you were taking anyway already answers the question — don't call both.

## Screenshot Output

`screenshot` returns the same console array plus the capture:
```json
{
  "screenshot": "capture_20240122_120000.png",
  "url": "http://localhost:8000/page",
  "title": "Page Title",
  "viewport": {"width": 1280, "height": 720, "dpr": 1},
  "console": [{"type": "error", "text": "...", "location": {...}}],
  "console_omitted": {"log": 12}
}
```

**Taking a screenshot is cheap; reading one into context is not.** A capture is ~1,700 tokens that every later turn re-reads. Capture freely for the audit trail, but only `Read` the ones whose *appearance* you need to judge — layout, styling, spacing, colour, state. To confirm that a click worked or a row disappeared, use the snapshot below.

## Page Snapshot

Interaction commands (`open`, `reload`, `click`, `fill`, `hover`, `press`, `scroll`, `drag`, `tap`, `resize`, `wait`, `auth`) print the focused element, then a page snapshot — a compact text tree of elements currently visible in the viewport:

```
focus: [button] "More" expanded haspopup=menu controls=m1 focused -> #more
[navigation] "Main"
  [link] "Home" current=page -> text="Home"
[main]
  [heading] level=1 "Dashboard"
  [toolbar] "Formatting"
    [button] "Bold" pressed -> [aria-label="Bold"]
    [button] "More" expanded haspopup=menu controls=m1 focused -> #more
  [textbox] "Body" value="Hello" -> [aria-label="Body"]
[menu] id=m1
  [menuitemcheckbox] "Wrap" checked -> text="Wrap"
  [menu-item] invalid-role "Broken"
```

- Only elements **on screen** (within the current viewport) are included
- Interactive elements include a `->` selector hint you can use directly with `click`, `fill`, etc.
- States shown when present: `disabled`, `checked`, `expanded`/`collapsed`, `selected`, `pressed`, `current=`, `haspopup=`, `focused`
- `controls=ID` on a trigger matches `id=ID` on its popup, even when the popup is portaled to the end of `<body>`
- `invalid-role` flags a `role` attribute that isn't an ARIA role
- Decorative nodes (`role="presentation"`/`none`, `alt=""`, `aria-hidden` subtrees) are omitted; an unnamed `[img]` is a missing-alt defect
- Form fields and contenteditable editors show their current `value`
- Use `scroll` to reveal more content and get an updated snapshot

Every interaction command takes these to cut the output on a busy page:

| Flag | Prints |
|------|--------|
| `--scope SELECTOR` | Only the subtree of the first match, e.g. `--scope '[role=menu]'` |
| `--snapshot diff` | Only lines changed since the last snapshot of the same scope |
| `--snapshot focus` | Only the focus line |
| `--snapshot none` | Nothing |

Use the snapshot to navigate pages without screenshots. Reserve `screenshot` for visual verification (layout, styling, colors).

## Authentication Flow

If a page redirects to login after `open`:
1. Use `auth` command with `--auth-url`, `--username`, `--password`
2. Then `open` the target page again — cookies persist in the session

**Finding the login URL:** Check the project's URL configuration (e.g., `urls.py`, route files) for login endpoints. Common paths: `/login/`, `/accounts/login/`, `/admin/login/`, `/account/login/`.

**Finding credentials:** Check test fixtures, `conftest.py`, `.env`/`.env.example` files, `Makefile` targets (e.g., `make superuser`), seed scripts, `docker-compose.yml`, or `README.md` dev setup instructions for default credentials. If not found, ask the user.

## Uploading to GitHub

`gh` uploads images and videos itself via `--attach`. Write the body with the local path and `gh` rewrites that reference to the uploaded asset URL.

```bash
drive-browser.py start --session pr
drive-browser.py open --session pr "http://localhost:8000/page"
drive-browser.py screenshot --session pr --output change.png
drive-browser.py stop --session pr

gh pr comment 19 --body '![Screenshot](./change.png)' \
  --attach './change.png#Settings page after the change'
```

- Available on `gh pr create`, `pr edit`, `pr comment`, `issue create`, `issue edit`, `issue comment`. Not on `gh pr review` — post evidence as a separate `pr comment --attach`.
- Alt text follows the path after `#`. A reference already in the body keeps the alt text written there. Videos take no alt text.
- An attached file the body doesn't reference is appended to the end.
- Repeat `--attach` per file, up to 50 per command; the same file can't be attached twice.
- A video renders as a player only when its `![](./demo.webm)` reference is the only content in its paragraph — inside a table cell it renders as a link.
- Limits: images/GIFs 10MB, videos 10MB (100MB on paid plans). Video formats: MP4, MOV, WebM.

## Navigation Planning

### Identify pages to screenshot from the diff

Inspect changed files to determine which pages need screenshots:
- Changed component/template files → trace to their route definitions (grep for the template filename in views/controllers, then find the URL pattern mapping to that view)
- Changed route/URL configs → identify the URLs directly
- Changed API endpoints → find the pages that consume them

### Navigating to them

Use the snapshot to navigate to the target pages — each interaction command prints the current on-screen elements with selector hints, so you can click through the UI without taking screenshots along the way. Reserve `screenshot` for when you've arrived at the page you need to capture.

- **Prefer text-based selectors** from the snapshot like `text="Edit"` or `text="Channels"` — these are readable, resilient, and match the exact label
- **Fall back to source code** if the snapshot is insufficient (e.g., elements without labels)
- **Take selectors from the snapshot, never from screenshot text.** Text selectors match DOM text, which CSS `text-transform` does not change: a KDS button reading `GENERATE` holds `Generate`, so `text="GENERATE"` times out.
- `:has-text('X')` and unquoted `text=X` match any element containing `X`, ignoring case: `button:has-text('Generate')` can pick `GENERATE LOG`. Use `text="X"` for an exact label. `button:text-is('X')` never matches a KDS button, whose label sits in an inner `<span>`.

### Record-then-replay (agent-human collaboration)

Use a headful session with `record`/`stop-record` to let a human demonstrate a navigation path, then replay it programmatically. The agent starts the session, auth, and recording; the human interacts; the agent stops recording and can replay the captured actions.

```bash
# Agent sets up and starts recording
drive-browser.py start --session demo --headful
drive-browser.py auth --session demo --auth-url "http://localhost:8000/login/" --username admin --password secret
drive-browser.py open --session demo "http://localhost:8000/"
drive-browser.py record --session demo --output nav.json

# Human interacts with the visible browser...

# Agent stops recording
drive-browser.py stop-record --session demo
drive-browser.py stop --session demo
```

**Record limitations:** No drag-and-drop, file uploads, or iframe support. Timing is not preserved. Recorded selectors may become stale after UI changes.

## Agentic UI Development Workflow

You are a multimodal model. Use the snapshot to understand page structure and navigate, and take screenshots when you need visual verification (layout, colors, spacing). When you capture a screenshot, **read the image file** to see what the page looks like. Combined with console output and the snapshot, this gives you full feedback on the state of the UI without needing a human to describe what they see.

**A screenshot you took to verify appearance, and did not read, has verified nothing.** The snapshot confirms DOM structure; the screenshot confirms visual appearance — these are different things. A page can have correct DOM structure but broken CSS (overlapping columns, invisible text, zero-height elements, white-on-white). If appearance is the question, read the capture.

The rule binds the *purpose*, not the file: a capture taken as evidence for a human — a PR audit trail, a before/after for the description — is doing its job on disk and does not need reading back. Claiming visual verification you didn't perform is the failure here; reading every PNG you happen to produce is not the fix, and it is expensive (~1,700 tokens each, re-read on every later turn).

### The Core Loop

```
1. Start session
2. Open page → read snapshot to understand page structure
3. Navigate using selectors from snapshot (click, fill, etc.)
4. Take screenshot when you need visual verification
5. Run a11y audit to check accessibility
6. Diagnose issues from snapshot + visual + console + a11y evidence
7. Make code fixes
8. `reload` → verify fix via snapshot + screenshot
9. Repeat until correct
10. Stop session
```

This loop lets you autonomously debug and refine frontend interfaces. Use it whenever you make UI changes. The session stays alive so each iteration is fast.

### Example: Iterative Debugging

```bash
drive-browser.py start --session debug
drive-browser.py open --session debug "http://localhost:8000/page"
# snapshot shows page structure — identify the issue from snapshot + screenshot
drive-browser.py screenshot --session debug --output before.png
# ... read before.png, make code fixes ...
drive-browser.py reload --session debug
# snapshot shows updated structure — check if elements changed as expected
drive-browser.py screenshot --session debug --output after.png
# ... read after.png to visually verify the fix ...
drive-browser.py stop --session debug
```

### Interactive State Verification

Use interaction commands to reach specific UI states before capturing:

```bash
drive-browser.py start --session test

# Verify error state
drive-browser.py open --session test "http://localhost:8000/form"
drive-browser.py click --session test "#submit-btn"
drive-browser.py screenshot --session test --output error-state.png

# Verify dropdown menu
drive-browser.py open --session test "http://localhost:8000/page"
drive-browser.py click --session test ".menu-trigger"
drive-browser.py screenshot --session test --output menu-open.png

# Verify tooltip on hover
drive-browser.py hover --session test ".info-icon"
drive-browser.py screenshot --session test --output tooltip.png

drive-browser.py stop --session test
```

### Choosing Screenshot vs Video

**Use video when the change involves any state transition or interaction.** A static screenshot shows a single moment — it cannot demonstrate that something actually *works*. Video shows the transition happening.

| Change type | Capture method | Why |
|-------------|---------------|-----|
| Static layout, styling, new page | Screenshot | No interaction to demonstrate |
| Form submission, save, edit flow | Video | Shows the action completing and the result appearing |
| Toggle, expand/collapse, tab switch | Video | Shows the state change happening |
| Animation, transition, drag-and-drop | Video | Screenshot literally cannot capture motion |
| Error handling, validation messages | Video | Shows the trigger and the response |
| Multi-step workflow | Video | Shows the steps connected, not isolated snapshots |

**Always capture a representative screenshot alongside the video** — screenshots are scannable in PRs, videos require clicking play. The screenshot is the overview; the video is the proof.

```bash
# Capture screenshot of the starting state
drive-browser.py screenshot --session ID --output feature-before.png

# Record the interaction; start-recording re-opens the page
drive-browser.py start-recording --session ID --output feature-demo.webm
drive-browser.py click --session ID "text=Save"
drive-browser.py wait --session ID ".success-toast"
drive-browser.py screenshot --session ID --output feature-after.png
drive-browser.py stop-recording --session ID

# Read both screenshots to visually verify
```

### Proving a Change Renders Unchanged

When a change must not alter rendering, prove it with identical capture hashes, not before/after pairs to eyeball.

1. Commit the change. Capture each affected page at a fixed viewport and scroll offset.
2. `git checkout <base> -- $(git diff --name-only --diff-filter=M <base> HEAD)`, wait for the dev server to serve the rebuilt bundle, then `reload`.
3. Recapture each page at the same viewport and scroll offset.
4. Restore the branch: `git checkout HEAD -- $(git diff --name-only --diff-filter=M <base> HEAD)`
5. `md5sum` each pair. Identical hashes prove a pixel-identical render; a mismatch names the page to inspect.

The same swap settles whether an `a11y` violation is introduced or pre-existing.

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
| "Playwright not found" | Should not happen — Chromium is auto-installed. Check `~/.drive-browser/sessions/<worktree>-<hash>/ID/daemon.log` |
| "Connection refused" | Dev server not running on specified port |
| "Navigation timeout" | Page slow to load, increase timeout or check URL |
| "Timeout 5000ms exceeded" on a selector | Take the selector from the snapshot printed under the error |
| "Session already running" | Run `stop` first, or use a different `--session` ID |
| "Daemon not responding" | Check `~/.drive-browser/sessions/<worktree>-<hash>/ID/daemon.log` for errors |
| Navigation timeout on loaded page | Page has persistent connections (WebSocket, long-polling). Use `--no-wait-for-idle`: `open --session ID URL --no-wait-for-idle` |
| Responsive testing | Use `resize` to change viewport without restarting: `resize --session ID --width 412 --height 915` |

## Scrolling in SPAs

Many single-page applications render content inside scrollable containers (`overflow-y: auto` divs) rather than the window. The default `scroll SELECTOR` (scroll-into-view) may not work for navigating within these containers.

Use `--container` to scroll within a specific element:
```bash
# Scroll to a pixel offset within a container
drive-browser.py scroll --session ID --container ".content-wrapper" --top 1600

# Scroll by a relative amount
drive-browser.py scroll --session ID --container ".content-wrapper" --by 500

# Scroll as a user does, firing wheel events
drive-browser.py scroll --session ID --container ".content-wrapper" --wheel 500
```

To discover which element scrolls, use `js` to inspect the DOM:
```bash
drive-browser.py js --session ID "document.querySelector('.content-wrapper').scrollHeight"
```
