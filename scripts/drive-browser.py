#!/usr/bin/env -S uv run --script
"""
Drive a browser using Playwright via persistent sessions.

A session name is scoped to the caller's git worktree, else its directory; --session defaults to
DRIVE_BROWSER_SESSION, else the worktree's name. A relative --output resolves against the caller's directory.

Session lifecycle:
    ./drive-browser.py start --session ID [--port PORT] [--width W] [--height H] [--headful] [--cdp-port N]
        [--touch] [--show-scrollbars] [--browser chromium|firefox|webkit|chrome|edge|safari [--version V]]
        [--remote browserstack] [--os OS] [--os-version V]
    ./drive-browser.py start --session ID --device NAME [--browser chrome|safari|samsung] [--os-version V]
    ./drive-browser.py stop --session ID
    ./drive-browser.py status [--session ID]

Navigation & interaction (FRAME = frame name or URL substring, see `frames`).
Each also takes [--scope SELECTOR] [--snapshot full|diff|focus|none]:
    ./drive-browser.py open --session ID URL [--timeout MS] [--no-wait-for-idle]
    ./drive-browser.py reload --session ID [--timeout MS] [--no-wait-for-idle]
    ./drive-browser.py click --session ID SELECTOR [--native] [--timeout MS] [--frame FRAME]
    ./drive-browser.py fill --session ID SELECTOR VALUE [--timeout MS] [--frame FRAME]
    ./drive-browser.py hover --session ID SELECTOR [--timeout MS] [--frame FRAME]
    ./drive-browser.py press --session ID KEY [KEY ...]
    ./drive-browser.py scroll --session ID SELECTOR [--frame FRAME]
    ./drive-browser.py scroll --session ID --container SEL --top PX [--frame FRAME]
    ./drive-browser.py scroll --session ID [SELECTOR | --container SEL] --wheel DY [--frame FRAME]
    ./drive-browser.py drag --session ID SOURCE TARGET [--frame FRAME]
    ./drive-browser.py tap --session ID SELECTOR [--timeout MS] [--frame FRAME]
    ./drive-browser.py resize --session ID --width W --height H
    ./drive-browser.py swipe --session ID [SELECTOR] [--dx PX] [--dy PX]
    ./drive-browser.py wait --session ID SELECTOR [--hidden] [--timeout MS] [--frame FRAME]
    ./drive-browser.py auth --session ID --auth-url URL --username U --password P

Inspection & capture (LEVELS = comma-separated console types, or all):
    ./drive-browser.py screenshot --session ID [--output PATH] [--full-page] [--level LEVELS]
    ./drive-browser.py console --session ID [--keep] [--level LEVELS]
    ./drive-browser.py frames --session ID
    ./drive-browser.py text --session ID SELECTOR [--frame FRAME]
    ./drive-browser.py html --session ID [SELECTOR] [--frame FRAME]
    ./drive-browser.py js --session ID EXPRESSION [--frame FRAME | --all-frames]

Accessibility:
    ./drive-browser.py a11y --session ID [--level A|AA|AAA] [--severity critical|serious|moderate|minor] [--verbose]

Video recording:
    ./drive-browser.py start-recording --session ID [--output PATH] [--audio | --audio-only]
    ./drive-browser.py stop-recording --session ID [--raw]

Action recording (for headful sessions):
    ./drive-browser.py record --session ID [--output PATH [--snapshots]]
    ./drive-browser.py stop-record --session ID

Batch execution:
    ./drive-browser.py batch --session ID < commands.txt

Other:
    ./drive-browser.py detect-servers
"""

# /// script
# requires-python = ">=3.9"
# dependencies = ["playwright", "selenium"]
# ///

from __future__ import annotations

import argparse
import base64
import difflib
import hashlib
import http.client
import http.server
import importlib.metadata
import io
import json
import os
import platform
import re
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import NamedTuple

try:
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import TimeoutError as PlaywrightTimeout
    from playwright.sync_api import sync_playwright
except ImportError:
    print(
        "Error: Playwright not installed. Run: pip install playwright && playwright install chromium", file=sys.stderr
    )
    sys.exit(1)


AUTH_TIMEOUT_MS = 10000
SELECTOR_TIMEOUT_MS = 5000
SELECTOR_COMMANDS = {"click", "drag", "fill", "hover", "html", "scroll", "tap", "text", "wait"}
USERNAME_SELECTORS = [
    "#username input",
    'input[name="username"]',
    'input[name="email"]',
    'input[type="email"]',
    "#id_username",
    "#email",
]
PASSWORD_SELECTORS = ["#password input", 'input[name="password"]', 'input[type="password"]', "#id_password"]
SUBMIT_SELECTORS = ['button[type="submit"]', 'input[type="submit"]', "#login-button", ".login-button"]
NEXT_SELECTORS = [".login-btn", 'button:has-text("Next")']


def _visible(page, selectors: list[str]):
    for selector in selectors:
        locator = page.locator(selector).first
        if locator.is_visible():
            return selector, locator
    return None


def _wait_visible(page, selectors: list[str], what: str):
    deadline = time.monotonic() + AUTH_TIMEOUT_MS / 1000
    while not (found := _visible(page, selectors)):
        if time.monotonic() > deadline:
            raise ValueError(f"auth found no {what} at {page.url} within {AUTH_TIMEOUT_MS} ms; tried {selectors}")
        page.wait_for_timeout(100)
    return found


def authenticate(page, auth_url: str, username: str, password: str):
    """Log in through a single-step or two-step (username, Next, password) form."""
    page.goto(auth_url)
    page.wait_for_load_state("networkidle")
    _wait_visible(page, USERNAME_SELECTORS, "username field")[1].fill(username)
    selector, field = _wait_visible(page, PASSWORD_SELECTORS + NEXT_SELECTORS, "password field or Next button")
    if selector in NEXT_SELECTORS:
        field.click()
        selector, field = _wait_visible(page, PASSWORD_SELECTORS, "password field after Next")
    field.fill(password)
    submit = _visible(page, SUBMIT_SELECTORS)
    if submit:
        submit[1].click()
    else:
        field.press("Enter")
    page.wait_for_load_state("networkidle")
    try:
        page.wait_for_selector(selector, state="hidden", timeout=AUTH_TIMEOUT_MS)
    except PlaywrightTimeout:
        raise ValueError(f"sign-in form still shown at {page.url} after submitting; check the credentials") from None


def execute_actions(page, actions: list, pace: int = 0):
    """Execute a sequence of actions on the page.

    Args:
        page: Playwright page object
        actions: List of action dicts
        pace: Milliseconds to pause between actions (0 = fast, 500 = human-like for videos)
    """
    for i, action in enumerate(actions):
        if "click" in action:
            page.locator(action["click"]).evaluate(SYNTHETIC_CLICK_JS)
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


RECORDER_JS = """
(function() {
  // Restore actions saved to sessionStorage before a page unload
  function restore(key, name) {
    var saved = JSON.parse(sessionStorage.getItem(key) || '[]');
    sessionStorage.removeItem(key);
    window[name] = saved.concat(window[name] || []);
  }
  restore('__captureUIActions', '__capturedActions');
  restore('__captureUISnapshots', '__capturedSnapshots');

  // Don't re-register event handlers on the same page
  if (window.__captureUIRecorderInstalled) return;
  window.__captureUIRecorderInstalled = true;

  var snapshotting = window.__captureUISnapshots && window === window.top;
  var lastSnapshot = null, lastSnapshotAt = 0, pendingSince = 0, snapshotTimer = null;

  function snapshot() {
    if (!snapshotting || !document.body) return;
    clearTimeout(snapshotTimer);
    pendingSince = 0;
    lastSnapshotAt = Date.now();
    var s = window.__captureUITakeSnapshot(document.body);
    var key = s.focus + '\\n' + s.tree;
    if (key === lastSnapshot) return;
    lastSnapshot = key;
    window.__capturedSnapshots.push({t: lastSnapshotAt, url: location.href, focus: s.focus, tree: s.tree});
  }

  function scheduleSnapshot() {
    if (!snapshotting) return;
    var now = Date.now();
    pendingSince = pendingSince || now;
    var delay = Math.max(300, lastSnapshotAt + 500 - now);
    delay = Math.min(delay, Math.max(0, pendingSince + 1000 - now));
    clearTimeout(snapshotTimer);
    snapshotTimer = setTimeout(snapshot, delay);
  }

  function record(action) {
    action.t = Date.now();
    snapshot();
    window.__capturedActions.push(action);
  }

  function whenBody(fn) {
    if (document.body) fn();
    else document.addEventListener('DOMContentLoaded', fn);
  }

  // Persist actions across full page loads via sessionStorage
  window.addEventListener('beforeunload', function() {
    [['__captureUIActions', '__capturedActions'], ['__captureUISnapshots', '__capturedSnapshots']].forEach(function(p) {
      if (window[p[1]].length === 0) return;
      try {
        sessionStorage.setItem(p[0], JSON.stringify(window[p[1]]));
      } catch (e) {}
    });
  });

  // Recording indicator overlay
  const indicator = document.createElement('div');
  indicator.textContent = '⏺ Recording';
  indicator.setAttribute('aria-hidden', 'true');
  indicator.style.cssText = 'position:fixed;top:8px;right:8px;z-index:999999;' +
    'background:rgba(220,38,38,0.9);color:white;padding:4px 10px;border-radius:4px;' +
    'font:12px/1.4 system-ui,sans-serif;pointer-events:none;';
  whenBody(function() {
    document.body.appendChild(indicator);
    snapshot();
  });

  // Selector generation with priority
  function getSelector(el) {
    // 1. data-testid
    if (el.dataset && el.dataset.testid) {
      var testid = '[data-testid="' + el.dataset.testid + '"]';
      if (document.querySelectorAll(testid).length === 1) return testid;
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
      return 'text="' + text.replace(/"/g, '\\\\"') + '"';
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
    record({click: sel});
  }, true);

  // Blur handler for inputs — captures final value as a single fill action
  document.addEventListener('blur', function(e) {
    var el = e.target;
    if ((el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.tagName === 'SELECT')
        && el.value !== el.defaultValue) {
      var sel = getSelector(el);
      record({fill: [sel, el.value]});
    }
  }, true);

  // Key press handler for special keys
  document.addEventListener('keydown', function(e) {
    if (['Escape','Enter','Tab','ArrowDown','ArrowUp','ArrowLeft','ArrowRight',
         'Backspace','Delete'].includes(e.key)) {
      record({press: e.key});
    }
  }, true);

  // SPA navigation detection via location.href polling + MutationObserver
  var lastHref = location.href;
  var observer = new MutationObserver(function() {
    if (location.href !== lastHref) {
      var newUrl = location.href;
      lastHref = newUrl;
      record({goto: newUrl});
    }
    scheduleSnapshot();
  });
  whenBody(function() {
    observer.observe(document.body, {childList: true, subtree: true, attributes: true, characterData: true});
  });
  ['resize', 'focusin'].forEach(function(type) {
    window.addEventListener(type, scheduleSnapshot, true);
  });
  // Also poll for history.pushState/replaceState changes
  setInterval(function() {
    if (location.href !== lastHref) {
      var newUrl = location.href;
      lastHref = newUrl;
      record({goto: newUrl});
    }
  }, 500);

  // Scroll handler — debounced, emits {scroll: selector} for the element
  // near the bottom of the viewport (what the user scrolled to see)
  var scrollTimer = null;
  window.addEventListener('scroll', function() {
    scheduleSnapshot();
    if (scrollTimer) clearTimeout(scrollTimer);
    scrollTimer = setTimeout(function() {
      var el = document.elementFromPoint(
        window.innerWidth / 2,
        window.innerHeight * 0.75
      );
      if (el && el !== document.body && el !== document.documentElement) {
        var sel = getSelector(el);
        record({scroll: sel});
      }
    }, 300);
  }, true);
})();
"""


SYNTHETIC_CLICK_JS = """
(el) => {
    const opts = {bubbles: true, cancelable: true};
    el.dispatchEvent(new PointerEvent('pointerdown', opts));
    el.dispatchEvent(new MouseEvent('mousedown', opts));
    el.dispatchEvent(new PointerEvent('pointerup', opts));
    el.dispatchEvent(new MouseEvent('mouseup', opts));
    el.dispatchEvent(new MouseEvent('click', opts));
}
"""

