#!/usr/bin/env python3
"""
Capture UI screenshots and recordings using Playwright.

Usage (run directly as executable):
    ./capture-ui.py capture <url> [--output PATH] [--actions JSON] [--actions-file PATH] [--auth-url URL --username USER --password PASS]
    ./capture-ui.py video <url> [--output PATH] [--actions JSON] [--actions-file PATH] [--auth-url URL --username USER --password PASS]
    ./capture-ui.py record <url> [--output PATH] [--auth-url URL --username USER --password PASS]
    ./capture-ui.py detect-servers

Examples:
    ./capture-ui.py capture "http://localhost:8000/page"
    ./capture-ui.py capture "http://localhost:8000/page" --actions '[{"click": "#button"}, {"wait": 1000}]'
    ./capture-ui.py capture "http://localhost:8000/admin/" --auth-url "http://localhost:8000/login/" --username admin --password secret
    ./capture-ui.py capture "http://localhost:8000/page" --actions-file recorded.json
    ./capture-ui.py video "http://localhost:8000/page" --actions '[{"click": "#button"}, {"wait": 2000}]'
    ./capture-ui.py record "http://localhost:8000/" --output nav.json
    ./capture-ui.py detect-servers
"""

# /// script
# requires-python = ">=3.9"
# dependencies = ["playwright"]
# ///

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

try:
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import TimeoutError as PlaywrightTimeout
    from playwright.sync_api import sync_playwright
except ImportError:
    print(
        "Error: Playwright not installed. Run: pip install playwright && playwright install chromium", file=sys.stderr
    )
    sys.exit(1)


def authenticate(page, auth_url: str, username: str, password: str):
    """Navigate to auth URL and log in.

    Supports both single-step and two-step (Vue.js style) login flows.
    """
    page.goto(auth_url)
    page.wait_for_load_state("networkidle")

    # Wait for Vue/React to render
    page.wait_for_timeout(1000)

    # Common login form patterns (order matters - more specific first)
    username_selectors = [
        "#username input",
        'input[name="username"]',
        'input[name="email"]',
        'input[type="email"]',
        "#id_username",
        "#email",
    ]
    password_selectors = ["#password input", 'input[name="password"]', 'input[type="password"]', "#id_password"]
    submit_selectors = ['button[type="submit"]', 'input[type="submit"]', "#login-button", ".login-button"]
    next_selectors = [".login-btn", 'button:has-text("Next")', 'button:has-text("next")']

    # Find and fill username
    username_filled = False
    for selector in username_selectors:
        try:
            locator = page.locator(selector).first
            if locator.is_visible():
                locator.fill(username)
                username_filled = True
                break
        except Exception:
            continue

    if not username_filled:
        return  # No username field found

    # Check if password field is visible (single-step login)
    password_visible = False
    for selector in password_selectors:
        try:
            locator = page.locator(selector).first
            if locator.is_visible():
                password_visible = True
                break
        except Exception:
            continue

    # Two-step login: click Next button first
    if not password_visible:
        for selector in next_selectors:
            try:
                locator = page.locator(selector).first
                if locator.is_visible():
                    locator.click()
                    # Wait for password form to appear
                    page.wait_for_timeout(1000)
                    break
            except Exception:
                continue

    # Find and fill password
    for selector in password_selectors:
        try:
            locator = page.locator(selector).first
            if locator.is_visible():
                locator.fill(password)
                break
        except Exception:
            continue

    # Submit
    for selector in submit_selectors:
        try:
            locator = page.locator(selector).first
            if locator.is_visible():
                locator.click()
                break
        except Exception:
            continue

    # Wait for navigation
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1000)


