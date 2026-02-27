# Manual QA

Manual QA runs after Phase 2 (Code Review) when:
1. The PR contains UI-related file changes (Phase 3 detection) **or** native app UI files (`.xml` in `res/layout/`, `.storyboard`, `.xib`, `.qml`, Compose/SwiftUI files)
2. No **blocking** findings were raised in Phase 2 code review

If blocking code issues exist, skip manual QA — the author needs to fix code problems before interactive testing is worthwhile.

## Scripts

Helper scripts are in the top-level `scripts/` directory (two levels up from this skill).
Before running the first script, set PATH:

    export PATH="SKILL_DIR/../../scripts:$PATH"

where SKILL_DIR is this skill file's parent directory.

## Prerequisites

- `drive-browser.py` available (from `driving-a-browser` skill — same `scripts/` directory)
- Dev server running or startable (see Step 1 below)

## Step 1: Determine App Type and Environment

### Web Applications

Check for web app indicators:
- `package.json` with dev/start/serve scripts
- Framework configs: `vite.config.*`, `next.config.*`, `webpack.config.*`, `nuxt.config.*`, `angular.json`
- Python web frameworks: `manage.py`, `wsgi.py`, `asgi.py`, Flask/Django/FastAPI imports
- `docker-compose.yml` with web service ports
- `Makefile` with serve/dev targets

If web app detected:
1. Run `uv run drive-browser.py detect-servers` to find active dev servers
2. If no server detected, check `Makefile`, `package.json` scripts, `docker-compose.yml` for a dev server command
3. Start the server in background if a command is found
4. Re-run `detect-servers` to confirm
5. If still no server, report inability to run manual QA and request the author provide a running dev server or screenshots

### Non-Web Applications

If no web app indicators found, check for:
- **Android:** `build.gradle`, `AndroidManifest.xml` → check for `adb` availability, emulator
- **iOS:** `*.xcodeproj`, `*.xcworkspace`, `Podfile` → check for Simulator
- **Desktop:** Electron (`main.js` + `package.json` with electron), Qt, GTK indicators
- **CLI tools:** If changes are purely CLI, manual QA is not applicable — skip

For non-web apps, document what was found and what tooling is available. If no automated testing path exists, note this as a limitation and recommend the author provide manual test evidence.

## Step 2: Identify Test Scenarios from PR Context

Before opening the browser, plan what to test:

1. **Read the PR description** for stated changes and expected behavior
2. **Read linked issue acceptance criteria** for specific behaviors to verify
3. **Analyze the diff** to identify:
   - Which pages/routes are affected (trace changed components to their routes)
   - What user interactions are involved (forms, buttons, navigation, state changes)
   - What the expected before/after behavior should be
4. **Build a test plan** as a numbered list of scenarios, each with:
   - Navigation path (URL + interactions to reach the state)
   - Expected behavior
   - What to verify (visual state, console output, a11y)

Example:
> 1. Navigate to `/settings` → click "Theme" toggle → verify dark mode applies without console errors
> 2. Navigate to `/profile/edit` → submit empty form → verify validation messages appear and are accessible

## Step 3: Execute Test Scenarios (Web Apps)

For each test scenario:

### 3a. Start Browser Session

```bash
uv run drive-browser.py start --session qa-review
```

If authentication is needed:
```bash
uv run drive-browser.py auth --session qa-review \
  --auth-url "<login-url>" \
  --username <user> --password <pass>
```

Find credentials in test fixtures, `conftest.py`, `.env.example`, `Makefile` targets, `README.md`, or `docker-compose.yml`. If not found, note this limitation.

### 3b. Navigate and Test

For each scenario in the test plan:

```bash
# Navigate to the page
uv run drive-browser.py open --session qa-review "<url>"

# Take a baseline screenshot
uv run drive-browser.py screenshot --session qa-review --output /tmp/qa-<scenario>-before.png

# Perform interactions (clicks, fills, etc.)
uv run drive-browser.py click --session qa-review "<selector>"
uv run drive-browser.py fill --session qa-review "<selector>" "<value>"

# Take an after screenshot
uv run drive-browser.py screenshot --session qa-review --output /tmp/qa-<scenario>-after.png
```

**Read each screenshot** with the Read tool to visually inspect the result.

**Check the screenshot JSON output** for console messages — the `console` field contains errors, warnings, and logs captured since the last screenshot.

### 3c. Run Accessibility Audit

After reaching each significant UI state:

```bash
uv run drive-browser.py a11y --session qa-review --level AA --severity moderate
```