_SNAPSHOT_LIB_JS = """
    const INTERACTIVE = new Set([
        'link', 'button', 'textbox', 'checkbox', 'radio', 'combobox',
        'listbox', 'menuitem', 'tab', 'switch', 'slider', 'spinbutton',
        'searchbox', 'option', 'menuitemcheckbox', 'menuitemradio', 'treeitem',
    ]);
    const VALID_ROLES = new Set([
        'alert', 'alertdialog', 'application', 'article', 'banner', 'blockquote', 'button', 'caption',
        'cell', 'checkbox', 'code', 'columnheader', 'combobox', 'comment', 'complementary', 'contentinfo',
        'definition', 'deletion', 'dialog', 'directory', 'document', 'emphasis', 'feed', 'figure', 'form',
        'generic', 'grid', 'gridcell', 'group', 'heading', 'image', 'img', 'insertion', 'link', 'list',
        'listbox', 'listitem', 'log', 'main', 'mark', 'marquee', 'math', 'menu', 'menubar', 'menuitem',
        'menuitemcheckbox', 'menuitemradio', 'meter', 'navigation', 'none', 'note', 'option', 'paragraph',
        'presentation', 'progressbar', 'radio', 'radiogroup', 'region', 'row', 'rowgroup', 'rowheader',
        'scrollbar', 'search', 'searchbox', 'sectionfooter', 'sectionheader', 'separator', 'slider',
        'spinbutton', 'status', 'strong', 'subscript', 'suggestion', 'superscript', 'switch', 'tab',
        'table', 'tablist', 'tabpanel', 'term', 'textbox', 'time', 'timer', 'toolbar', 'tooltip', 'tree',
        'treegrid', 'treeitem',
    ]);
    const POPUP_ROLES = new Set(['menu', 'menubar', 'listbox', 'dialog', 'alertdialog', 'tooltip', 'tree', 'grid']);
    const NAME_FROM_CONTENT = new Set([
        'button', 'cell', 'checkbox', 'columnheader', 'gridcell', 'heading', 'link', 'listitem', 'menuitem',
        'menuitemcheckbox', 'menuitemradio', 'option', 'radio', 'row', 'rowheader', 'switch', 'tab',
        'tooltip', 'treeitem',
    ]);
    const VALUE_TAGS = new Set(['INPUT', 'TEXTAREA', 'SELECT']);
    const NO_VALUE_TYPES = new Set(['checkbox', 'radio', 'submit', 'reset', 'button', 'image']);
    const SKIP = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE']);
    const TAG_ROLE = {
        'A': 'link', 'BUTTON': 'button', 'INPUT': null, 'SELECT': 'combobox',
        'TEXTAREA': 'textbox', 'NAV': 'navigation', 'MAIN': 'main',
        'HEADER': 'banner', 'FOOTER': 'contentinfo', 'ASIDE': 'complementary',
        'FORM': 'form', 'TABLE': 'table', 'THEAD': 'rowgroup', 'TBODY': 'rowgroup',
        'TR': 'row', 'TH': 'columnheader', 'TD': 'cell', 'UL': 'list',
        'OL': 'list', 'LI': 'listitem', 'DIALOG': 'dialog', 'IMG': 'img',
    };
    const INPUT_ROLE = {
        'text': 'textbox', 'email': 'textbox', 'password': 'textbox',
        'search': 'searchbox', 'tel': 'textbox', 'url': 'textbox',
        'number': 'spinbutton', 'range': 'slider', 'checkbox': 'checkbox',
        'radio': 'radio', 'submit': 'button', 'reset': 'button',
        'button': 'button',
    };

    const vw = window.innerWidth, vh = window.innerHeight;

    function deepActiveElement() {
        let a = document.activeElement;
        while (a && a.shadowRoot && a.shadowRoot.activeElement) a = a.shadowRoot.activeElement;
        return a;
    }
    const focused = deepActiveElement();

    function getRole(el) {
        const r = (el.getAttribute('role') || '').trim().split(/\\s+/)[0];
        if (r) return r;
        const tag = el.tagName.toUpperCase();
        if (tag === 'INPUT') return INPUT_ROLE[el.type] || 'textbox';
        if (/^H[1-6]$/.test(tag)) return 'heading';
        return TAG_ROLE[tag] || null;
    }

    function isValidRole(r) {
        return VALID_ROLES.has(r) || r.startsWith('doc-') || r.startsWith('graphics-');
    }

    function isDecorative(el, role) {
        return role === 'presentation' || role === 'none'
            || (el.tagName === 'IMG' && el.getAttribute('alt') === '');
    }

    function onScreen(el) {
        const r = el.getBoundingClientRect();
        return r.bottom > 0 && r.top < vh && r.right > 0 && r.left < vw && r.width > 0 && r.height > 0;
    }

    function isVisible(el) {
        const s = getComputedStyle(el);
        return s.display !== 'none' && s.visibility !== 'hidden' && (s.opacity !== '0' || el.tagName === 'INPUT');
    }

    function bestSelector(el, name) {
        const t = el.getAttribute('data-testid') || el.getAttribute('data-test-id');
        const testid = t && '[data-testid="' + t + '"]';
        if (testid && document.querySelectorAll(testid).length === 1) return testid;
        if (el.id) return '#' + CSS.escape(el.id);
        const a = el.getAttribute('aria-label');
        if (a) return '[aria-label="' + a.replace(/"/g, '\\\\"') + '"]';
        if (name && name.length <= 50) return 'text="' + name.replace(/"/g, '\\\\"') + '"';
        return null;
    }

    function getName(el, role) {
        const labelledby = el.getAttribute('aria-labelledby');
        if (labelledby) {
            const text = labelledby.split(/\\s+/)
                .map(id => document.getElementById(id))
                .filter(Boolean)
                .map(l => l.textContent.trim())
                .join(' ');
            if (text) return text;
        }
        const aria = el.getAttribute('aria-label');
        if (aria) return aria.trim();
        const labelled = [...(el.labels || [])].map(l => l.textContent.trim()).join(' ');
        if (labelled) return labelled;
        if (el.tagName === 'IMG' && el.alt) return el.alt.trim();
        const placeholder = el.getAttribute('placeholder');
        if (placeholder) return placeholder.trim();
        if (role && (NAME_FROM_CONTENT.has(role) || !isValidRole(role))) {
            // Direct text nodes first, fall back to full textContent
            let direct = '';
            for (const n of el.childNodes) if (n.nodeType === 3) direct += n.textContent;
            direct = direct.trim();
            if (direct) return direct;
            const full = el.textContent.trim().replace(/\\s+/g, ' ');
            if (full) return full;
        }
        return (el.getAttribute('title') || '').trim();
    }

    function ariaToken(el, attr) {
        const v = el.getAttribute(attr);
        return v === null || v === 'false' ? null : v;
    }

    function describe(el, role) {
        const p = ['[' + role + ']'];
        if (el.hasAttribute('role') && !isValidRole(role)) p.push('invalid-role');
        if (role === 'heading') p.push('level=' + (el.getAttribute('aria-level') || el.tagName[1]));

        const name = getName(el, role);
        if (name && name.length <= 80) p.push('"' + name.replace(/\\s+/g, ' ').trim() + '"');

        if (VALUE_TAGS.has(el.tagName) && !NO_VALUE_TYPES.has(el.type) && el.value !== '') {
            p.push('value="' + String(el.value).substring(0, 40) + '"');
        } else if (el.hasAttribute('contenteditable') && el.isContentEditable) {
            p.push('value="' + el.textContent.replace(/\\s+/g, ' ').trim().substring(0, 40) + '"');
        }
        if (el.disabled || el.getAttribute('aria-disabled') === 'true') p.push('disabled');
        const checked = el.checked ? 'true' : ariaToken(el, 'aria-checked');
        if (checked) p.push(checked === 'true' ? 'checked' : 'checked=' + checked);
        const expanded = el.getAttribute('aria-expanded');
        if (expanded === 'true') p.push('expanded');
        if (expanded === 'false') p.push('collapsed');
        if (el.getAttribute('aria-selected') === 'true') p.push('selected');
        const pressed = ariaToken(el, 'aria-pressed');
        if (pressed) p.push(pressed === 'true' ? 'pressed' : 'pressed=' + pressed);
        const current = ariaToken(el, 'aria-current');
        if (current) p.push('current=' + current);
        const haspopup = ariaToken(el, 'aria-haspopup');
        if (haspopup) p.push('haspopup=' + (haspopup === 'true' ? 'menu' : haspopup));
        const controls = el.getAttribute('aria-controls');
        if (controls) p.push('controls=' + controls);
        if (POPUP_ROLES.has(role) && el.id) p.push('id=' + el.id);
        if (el === focused) p.push('focused');

        if (INTERACTIVE.has(role)) {
            const s = bestSelector(el, name);
            if (s) p.push('-> ' + s);
        }
        return p.join(' ');
    }

    function walk(el, depth) {
        const tag = el.tagName.toUpperCase();
        if (SKIP.has(tag)) return [];
        if (el.getAttribute('aria-hidden') === 'true') return [];
        if (!isVisible(el)) return [];

        const role = getRole(el);
        const lines = [];
        let emitted = false;

        if (role && !isDecorative(el, role) && onScreen(el)) {
            lines.push('  '.repeat(depth) + describe(el, role));
            emitted = true;
        }

        if (tag === 'SVG') return lines;
        for (const child of el.children) {
            lines.push(...walk(child, emitted ? depth + 1 : depth));
        }
        return lines;
    }

    function focusLine() {
        if (!focused || focused === document.body || focused === document.documentElement) return 'none';
        return describe(focused, getRole(focused) || focused.tagName.toLowerCase());
    }
"""

PAGE_SNAPSHOT_JS = (
    "(root) => {"
    + _SNAPSHOT_LIB_JS
    + "    return {tree: walk(root || document.body, 0).join('\\n'), focus: focusLine()};\n}"
)

FOCUS_JS = "() => {" + _SNAPSHOT_LIB_JS + "    return focusLine();\n}"

DRAIN_RECORDED_JS = """() => {
    const out = {actions: window.__capturedActions || [], snapshots: window.__capturedSnapshots || []};
    window.__capturedActions = [];
    window.__capturedSnapshots = [];
    return out;
}"""


def _recorder_js(snapshots: bool) -> str:
    return (
        f"window.__captureUISnapshots = {json.dumps(snapshots)};\n"
        f"window.__captureUITakeSnapshot = {PAGE_SNAPSHOT_JS};\n{RECORDER_JS}"
    )


VIEWPORT_JS = "() => ({width: window.innerWidth, height: window.innerHeight, dpr: window.devicePixelRatio})"

NEXT_FRAME_JS = "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))"
FLUSH_TIMERS_JS = "() => new Promise(r => setTimeout(r, 0))"

DRAG_STEPS = 20
# Measured on SortableJS 1.15 native lists: releasing under 30 ms after the last move drops the item one place short.
DRAG_HOLD_MS = 100

SNAPSHOT_MODES = ["full", "diff", "focus", "none"]

CONSOLE_TYPES = {
    "log",
    "debug",
    "info",
    "error",
    "warning",
    "dir",
    "dirxml",
    "table",
    "trace",
    "clear",
    "startGroup",
    "startGroupCollapsed",
    "endGroup",
    "assert",
    "profile",
    "profileEnd",
    "count",
    "timeEnd",
}


def _diff_lines(before: str, after: str) -> str:
    lines = difflib.unified_diff(before.splitlines(), after.splitlines(), lineterm="", n=0)
    changed = [line for line in lines if not line.startswith(("---", "+++", "@@"))]
    return "\n".join(changed) or "(no change)"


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


BROWSER_ENGINES = ("chromium", "firefox", "webkit")

BROWSER_RELEASES = Path(__file__).resolve().parent / "drive-browser-releases.json"


class PinnedRelease(NamedTuple):
    release: str
    python: str
    date: str


def version_key(engine: str, version: str) -> str:
    parts = version.split(".")
    return ".".join(parts[:2]) if engine == "webkit" else parts[0]


def _numeric(key: str) -> tuple:
    return tuple(int(p) for p in key.split(".") if p.isdigit())


def resolve_release(engine: str, version: str) -> PinnedRelease:
    if engine not in BROWSER_ENGINES:
        raise ValueError(f"Unknown browser {engine!r}; expected one of {list(BROWSER_ENGINES)}")
    if (platform.system(), platform.machine()) != ("Linux", "x86_64"):
        raise ValueError("--version needs a Linux x86_64 host")
    releases = json.loads(BROWSER_RELEASES.read_text())
    wanted = version_key(engine, version)
    matches = [row for row in releases if version_key(engine, row[engine]) == wanted]
    if matches:
        return PinnedRelease(matches[-1]["release"], matches[-1]["python"], matches[-1]["date"])
    shipped = sorted({version_key(engine, row[engine]) for row in releases}, key=_numeric)
    raise ValueError(f"{engine} {version} is not available locally; {_nearest_hint(shipped, wanted)}")


def _nearest_hint(shipped: list[str], wanted: str) -> str:
    older = [k for k in shipped if _numeric(k) < _numeric(wanted)]
    newer = [k for k in shipped if _numeric(k) > _numeric(wanted)]
    if not older:
        return f"the oldest is {shipped[0]}"
    if not newer:
        return f"the newest is {shipped[-1]}"
    return f"the nearest are {older[-1]} and {newer[0]}"


REMOTE_ONLY_ENGINES = ("chrome", "edge", "safari")
REMOTE_ENGINES = (*REMOTE_ONLY_ENGINES, "firefox")
BROWSER_CHOICES = (*BROWSER_ENGINES, *REMOTE_ONLY_ENGINES, "samsung")
DEVICE_OFFERS = {"chrome": ("android", "chromium"), "samsung": ("samsung",), "safari": ("iphone", "ipad")}
DEVICE_VERSION_PATTERNS = {
    "chrome": r"(?:Chrome|CriOS)/([\d.]+)",
    "samsung": r"SamsungBrowser/([\d.]+)",
    "safari": r"Version/([\d.]+)",
}
BROWSERSTACK_ALTERNATIVE = {
    "chromium": "--browser chrome",
    "webkit": "--browser safari",
    "firefox": "--remote browserstack",
}
BROWSERSTACK_HUB = "https://hub-cloud.browserstack.com/wd/hub"
BROWSERSTACK_API = "https://api.browserstack.com/automate"
SWIPE_NEEDS_DEVICE = "swipe needs a BrowserStack --device session"
BROWSERSTACK_SETUP = (
    "BrowserStack needs BROWSERSTACK_USERNAME and BROWSERSTACK_ACCESS_KEY in the environment; "
    "both are under 'Access Key' at https://www.browserstack.com/accounts/settings"
)


class RemoteBrowser(NamedTuple):
    browser: str
    browser_version: str
    os: str
    os_version: str


class RemoteDevice(NamedTuple):
    browser: str
    device: str
    os: str
    os_version: str

    @property
    def browser_name(self) -> str:
        # BrowserStack names Chrome on iOS "chromium", in browsers.json and in capabilities.
        return "chromium" if (self.os, self.browser) == ("ios", "chrome") else self.browser


def shared_tunnel() -> str | None:
    return os.environ.get("BROWSERSTACK_LOCAL_IDENTIFIER")


def browserstack_credentials() -> tuple[str, str] | None:
    if shared_tunnel():
        return None
    user, key = os.environ.get("BROWSERSTACK_USERNAME"), os.environ.get("BROWSERSTACK_ACCESS_KEY")
    if not (user and key):
        raise ValueError(BROWSERSTACK_SETUP)
    return user, key