def execute_actions(page, actions: list, pace: int = 0):
    """Execute a sequence of actions on the page.

    Args:
        page: Playwright page object
        actions: List of action dicts
        pace: Milliseconds to pause between actions (0 = fast, 500 = human-like for videos)
    """
    for i, action in enumerate(actions):
        if "click" in action:
            page.click(action["click"])
        elif "fill" in action:
            selector, value = action["fill"]
            page.fill(selector, value)
        elif "wait" in action:
            page.wait_for_timeout(action["wait"])
        elif "scroll" in action:
            page.locator(action["scroll"]).scroll_into_view_if_needed()
        elif "hover" in action:
            page.hover(action["hover"])
        elif "press" in action:
            page.keyboard.press(action["press"])
        elif "goto" in action:
            url = action["goto"]
            if not url.startswith(("http://", "https://")):
                print(f"Warning: goto URL missing scheme: {url}", file=sys.stderr)
            page.goto(url)
            page.wait_for_load_state("networkidle")
        else:
            print(f"Warning: unknown action type: {action}", file=sys.stderr)

        # Add pause between actions for natural pacing in videos
        if pace > 0 and "wait" not in action and i < len(actions) - 1:
            page.wait_for_timeout(pace)


def capture_video(
    url: str,
    actions: list = None,
    output: str = None,
    auth_url: str = None,
    username: str = None,
    password: str = None,
    viewport: tuple = (1280, 720),
) -> str:
    """Capture a video recording of interactions on the page."""
    if output is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output = f"recording_{timestamp}.webm"

    output_path = Path(output)
    video_dir = output_path.parent or Path(".")

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(
            viewport={"width": viewport[0], "height": viewport[1]},
            record_video_dir=str(video_dir),
            record_video_size={"width": viewport[0], "height": viewport[1]},
        )
        page = context.new_page()

        # Authenticate if needed
        if auth_url and username and password:
            authenticate(page, auth_url, username, password)

        # Navigate to target
        page.goto(url)
        page.wait_for_load_state("networkidle")

        # Check if we got redirected to login
        if "login" in page.url.lower() and not auth_url:
            print(
                f"Error: Page redirected to login ({page.url}). Provide --auth-url, --username, --password",
                file=sys.stderr,
            )
            context.close()
            browser.close()
            sys.exit(1)

        # Execute actions if provided (with pacing for natural-looking video)
        if actions:
            execute_actions(page, actions, pace=500)
        else:
            # Default: wait a moment to capture initial state
            page.wait_for_timeout(1000)

        # Close context to save video
        video_path = page.video.path()
        context.close()
        browser.close()

        # Rename to desired output
        Path(video_path).rename(output_path)

    return str(output_path)


