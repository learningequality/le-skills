#!/usr/bin/env python3
"""
Capture UI screenshots and recordings using Playwright.

Usage:
    capture-ui.py screenshot <url> [--output PATH] [--auth-url URL --username USER --password PASS]
    capture-ui.py video <url> [--output PATH] [--actions JSON] [--auth-url URL --username USER --password PASS]

Examples:
    capture-ui.py screenshot "http://localhost:8000/page"
    capture-ui.py screenshot "http://localhost:8000/admin/" --auth-url "http://localhost:8000/login/" --username admin --password secret
    capture-ui.py video "http://localhost:8000/page" --actions '[{"click": "#button"}, {"wait": 1000}]'
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
except ImportError:
    print("Error: Playwright not installed. Run: pip install playwright && playwright install chromium", file=sys.stderr)
    sys.exit(1)


def authenticate(page, auth_url: str, username: str, password: str):
    """Navigate to auth URL and log in."""
    page.goto(auth_url)

    # Common login form patterns
    username_selectors = ['input[name="username"]', 'input[name="email"]', 'input[type="email"]', '#id_username', '#username', '#email']
    password_selectors = ['input[name="password"]', 'input[type="password"]', '#id_password', '#password']
    submit_selectors = ['button[type="submit"]', 'input[type="submit"]', '#login-button', '.login-button']

    # Find and fill username
    for selector in username_selectors:
        try:
            if page.locator(selector).count() > 0:
                page.fill(selector, username)
                break
        except:
            continue

    # Find and fill password
    for selector in password_selectors:
        try:
            if page.locator(selector).count() > 0:
                page.fill(selector, password)
                break
        except:
            continue

    # Submit
    for selector in submit_selectors:
        try:
            if page.locator(selector).count() > 0:
                page.click(selector)
                break
        except:
            continue

    # Wait for navigation
    page.wait_for_load_state("networkidle")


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

        # Add pause between actions for natural pacing in videos
        if pace > 0 and "wait" not in action and i < len(actions) - 1:
            page.wait_for_timeout(pace)


def capture_screenshot(url: str, output: str = None, auth_url: str = None,
                       username: str = None, password: str = None,
                       viewport: tuple = (1280, 720)) -> str:
    """Capture a screenshot of the given URL."""
    if output is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output = f"screenshot_{timestamp}.png"

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": viewport[0], "height": viewport[1]})
        page = context.new_page()

        # Authenticate if needed
        if auth_url and username and password:
            authenticate(page, auth_url, username, password)

        # Navigate to target
        page.goto(url)
        page.wait_for_load_state("networkidle")

        # Check if we got redirected to login
        if "login" in page.url.lower() and not auth_url:
            print(f"Error: Page redirected to login ({page.url}). Provide --auth-url, --username, --password", file=sys.stderr)
            browser.close()
            sys.exit(1)

        # Capture
        page.screenshot(path=output, full_page=True)
        browser.close()

    return output


def capture_video(url: str, actions: list = None, output: str = None,
                  auth_url: str = None, username: str = None, password: str = None,
                  viewport: tuple = (1280, 720)) -> str:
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
            record_video_size={"width": viewport[0], "height": viewport[1]}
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
            print(f"Error: Page redirected to login ({page.url}). Provide --auth-url, --username, --password", file=sys.stderr)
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


def interact(url: str, actions: list = None, output: str = None,
             auth_url: str = None, username: str = None, password: str = None,
             viewport: tuple = (1280, 720)) -> dict:
    """Execute actions and capture result for interactive debugging.

    Returns dict with screenshot path and any console messages.
    """
    if output is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output = f"interact_{timestamp}.png"

    console_messages = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": viewport[0], "height": viewport[1]})
        page = context.new_page()

        # Capture console messages
        page.on("console", lambda msg: console_messages.append({
            "type": msg.type,
            "text": msg.text,
            "location": msg.location
        }))

        # Authenticate if needed
        if auth_url and username and password:
            authenticate(page, auth_url, username, password)

        # Navigate to target
        page.goto(url)
        page.wait_for_load_state("networkidle")

        # Check if we got redirected to login
        if "login" in page.url.lower() and not auth_url:
            print(f"Error: Page redirected to login ({page.url}). Provide --auth-url, --username, --password", file=sys.stderr)
            browser.close()
            sys.exit(1)

        # Execute actions (fast, no pacing)
        if actions:
            execute_actions(page, actions, pace=0)

        # Capture screenshot
        page.screenshot(path=output, full_page=True)
        browser.close()

    return {
        "screenshot": output,
        "console": console_messages,
        "url": url
    }


def main():
    parser = argparse.ArgumentParser(description="Capture UI screenshots and recordings")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Screenshot subcommand
    screenshot_parser = subparsers.add_parser("screenshot", help="Capture a screenshot")
    screenshot_parser.add_argument("url", help="URL to capture")
    screenshot_parser.add_argument("--output", "-o", help="Output file path")
    screenshot_parser.add_argument("--auth-url", help="Login page URL")
    screenshot_parser.add_argument("--username", help="Login username")
    screenshot_parser.add_argument("--password", help="Login password")
    screenshot_parser.add_argument("--width", type=int, default=1280, help="Viewport width")
    screenshot_parser.add_argument("--height", type=int, default=720, help="Viewport height")

    # Video subcommand
    video_parser = subparsers.add_parser("video", help="Capture a video recording")
    video_parser.add_argument("url", help="URL to capture")
    video_parser.add_argument("--output", "-o", help="Output file path")
    video_parser.add_argument("--actions", help="JSON array of actions to perform")
    video_parser.add_argument("--auth-url", help="Login page URL")
    video_parser.add_argument("--username", help="Login username")
    video_parser.add_argument("--password", help="Login password")
    video_parser.add_argument("--width", type=int, default=1280, help="Viewport width")
    video_parser.add_argument("--height", type=int, default=720, help="Viewport height")

    # Interact subcommand (fast feedback for dev loop)
    interact_parser = subparsers.add_parser("interact", help="Execute actions and capture result (fast, for debugging)")
    interact_parser.add_argument("url", help="URL to test")
    interact_parser.add_argument("--output", "-o", help="Output screenshot path")
    interact_parser.add_argument("--actions", help="JSON array of actions to perform")
    interact_parser.add_argument("--auth-url", help="Login page URL")
    interact_parser.add_argument("--username", help="Login username")
    interact_parser.add_argument("--password", help="Login password")
    interact_parser.add_argument("--width", type=int, default=1280, help="Viewport width")
    interact_parser.add_argument("--height", type=int, default=720, help="Viewport height")

    args = parser.parse_args()

    try:
        if args.command == "screenshot":
            output = capture_screenshot(
                url=args.url,
                output=args.output,
                auth_url=args.auth_url,
                username=args.username,
                password=args.password,
                viewport=(args.width, args.height)
            )
            print(output)

        elif args.command == "video":
            actions = json.loads(args.actions) if args.actions else None
            output = capture_video(
                url=args.url,
                actions=actions,
                output=args.output,
                auth_url=args.auth_url,
                username=args.username,
                password=args.password,
                viewport=(args.width, args.height)
            )
            print(output)

        elif args.command == "interact":
            actions = json.loads(args.actions) if args.actions else None
            result = interact(
                url=args.url,
                actions=actions,
                output=args.output,
                auth_url=args.auth_url,
                username=args.username,
                password=args.password,
                viewport=(args.width, args.height)
            )
            # Output as JSON for easy parsing
            print(json.dumps(result, indent=2))

    except PlaywrightTimeout as e:
        print(f"Error: Timeout - {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