Record all violations.

### 3d. Record Video for Complex Interactions

For multi-step interactions where a screenshot doesn't capture the full behavior:

```bash
uv run drive-browser.py start-recording --session qa-review --output /tmp/qa-<scenario>.webm

# Perform the interaction sequence
uv run drive-browser.py click --session qa-review "<selector>"
uv run drive-browser.py wait --session qa-review "<selector>" --timeout 5000
uv run drive-browser.py screenshot --session qa-review --output /tmp/qa-<scenario>-final.png

uv run drive-browser.py stop-recording --session qa-review
```

### 3e. Stop Session

```bash
uv run drive-browser.py stop --session qa-review
```

## Step 4: Analyze Results

### Console Error Attribution

For each console error found:
1. Check if the error message references files or functions from the PR diff
2. Check if the error appears on pages affected by the PR changes
3. Check if the error is a pre-existing issue (navigate to an unmodified page — if the same error appears, it's pre-existing)

Classify each console error as:
- **Attributable to PR:** Error references changed code or only appears on affected pages
- **Pre-existing:** Error appears on unrelated pages too
- **Indeterminate:** Cannot determine origin — note for author

### Accessibility Issue Attribution

For each a11y violation:
1. Check if the violation's DOM element corresponds to code added or modified in the diff
2. Check if the violation is on a component that existed before the PR (pre-existing)
3. If the violation is on a new or modified element, it's attributable to the PR

Classify each violation as:
- **Attributable to PR:** Violation on new/modified DOM elements
- **Pre-existing:** Violation on unchanged elements
- **Indeterminate:** Cannot determine

### Behavioral Verification

For each test scenario, assess:
- **Pass:** Behavior matches expected outcome from PR description / acceptance criteria
- **Fail:** Behavior does not match — capture screenshot or video as evidence
- **Unexpected:** Behavior observed that wasn't anticipated — capture evidence

## Step 5: Report Findings

Structure the QA report as findings integrated into the review:

### Console Errors (attributable to PR)

For each attributable console error, create an inline review comment on the most relevant file/line:

```
**blocking:** Console error during manual QA: `<error message>`.
Reproduced by: <navigation steps>. Screenshot: <link or local path>.
```

### Accessibility Issues (attributable to PR)

For each attributable a11y violation, create an inline review comment:

```
**blocking:** Accessibility violation (<rule-id>, <impact>): <description>.
Element: `<selector>`. WCAG: <tags>.
Reproduced on: <page URL>.
```

Use **blocking** for critical/serious a11y issues, **suggestion** for moderate/minor.

### Behavioral Issues

For unexpected or failing scenarios:

```
**blocking:** Manual QA: <description of unexpected behavior>.
Steps to reproduce: <steps>. Expected: <expected>. Actual: <actual>.
Evidence: <screenshot/video path>.
```

### Evidence Attachment

If issues were found, upload screenshots/videos and post as a PR comment:

```bash
url=$(upload-to-imgur /tmp/qa-<scenario>.png)
```

Format as a table in a PR comment:

```markdown
gh pr comment <pr-number> --body '## Manual QA Findings

| Scenario | Result | Evidence |
|----------|--------|----------|
| <scenario 1> | Pass | — |
| <scenario 2> | Fail | ![Issue](<url>) |

*Automated manual QA performed during code review.*'
```

If all scenarios pass and no issues found, note briefly in the review summary: "Manual QA: all scenarios passed, no console errors or a11y issues attributable to PR changes."

### No-Issue Path

If manual QA finds no problems:
- Do NOT create a separate PR comment (avoid noise)
- Include a brief note in the review summary body: "Manual QA: <N> scenarios tested, no issues found."
- This does NOT automatically mean APPROVE — the review verdict still depends on all phases combined

## Limitations and Failure Modes

| Situation | Action |
|-----------|--------|
| No dev server and can't start one | Skip manual QA, note in review as **suggestion**: "Unable to run manual QA — no dev server available. Consider adding screenshots to PR." |
| Auth required but no credentials found | Skip authenticated pages, test only public pages. Note limitation in review. |
| Playwright/chromium not installed | Attempt `uvx playwright install chromium`. If fails, skip and note. |
| App requires specific data/state | Note limitation — "Manual QA limited: app requires seed data not available in dev environment." |
| Non-web app with no automation tooling | Skip manual QA, note as **suggestion**: "UI changes detected but no automated QA path available for this app type." |
| Test scenarios unclear from PR | Test basic navigation to affected pages, verify no crashes/errors, run a11y audit |