RECORDER_JS = """
(function() {
  // Recording indicator overlay
  const indicator = document.createElement('div');
  indicator.textContent = '⏺ Recording';
  indicator.style.cssText = 'position:fixed;top:8px;right:8px;z-index:999999;' +
    'background:rgba(220,38,38,0.9);color:white;padding:4px 10px;border-radius:4px;' +
    'font:12px/1.4 system-ui,sans-serif;pointer-events:none;';
  document.body.appendChild(indicator);

  // Selector generation with priority
  function getSelector(el) {
    // 1. data-testid
    if (el.dataset && el.dataset.testid) {
      return '[data-testid="' + el.dataset.testid + '"]';
    }
    // 2. id (skip auto-generated — heuristic: ids with 5+ hex chars or uuids)
    if (el.id && !/[0-9a-f]{5,}/i.test(el.id) && !/^:/.test(el.id)) {
      return '#' + CSS.escape(el.id);
    }
    // 3. ARIA role + accessible name (aria-label only, NOT textContent which
    //    concatenates all descendant text and produces unmatchable selectors)
    var role = el.getAttribute('role') || (el.tagName === 'BUTTON' ? 'button' : '');
    var ariaName = el.getAttribute('aria-label');
    if (role && ariaName && ariaName.length <= 60) {
      return 'role=' + role + '[name="' + ariaName.replace(/"/g, '\\\\"') + '"]';
    }
    // 4. placeholder (inputs)
    if (el.placeholder) {
      return '[placeholder="' + el.placeholder.replace(/"/g, '\\\\"') + '"]';
    }
    // 5. name attribute (inputs)
    if (el.tagName === 'INPUT' && el.name) {
      return 'input[name="' + el.name.replace(/"/g, '\\\\"') + '"]';
    }
    // 6. Text content (short, clickable elements)
    var tag = el.tagName.toLowerCase();
    var text = el.textContent.trim();
    if (['a','button','label','th','td','li','span','h1','h2','h3','h4','h5','h6'].includes(tag)
        && text.length > 0 && text.length <= 40 && !text.includes('\\n')) {
      return 'text=' + text;
    }
    // 7. CSS path fallback
    var path = [];
    var current = el;
    while (current && current !== document.body) {
      var seg = current.tagName.toLowerCase();
      if (current.className && typeof current.className === 'string') {
        var cls = current.className.trim().split(/\\s+/).filter(function(c) {
          return c && !/[0-9a-f]{5,}/i.test(c);
        });
        if (cls.length > 0) seg += '.' + cls[0];
      }
      var parent = current.parentElement;
      if (parent) {
        var siblings = Array.from(parent.children).filter(function(s) {
          return s.tagName === current.tagName;
        });
        if (siblings.length > 1) {
          seg += ':nth-child(' + (Array.from(parent.children).indexOf(current) + 1) + ')';
        }
      }
      path.unshift(seg);
      current = current.parentElement;
    }
    return path.join(' > ');
  }

  // Walk up from target to nearest interactive element (button, link, input, etc.)
  // so clicks on inner <span>/<svg> record the parent button's selector
  function findInteractive(el) {
    var tags = ['A','BUTTON','INPUT','SELECT','TEXTAREA'];
    var cur = el;
    while (cur && cur !== document.body) {
      if (tags.includes(cur.tagName) || cur.getAttribute('role')) return cur;
      cur = cur.parentElement;
    }
    return el;
  }

  // Click handler — skip INPUT/TEXTAREA/SELECT (captured by blur handler as fill)
  document.addEventListener('click', function(e) {
    var el = findInteractive(e.target);
    if (['INPUT','TEXTAREA','SELECT'].includes(el.tagName)) return;
    var sel = getSelector(el);
    window.__recordAction(JSON.stringify({click: sel}));
  }, true);

  // Blur handler for inputs — captures final value as a single fill action
  document.addEventListener('blur', function(e) {
    var el = e.target;
    if ((el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.tagName === 'SELECT')
        && el.value !== el.defaultValue) {
      var sel = getSelector(el);
      window.__recordAction(JSON.stringify({fill: [sel, el.value]}));
    }
  }, true);

  // Key press handler for special keys
  document.addEventListener('keydown', function(e) {
    if (['Escape','Enter','Tab','ArrowDown','ArrowUp','ArrowLeft','ArrowRight',
         'Backspace','Delete'].includes(e.key)) {
      window.__recordAction(JSON.stringify({press: e.key}));
    }
  }, true);

  // SPA navigation detection via location.href polling + MutationObserver
  var lastHref = location.href;
  var observer = new MutationObserver(function() {
    if (location.href !== lastHref) {
      var newUrl = location.href;
      lastHref = newUrl;
      window.__recordAction(JSON.stringify({goto: newUrl}));
    }
  });
  observer.observe(document.body, {childList: true, subtree: true});
  // Also poll for history.pushState/replaceState changes
  setInterval(function() {
    if (location.href !== lastHref) {
      var newUrl = location.href;
      lastHref = newUrl;
      window.__recordAction(JSON.stringify({goto: newUrl}));
    }
  }, 500);

  // Scroll handler — debounced, emits {scroll: selector} for the element
  // near the bottom of the viewport (what the user scrolled to see)
  var scrollTimer = null;
  window.addEventListener('scroll', function() {
    if (scrollTimer) clearTimeout(scrollTimer);
    scrollTimer = setTimeout(function() {
      var el = document.elementFromPoint(
        window.innerWidth / 2,
        window.innerHeight * 0.75
      );
      if (el && el !== document.body && el !== document.documentElement) {
        var sel = getSelector(el);
        window.__recordAction(JSON.stringify({scroll: sel}));
      }
    }, 300);
  }, true);
})();
"""