def _browserstack_api(path: str, credentials: tuple[str, str] | None):
    headers = {}
    if credentials:
        headers["Authorization"] = "Basic " + base64.b64encode(":".join(credentials).encode()).decode()
    req = urllib.request.Request(f"{BROWSERSTACK_API}/{path}", headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def _version_matches(wanted: str, actual: str) -> bool:
    parts = wanted.split(".")
    return actual.split(".")[: len(parts)] == parts


def resolve_browserstack(
    engine: str, version: str | None, os_name: str | None, os_version: str | None, browsers: list[dict]
) -> RemoteBrowser:
    def allowed(value: str, wanted: str | None) -> bool:
        return wanted is None or value.lower() == wanted.lower()

    offered = [
        b
        for b in browsers
        if b["browser"] == engine
        and not b.get("device")
        and re.fullmatch(r"\d+(\.\d+)*", b["browser_version"] or "")
        and allowed(b["os"], os_name)
        and allowed(b["os_version"], os_version)
    ]
    matches = [b for b in offered if version is None or _version_matches(version, b["browser_version"])]
    if not matches:
        platform_name = " ".join(filter(None, [os_name, os_version]))
        where = f" on {platform_name}" if platform_name else ""
        if not offered:
            raise ValueError(f"BrowserStack offers no {engine}{where}")
        shipped = sorted({b["browser_version"] for b in offered}, key=_numeric)
        raise ValueError(f"BrowserStack offers no {engine} {version}{where}; {_nearest_hint(shipped, version)}")

    preferred_os = "OS X" if engine == "safari" else "Windows"

    def newest_on_same_os(b: dict) -> tuple:
        return max(
            _numeric(o["browser_version"]) for o in offered if (o["os"], o["os_version"]) == (b["os"], b["os_version"])
        )

    best = max(
        matches,
        key=lambda b: (
            _numeric(b["browser_version"]),
            b["os"] == preferred_os,
            newest_on_same_os(b),
            _numeric(b["os_version"]),
        ),
    )
    return RemoteBrowser(engine, best["browser_version"], best["os"], best["os_version"])


def resolve_device(device: str, engine: str | None, os_version: str | None, browsers: list[dict]) -> RemoteDevice:
    on_device = [b for b in browsers if (b.get("device") or "").lower() == device.lower()]
    if not on_device:
        names = sorted({b["device"] for b in browsers if b.get("device")})
        raise ValueError(f"BrowserStack offers no device {device!r}; it offers {', '.join(names)}")
    device_os = on_device[0]["os"]
    engine = engine or ("safari" if device_os == "ios" else "chrome")
    offered = [b for b in on_device if b["browser"] in DEVICE_OFFERS.get(engine, ())]
    if not offered:
        raise ValueError(f"BrowserStack offers no {engine} on {on_device[0]['device']}")
    matches = [b for b in offered if os_version is None or b["os_version"] == os_version]
    if not matches:
        shipped = ", ".join(sorted({b["os_version"] for b in offered}, key=_numeric))
        raise ValueError(f"BrowserStack offers {on_device[0]['device']} on {device_os} {shipped} only")
    best = max(matches, key=lambda b: _numeric(b["os_version"]))
    return RemoteDevice(engine, best["device"], device_os, best["os_version"])


def _resolve_remote(engine: str, version: str | None, os_name: str | None, os_version: str | None) -> RemoteBrowser:
    browsers = _browserstack_api("browsers.json", browserstack_credentials())
    return resolve_browserstack(engine, version, os_name, os_version, browsers)


def plan_session(
    engine: str,
    version: str | None,
    remote: str | None,
    os_name: str | None,
    os_version: str | None,
    device: str | None = None,
    browser: str | None = None,
) -> tuple[PinnedRelease | None, RemoteBrowser | RemoteDevice | None]:
    if device:
        if version or os_name:
            raise ValueError("--device runs the device's own browser on the device's OS; drop --version and --os")
        if browser and browser not in DEVICE_OFFERS:
            raise ValueError(f"{browser} does not run on BrowserStack devices; use {', '.join(DEVICE_OFFERS)}")
        browsers = _browserstack_api("browsers.json", browserstack_credentials())
        return None, resolve_device(device, browser, os_version, browsers)
    if engine == "samsung":
        raise ValueError("samsung runs on a BrowserStack device only; add --device, e.g. 'Samsung Galaxy S23'")
    if engine in REMOTE_ONLY_ENGINES or remote or os_name or os_version:
        if engine not in REMOTE_ENGINES:
            raise ValueError(f"{engine} runs locally only; use {BROWSERSTACK_ALTERNATIVE[engine]} for BrowserStack")
        return None, _resolve_remote(engine, version, os_name, os_version)
    if not version:
        return None, None
    try:
        return resolve_release(engine, version), None
    except ValueError as e:
        if engine != "firefox":
            raise ValueError(f"{e}; use {BROWSERSTACK_ALTERNATIVE[engine]} for BrowserStack") from None
        local_error = e
    try:
        return None, _resolve_remote(engine, version, None, None)
    except ValueError as e:
        raise ValueError(f"{local_error}; {e}") from None


def browserstack_capabilities(
    credentials: tuple[str, str] | None, local_id: str, session_id: str, target: RemoteBrowser | RemoteDevice
) -> dict:
    if isinstance(target, RemoteDevice):
        caps = {"browserName": target.browser_name}
        platform_options = {"deviceName": target.device, "osVersion": target.os_version, "realMobile": "true"}
    else:
        caps = {"browserName": target.browser.capitalize(), "browserVersion": target.browser_version}
        platform_options = {"os": target.os, "osVersion": target.os_version, "resolution": "1920x1080"}
    caps["bstack:options"] = {
        **platform_options,
        "local": "true",
        "localIdentifier": local_id,
        "sessionName": session_id,
        "buildName": "drive-browser",
        "consoleLogs": "verbose",
        "idleTimeout": 300,
    }
    if credentials:
        caps["bstack:options"]["userName"], caps["bstack:options"]["accessKey"] = credentials
    if isinstance(target, RemoteDevice):
        return caps
    if target.browser == "chrome":
        caps["goog:loggingPrefs"] = {"browser": "ALL"}
    elif target.browser == "edge":
        caps["ms:loggingPrefs"] = {"browser": "ALL"}
    return caps


def selenium_keys(combo: str, jsonwire: bool) -> list[str]:
    from selenium.webdriver.common.keys import Keys

    def code(name: str) -> str:
        if len(name) == 1:
            return name
        attr = re.sub(r"(?<!^)(?=[A-Z])", "_", name).upper()
        if not hasattr(Keys, attr):
            raise ValueError(f"Unknown key {name!r}")
        return getattr(Keys, attr)

    *modifiers, key = re.split(r"\+(?=.)", combo)
    codes = [code(m) for m in modifiers] + [code(key)]
    # W3C releases modifiers after each send-keys and types NULL as a character; JSONWire needs NULL to release them.
    return codes + [Keys.NULL] if modifiers and jsonwire else codes


# --- Session infrastructure ---

SESSIONS_DIR = Path.home() / ".drive-browser" / "sessions"
# Covers the daemon's first-run Chromium download (~115 MB).
STARTUP_TIMEOUT = 180
# A first pinned start also downloads a Python, a ~35 MB wheel and a ~130 MB build.
PINNED_STARTUP_TIMEOUT = 600
PLAYWRIGHT_ARCHIVE_HOST = "https://cdn.playwright.dev/dbazure/download/playwright"
STOP_TIMEOUT = 30
TUNNEL_TIMEOUT = 60
BROWSERSTACK_LOCAL_DIR = Path.home() / ".drive-browser" / "browserstack-local"
BROWSERSTACK_LOCAL_PLATFORMS = {
    ("Linux", "x86_64"): "linux-x64",
    ("Linux", "aarch64"): "linux-arm64",
    ("Darwin", "x86_64"): "darwin-x64",
    ("Darwin", "arm64"): "darwin-x64",
}
TUNNEL_READY = "You can now access your local server(s)"


def _worktree() -> Path:
    try:
        top = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        top = ""
    return Path(top or os.getcwd()).resolve()


def _session_dir(session_id: str) -> Path:
    worktree = _worktree()
    namespace = f"{worktree.name}-{hashlib.sha256(str(worktree).encode()).hexdigest()[:12]}"
    return SESSIONS_DIR / namespace / session_id


def _save_state(session_id: str, pid: int, port: int, cdp_port: int | None = None, browser: dict | None = None) -> Path:
    """Write session state to disk."""
    session_dir = _session_dir(session_id)
    session_dir.mkdir(parents=True, exist_ok=True)
    state = {
        "session_id": session_id,
        "worktree": str(_worktree()),
        "pid": pid,
        "port": port,
        "cdp_port": cdp_port,
        "browser": browser,
        "started_at": datetime.now().isoformat(),
    }
    state_file = session_dir / "state.json"
    state_file.write_text(json.dumps(state, indent=2))
    return state_file


def _load_state(session_id: str) -> dict | None:
    """Load session state from disk. Returns None if not found."""
    state_file = _session_dir(session_id) / "state.json"
    if not state_file.exists():
        return None
    return json.loads(state_file.read_text())


def _remove_state(session_id: str):
    """Remove session state from disk."""
    session_dir = _session_dir(session_id)
    state_file = session_dir / "state.json"
    if state_file.exists():
        state_file.unlink()
    for log in ("daemon.log", "tunnel.log"):
        (session_dir / log).unlink(missing_ok=True)
    for empty in (session_dir, session_dir.parent):
        try:
            empty.rmdir()
        except OSError:
            break


def _list_sessions() -> list[dict]:
    """List every worktree's sessions with state files, annotated with liveness."""
    sessions = []
    for state_file in sorted(SESSIONS_DIR.glob("*/*/state.json")):
        state = json.loads(state_file.read_text())
        state["alive"] = _is_process_alive(state["pid"])
        sessions.append(state)
    return sessions


def _is_process_alive(pid: int) -> bool:
    """Check if a process is running."""
    try:
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, PermissionError):
        return False


MAX_STILL_SECONDS = 5
DRAIN_SECONDS = 2


def _ffmpeg() -> str | None:
    """System ffmpeg, else imageio-ffmpeg's static build: Playwright's own ffmpeg can't decode VP9 or run mpdecimate."""
    if system := shutil.which("ffmpeg"):
        return system
    if not (uv := shutil.which("uv")):
        return None
    find = "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"
    found = subprocess.run(
        [uv, "run", "--quiet", "--no-project", "--with", "imageio-ffmpeg", "python", "-c", find],
        capture_output=True,
        text=True,
    )
    return found.stdout.strip() if found.returncode == 0 else None


def _epoch_ms() -> int:
    return time.time_ns() // 1_000_000


def _mic_input(ffmpeg: str) -> list[str]:
    if sys.platform == "darwin":
        return ["-f", "avfoundation", "-i", ":default"]
    if sys.platform == "win32":
        listing = subprocess.run(
            [ffmpeg, "-hide_banner", "-list_devices", "true", "-f", "dshow", "-i", "dummy"],
            capture_output=True,
            text=True,
        ).stderr
        devices = re.findall(r'"([^"]+)" \(audio\)', listing)
        if not devices:
            raise ValueError("no microphone found")
        return ["-f", "dshow", "-i", f"audio={devices[0]}"]
    return ["-f", "pulse", "-i", "default"]


