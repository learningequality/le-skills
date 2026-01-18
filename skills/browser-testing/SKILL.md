---
name: browser-testing
description: Use when developing UI features to test changes iteratively - navigate pages, interact with elements, verify behavior, check for console errors, like a frontend developer would
---

# Browser Testing During Development

## Scripts Location

This skill uses helper scripts from the le-skills plugin. The scripts are located at `{PLUGIN_ROOT}/scripts/` where `{PLUGIN_ROOT}` is two directories up from this skill's base directory.

When running scripts, use the full path (replace `{PLUGIN_ROOT}` with the actual path shown in "Base directory for this skill").

## Overview

Test UI changes iteratively during development using Playwright. Navigate to pages, interact with elements, capture screenshots, and check console output - like a frontend developer testing in their browser.

## When to Use

- Implementing or modifying UI features
- Debugging frontend issues
- Verifying UI behavior after code changes
- Checking for JavaScript errors

## Prerequisites

- Dev server running
- `{PLUGIN_ROOT}/scripts/capture-ui.py` script available

## Core Loop

```
1. Make code change
2. Test with browser
3. Review result (screenshot + console)
4. Iterate
```

## Usage

```bash
# Basic: navigate and screenshot
python {PLUGIN_ROOT}/scripts/capture-ui.py interact "http://localhost:8000/page"

# With actions: click, fill forms, etc.
python {PLUGIN_ROOT}/scripts/capture-ui.py interact "http://localhost:8000/page" \
  --actions '[{"click": "#submit-btn"}]'

# With auth
python {PLUGIN_ROOT}/scripts/capture-ui.py interact "http://localhost:8000/admin/" \
  --auth-url "http://localhost:8000/admin/login/" \
  --username admin --password admin
```

## Output

Returns JSON with:
- `screenshot`: Path to captured screenshot
- `console`: Array of console messages (errors, warnings, logs)
- `url`: Final URL after navigation

```json
{
  "screenshot": "interact_20240116_120000.png",
  "console": [
    {"type": "error", "text": "Uncaught TypeError: ...", "location": {...}}
  ],
  "url": "http://localhost:8000/page"
}
```

## Actions Reference

| Action | Format | Example |
|--------|--------|---------|
| Click | `{"click": "selector"}` | `{"click": "#submit-btn"}` |
| Fill | `{"fill": ["selector", "value"]}` | `{"fill": ["#email", "test@example.com"]}` |
| Wait | `{"wait": milliseconds}` | `{"wait": 1000}` |
| Scroll | `{"scroll": "selector"}` | `{"scroll": "#footer"}` |
| Hover | `{"hover": "selector"}` | `{"hover": ".dropdown"}` |
| Press | `{"press": "key"}` | `{"press": "Enter"}` |

## Workflow Pattern

### 1. Start Dev Server

Ensure dev server is running before testing.

### 2. Identify Test Scenario

Based on the change, determine:
- Which page to test
- What actions to perform
- What to look for in the result

### 3. Execute and Observe

```bash
result=$(python {PLUGIN_ROOT}/scripts/capture-ui.py interact "http://localhost:8000/page" \
  --actions '[{"click": "#button"}]')
echo "$result"
```

Then read the screenshot to see the visual result.

### 4. Check Console

Look for errors in the console output:
- `error`: JavaScript errors, failed requests
- `warning`: Deprecation warnings, potential issues
- `log`: Debug output

### 5. Iterate

Based on results:
- If errors → investigate and fix
- If visual issues → adjust code
- If works → move to next test case

## Common Scenarios

### Form Submission
```json
[
  {"fill": ["#name", "Test User"]},
  {"fill": ["#email", "test@example.com"]},
  {"click": "button[type=submit]"}
]
```

### Modal Interaction
```json
[
  {"click": "#open-modal-btn"},
  {"wait": 300},
  {"click": ".modal-close"}
]
```

### Navigation Flow
```json
[
  {"click": "nav a[href='/about']"},
  {"wait": 500},
  {"scroll": "#contact-section"}
]
```

## Debugging Tips

1. **Element not found**: Check selector in browser dev tools
2. **Action fails**: Add `{"wait": 300}` before action for dynamic content
3. **Auth redirect**: Ensure auth credentials are correct
4. **Console errors**: Address JS errors before visual testing