def record(
    url: str,
    output: str = None,
    auth_url: str = None,
    username: str = None,
    password: str = None,
    viewport: tuple = (1280, 720),
) -> str:
    """Open a headful browser for recording user actions to a JSON file.

    Injects JavaScript to capture clicks, inputs, and navigation. The user
    interacts with the browser normally; closing the browser saves the
    recorded actions to the output file.
    """
    if output is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output = f"actions_{timestamp}.json"

    actions = []

    def on_action(action_json: str):
        actions.append(json.loads(action_json))

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(viewport={"width": viewport[0], "height": viewport[1]})

        # Expose the callback function so injected JS can send actions to Python
        context.expose_function("__recordAction", on_action)

        # Inject the recorder script into every page/frame
        context.add_init_script(RECORDER_JS)

        page = context.new_page()

        # Authenticate if needed
        if auth_url and username and password:
            authenticate(page, auth_url, username, password)
            actions.clear()  # Discard authentication interactions

        # Navigate to target
        page.goto(url)
        page.wait_for_load_state("networkidle")

        print(f"Recording... interact with the browser, then close it to save to {output}", file=sys.stderr)

        # Wait for the user to close the browser (timeout=0 means wait indefinitely)
        try:
            page.wait_for_event("close", timeout=0)
        except PlaywrightError:
            pass

        try:
            context.close()
        except PlaywrightError:
            pass
        try:
            browser.close()
        except PlaywrightError:
            pass

    # Save actions
    Path(output).write_text(json.dumps(actions, indent=2))
    return output


def capture(
    url: str,
    actions: list = None,
    output: str = None,
    auth_url: str = None,
    username: str = None,
    password: str = None,
    viewport: tuple = (1280, 720),
) -> dict:
    """Capture a screenshot, optionally after executing actions.

    Returns dict with screenshot path, final URL, and any console messages.
    """
    if output is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output = f"capture_{timestamp}.png"

    console_messages = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": viewport[0], "height": viewport[1]})
        page = context.new_page()

        # Capture console messages
        page.on(
            "console",
            lambda msg: console_messages.append({"type": msg.type, "text": msg.text, "location": msg.location}),
        )

        # Authenticate if needed
        if auth_url and username and password:
            authenticate(page, auth_url, username, password)

        # Navigate to target
        page.goto(url)
        page.wait_for_load_state("networkidle")

        # Check if we got redirected to login
        if "login" in page.url.lower() and not auth_url:
            print(
                f"Error: Page redirected to login ({page.url}). Provide --auth-url, --username, --password",
                file=sys.stderr,
            )
            browser.close()
            sys.exit(1)

        # Execute actions (fast, no pacing)
        if actions:
            execute_actions(page, actions, pace=0)

        # Capture screenshot
        page.screenshot(path=output, full_page=True)
        browser.close()

    return {"screenshot": output, "console": console_messages, "url": url}


DEFAULT_PORTS = [3000, 4200, 5000, 5173, 8000, 8080, 8888, 9000]


def detect_servers(ports: list[int] = None) -> list[dict]:
    """Check common localhost ports for active HTTP servers."""
    ports = ports or DEFAULT_PORTS
    active = []
    for port in ports:
        try:
            urllib.request.urlopen(f"http://localhost:{port}/", timeout=1.5)
            active.append({"port": port, "url": f"http://localhost:{port}/"})
        except urllib.error.HTTPError:
            # Server is running but returned an error status — still active
            active.append({"port": port, "url": f"http://localhost:{port}/"})
        except (urllib.error.URLError, ConnectionError, OSError, TimeoutError):
            continue
    return active


def load_actions(args) -> list | None:
    """Load actions from --actions-file (preferred) or --actions inline JSON."""
    if getattr(args, "actions_file", None):
        path = Path(args.actions_file)
        if not path.exists():
            print(f"Error: Actions file not found: {args.actions_file}", file=sys.stderr)
            sys.exit(1)
        try:
            data = json.loads(path.read_text())
        except json.JSONDecodeError as e:
            print(f"Error: Actions file contains invalid JSON: {e}", file=sys.stderr)
            sys.exit(1)
        if not isinstance(data, list):
            print(f"Error: Actions file must contain a JSON array, got {type(data).__name__}", file=sys.stderr)
            sys.exit(1)
        return data
    if getattr(args, "actions", None):
        try:
            data = json.loads(args.actions)
        except json.JSONDecodeError as e:
            print(f"Error: --actions contains invalid JSON: {e}", file=sys.stderr)
            sys.exit(1)
        if not isinstance(data, list):
            print(f"Error: --actions must be a JSON array, got {type(data).__name__}", file=sys.stderr)
            sys.exit(1)
        return data
    return None