def _check_mic(ffmpeg: str, mic: list[str]) -> None:
    probe = subprocess.run(
        [ffmpeg, "-hide_banner", "-loglevel", "error", *mic, "-t", "1", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
        capture_output=True,
        timeout=10,
    )
    if probe.returncode:
        raise RuntimeError(f"microphone recording failed: {probe.stderr.decode(errors='replace').strip()}")
    if len(set(memoryview(probe.stdout).cast("h"))) < 2:
        raise ValueError("the microphone gives a flat signal: check it is unmuted and is the default input")


def _start_mic(path: Path) -> tuple[subprocess.Popen, int]:
    ffmpeg = _ffmpeg()
    if not ffmpeg:
        raise ValueError("--audio needs ffmpeg on PATH, or uv to fetch one")
    mic = _mic_input(ffmpeg)
    _check_mic(ffmpeg, mic)
    started = _epoch_ms()
    process = subprocess.Popen(
        [ffmpeg, "-hide_banner", "-loglevel", "error", "-nostats", "-y", *mic]
        + ["-ac", "1", "-ar", "16000", str(path)],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    try:
        process.wait(timeout=0.5)
    except subprocess.TimeoutExpired:
        return process, started
    raise RuntimeError(f"microphone recording failed: {process.stderr.read().decode(errors='replace').strip()}")


def _stop_mic(process: subprocess.Popen) -> None:
    try:
        _, stderr = process.communicate(b"q", timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
        _, stderr = process.communicate()
    if process.returncode not in (0, 255):
        raise RuntimeError(f"microphone recording failed: {stderr.decode(errors='replace').strip()}")


def _video_seconds(ffmpeg: str, video: Path) -> float:
    probe = subprocess.run([ffmpeg, "-hide_banner", "-i", str(video)], capture_output=True, text=True)
    hours, minutes, seconds = re.search(r"Duration: (\d+):(\d+):([\d.]+)", probe.stderr).groups()
    return round(int(hours) * 3600 + int(minutes) * 60 + float(seconds), 2)


def cap_stills(video: Path) -> dict:
    ffmpeg = _ffmpeg()
    if not ffmpeg:
        return {"warning": "no ffmpeg on PATH and no uv to fetch one: still stretches kept"}
    recorded = _video_seconds(ffmpeg, video)
    capped = video.with_name(f"{video.stem}.capped{video.suffix}")
    gap = f"if(eq(N,0),PTS,PREV_OUTPTS+min(PTS-PREV_INPTS,{MAX_STILL_SECONDS}/TB))"
    hold = "tpad=stop_mode=clone:stop=1"
    encode = subprocess.run(
        [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(video),
            "-vf",
            f"mpdecimate,setpts='{gap}',{hold}",
            "-fps_mode",
            "vfr",
            "-map_metadata",
            "-1",
            "-c:v",
            "libvpx-vp9",
            "-crf",
            "8",
            "-qmin",
            "0",
            "-qmax",
            "50",
            "-b:v",
            "0",
            "-deadline",
            "realtime",
            "-cpu-used",
            "8",
            "-row-mt",
            "1",
            str(capped),
        ],
        capture_output=True,
        text=True,
    )
    if encode.returncode:
        capped.unlink(missing_ok=True)
        return {"warning": f"still stretches kept; ffmpeg failed: {encode.stderr.strip()}"}
    os.replace(capped, video)
    return {"seconds": _video_seconds(ffmpeg, video), "recorded_seconds": recorded}


def _is_port_available(port: int) -> bool:
    """Check if a TCP port is available for binding."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def _find_available_port(start: int = 9222, avoid: int | None = None) -> int:
    """Find the first available port starting from `start`, other than `avoid`."""
    for port in range(start, start + 100):
        if port != avoid and _is_port_available(port):
            return port
    raise RuntimeError(f"No available port found in range {start}-{start + 99}")


def _get_session_id(args) -> str:
    """Session name from --session, DRIVE_BROWSER_SESSION, else the worktree's name."""
    return getattr(args, "session", None) or os.environ.get("DRIVE_BROWSER_SESSION") or _worktree().name or "default"


def _send_command(session_id: str, command: str, **args) -> dict:
    """Send a command to a session daemon. Returns response dict."""
    state = _load_state(session_id)
    if not state:
        print(f"Error: No active session '{session_id}'", file=sys.stderr)
        sys.exit(1)
    if not _is_process_alive(state["pid"]):
        _remove_state(session_id)
        print(
            f"Error: Session '{session_id}' daemon (PID {state['pid']}) is not running. State cleaned up.",
            file=sys.stderr,
        )
        sys.exit(1)
    payload = {"command": command, "args": args}
    req = urllib.request.Request(
        f"http://127.0.0.1:{state['port']}",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        resp = urllib.request.urlopen(req, timeout=120)
    except (ConnectionRefusedError, urllib.error.URLError) as e:
        # Daemon might have crashed between the alive check and the request
        if _is_process_alive(state["pid"]):
            print(f"Error: Session '{session_id}' daemon not responding: {e}", file=sys.stderr)
        else:
            _remove_state(session_id)
            print(f"Error: Session '{session_id}' daemon crashed. State cleaned up.", file=sys.stderr)
        sys.exit(1)
    result = json.loads(resp.read())
    restarted = result.pop("restarted", None)
    if restarted:
        print(
            f"BrowserStack session timed out; restarted at {restarted['url']}\n"
            f"BrowserStack session: {restarted['session_url']}",
            file=sys.stderr,
        )
    if "error" in result:
        print(f"Error: {result['error']}", file=sys.stderr)
        _print_snapshot(result, file=sys.stderr)
        sys.exit(1)
    return result


# --- Session daemon (HTTP server) ---


class SessionHandler(http.server.BaseHTTPRequestHandler):
    """HTTP request handler for the session daemon."""

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length)) if length else {}
        result = self.server.dispatch(data.get("command", ""), data.get("args", {}))
        body = json.dumps(result).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        """Suppress default stderr logging."""
        pass


SEVERITY_ORDER = ["critical", "serious", "moderate", "minor"]

AXE_CDN_URL = "https://cdn.jsdelivr.net/npm/axe-core@latest/axe.min.js"
AXE_CACHE_PATH = Path.home() / ".drive-browser" / "axe-core.min.js"
AXE_CACHE_MAX_AGE_SECONDS = 24 * 60 * 60


class ConsoleBuffer:
    console_messages: list[dict]

    def _drain_console(self, level: str, keep: bool) -> dict:
        wanted = None if level == "all" else set(level.split(","))
        unknown = (wanted or set()) - CONSOLE_TYPES
        if unknown:
            raise ValueError(f"Unknown console level(s) {sorted(unknown)}; expected 'all' or {sorted(CONSOLE_TYPES)}")
        messages = list(self.console_messages)
        if not keep:
            self.console_messages.clear()
        if wanted is None:
            return {"console": messages}
        out = {"console": [m for m in messages if m["type"] in wanted]}
        omitted = Counter(m["type"] for m in messages if m["type"] not in wanted)
        if omitted:
            out["console_omitted"] = dict(omitted)
        return out


class SessionServer(ConsoleBuffer, http.server.HTTPServer):
    """HTTP server that owns a Playwright browser and dispatches commands."""

    def __init__(
        self,
        port: int,
        playwright,
        browser,
        context,
        page,
        viewport: tuple,
        browser_info: dict = None,
        has_touch: bool = False,
    ):
        self.pw = playwright
        self.browser = browser
        self.context = context
        self.page = page
        self.viewport = viewport
        self.browser_info = browser_info
        self.has_touch = has_touch
        self.console_messages: list[dict] = []
        self.recording = False
        self._recording_output: str | None = None
        self._recording_video = False
        self._video_started: int | None = None
        self._mic: subprocess.Popen | None = None
        self._audio: dict = {}
        self.recording_actions = False
        self._record_output: str | None = None
        self._record_snapshots = False
        self._accumulated_actions: list[dict] = []
        self._accumulated_snapshots: list[dict] = []
        self._last_drain = 0.0
        self._snapshots: dict[tuple, str] = {}
        self._setup_console_listener()
        super().__init__(("127.0.0.1", port), SessionHandler)

    def _setup_console_listener(self):
        """Attach console message listener to current page."""
        self.page.on(
            "console",
            lambda msg: self.console_messages.append({"type": msg.type, "text": msg.text, "location": msg.location}),
        )

    def _snapshot(self, target=None, scope: str = None, snapshot: str = "full", frame: str = None) -> dict:
        """Return the focused element and the on-screen tree (whole, or diffed against the last one)."""
        if snapshot not in SNAPSHOT_MODES:
            raise ValueError(f"Unknown snapshot mode {snapshot!r}; expected one of {SNAPSHOT_MODES}")
        if snapshot == "none":
            return {}
        target = target or self.page
        if scope:
            try:
                result = target.locator(scope).first.evaluate(PAGE_SNAPSHOT_JS, timeout=1000)
            except PlaywrightTimeout:
                return {"focus": target.evaluate(FOCUS_JS), "snapshot": f"(--scope {scope} matched nothing)"}
        else:
            result = target.evaluate(PAGE_SNAPSHOT_JS)
        tree = result["tree"]
        previous = self._snapshots.get((frame, scope))
        self._snapshots[(frame, scope)] = tree
        out = {"focus": result["focus"]}
        if snapshot == "diff" and previous is not None:
            out["diff"] = _diff_lines(previous, tree)
        elif snapshot != "focus":
            out["snapshot"] = tree
        return out

    def _viewport(self) -> dict:
        return self.page.evaluate(VIEWPORT_JS)

    def _target(self, frame: str | None):
        """Resolve a frame by exact name, else by URL substring; the page itself when frame is None."""
        if frame is None:
            return self.page
        frames = self.page.frames
        matches = [f for f in frames if f.name == frame] or [f for f in frames if frame in f.url]
        if len(matches) == 1:
            return matches[0]
        if not matches:
            raise ValueError(f"No frame matches {frame!r}. Frames: {[f.url for f in frames]}")
        raise ValueError(f"Frame {frame!r} is ambiguous: {[f.url for f in matches]}")

    def dispatch(self, command: str, args: dict) -> dict:
        handler = getattr(self, f"cmd_{command}", None)
        if not handler:
            return {"error": f"Unknown command: {command}"}
        try:
            return handler(**args)
        except PlaywrightError as e:
            if command not in SELECTOR_COMMANDS:
                return {"error": str(e)}
            return {"error": str(e), **self._failure_snapshot(args.get("frame"))}
        except Exception as e:
            return {"error": str(e)}

    def _failure_snapshot(self, frame: str | None) -> dict:
        try:
            return self._snapshot(self._target(frame), frame=frame)
        except (PlaywrightError, ValueError):
            return {}

    def cmd_stop(self) -> dict:
        """Stop the daemon."""
        # Schedule shutdown after response is sent
        threading.Thread(target=self.shutdown, daemon=True).start()
        return {"stopped": True}

    def cmd_status(self) -> dict:
        """Return current session status."""
        return {
            "url": self.page.url,
            "title": self.page.title(),
            "viewport": self._viewport(),
            "recording": self.recording,
            "recording_actions": self.recording_actions,
            "browser": self.browser_info,
        }

    def cmd_open(
        self,
        url: str,
        timeout: int = None,
        no_wait_for_idle: bool = False,
        scope: str = None,
        snapshot: str = "full",
    ) -> dict:
        """Navigate to a URL."""
        self._drain_recorded_actions()
        self.page.goto(url, **({} if timeout is None else {"timeout": timeout}))
        return self._loaded(no_wait_for_idle, scope, snapshot)

    def cmd_reload(
        self, timeout: int = None, no_wait_for_idle: bool = False, scope: str = None, snapshot: str = "full"
    ) -> dict:
        """Reload the current page, which `open` does not do when only the URL's fragment differs."""
        self._drain_recorded_actions()
        self.page.reload(**({} if timeout is None else {"timeout": timeout}))
        return self._loaded(no_wait_for_idle, scope, snapshot)

    def _loaded(self, no_wait_for_idle: bool, scope: str, snapshot: str) -> dict:
        self.page.wait_for_load_state("domcontentloaded" if no_wait_for_idle else "networkidle")
        return {"url": self.page.url, **self._snapshot(scope=scope, snapshot=snapshot)}

    def cmd_click(
        self,
        selector: str,
        native: bool = False,
        timeout: int = SELECTOR_TIMEOUT_MS,
        frame: str = None,
        scope: str = None,
        snapshot: str = "full",
    ) -> dict:
        """Click an element using synthetic events for framework compatibility."""
        target = self._target(frame)
        if native:
            target.click(selector, timeout=timeout)
        else:
            target.locator(selector).evaluate(SYNTHETIC_CLICK_JS, timeout=timeout)
        return {"clicked": selector, **self._snapshot(target, scope, snapshot, frame)}

    def cmd_fill(
        self,
        selector: str,
        value: str,
        timeout: int = SELECTOR_TIMEOUT_MS,
        frame: str = None,
        scope: str = None,
        snapshot: str = "full",
    ) -> dict:
        """Fill a form field."""
        target = self._target(frame)
        target.fill(selector, value, timeout=timeout)
        return {"filled": selector, **self._snapshot(target, scope, snapshot, frame)}

    def cmd_hover(
        self,
        selector: str,
        timeout: int = SELECTOR_TIMEOUT_MS,
        frame: str = None,
        scope: str = None,
        snapshot: str = "full",
    ) -> dict:
        """Hover over an element."""
        target = self._target(frame)
        target.hover(selector, timeout=timeout)
        return {"hovered": selector, **self._snapshot(target, scope, snapshot, frame)}

    def cmd_press(self, keys: list[str], scope: str = None, snapshot: str = "full") -> dict:
        """Press keys in order, reporting the focused element after each."""
        steps = []
        for key in keys:
            self.page.keyboard.press(key)
            self.page.evaluate(FLUSH_TIMERS_JS)
            steps.append({"key": key, "focus": self.page.evaluate(FOCUS_JS)})
        result = self._snapshot(scope=scope, snapshot=snapshot)
        result.pop("focus", None)
        return {"pressed": keys, "steps": steps, **result}

    def cmd_scroll(
        self,
        selector: str = None,
        container: str = None,
        top: int = None,
        by: int = None,
        wheel: int = None,
        frame: str = None,
        scope: str = None,
        snapshot: str = "full",
    ) -> dict:
        """Scroll an element into view, scroll within a container, or turn the mouse wheel."""
        target = self._target(frame)
        if wheel is not None:
            if not hasattr(self.page.mouse, "wheel"):
                raise ValueError("scroll --wheel needs Playwright 1.15 or newer: Chromium 96+, Firefox 92+")
            pointed = container or selector
            self.page.mouse.move(*(self._centre(target, pointed) if pointed else (v / 2 for v in self.viewport)))
            self.page.mouse.wheel(0, wheel)
            # Playwright's mouse.wheel returns before the scroll it causes is applied.
            self.page.evaluate(NEXT_FRAME_JS)
            result = {"wheel": wheel, "at": pointed}
        elif container:
            if by is not None:
                target.locator(container).evaluate(f"el => el.scrollTop += {by}")
                result = {"scrolled": container, "by": by}
            else:
                offset = top if top is not None else 0
                target.locator(container).evaluate(f"el => el.scrollTop = {offset}")
                result = {"scrolled": container, "top": offset}
        else:
            if selector is None:
                return {"error": "Either selector or --container is required"}
            target.locator(selector).scroll_into_view_if_needed()
            result = {"scrolled": selector}
        result.update(self._snapshot(target, scope, snapshot, frame))
        return result

    def cmd_swipe(self, selector: str = None, dx: int = 0, dy: int = 0) -> dict:
        raise ValueError(SWIPE_NEEDS_DEVICE)

    @staticmethod
    def _centre(target, selector: str) -> tuple[float, float]:
        locator = target.locator(selector).first
        locator.scroll_into_view_if_needed()
        box = locator.bounding_box()
        if box is None:
            raise ValueError(f"{selector!r} is not visible")
        return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2

    def cmd_drag(self, source: str, target: str, frame: str = None, scope: str = None, snapshot: str = "full") -> dict:
        """Press the mouse on SOURCE, move to TARGET in steps, and release it there."""
        where = self._target(frame)
        self.page.mouse.move(*self._centre(where, source))
        self.page.mouse.down()
        self.page.mouse.move(*self._centre(where, target), steps=DRAG_STEPS)
        self.page.wait_for_timeout(DRAG_HOLD_MS)
        self.page.mouse.up()
        return {"dragged": source, "to": target, **self._snapshot(where, scope, snapshot, frame)}

    def cmd_tap(
        self,
        selector: str,
        timeout: int = SELECTOR_TIMEOUT_MS,
        frame: str = None,
        scope: str = None,
        snapshot: str = "full",
    ) -> dict:
        """Tap an element with a touch."""
        if not self.has_touch:
            raise ValueError("tap needs a session started with --touch")
        where = self._target(frame)
        where.tap(selector, timeout=timeout)
        return {"tapped": selector, **self._snapshot(where, scope, snapshot, frame)}

    def cmd_resize(self, width: int, height: int, scope: str = None, snapshot: str = "full") -> dict:
        """Resize the viewport without restarting the session."""
        self.page.set_viewport_size({"width": width, "height": height})
        self.viewport = (width, height)
        return {"viewport": self._viewport(), **self._snapshot(scope=scope, snapshot=snapshot)}

    def cmd_wait(
        self,
        selector: str,
        timeout: int = 30000,
        hidden: bool = False,
        frame: str = None,
        scope: str = None,
        snapshot: str = "full",
    ) -> dict:
        """Wait for any match to be visible (or, with --hidden, for none to be)."""
        state = "hidden" if hidden else "visible"
        target = self._target(frame)
        target.wait_for_selector(f"{selector} >> visible=true", state=state, timeout=timeout)
        return {state: selector, **self._snapshot(target, scope, snapshot, frame)}

    def cmd_screenshot(self, output: str = None, full_page: bool = False, level: str = "error,warning") -> dict:
        """Take a screenshot."""
        output = os.path.abspath(output or f"capture_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
        self.page.screenshot(path=output, full_page=full_page)
        return {
            "screenshot": output,
            "url": self.page.url,
            "title": self.page.title(),
            "viewport": self._viewport(),
            **self._drain_console(level, keep=False),
        }

    def cmd_console(self, keep: bool = False, level: str = "all") -> dict:
        """Drain accumulated console messages without capturing an image.

        Console access used to be reachable only through `screenshot`, which
        drains the buffer as a side effect. Checking for JS errors is not a
        visual question, so that coupling made every console check cost a PNG
        the agent then read into context — measured at 331 screenshots across
        one week of QA runs, 268 of them read back (80%).
        """
        # Sync Playwright dispatches page events only while an API call is in flight.
        try:
            self.page.evaluate("0")
        except PlaywrightError:
            pass
        return {"url": self.page.url, **self._drain_console(level, keep)}

    def cmd_frames(self) -> dict:
        """List every frame, including cross-origin and out-of-process iframes."""
        frames = self.page.frames
        return {
            "frames": [
                {
                    "index": i,
                    "name": f.name,
                    "url": f.url,
                    "parent": frames.index(f.parent_frame) if f.parent_frame else None,
                }
                for i, f in enumerate(frames)
            ]
        }

    def cmd_text(self, selector: str, frame: str = None) -> dict:
        """Get text content of an element."""
        text = self._target(frame).locator(selector).text_content()
        return {"text": text}

    def cmd_html(self, selector: str = None, frame: str = None) -> dict:
        """Get HTML of an element or the full page."""
        target = self._target(frame)
        if selector:
            html = target.locator(selector).inner_html()
        else:
            html = target.content()
        return {"html": html}

    def cmd_js(self, expression: str, frame: str = None, all_frames: bool = False) -> dict:
        """Evaluate JavaScript and return the result."""
        if not all_frames:
            return {"result": self._target(frame).evaluate(expression)}
        results = []
        for f in self.page.frames:
            entry = {"name": f.name, "url": f.url}
            try:
                entry["value"] = f.evaluate(expression)
            except Exception as e:
                entry["error"] = str(e)
            results.append(entry)
        return {"result": results}

    def _inject_axe(self) -> None:
        """Inject the cached axe-core with evaluate, which the page's CSP does not govern."""
        if not AXE_CACHE_PATH.exists() or time.time() - AXE_CACHE_PATH.stat().st_mtime > AXE_CACHE_MAX_AGE_SECONDS:
            AXE_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(dir=AXE_CACHE_PATH.parent, suffix=".part")
            try:
                with os.fdopen(fd, "wb") as out, urllib.request.urlopen(AXE_CDN_URL, timeout=30) as resp:
                    shutil.copyfileobj(resp, out)
                os.replace(tmp_name, AXE_CACHE_PATH)
            except (OSError, http.client.HTTPException):
                if not AXE_CACHE_PATH.exists():
                    raise
            finally:
                Path(tmp_name).unlink(missing_ok=True)

        axe_source = AXE_CACHE_PATH.read_text()
        self.page.evaluate(axe_source)

    def cmd_a11y(self, level: str = "AA", severity: str = "moderate", verbose: bool = False) -> dict:
        """Run axe-core accessibility audit on the current page."""
        self._inject_axe()
        raw = self.page.evaluate("axe.run()")

        if verbose:
            return {"url": self.page.url, "results": raw}

        # Severity threshold — include this level and above
        severity_idx = SEVERITY_ORDER.index(severity.lower())
        allowed_severities = set(SEVERITY_ORDER[: severity_idx + 1])

        # WCAG level patterns to include
        level_upper = level.upper()
        if level_upper == "A":
            wcag_suffixes = ("a",)
        elif level_upper == "AA":
            wcag_suffixes = ("a", "aa")
        else:  # AAA
            wcag_suffixes = ("a", "aa", "aaa")

        def _matches_wcag_level(tags: list[str]) -> bool:
            """Check if any tag matches the allowed WCAG level pattern.

            Tags like 'wcag2a', 'wcag2aa', 'wcag2aaa' encode the WCAG level.
            Tags like 'wcag111', 'wcag143' are criterion numbers (digits after wcag2)
            and should be ignored for level filtering.
            """
            for t in tags:
                if not t.startswith("wcag2"):
                    continue
                suffix = t[5:]
                # Skip criterion numbers like wcag2111, wcag2143
                if suffix and suffix[0].isdigit():
                    continue
                # suffix should be 'a', 'aa', or 'aaa'
                if suffix in wcag_suffixes:
                    return True
            return False

        filtered = []
        for violation in raw.get("violations", []):
            if violation.get("impact") not in allowed_severities:
                continue
            if not _matches_wcag_level(violation.get("tags", [])):
                continue
            filtered.append(
                {
                    "id": violation["id"],
                    "impact": violation["impact"],
                    "description": violation["description"],
                    "wcag": [t for t in violation.get("tags", []) if t.startswith("wcag2") and not t[5:].isdigit()],
                    "nodes_count": len(violation.get("nodes", [])),
                    "selectors": [n["target"][0] for n in violation.get("nodes", []) if n.get("target")],
                }
            )

        return {
            "url": self.page.url,
            "violations_count": len(filtered),
            "violations": filtered,
        }

    def cmd_auth(self, auth_url: str, username: str, password: str, scope: str = None, snapshot: str = "full") -> dict:
        """Authenticate using the standard login flow."""
        authenticate(self.page, auth_url, username, password)
        return {"authenticated": auth_url, **self._snapshot(scope=scope, snapshot=snapshot)}

    def cmd_start_recording(self, output: str = None, audio: bool = False, audio_only: bool = False) -> dict:
        """Start video recording: re-open the page in a new context that records video."""
        if self.recording:
            return {"error": "Already recording"}
        video_dir = Path(output).parent if output else Path.cwd()
        video_dir.mkdir(parents=True, exist_ok=True)
        if audio or audio_only:
            path = Path(output).with_suffix(".wav") if output else video_dir / f"recording-{time.time_ns()}.wav"
            self._mic, started = _start_mic(path)
            self._audio = {"audio": str(path), "audio_started": started}
        if not audio_only:
            size = {"width": self.viewport[0], "height": self.viewport[1]}
            try:
                self._switch_context(record_video_dir=str(video_dir), record_video_size=size)
            except Exception:
                if self._mic:
                    self._mic.kill()
                    self._mic, self._audio = None, {}
                raise
        self._recording_video = not audio_only
        self._recording_output = output
        self.recording = True
        return {"recording": True}

    def cmd_stop_recording(self) -> dict:
        """Stop video recording: re-open the page in a new context without video, and return the video path."""
        if not self.recording:
            return {"error": "Not recording"}
        if self._mic:
            _stop_mic(self._mic)
            self._mic = None
        result = dict(self._audio)
        if self._recording_video:
            started = self._video_started
            video = Path(self._switch_context().video.path())
            if self._recording_output:
                video = Path(shutil.move(video, self._recording_output))
            result = {"video": str(video), "video_started": started, **result}
        self.recording = False
        self._recording_output = None
        self._audio = {}
        return result

    def _switch_context(self, **video):
        """Playwright records video per context, so starting or stopping it takes a new context."""
        self._drain_recorded_actions()
        old = self.page
        url = old.url
        web = urllib.parse.urlsplit(url).scheme in ("http", "https")
        session_storage = old.evaluate("() => Object.entries(sessionStorage)") if web else []
        storage_state = self.context.storage_state()
        self.context.close()

        self.context = self.browser.new_context(
            viewport={"width": self.viewport[0], "height": self.viewport[1]},
            has_touch=self.has_touch,
            storage_state=storage_state,
            **_proxy_options(os.environ)[1],
            **video,
        )
        self._video_started = _epoch_ms()
        self.page = self.context.new_page()
        if session_storage:
            self._restore_session_storage(url, session_storage)
        self._setup_console_listener()
        if url != "about:blank":
            self.page.goto(url)
            self.page.wait_for_load_state("networkidle")
        if self.recording_actions:
            self._install_recorder()
        return old

    def _restore_session_storage(self, url: str, entries: list) -> None:
        parts = urllib.parse.urlsplit(url)
        blank = f"{parts.scheme}://{parts.netloc}/__drive-browser-session-storage__"
        self.page.route(blank, lambda route: route.fulfill(status=200, content_type="text/html", body=""))
        self.page.goto(blank)
        self.page.evaluate("entries => entries.forEach(([k, v]) => sessionStorage.setItem(k, v))", entries)
        self.page.unroute(blank)

    # --- Action recording (for headful sessions) ---

    def _drain_recorded_actions(self):
        """Collect actions from browser JS array into server-side accumulator.

        Called before navigation (which resets JS state) to preserve actions
        across page loads. No-op if not recording.
        """
        if not self.recording_actions:
            return
        self._last_drain = time.monotonic()
        try:
            drained = self.page.evaluate(DRAIN_RECORDED_JS)
        except Exception:
            return  # Page may be navigating, JS context unavailable
        self._accumulated_actions.extend(drained["actions"])
        self._accumulated_snapshots.extend(drained["snapshots"])

    def service_actions(self):
        if self.recording_actions and time.monotonic() - self._last_drain >= DRAIN_SECONDS:
            self._drain_recorded_actions()

    def _install_recorder(self):
        """Inject RECORDER_JS on current context/page."""
        recorder = _recorder_js(self._record_snapshots)
        self.context.add_init_script(recorder)
        # Reset the guard so the IIFE actually runs on the current page
        # (add_init_script may have already set it for future pages)
        self.page.evaluate("window.__captureUIRecorderInstalled = false")
        self.page.evaluate(recorder)

    def cmd_record(self, output: str = None, snapshots: bool = False) -> dict:
        """Start recording user actions via injected JavaScript."""
        if self.recording_actions:
            return {"error": "Already recording actions"}
        if snapshots and not output:
            return {"error": "--snapshots needs --output: they are saved beside it"}
        self.recording_actions = True
        self._record_output = output
        self._record_snapshots = snapshots
        self._accumulated_actions = []
        self._accumulated_snapshots = []
        # Clear any stale sessionStorage from previous recordings
        try:
            self.page.evaluate(
                "['__captureUIActions', '__captureUISnapshots'].forEach(k => sessionStorage.removeItem(k))"
            )
        except Exception:
            pass
        self._install_recorder()
        return {"recording_actions": True}

    def cmd_stop_record(self) -> dict:
        """Stop recording actions and return them."""
        if not self.recording_actions:
            return {"error": "Not recording actions"}
        # Drain any remaining actions from the current page before stopping
        self._drain_recorded_actions()
        self.recording_actions = False
        actions = list(self._accumulated_actions)
        self._accumulated_actions = []
        result = {"actions": actions, "count": len(actions)}
        save_path = self._record_output
        if save_path:
            Path(save_path).write_text(json.dumps(actions, indent=2))
        if self._record_snapshots:
            snapshots = Path(save_path).with_suffix(".snapshots.json")
            snapshots.write_text(json.dumps(self._accumulated_snapshots))
            result.update(snapshots=str(snapshots), snapshot_count=len(self._accumulated_snapshots))
        self._accumulated_snapshots = []
        self._record_snapshots = False
        self._record_output = None
        return result


CONSOLE_SHIM_JS = """
if (window.__driveBrowserConsole) return;
var buffer = window.__driveBrowserConsole = [];
['log', 'info', 'warn', 'error', 'debug'].forEach(function (type) {
  var original = console[type];
  console[type] = function () {
    var parts = [];
    for (var i = 0; i < arguments.length; i++) {
      var arg = arguments[i];
      try {
        parts.push(typeof arg === 'string' ? arg : arg instanceof Error ? (arg.stack || String(arg)) : JSON.stringify(arg));
      } catch (e) {
        parts.push(String(arg));
      }
    }
    buffer.push({type: type === 'warn' ? 'warning' : type, text: parts.join(' ')});
    return original.apply(console, arguments);
  };
});
window.addEventListener('error', function (e) {
  buffer.push({type: 'error', text: e.message, location: {url: e.filename, lineNumber: e.lineno, columnNumber: e.colno}});
});
window.addEventListener('unhandledrejection', function (e) {
  buffer.push({type: 'error', text: 'Unhandled rejection: ' + e.reason});
});
"""

CONSOLE_DRAIN_JS = "return window.__driveBrowserConsole ? window.__driveBrowserConsole.splice(0) : [];"

FOCUS_ES5_JS = """
var e = document.activeElement;
if (!e || e === document.body) return 'none';
var d = e.tagName.toLowerCase() + (e.id ? '#' + e.id : '');
var name = e.getAttribute('aria-label') || (e.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 60);
return name ? d + ' "' + name + '"' : d;
"""

EMPTY_FIELD_ES5_JS = """
var el = arguments[0], native = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value');
if (!native) return;
native.set.call(el, '');
el.dispatchEvent(new Event('input', {bubbles: true}));
"""

VIEWPORT_ES5_JS = "return {width: window.innerWidth, height: window.innerHeight, dpr: window.devicePixelRatio};"
SWIPE_POINTS_ES5_JS = """
var el = arguments[0], w = window.innerWidth, h = window.innerHeight, x = w / 2, y = h / 2;
function clamp(v, max) { return Math.round(Math.max(1, Math.min(max - 2, v))); }
if (el) {
  var r = el.getBoundingClientRect();
  x = (Math.max(r.left, 0) + Math.min(r.right, w)) / 2;
  y = (Math.max(r.top, 0) + Math.min(r.bottom, h)) / 2;
}
return [[clamp(x, w), clamp(y, h)], [clamp(x + arguments[1], w), clamp(y + arguments[2], h)]];
"""


DRIVER_LOG_LEVELS = {"SEVERE": "error", "WARNING": "warning", "INFO": "info", "DEBUG": "debug"}
BROWSERSTACK_SESSION_GONE = "Session not started or terminated"


def _session_expired(error: Exception) -> bool:
    from selenium.common.exceptions import InvalidSessionIdException
    from selenium.common.exceptions import WebDriverException

    return isinstance(error, InvalidSessionIdException) or (
        isinstance(error, WebDriverException) and BROWSERSTACK_SESSION_GONE in (error.msg or "")
    )


class BrowserStackServer(ConsoleBuffer, http.server.HTTPServer):
    def __init__(self, port: int, connect):
        self.connect = connect
        self.console_messages: list[dict] = []
        self.last_url = None
        super().__init__(("127.0.0.1", port), SessionHandler, bind_and_activate=False)
        self._attach()

    def _attach(self):
        self.driver, self.browser_info = self.connect()
        self.driver.command_executor.add_command("getBrowserLog", "POST", "/session/$sessionId/log")
        # Firefox and Safari on BrowserStack have no driver log, and iOS devices return one that stays empty;
        # the JS shim misses messages logged before it installs.
        self.driver_log = self.browser_info.get("os") != "ios" and self._driver_log() is not None

    def _reconnect(self) -> dict:
        self._attach()
        if self.last_url:
            self.driver.get(self.last_url)
            self._install_console_shim()
        return {"url": self.last_url, "session_url": self.browser_info["session_url"]}

    def dispatch(self, command: str, args: dict) -> dict:
        handler = getattr(self, f"cmd_{command}", None)
        if not handler:
            if hasattr(SessionServer, f"cmd_{command}"):
                return {"error": f"{command.replace('_', '-')} is not supported on the BrowserStack backend"}
            return {"error": f"Unknown command: {command}"}
        try:
            return handler(**args)
        except Exception as e:
            if not _session_expired(e):
                return {"error": str(e)}
        try:
            restarted = self._reconnect()
            return {**handler(**args), "restarted": restarted}
        except Exception as e:
            return {"error": str(e)}

    @staticmethod
    def _unsupported(**options):
        for name, value in options.items():
            if value:
                raise ValueError(f"--{name.replace('_', '-')} is not supported on the BrowserStack backend")

    def _driver_log(self) -> list | None:
        try:
            return self.driver.execute("getBrowserLog", {"type": "browser"})["value"]
        except Exception:
            return None

    def _collect_console(self):
        if self.driver_log:
            for entry in self._driver_log() or []:
                self.console_messages.append(
                    {"type": DRIVER_LOG_LEVELS.get(entry["level"], "log"), "text": entry["message"]}
                )
        else:
            self.console_messages.extend(_script_json(self.driver, CONSOLE_DRAIN_JS) or [])

    def _install_console_shim(self):
        if not self.driver_log:
            self.driver.execute_script(CONSOLE_SHIM_JS)

    def _page(self) -> dict:
        self.last_url = self.driver.current_url
        return {"url": self.last_url, "title": self.driver.title}

    def _find(self, selector: str, timeout: int = SELECTOR_TIMEOUT_MS):
        if re.match(r"[a-z-]+=", selector):
            raise ValueError(f"BrowserStack takes CSS selectors only, not {selector!r}")
        deadline = time.monotonic() + timeout / 1000
        while True:
            found = self.driver.find_elements("css selector", selector)
            if found:
                return found[0]
            if time.monotonic() > deadline:
                raise ValueError(f"No element matches {selector!r} after {timeout} ms")
            time.sleep(0.25)

    def cmd_stop(self) -> dict:
        threading.Thread(target=self.shutdown, daemon=True).start()
        return {"stopped": True, "session_url": self.browser_info["session_url"]}

    def cmd_status(self) -> dict:
        return {
            **self._page(),
            "viewport": _script_json(self.driver, VIEWPORT_ES5_JS),
            "recording": False,
            "recording_actions": False,
            "browser": self.browser_info,
        }

    def cmd_open(
        self, url: str, timeout: int = None, no_wait_for_idle: bool = False, scope: str = None, snapshot: str = "full"
    ) -> dict:
        return self._navigate(lambda: self.driver.get(url), timeout, scope)

    def cmd_reload(
        self, timeout: int = None, no_wait_for_idle: bool = False, scope: str = None, snapshot: str = "full"
    ) -> dict:
        return self._navigate(self.driver.refresh, timeout, scope)

    def _navigate(self, go, timeout: int | None, scope: str | None) -> dict:
        self._unsupported(scope=scope)
        if timeout is not None:
            self.driver.set_page_load_timeout(timeout / 1000)
        self._collect_console()
        go()
        self._install_console_shim()
        page = self._page()
        return {"url": page["url"], "page": page}

    def cmd_click(
        self,
        selector: str,
        native: bool = False,
        timeout: int = SELECTOR_TIMEOUT_MS,
        frame: str = None,
        scope: str = None,
        snapshot: str = "full",
    ) -> dict:
        self._unsupported(frame=frame, scope=scope)
        self._collect_console()
        self._find(selector, timeout).click()
        self._install_console_shim()
        return {"clicked": selector, "page": self._page()}

    def cmd_fill(
        self,
        selector: str,
        value: str,
        timeout: int = SELECTOR_TIMEOUT_MS,
        frame: str = None,
        scope: str = None,
        snapshot: str = "full",
    ) -> dict:
        self._unsupported(frame=frame, scope=scope)
        element = self._find(selector, timeout)
        element.clear()
        # WebDriver's clear() fires change and blur but no input, so a Vue model keeps the old value.
        self.driver.execute_script(EMPTY_FIELD_ES5_JS, element)
        element.send_keys(value)
        return {"filled": selector, "page": self._page()}

    def cmd_press(self, keys: list[str], scope: str = None, snapshot: str = "full") -> dict:
        self._unsupported(scope=scope)
        self._collect_console()
        steps = []
        for key in keys:
            focused = self.driver.execute_script("return document.activeElement;")
            focused.send_keys(*selenium_keys(key, jsonwire="browserVersion" not in self.driver.capabilities))
            steps.append({"key": key, "focus": self.driver.execute_script(FOCUS_ES5_JS)})
        self._install_console_shim()
        return {"pressed": keys, "steps": steps, "page": self._page()}

    def cmd_screenshot(self, output: str = None, full_page: bool = False, level: str = "error,warning") -> dict:
        self._unsupported(full_page=full_page)
        output = os.path.abspath(output or f"capture_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
        if not self.driver.save_screenshot(output):
            raise RuntimeError(f"Could not write {output}")
        self._collect_console()
        return {
            "screenshot": output,
            **self._page(),
            "viewport": _script_json(self.driver, VIEWPORT_ES5_JS),
            **self._drain_console(level, keep=False),
        }

    def cmd_console(self, keep: bool = False, level: str = "all") -> dict:
        self._collect_console()
        return {"url": self.driver.current_url, **self._drain_console(level, keep)}

    def cmd_js(self, expression: str, frame: str = None, all_frames: bool = False) -> dict:
        self._unsupported(frame=frame, all_frames=all_frames)
        return {"result": _script_json(self.driver, "return eval(arguments[0]);", expression)}

    def cmd_swipe(self, selector: str = None, dx: int = 0, dy: int = 0) -> dict:
        from selenium.webdriver.common.actions import interaction
        from selenium.webdriver.common.actions.action_builder import ActionBuilder
        from selenium.webdriver.common.actions.pointer_input import PointerInput

        if "device" not in self.browser_info:
            raise ValueError(SWIPE_NEEDS_DEVICE)
        element = self._find(selector) if selector else None
        start, end = _script_json(self.driver, SWIPE_POINTS_ES5_JS, element, dx, dy)
        finger = ActionBuilder(self.driver, mouse=PointerInput(interaction.POINTER_TOUCH, "finger"))
        finger.pointer_action.move_to_location(*start)
        finger.pointer_action.pointer_down()
        finger.pointer_action.move_to_location(*end)
        finger.pointer_action.pointer_up()
        finger.perform()
        return {"swiped": {"from": start, "to": end}, "page": self._page()}


def _script_json(driver, script: str, *args):
    # BrowserStack's JSONWire sessions add sessionId and capabilities keys to any object a script returns.
    wrapped = f"return JSON.stringify((function () {{ {script} }}).apply(this, arguments));"
    result = driver.execute_script(wrapped, *args)
    return None if result is None else json.loads(result)


def _browserstack_local() -> Path:
    suffix = BROWSERSTACK_LOCAL_PLATFORMS.get((platform.system(), platform.machine()))
    if not suffix:
        raise RuntimeError(f"BrowserStack Local has no binary for {platform.system()} {platform.machine()}")
    binary = BROWSERSTACK_LOCAL_DIR / "BrowserStackLocal"
    if binary.exists():
        return binary
    BROWSERSTACK_LOCAL_DIR.mkdir(parents=True, exist_ok=True)
    url = f"https://www.browserstack.com/browserstack-local/BrowserStackLocal-{suffix}.zip"
    with (
        urllib.request.urlopen(url, timeout=120) as resp,
        tempfile.TemporaryDirectory(dir=BROWSERSTACK_LOCAL_DIR) as tmp,
    ):
        with zipfile.ZipFile(io.BytesIO(resp.read())) as archive:
            extracted = Path(archive.extract("BrowserStackLocal", tmp))
        extracted.chmod(0o755)
        os.replace(extracted, binary)
    return binary


def _start_tunnel(key: str, local_id: str, log_path: Path) -> subprocess.Popen:
    with open(log_path, "w") as log:
        proc = subprocess.Popen(
            [str(_browserstack_local()), "--key", key, "--local-identifier", local_id],
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    deadline = time.monotonic() + TUNNEL_TIMEOUT
    while time.monotonic() < deadline:
        output = log_path.read_text()
        if TUNNEL_READY in output:
            return proc
        if proc.poll() is not None:
            raise RuntimeError(f"BrowserStack Local exited:\n{output}")
        time.sleep(0.5)
    proc.terminate()
    raise RuntimeError(f"BrowserStack Local did not connect within {TUNNEL_TIMEOUT} seconds:\n{log_path.read_text()}")


def _set_window_size(driver, width: int, height: int):
    from selenium.common.exceptions import WebDriverException

    try:
        driver.set_window_size(width, height)
    except WebDriverException:
        driver.execute("legacySetWindowSize", {"windowHandle": "current", "width": width, "height": height})


def _fit_viewport(driver, width: int, height: int):
    driver.command_executor.add_command("legacySetWindowSize", "POST", "/session/$sessionId/window/$windowHandle/size")
    _set_window_size(driver, width, height)
    inner_width, inner_height = driver.execute_script("return [window.innerWidth, window.innerHeight];")
    _set_window_size(driver, 2 * width - inner_width, 2 * height - inner_height)


def _launched_version(driver, engine: str) -> str:
    if engine == "safari":
        match = re.search(r"Version/([\d.]+)", driver.execute_script("return navigator.userAgent;"))
        if match:
            return match.group(1)
    return driver.capabilities.get("browserVersion") or driver.capabilities.get("version", "")


def _device_version(driver, engine: str) -> str:
    match = re.search(DEVICE_VERSION_PATTERNS[engine], driver.execute_script("return navigator.userAgent;"))
    return match.group(1) if match else ""


def _connect_browserstack(
    credentials: tuple[str, str] | None,
    local_id: str,
    session_id: str,
    target: RemoteBrowser | RemoteDevice,
    width: int,
    height: int,
):
    from selenium import webdriver
    from selenium.webdriver.common.options import ArgOptions

    options = ArgOptions()
    for name, value in browserstack_capabilities(credentials, local_id, session_id, target).items():
        options.set_capability(name, value)
    driver = webdriver.Remote(command_executor=BROWSERSTACK_HUB, options=options)
    try:
        if isinstance(target, RemoteDevice):
            reported = _device_version(driver, target.browser)
        else:
            reported = _launched_version(driver, target.browser)
            if not _version_matches(target.browser_version, reported):
                sys.exit(
                    f"Error: requested {target.browser} {target.browser_version} but BrowserStack launched {reported}"
                )
            _fit_viewport(driver, width, height)
        details = _browserstack_api(f"sessions/{driver.session_id}.json", credentials)["automation_session"]
    except BaseException:
        _quit(driver)
        raise
    browser_info = {
        "engine": target.browser,
        "version": reported,
        "os": target.os,
        "os_version": target.os_version,
        "backend": "browserstack",
        "session_url": details["browser_url"],
    }
    if isinstance(target, RemoteDevice):
        browser_info["device"] = target.device
    return driver, browser_info


def _quit(driver):
    try:
        driver.quit()
    except Exception:
        pass


def _serve_browserstack(session_id: str, port: int, width: int, height: int, target: RemoteBrowser | RemoteDevice):
    credentials = browserstack_credentials()
    local_id = shared_tunnel()
    tunnel = None
    if not local_id:
        local_id = f"drive-browser-{session_id}-{os.getpid()}"
        tunnel = _start_tunnel(credentials[1], local_id, _session_dir(session_id) / "tunnel.log")
    server = None
    try:
        server = BrowserStackServer(
            port, lambda: _connect_browserstack(credentials, local_id, session_id, target, width, height)
        )
        server.server_bind()
        server.server_activate()
        server.serve_forever()
    finally:
        if server is not None:
            _quit(server.driver)
        if tunnel:
            tunnel.terminate()
            tunnel.wait(timeout=10)


def _proxy_options(env) -> tuple[dict, dict]:
    """Chromium reads no credentials from a proxy URL, and no CA from `SSL_CERT_FILE`, where a nono sandbox
    names the CA its proxy re-signs intercepted hosts with."""
    proxy = urllib.parse.urlsplit(env.get("HTTPS_PROXY") or env.get("https_proxy") or "")
    if not proxy.username:
        return {}, {}
    server = {
        "server": f"{proxy.scheme}://{proxy.netloc.rpartition('@')[2]}",
        "username": urllib.parse.unquote(proxy.username),
        "password": urllib.parse.unquote(proxy.password or ""),
    }
    if bypass := env.get("NO_PROXY") or env.get("no_proxy"):
        server["bypass"] = bypass
    return {"proxy": server}, {"ignore_https_errors": True} if env.get("SSL_CERT_FILE") else {}


def _ensure_browser(engine: str):
    install = subprocess.run([sys.executable, "-m", "playwright", "install", engine], capture_output=True, text=True)
    if install.returncode:
        raise RuntimeError(f"playwright install {engine} failed:\n{install.stderr}{install.stdout}")


def _serve(
    session_id: str,
    port: int,
    width: int,
    height: int,
    headful: bool = False,
    cdp_port: int = None,
    engine: str = "chromium",
    expect_version: str = None,
    touch: bool = False,
    show_scrollbars: bool = False,
):
    """Internal daemon entry point. Starts Playwright + HTTP server."""
    proxied, context_options = _proxy_options(os.environ)
    launch = {"headless": not headful, "args": [f"--remote-debugging-port={cdp_port}"] if cdp_port else [], **proxied}
    if show_scrollbars:
        launch["ignore_default_args"] = ["--hide-scrollbars"]
    pw = sync_playwright().start()
    try:
        browser = getattr(pw, engine).launch(**launch)
    except Exception:
        pw.stop()
        _ensure_browser(engine)
        pw = sync_playwright().start()
        browser = getattr(pw, engine).launch(**launch)
    if expect_version and version_key(engine, browser.version) != expect_version:
        browser.close()
        pw.stop()
        sys.exit(f"Error: requested {engine} {expect_version} but launched {browser.version}")
    context = browser.new_context(viewport={"width": width, "height": height}, has_touch=touch, **context_options)
    page = context.new_page()

    browser_info = {
        "engine": engine,
        "version": browser.version,
        "playwright": importlib.metadata.version("playwright"),
    }
    server = SessionServer(
        port, pw, browser, context, page, (width, height), browser_info=browser_info, has_touch=touch
    )
    try:
        server.serve_forever()
    finally:
        try:
            browser.close()
        except Exception:
            pass
        try:
            pw.stop()
        except Exception:
            pass


# --- Session client functions ---


def _format_viewport(viewport: dict | None, width: int, height: int) -> str:
    if not viewport:
        return "Viewport: unknown"
    line = f"Viewport: {viewport['width']}x{viewport['height']} @ DPR {viewport['dpr']}"
    if (viewport["width"], viewport["height"]) != (width, height):
        line += f" (requested {width}x{height})"
    return line


def _print_snapshot(result: dict, file=None):
    if "page" in result:
        print(f"page: {result['page']['title']!r} at {result['page']['url']}", file=file)
    if "focus" in result:
        print(f"focus: {result['focus']}", file=file)
    if "diff" in result:
        print(result["diff"], file=file)
    elif "snapshot" in result:
        print(result["snapshot"], file=file)


def session_start(
    session_id: str,
    port: int = None,
    width: int = 1280,
    height: int = 720,
    headful: bool = False,
    cdp_port: int = None,
    browser: str = None,
    version: str = None,
    remote: str = None,
    os_name: str = None,
    os_version: str = None,
    device: str = None,
    touch: bool = False,
    show_scrollbars: bool = False,
):
    """Start a new session daemon."""
    # Check for existing session
    state = _load_state(session_id)
    if state and _is_process_alive(state["pid"]):
        print(f"Error: Session '{session_id}' already running (PID {state['pid']}). Use 'stop' first.", file=sys.stderr)
        sys.exit(1)
    elif state:
        # Stale state, clean up
        _remove_state(session_id)

    engine = browser or "chromium"
    for flag, given in (("--cdp-port", cdp_port is not None), ("--show-scrollbars", show_scrollbars)):
        if given and (engine != "chromium" or device):
            print(f"Error: {flag} needs --browser chromium", file=sys.stderr)
            sys.exit(1)
    try:
        pinned, target = plan_session(engine, version, remote, os_name, os_version, device, browser)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    if target and touch:
        print("Error: --touch needs a local browser; a --device session is already touch", file=sys.stderr)
        sys.exit(1)
    if target:
        engine = target.browser
    if target:
        python, env, startup_timeout = [sys.executable], None, STARTUP_TIMEOUT
    elif pinned:
        uv = shutil.which("uv")
        if not uv:
            print("Error: --version needs uv on PATH: https://docs.astral.sh/uv/", file=sys.stderr)
            sys.exit(1)
        python = [
            uv,
            "run",
            "--no-project",
            "--python",
            pinned.python,
            "--exclude-newer",
            f"{pinned.date}T23:59:59Z",
            "--with",
            f"playwright=={pinned.release}",
            "python",
        ]
        env = {**os.environ, "PLAYWRIGHT_DOWNLOAD_HOST": PLAYWRIGHT_ARCHIVE_HOST}
        startup_timeout = PINNED_STARTUP_TIMEOUT
    else:
        python, env, startup_timeout = [sys.executable], None, STARTUP_TIMEOUT

    if port is None:
        port = _find_available_port(avoid=cdp_port)
    elif not _is_port_available(port):
        print(f"Error: Port {port} is already in use", file=sys.stderr)
        sys.exit(1)
    if cdp_port is not None and (cdp_port == port or not _is_port_available(cdp_port)):
        print(f"Error: CDP port {cdp_port} is already in use", file=sys.stderr)
        sys.exit(1)

    log_dir = _session_dir(session_id)
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "daemon.log"

    cmd = [
        *python,
        __file__,
        "_serve",
        "--session",
        session_id,
        "--port",
        str(port),
        "--width",
        str(width),
        "--height",
        str(height),
        "--browser",
        engine,
    ]
    if headful:
        cmd.append("--headful")
    if cdp_port is not None:
        cmd.extend(["--cdp-port", str(cdp_port)])
    if touch:
        cmd.append("--touch")
    if show_scrollbars:
        cmd.append("--show-scrollbars")
    if pinned:
        cmd.extend(["--expect-version", version_key(engine, version)])
    if target:
        cmd.extend(["--remote", "browserstack", "--os", target.os, "--os-version", target.os_version])
    if isinstance(target, RemoteDevice):
        cmd.extend(["--device", target.device])
    elif target:
        cmd.extend(["--expect-version", target.browser_version])

    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.DEVNULL,
        stderr=open(log_path, "w"),
        start_new_session=True,
        env=env,
    )

    _save_state(
        session_id,
        proc.pid,
        port,
        cdp_port,
        browser={"engine": engine, "backend": "browserstack"}
        if target
        else {"engine": engine, "playwright": pinned and pinned.release},
    )

    deadline = time.monotonic() + startup_timeout
    while time.monotonic() < deadline:
        try:
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}",
                data=json.dumps({"command": "status", "args": {}}).encode(),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            status = json.loads(urllib.request.urlopen(req, timeout=2).read())
            print(f'Started session "{session_id}" (PID {proc.pid}) on port {port}')
            viewport = status.get("viewport")
            if isinstance(target, RemoteDevice) and viewport:
                width, height = viewport["width"], viewport["height"]
            print(_format_viewport(viewport, width, height))
            info = status.get("browser") or {}
            if isinstance(target, RemoteDevice):
                print(
                    f"Browser: {info['engine']} {info['version']} on {info['device']}, "
                    f"{info['os']} {info['os_version']} (BrowserStack)"
                )
                print(f"BrowserStack session: {info['session_url']}")
            elif target:
                print(
                    f"Browser: {info['engine']} {info['version']} on {info['os']} {info['os_version']} (BrowserStack)"
                )
                print(f"BrowserStack session: {info['session_url']}")
            else:
                print(f"Browser: {info.get('engine')} {info.get('version')} (Playwright {info.get('playwright')})")
            if cdp_port is not None:
                print(f"CDP endpoint: http://127.0.0.1:{cdp_port}")
            return
        except (ConnectionRefusedError, urllib.error.URLError, OSError):
            if proc.poll() is not None:
                # Process exited
                log_content = log_path.read_text() if log_path.exists() else "(no log)"
                _remove_state(session_id)
                print(f"Error: Daemon exited immediately.\n{log_content}", file=sys.stderr)
                if pinned:
                    print(f"To run on BrowserStack instead: {BROWSERSTACK_ALTERNATIVE[engine]}", file=sys.stderr)
                sys.exit(1)
            time.sleep(0.3)

    # Timeout
    os.killpg(proc.pid, signal.SIGKILL)
    _remove_state(session_id)
    print(f"Error: Daemon failed to start within {startup_timeout} seconds", file=sys.stderr)
    sys.exit(1)


def session_stop(session_id: str):
    """Stop a running session daemon."""
    state = _load_state(session_id)
    if not state:
        print(f"Error: No active session '{session_id}'", file=sys.stderr)
        sys.exit(1)

    pid = state["pid"]
    if not _is_process_alive(pid):
        _remove_state(session_id)
        print(f'Session "{session_id}" was not running. State cleaned up.')
        return

    # Try graceful stop via HTTP (bypass _send_command to avoid sys.exit on error)
    try:
        payload = {"command": "stop", "args": {}}
        req = urllib.request.Request(
            f"http://127.0.0.1:{state['port']}",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        session_url = json.loads(urllib.request.urlopen(req, timeout=5).read()).get("session_url")
    except Exception:
        session_url = None

    deadline = time.monotonic() + STOP_TIMEOUT
    while time.monotonic() < deadline and _is_process_alive(pid):
        time.sleep(0.2)

    # Force kill if still alive
    if _is_process_alive(pid):
        try:
            os.killpg(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    _remove_state(session_id)
    print(f'Stopped session "{session_id}"')
    if session_url:
        print(f"BrowserStack session: {session_url}")


def session_status(session_id: str = None):
    """Show session status."""
    if session_id:
        state = _load_state(session_id)
        if not state:
            print(f"Error: No active session '{session_id}'", file=sys.stderr)
            sys.exit(1)
        alive = _is_process_alive(state["pid"])
        if alive:
            result = _send_command(session_id, "status")
            result.update(
                {
                    "session_id": session_id,
                    "pid": state["pid"],
                    "port": state["port"],
                    "cdp_port": state.get("cdp_port"),
                }
            )
            print(json.dumps(result, indent=2))
        else:
            _remove_state(session_id)
            print(f"Session '{session_id}' is not running. State cleaned up.", file=sys.stderr)
            sys.exit(1)
    else:
        sessions = _list_sessions()
        if not sessions:
            print("No active sessions")
        else:
            print(json.dumps(sessions, indent=2))


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    def _add_session_arg(p):
        p.add_argument(
            "--session",
            help="Session name, scoped to this worktree (default: DRIVE_BROWSER_SESSION, else the worktree's name)",
        )

    # Action recording subcommands
    record_parser = subparsers.add_parser("record", help="Start recording user actions in the session")
    _add_session_arg(record_parser)
    record_parser.add_argument(
        "--output", "-o", type=os.path.abspath, help="Output JSON file path for recorded actions"
    )
    record_parser.add_argument(
        "--snapshots",
        action="store_true",
        help="Also save a timed page snapshot at each action and change, to OUTPUT's .snapshots.json",
    )

    stop_rec_actions_parser = subparsers.add_parser("stop-record", help="Stop recording user actions")
    _add_session_arg(stop_rec_actions_parser)

    # Detect-servers subcommand
    detect_parser = subparsers.add_parser("detect-servers", help="Check common localhost ports for active dev servers")
    detect_parser.add_argument(
        "--ports", help="Comma-separated list of ports to check (default: 3000,4200,5000,5173,8000,8080,8888,9000)"
    )

    # Session lifecycle subcommands
    start_parser = subparsers.add_parser("start", help="Start a persistent browser session")
    _add_session_arg(start_parser)
    start_parser.add_argument("--port", type=int, help="Port for session daemon (auto-assigned if omitted)")
    start_parser.add_argument("--width", type=int, default=1280, help="Viewport width")
    start_parser.add_argument("--height", type=int, default=720, help="Viewport height")
    start_parser.add_argument(
        "--headful", action="store_true", help="Show browser window (for human observation/collaboration)"
    )
    start_parser.add_argument(
        "--cdp-port", type=int, help="Expose Chromium's DevTools endpoint on this port for connect_over_cdp"
    )
    start_parser.add_argument(
        "--browser",
        choices=BROWSER_CHOICES,
        help="chromium, firefox, webkit run locally; chrome, edge, safari run on BrowserStack; "
        "with --device: chrome, safari or samsung (default: chromium, or the device's own)",
    )
    start_parser.add_argument(
        "--version",
        help="Browser version (local: Chromium/Firefox major or WebKit major.minor, needs Linux x86_64 and uv); "
        "firefox falls back to BrowserStack when no local build exists",
    )
    start_parser.add_argument("--remote", choices=["browserstack"], help="Run firefox on BrowserStack")
    start_parser.add_argument("--os", dest="os_name", help="BrowserStack OS, e.g. Windows or 'OS X'")
    start_parser.add_argument("--os-version", help="BrowserStack OS version, e.g. 10 or 'High Sierra'")
    start_parser.add_argument("--device", help="BrowserStack real device, e.g. 'Google Pixel 7' or 'iPhone 15'")
    start_parser.add_argument("--touch", action="store_true", help="Emulate a touchscreen, for `tap`")
    start_parser.add_argument(
        "--show-scrollbars", action="store_true", help="Keep scrollbars, which headless Chromium hides"
    )

    stop_parser = subparsers.add_parser("stop", help="Stop a persistent browser session")
    _add_session_arg(stop_parser)

    status_parser = subparsers.add_parser("status", help="Show session status")
    status_parser.add_argument("--session", help="Session name in this worktree (omit to list every worktree's)")

    def _add_frame_arg(p):
        p.add_argument("--frame", help="Act in the frame with this name or URL substring (see `frames`)")

    def _add_snapshot_args(p):
        p.add_argument("--scope", help="Snapshot only the subtree of the first element matching this selector")
        p.add_argument(
            "--snapshot",
            default="full",
            choices=SNAPSHOT_MODES,
            help="full: whole tree; diff: lines changed since the last snapshot of this scope; "
            "focus: focused element only; none: nothing (default: full)",
        )

    def _add_timeout_arg(p, default=SELECTOR_TIMEOUT_MS):
        p.add_argument("--timeout", type=int, default=default, help=f"Timeout in ms (default: {default})")

    def _add_level_arg(p, default):
        p.add_argument(
            "--level",
            default=default,
            help=f"Comma-separated console types to return, e.g. error,warning, or 'all' (default: {default})",
        )

    open_parser = subparsers.add_parser("open", help="Navigate to a URL")
    _add_session_arg(open_parser)
    _add_snapshot_args(open_parser)
    open_parser.add_argument("--timeout", type=int, default=None, help="Navigation timeout in ms")
    open_parser.add_argument(
        "--no-wait-for-idle", action="store_true", help="Don't wait for network idle (use domcontentloaded)"
    )
    open_parser.add_argument("url", help="URL to navigate to")

    reload_parser = subparsers.add_parser("reload", help="Reload the current page")
    _add_session_arg(reload_parser)
    _add_snapshot_args(reload_parser)
    reload_parser.add_argument("--timeout", type=int, default=None, help="Navigation timeout in ms")
    reload_parser.add_argument(
        "--no-wait-for-idle", action="store_true", help="Don't wait for network idle (use domcontentloaded)"
    )

    click_parser = subparsers.add_parser("click", help="Click an element")
    _add_session_arg(click_parser)
    click_parser.add_argument(
        "--native", action="store_true", help="Use Playwright native click instead of synthetic events"
    )
    click_parser.add_argument("selector", help="CSS/text selector")
    _add_timeout_arg(click_parser)
    _add_frame_arg(click_parser)
    _add_snapshot_args(click_parser)

    fill_parser = subparsers.add_parser("fill", help="Fill a form field")
    _add_session_arg(fill_parser)
    fill_parser.add_argument("selector", help="CSS/text selector")
    fill_parser.add_argument("value", help="Value to fill")
    _add_timeout_arg(fill_parser)
    _add_frame_arg(fill_parser)
    _add_snapshot_args(fill_parser)

    hover_parser = subparsers.add_parser("hover", help="Hover over an element")
    _add_session_arg(hover_parser)
    hover_parser.add_argument("selector", help="CSS/text selector")
    _add_timeout_arg(hover_parser)
    _add_frame_arg(hover_parser)
    _add_snapshot_args(hover_parser)

    press_parser = subparsers.add_parser("press", help="Press keys in order, printing the focused element after each")
    _add_session_arg(press_parser)
    press_parser.add_argument("keys", nargs="+", help="Keys to press (e.g., Enter ArrowDown ArrowDown)")
    _add_snapshot_args(press_parser)

    scroll_parser = subparsers.add_parser("scroll", help="Scroll element into view or scroll within a container")
    _add_session_arg(scroll_parser)
    scroll_parser.add_argument("selector", nargs="?", default=None, help="CSS/text selector to scroll into view")
    scroll_parser.add_argument("--container", help="CSS selector for scrollable container")
    scroll_parser.add_argument("--top", type=int, default=None, help="Scroll container to this pixel offset")
    scroll_parser.add_argument("--by", type=int, default=None, help="Scroll container by this many pixels")
    scroll_parser.add_argument(
        "--wheel",
        type=int,
        metavar="DY",
        help="Turn the mouse wheel DY pixels over --container, else SELECTOR, else the viewport's centre",
    )
    _add_frame_arg(scroll_parser)
    _add_snapshot_args(scroll_parser)

    drag_parser = subparsers.add_parser("drag", help="Drag one element onto another with the mouse")
    _add_session_arg(drag_parser)
    drag_parser.add_argument("source", help="CSS/text selector to press on")
    drag_parser.add_argument("target", help="CSS/text selector to release on")
    _add_frame_arg(drag_parser)
    _add_snapshot_args(drag_parser)

    tap_parser = subparsers.add_parser("tap", help="Tap an element (needs start --touch)")
    _add_session_arg(tap_parser)
    tap_parser.add_argument("selector", help="CSS/text selector")
    _add_timeout_arg(tap_parser)
    _add_frame_arg(tap_parser)
    _add_snapshot_args(tap_parser)

    swipe_parser = subparsers.add_parser("swipe", help="Drag a finger on a BrowserStack device")
    _add_session_arg(swipe_parser)
    swipe_parser.add_argument("selector", nargs="?", default=None, help="CSS selector to start on (default: viewport)")
    swipe_parser.add_argument("--dx", type=int, default=0, help="Finger's horizontal travel in CSS pixels")
    swipe_parser.add_argument("--dy", type=int, default=0, help="Finger's vertical travel; negative scrolls down")

    resize_parser = subparsers.add_parser("resize", help="Resize viewport without restarting session")
    _add_session_arg(resize_parser)
    resize_parser.add_argument("--width", type=int, required=True, help="New viewport width")
    resize_parser.add_argument("--height", type=int, required=True, help="New viewport height")
    _add_snapshot_args(resize_parser)

    wait_parser = subparsers.add_parser("wait", help="Wait for an element to appear or disappear")
    _add_session_arg(wait_parser)
    wait_parser.add_argument("selector", help="CSS/text selector")
    wait_parser.add_argument("--hidden", action="store_true", help="Wait for element to disappear instead")
    _add_timeout_arg(wait_parser, 30000)
    _add_frame_arg(wait_parser)
    _add_snapshot_args(wait_parser)

    # Inspection & capture subcommands
    screenshot_parser = subparsers.add_parser("screenshot", help="Take a screenshot")
    _add_session_arg(screenshot_parser)
    screenshot_parser.add_argument("--output", "-o", type=os.path.abspath, help="Output file path")
    screenshot_parser.add_argument("--full-page", action="store_true", help="Capture full page")
    _add_level_arg(screenshot_parser, "error,warning")

    console_parser = subparsers.add_parser("console", help="Drain console messages without a screenshot")
    _add_session_arg(console_parser)
    console_parser.add_argument(
        "--keep", action="store_true", help="Leave messages in the buffer instead of draining them"
    )
    _add_level_arg(console_parser, "all")

    frames_parser = subparsers.add_parser("frames", help="List frames (name, URL, parent index)")
    _add_session_arg(frames_parser)

    text_parser = subparsers.add_parser("text", help="Get text content of an element")
    _add_session_arg(text_parser)
    text_parser.add_argument("selector", help="CSS/text selector")
    _add_frame_arg(text_parser)

    html_parser = subparsers.add_parser("html", help="Get HTML content")
    _add_session_arg(html_parser)
    html_parser.add_argument("selector", nargs="?", help="CSS/text selector (omit for full page)")
    _add_frame_arg(html_parser)

    js_parser = subparsers.add_parser("js", help="Evaluate JavaScript")
    _add_session_arg(js_parser)
    js_parser.add_argument("expression", help="JavaScript expression")
    js_scope = js_parser.add_mutually_exclusive_group()
    _add_frame_arg(js_scope)
    js_scope.add_argument(
        "--all-frames", action="store_true", help="Evaluate in every frame; prints [{name, url, value|error}]"
    )

    auth_parser = subparsers.add_parser("auth", help="Authenticate in the session")
    _add_session_arg(auth_parser)
    auth_parser.add_argument("--auth-url", required=True, help="Login page URL")
    auth_parser.add_argument("--username", required=True, help="Login username")
    auth_parser.add_argument("--password", required=True, help="Login password")
    _add_snapshot_args(auth_parser)

    # Accessibility auditing
    a11y_parser = subparsers.add_parser("a11y", help="Run axe-core accessibility audit")
    _add_session_arg(a11y_parser)
    a11y_parser.add_argument(
        "--level", default="AA", choices=["A", "AA", "AAA"], help="WCAG conformance level (default: AA)"
    )
    a11y_parser.add_argument(
        "--severity",
        default="moderate",
        choices=["critical", "serious", "moderate", "minor"],
        help="Minimum severity threshold (default: moderate)",
    )
    a11y_parser.add_argument("--verbose", action="store_true", help="Return full axe-core response (unfiltered)")

    # Video recording subcommands
    start_rec_parser = subparsers.add_parser("start-recording", help="Start video recording")
    _add_session_arg(start_rec_parser)
    start_rec_parser.add_argument("--output", "-o", type=os.path.abspath, help="Output video path")
    start_rec_audio = start_rec_parser.add_mutually_exclusive_group()
    start_rec_audio.add_argument(
        "--audio", action="store_true", help="Also record the microphone, to the output path with .wav"
    )
    start_rec_audio.add_argument(
        "--audio-only", action="store_true", help="Record only the microphone, leaving the page as it is"
    )

    stop_rec_parser = subparsers.add_parser("stop-recording", help="Stop video recording")
    _add_session_arg(stop_rec_parser)
    stop_rec_parser.add_argument("--raw", action="store_true", help="Keep still stretches, so times stay real")

    # Internal daemon subcommand (hidden from help)
    serve_parser = subparsers.add_parser("_serve", help=argparse.SUPPRESS)
    serve_parser.add_argument("--session", required=True)
    serve_parser.add_argument("--port", type=int, required=True)
    serve_parser.add_argument("--width", type=int, default=1280)
    serve_parser.add_argument("--height", type=int, default=720)
    serve_parser.add_argument("--headful", action="store_true")
    serve_parser.add_argument("--cdp-port", type=int)
    serve_parser.add_argument("--browser", choices=BROWSER_CHOICES, default="chromium")
    serve_parser.add_argument("--expect-version")
    serve_parser.add_argument("--remote", choices=["browserstack"])
    serve_parser.add_argument("--os", dest="os_name")
    serve_parser.add_argument("--os-version")
    serve_parser.add_argument("--device")
    serve_parser.add_argument("--touch", action="store_true")
    serve_parser.add_argument("--show-scrollbars", action="store_true")

    # Batch command
    batch_parser = subparsers.add_parser("batch", help="Execute commands from stdin sequentially")
    _add_session_arg(batch_parser)

    args = parser.parse_args()
    if args.command == "start" and args.version and not (args.browser or args.device):
        start_parser.error("--version needs --browser")

    try:
        if args.command == "detect-servers":
            ports = [int(p) for p in args.ports.split(",")] if args.ports else None
            servers = detect_servers(ports=ports)
            print(json.dumps(servers))
            return

        elif args.command == "record":
            sid = _get_session_id(args)
            result = _send_command(sid, "record", output=args.output, snapshots=args.snapshots)
            print("Recording actions... interact with the browser, then run 'stop-record'")

        elif args.command == "stop-record":
            sid = _get_session_id(args)
            result = _send_command(sid, "stop_record")
            print(json.dumps(result))

        elif args.command == "start":
            sid = _get_session_id(args)
            session_start(
                sid,
                port=args.port,
                width=args.width,
                height=args.height,
                headful=args.headful,
                cdp_port=args.cdp_port,
                browser=args.browser,
                version=args.version,
                remote=args.remote,
                os_name=args.os_name,
                os_version=args.os_version,
                device=args.device,
                touch=args.touch,
                show_scrollbars=args.show_scrollbars,
            )

        elif args.command == "stop":
            sid = _get_session_id(args)
            session_stop(sid)

        elif args.command == "status":
            session_status(getattr(args, "session", None) or os.environ.get("DRIVE_BROWSER_SESSION"))

        elif args.command == "_serve" and args.remote:
            if args.device:
                target = RemoteDevice(args.browser, args.device, args.os_name, args.os_version)
            else:
                target = RemoteBrowser(args.browser, args.expect_version, args.os_name, args.os_version)
            _serve_browserstack(args.session, args.port, args.width, args.height, target)

        elif args.command == "_serve":
            _serve(
                args.session,
                args.port,
                args.width,
                args.height,
                headful=args.headful,
                cdp_port=args.cdp_port,
                engine=args.browser,
                expect_version=args.expect_version,
                touch=args.touch,
                show_scrollbars=args.show_scrollbars,
            )

        elif args.command == "batch":
            sid = _get_session_id(args)
            frame_flag = {"--frame": ("frame", str)}
            snapshot_flags = {"--scope": ("scope", str), "--snapshot": ("snapshot", str)}
            level_flag = {"--level": ("level", str)}
            timeout_flag = {"--timeout": ("timeout", int)}
            load_flags = {**timeout_flag, "--no-wait-for-idle": ("no_wait_for_idle", None)}
            _batch_specs = {
                "open": {"positional": ["url"], "flags": {**load_flags, **snapshot_flags}},
                "reload": {"positional": [], "flags": {**load_flags, **snapshot_flags}},
                "click": {
                    "positional": ["selector"],
                    "flags": {"--native": ("native", None), **timeout_flag, **frame_flag, **snapshot_flags},
                },
                "fill": {
                    "positional": ["selector", "value"],
                    "flags": {**timeout_flag, **frame_flag, **snapshot_flags},
                },
                "hover": {"positional": ["selector"], "flags": {**timeout_flag, **frame_flag, **snapshot_flags}},
                "press": {"positional": ["keys"], "variadic": True, "flags": snapshot_flags},
                "scroll": {
                    "positional": ["selector"],
                    "flags": {
                        "--container": ("container", str),
                        "--top": ("top", int),
                        "--by": ("by", int),
                        "--wheel": ("wheel", int),
                        **frame_flag,
                        **snapshot_flags,
                    },
                },
                "drag": {"positional": ["source", "target"], "flags": {**frame_flag, **snapshot_flags}},
                "tap": {"positional": ["selector"], "flags": {**timeout_flag, **frame_flag, **snapshot_flags}},
                "swipe": {"positional": ["selector"], "flags": {"--dx": ("dx", int), "--dy": ("dy", int)}},
                "resize": {
                    "positional": [],
                    "flags": {"--width": ("width", int), "--height": ("height", int), **snapshot_flags},
                },
                "screenshot": {
                    "positional": [],
                    "flags": {
                        "--output": ("output", os.path.abspath),
                        "--full-page": ("full_page", None),
                        **level_flag,
                    },
                },
                "console": {"positional": [], "flags": {"--keep": ("keep", None), **level_flag}},
                "frames": {"positional": [], "flags": {}},
                "text": {"positional": ["selector"], "flags": frame_flag},
                "html": {"positional": ["selector"], "flags": frame_flag},
                "js": {"positional": ["expression"], "flags": {"--all-frames": ("all_frames", None), **frame_flag}},
            }
            for line in sys.stdin:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = shlex.split(line)
                cmd_name = parts[0]
                cmd_args = parts[1:]

                if cmd_name == "wait":
                    ms = int(cmd_args[0]) if cmd_args else 1000
                    time.sleep(ms / 1000.0)
                    print(json.dumps({"waited": ms}))
                    continue

                spec = _batch_specs.get(cmd_name)
                if spec is None:
                    print(json.dumps({"error": f"Unknown batch command: {cmd_name}"}))
                    continue

                kwargs = {}
                positional_idx = 0
                i = 0
                while i < len(cmd_args):
                    arg = cmd_args[i]
                    if arg.startswith("--"):
                        flag_spec = spec["flags"].get(arg)
                        if flag_spec:
                            name, typ = flag_spec
                            if typ is None:
                                kwargs[name] = True
                            else:
                                i += 1
                                kwargs[name] = typ(cmd_args[i])
                    elif spec.get("variadic") and positional_idx >= len(spec["positional"]) - 1:
                        kwargs.setdefault(spec["positional"][-1], []).append(arg)
                    elif positional_idx < len(spec["positional"]):
                        kwargs[spec["positional"][positional_idx]] = arg
                        positional_idx += 1
                    i += 1

                result = _send_command(sid, cmd_name, **kwargs)
                print(json.dumps(result))

        # Session commands (thin wrappers around _send_command)
        elif args.command == "open":
            sid = _get_session_id(args)
            result = _send_command(
                sid,
                "open",
                url=args.url,
                timeout=args.timeout,
                no_wait_for_idle=args.no_wait_for_idle,
                scope=args.scope,
                snapshot=args.snapshot,
            )
            print(result["url"])
            _print_snapshot(result)

        elif args.command == "reload":
            sid = _get_session_id(args)
            result = _send_command(
                sid,
                "reload",
                timeout=args.timeout,
                no_wait_for_idle=args.no_wait_for_idle,
                scope=args.scope,
                snapshot=args.snapshot,
            )
            print(result["url"])
            _print_snapshot(result)

        elif args.command == "click":
            sid = _get_session_id(args)
            result = _send_command(
                sid,
                "click",
                selector=args.selector,
                native=args.native,
                timeout=args.timeout,
                frame=args.frame,
                scope=args.scope,
                snapshot=args.snapshot,
            )
            print(result["clicked"])
            _print_snapshot(result)

        elif args.command == "fill":
            sid = _get_session_id(args)
            result = _send_command(
                sid,
                "fill",
                selector=args.selector,
                value=args.value,
                timeout=args.timeout,
                frame=args.frame,
                scope=args.scope,
                snapshot=args.snapshot,
            )
            print(result["filled"])
            _print_snapshot(result)

        elif args.command == "hover":
            sid = _get_session_id(args)
            result = _send_command(
                sid,
                "hover",
                selector=args.selector,
                timeout=args.timeout,
                frame=args.frame,
                scope=args.scope,
                snapshot=args.snapshot,
            )
            print(result["hovered"])
            _print_snapshot(result)

        elif args.command == "press":
            sid = _get_session_id(args)
            result = _send_command(sid, "press", keys=args.keys, scope=args.scope, snapshot=args.snapshot)
            for step in result["steps"]:
                print(f"{step['key']} -> {step['focus']}")
            _print_snapshot(result)

        elif args.command == "scroll":
            sid = _get_session_id(args)
            result = _send_command(
                sid,
                "scroll",
                container=args.container,
                top=args.top,
                by=args.by,
                wheel=args.wheel,
                selector=args.selector,
                frame=args.frame,
                scope=args.scope,
                snapshot=args.snapshot,
            )
            print(json.dumps({k: v for k, v in result.items() if k not in ("snapshot", "diff", "focus")}))
            _print_snapshot(result)

        elif args.command == "drag":
            sid = _get_session_id(args)
            result = _send_command(
                sid,
                "drag",
                source=args.source,
                target=args.target,
                frame=args.frame,
                scope=args.scope,
                snapshot=args.snapshot,
            )
            print(f"{result['dragged']} -> {result['to']}")
            _print_snapshot(result)

        elif args.command == "tap":
            sid = _get_session_id(args)
            result = _send_command(
                sid,
                "tap",
                selector=args.selector,
                timeout=args.timeout,
                frame=args.frame,
                scope=args.scope,
                snapshot=args.snapshot,
            )
            print(result["tapped"])
            _print_snapshot(result)

        elif args.command == "swipe":
            sid = _get_session_id(args)
            result = _send_command(sid, "swipe", selector=args.selector, dx=args.dx, dy=args.dy)
            print(json.dumps(result["swiped"]))
            _print_snapshot(result)

        elif args.command == "resize":
            sid = _get_session_id(args)
            result = _send_command(
                sid, "resize", width=args.width, height=args.height, scope=args.scope, snapshot=args.snapshot
            )
            print(_format_viewport(result.get("viewport"), args.width, args.height))
            _print_snapshot(result)

        elif args.command == "wait":
            sid = _get_session_id(args)
            result = _send_command(
                sid,
                "wait",
                selector=args.selector,
                timeout=args.timeout,
                hidden=args.hidden,
                frame=args.frame,
                scope=args.scope,
                snapshot=args.snapshot,
            )
            state = "hidden" if args.hidden else "visible"
            print(result[state])
            _print_snapshot(result)

        elif args.command == "screenshot":
            sid = _get_session_id(args)
            result = _send_command(sid, "screenshot", output=args.output, full_page=args.full_page, level=args.level)
            print(json.dumps(result, indent=2))

        elif args.command == "console":
            sid = _get_session_id(args)
            result = _send_command(sid, "console", keep=args.keep, level=args.level)
            print(json.dumps(result, indent=2))

        elif args.command == "frames":
            sid = _get_session_id(args)
            result = _send_command(sid, "frames")
            print(json.dumps(result["frames"], indent=2))

        elif args.command == "text":
            sid = _get_session_id(args)
            result = _send_command(sid, "text", selector=args.selector, frame=args.frame)
            print(result["text"])

        elif args.command == "html":
            sid = _get_session_id(args)
            result = _send_command(sid, "html", selector=args.selector, frame=args.frame)
            print(result["html"])

        elif args.command == "js":
            sid = _get_session_id(args)
            result = _send_command(sid, "js", expression=args.expression, frame=args.frame, all_frames=args.all_frames)
            print(json.dumps(result["result"]))

        elif args.command == "auth":
            sid = _get_session_id(args)
            result = _send_command(
                sid,
                "auth",
                auth_url=args.auth_url,
                username=args.username,
                password=args.password,
                scope=args.scope,
                snapshot=args.snapshot,
            )
            print(f"Authenticated at {result['authenticated']}")
            _print_snapshot(result)

        elif args.command == "a11y":
            sid = _get_session_id(args)
            result = _send_command(sid, "a11y", level=args.level, severity=args.severity, verbose=args.verbose)
            print(json.dumps(result, indent=2))

        elif args.command == "start-recording":
            sid = _get_session_id(args)
            result = _send_command(
                sid, "start_recording", output=args.output, audio=args.audio, audio_only=args.audio_only
            )
            print("Recording started")

        elif args.command == "stop-recording":
            sid = _get_session_id(args)
            result = _send_command(sid, "stop_recording")
            if "video" in result and not args.raw:
                result.update(cap_stills(Path(result["video"])))
            print(json.dumps(result))

    except PlaywrightTimeout as e:
        print(f"Error: Timeout - {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