def main():
    parser = argparse.ArgumentParser(description="Capture UI screenshots and recordings")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Capture subcommand (unified screenshot with optional actions)
    capture_parser = subparsers.add_parser("capture", help="Capture a screenshot, optionally with interactions")
    capture_parser.add_argument("url", help="URL to capture")
    capture_parser.add_argument("--output", "-o", help="Output file path")
    capture_parser.add_argument("--actions", help="JSON array of actions to perform before capture")
    capture_parser.add_argument("--actions-file", help="Path to JSON file containing actions array")
    capture_parser.add_argument("--auth-url", help="Login page URL")
    capture_parser.add_argument("--username", help="Login username")
    capture_parser.add_argument("--password", help="Login password")
    capture_parser.add_argument("--width", type=int, default=1280, help="Viewport width")
    capture_parser.add_argument("--height", type=int, default=720, help="Viewport height")
    capture_parser.add_argument("--path-only", action="store_true", help="Output only the file path (no JSON)")

    # Video subcommand
    video_parser = subparsers.add_parser("video", help="Capture a video recording")
    video_parser.add_argument("url", help="URL to capture")
    video_parser.add_argument("--output", "-o", help="Output file path")
    video_parser.add_argument("--actions", help="JSON array of actions to perform")
    video_parser.add_argument("--actions-file", help="Path to JSON file containing actions array")
    video_parser.add_argument("--auth-url", help="Login page URL")
    video_parser.add_argument("--username", help="Login username")
    video_parser.add_argument("--password", help="Login password")
    video_parser.add_argument("--width", type=int, default=1280, help="Viewport width")
    video_parser.add_argument("--height", type=int, default=720, help="Viewport height")

    # Record subcommand
    record_parser = subparsers.add_parser("record", help="Record browser interactions to a JSON actions file")
    record_parser.add_argument("url", help="Starting URL")
    record_parser.add_argument("--output", "-o", help="Output JSON file path")
    record_parser.add_argument("--auth-url", help="Login page URL")
    record_parser.add_argument("--username", help="Login username")
    record_parser.add_argument("--password", help="Login password")
    record_parser.add_argument("--width", type=int, default=1280, help="Viewport width")
    record_parser.add_argument("--height", type=int, default=720, help="Viewport height")

    # Detect-servers subcommand
    detect_parser = subparsers.add_parser("detect-servers", help="Check common localhost ports for active dev servers")
    detect_parser.add_argument(
        "--ports", help="Comma-separated list of ports to check (default: 3000,4200,5000,5173,8000,8080,8888,9000)"
    )

    args = parser.parse_args()

    try:
        if args.command == "detect-servers":
            ports = [int(p) for p in args.ports.split(",")] if args.ports else None
            servers = detect_servers(ports=ports)
            print(json.dumps(servers))
            return

        elif args.command == "capture":
            actions = load_actions(args)
            result = capture(
                url=args.url,
                actions=actions,
                output=args.output,
                auth_url=args.auth_url,
                username=args.username,
                password=args.password,
                viewport=(args.width, args.height),
            )
            if args.path_only:
                print(result["screenshot"])
            else:
                print(json.dumps(result, indent=2))

        elif args.command == "record":
            output = record(
                url=args.url,
                output=args.output,
                auth_url=args.auth_url,
                username=args.username,
                password=args.password,
                viewport=(args.width, args.height),
            )
            print(output)

        elif args.command == "video":
            actions = load_actions(args)
            output = capture_video(
                url=args.url,
                actions=actions,
                output=args.output,
                auth_url=args.auth_url,
                username=args.username,
                password=args.password,
                viewport=(args.width, args.height),
            )
            print(output)

    except PlaywrightTimeout as e:
        print(f"Error: Timeout - {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
