import base64
import http.client
import http.server
import importlib.machinery
import importlib.util
import io
import json
import os
import select
import socket
import ssl
import subprocess
import threading
import time
import urllib.error
import urllib.parse
from pathlib import Path
from unittest.mock import MagicMock
from unittest.mock import patch

import pytest
from playwright.sync_api import sync_playwright

# Import the script as a module (same pattern as test_extract_pr_media.py)
_script = Path(__file__).resolve().parent.parent / "drive-browser.py"
_loader = importlib.machinery.SourceFileLoader("drive_browser", str(_script))
_spec = importlib.util.spec_from_loader("drive_browser", _loader)
mod = importlib.util.module_from_spec(_spec)
_loader.exec_module(mod)

NO_TARGET = {
    "browser": None,
    "version": None,
    "remote": None,
    "os_name": None,
    "os_version": None,
    "device": None,
    "touch": False,
    "show_scrollbars": False,
}

execute_actions = mod.execute_actions
main = mod.main
SessionServer = mod.SessionServer
SessionHandler = mod.SessionHandler


class _Site(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        html, headers = self.server.pages.get(urllib.parse.urlsplit(self.path).path, ("", {}))
        body = html.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass


@pytest.fixture
def site():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Site)
    server.pages = {}
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


def _page(site, path: str, html: str, headers: dict | None = None) -> str:
    site.pages[path] = (html, headers or {})
    return f"http://127.0.0.1:{site.server_port}{path}"


@pytest.fixture(scope="module")
def chromium():
    pw = sync_playwright().start()
    try:
        browser = pw.chromium.launch()
    except Exception:
        mod._ensure_browser("chromium")
        browser = pw.chromium.launch()
    yield pw, browser
    browser.close()
    pw.stop()


@pytest.fixture
def live(chromium):
    pw, browser = chromium
    context = browser.new_context(viewport={"width": 1280, "height": 720})
    server = SessionServer(0, pw, browser, context, context.new_page(), (1280, 720))
    yield server
    server.server_close()
    server.context.close()


class TestGotoAction:
    """execute_actions should handle {"goto": url} by navigating to the URL."""

    def test_goto_calls_page_goto(self):
        page = MagicMock()
        execute_actions(page, [{"goto": "http://localhost:8000/page2"}])
        page.goto.assert_called_once_with("http://localhost:8000/page2")

    def test_goto_waits_for_networkidle(self):
        page = MagicMock()
        execute_actions(page, [{"goto": "http://localhost:8000/page2"}])
        page.wait_for_load_state.assert_called_once_with("networkidle")

    def test_goto_among_other_actions(self):
        page = MagicMock()
        actions = [
            {"click": "#btn"},
            {"goto": "http://localhost:8000/other"},
            {"click": "#btn2"},
        ]
        execute_actions(page, actions)
        # click actions use locator().evaluate() for synthetic dispatch
        assert page.locator.call_count == 2
        page.goto.assert_called_once_with("http://localhost:8000/other")

    def test_multiple_gotos(self):
        page = MagicMock()
        actions = [
            {"goto": "http://localhost:8000/a"},
            {"goto": "http://localhost:8000/b"},
        ]
        execute_actions(page, actions)
        assert page.goto.call_count == 2
        page.goto.assert_any_call("http://localhost:8000/a")
        page.goto.assert_any_call("http://localhost:8000/b")


class TestDetectServers:
    """detect-servers command should check common localhost ports."""

    def test_detects_active_server(self):
        """Should report a port that responds."""

        def fake_urlopen(url, timeout=None):
            if ":3000" in url:
                return MagicMock()
            raise ConnectionRefusedError("refused")

        stdout_lines = []

        with (
            patch.object(mod.urllib.request, "urlopen", side_effect=fake_urlopen),
            patch.object(mod.sys, "argv", ["drive-browser.py", "detect-servers"]),
            patch("builtins.print", side_effect=lambda *a, **kw: stdout_lines.append(str(a[0]) if a else "")),
        ):
            main()

        output = "\n".join(stdout_lines)
        assert "3000" in output

    def test_no_active_servers(self):
        """Should output empty JSON array when no servers are running."""
        stdout_lines = []

        with (
            patch.object(mod.urllib.request, "urlopen", side_effect=ConnectionRefusedError("refused")),
            patch.object(mod.sys, "argv", ["drive-browser.py", "detect-servers"]),
            patch("builtins.print", side_effect=lambda *a, **kw: stdout_lines.append(str(a[0]) if a else "")),
        ):
            main()

        output = "\n".join(stdout_lines)
        result = json.loads(output)
        assert result == []

    def test_http_error_still_detected(self):
        """A server returning 403/500 should still be reported as active."""

        def fake_urlopen(url, timeout=None):
            if ":5000" in url:
                raise urllib.error.HTTPError(url, 403, "Forbidden", {}, None)
            raise ConnectionRefusedError("refused")

        stdout_lines = []

        with (
            patch.object(mod.urllib.request, "urlopen", side_effect=fake_urlopen),
            patch.object(mod.sys, "argv", ["drive-browser.py", "detect-servers"]),
            patch("builtins.print", side_effect=lambda *a, **kw: stdout_lines.append(str(a[0]) if a else "")),
        ):
            main()

        output = "\n".join(stdout_lines)
        result = json.loads(output)
        assert any(s["port"] == 5000 for s in result)

    def test_json_output(self):
        """detect-servers should output parseable JSON with port and url."""

        def fake_urlopen(url, timeout=None):
            if ":8000" in url:
                return MagicMock()
            raise ConnectionRefusedError("refused")

        stdout_lines = []

        with (
            patch.object(mod.urllib.request, "urlopen", side_effect=fake_urlopen),
            patch.object(mod.sys, "argv", ["drive-browser.py", "detect-servers"]),
            patch("builtins.print", side_effect=lambda *a, **kw: stdout_lines.append(str(a[0]) if a else "")),
        ):
            main()

        output = "\n".join(stdout_lines)
        result = json.loads(output)
        assert isinstance(result, list)
        assert any(s["port"] == 8000 for s in result)


class TestRecordCommand:
    """record/stop-record session commands should be registered as subcommands."""

    def test_record_subcommand_exists(self):
        """Parser should accept 'record' as a subcommand without error."""
        with (
            patch.object(mod.sys, "argv", ["drive-browser.py", "record", "--help"]),
            pytest.raises(SystemExit) as exc_info,
        ):
            main()
        assert exc_info.value.code == 0

    def test_stop_record_subcommand_exists(self):
        """Parser should accept 'stop-record' as a subcommand without error."""
        with (
            patch.object(mod.sys, "argv", ["drive-browser.py", "stop-record", "--help"]),
            pytest.raises(SystemExit) as exc_info,
        ):
            main()
        assert exc_info.value.code == 0

    def test_record_routes_to_send_command(self):
        with (
            patch.object(mod, "_send_command", return_value={"recording_actions": True}) as mock_send,
            patch.object(
                mod.sys,
                "argv",
                [
                    "drive-browser.py",
                    "record",
                    "--session",
                    "s1",
                    "--output",
                    "actions.json",
                ],
            ),
        ):
            main()
        mock_send.assert_called_once_with("s1", "record", output=os.path.abspath("actions.json"), snapshots=False)

    def test_record_routes_snapshots(self):
        with (
            patch.object(mod, "_send_command", return_value={"recording_actions": True}) as mock_send,
            patch.object(
                mod.sys, "argv", ["drive-browser.py", "record", "--session", "s1", "-o", "a.json", "--snapshots"]
            ),
        ):
            main()
        mock_send.assert_called_once_with("s1", "record", output=os.path.abspath("a.json"), snapshots=True)

    def test_stop_record_routes_to_send_command(self):
        with (
            patch.object(mod, "_send_command", return_value={"actions": [], "count": 0}) as mock_send,
            patch.object(mod.sys, "argv", ["drive-browser.py", "stop-record", "--session", "s1"]),
        ):
            main()
        mock_send.assert_called_once_with("s1", "stop_record")


class TestUnknownActionWarning:
    """Unknown action types in execute_actions should produce a warning."""

    def test_unknown_action_warns_to_stderr(self, capsys):
        """An action like {"drag": ...} should print a warning to stderr."""
        page = MagicMock()
        execute_actions(page, [{"drag": "#element"}])
        captured = capsys.readouterr()
        assert "unknown" in captured.err.lower() or "drag" in captured.err

    def test_unknown_action_does_not_crash(self):
        """Unknown actions should be warned about but not cause an exception."""
        page = MagicMock()
        # Should not raise
        execute_actions(page, [{"click": "#btn"}, {"typo_action": "value"}, {"wait": 100}])
        # click uses synthetic dispatch via locator().evaluate()
        page.locator.assert_called_once_with("#btn")
        page.wait_for_timeout.assert_called_once_with(100)


class TestExecuteActionsSyntheticClick:
    """execute_actions should use synthetic click dispatch like cmd_click."""

    def test_click_action_uses_locator_evaluate(self):
        page = MagicMock()
        execute_actions(page, [{"click": "#btn"}])
        page.click.assert_not_called()
        page.locator.assert_called_once_with("#btn")
        page.locator.return_value.evaluate.assert_called_once()
        js_code = page.locator.return_value.evaluate.call_args[0][0]
        assert "pointerdown" in js_code


class TestRecorderJS:
    """RECORDER_JS constant should exist and contain the injected JavaScript."""

    def test_recorder_js_exists(self):
        assert hasattr(mod, "RECORDER_JS")
        assert isinstance(mod.RECORDER_JS, str)
        assert len(mod.RECORDER_JS) > 100  # Non-trivial JS

    def test_recorder_js_has_click_handler(self):
        assert "click" in mod.RECORDER_JS

    def test_recorder_js_has_selector_generation(self):
        js = mod.RECORDER_JS
        # Should reference data-testid as highest priority selector
        assert "data-testid" in js

    def test_recorder_js_has_recording_indicator(self):
        """Should create a visible recording indicator overlay."""
        js = mod.RECORDER_JS
        assert "recording" in js.lower() or "Recording" in js

    def test_recorder_js_has_blur_handler_for_inputs(self):
        """Should listen for blur events on inputs for debounced fill actions."""
        js = mod.RECORDER_JS
        assert "blur" in js

    def test_recorder_js_has_spa_navigation_detection(self):
        """Should detect SPA route changes via MutationObserver or location tracking."""
        js = mod.RECORDER_JS
        assert "MutationObserver" in js or "location" in js

    def test_aria_selector_does_not_use_textcontent_fallback(self):
        """ARIA role selector should only use aria-label, not textContent.

        textContent on containers returns all descendant text concatenated,
        producing selectors like role=nav[name="Home About Contact"] that
        Playwright can't match.
        """
        js = mod.RECORDER_JS
        # Find the ARIA role selector section
        # It should check aria-label but NOT fall back to el.textContent for the name
        # The pattern "el.getAttribute('aria-label') || el.textContent" is the bug
        assert "el.getAttribute('aria-label') || el.textContent" not in js

    def test_click_handler_walks_to_interactive_ancestor(self):
        """Click handler should find the nearest interactive element, not use e.target directly.

        Clicking a <span> inside a <button> should record the button's selector,
        not the span's. The handler should walk up from e.target to find the
        nearest <a>, <button>, <input>, <select>, <textarea>, or role element.
        """
        js = mod.RECORDER_JS
        # The click handler should NOT just use e.target directly — it should
        # walk up the DOM tree to find an interactive ancestor
        # Look for a function/pattern that walks up from the target
        assert "parentElement" in js or "parentNode" in js or "closest" in js
        # But it should specifically be in the click handler context, not just
        # in the CSS path fallback. Check that the click handler does NOT simply
        # pass e.target to getSelector without first finding an interactive ancestor.
        # We look for a helper function or inline walk-up in the click handler.
        import re

        click_handler_match = re.search(r"addEventListener\('click',\s*function\(e\)\s*\{(.*?)\}", js, re.DOTALL)
        assert click_handler_match, "Could not find click handler in RECORDER_JS"
        click_body = click_handler_match.group(1)
        # The click handler should NOT just do getSelector(e.target) directly
        # It should walk up to an interactive ancestor first
        assert "e.target" not in click_body or "findInteractive" in click_body or "closest" in click_body


class TestClickHandlerSkipsInputs:
    """Click handler should skip INPUT/TEXTAREA/SELECT elements.

    These elements' interactions are captured by the blur handler as fill actions.
    Recording both click and fill produces redundant actions and can cause flaky
    replay on <select> elements (click opens dropdown, fill can't dismiss it).
    """

    def test_click_handler_skips_input_elements(self):
        """Click handler should return early for INPUT, TEXTAREA, SELECT tags."""
        import re

        js = mod.RECORDER_JS
        click_handler_match = re.search(r"addEventListener\('click',\s*function\(e\)\s*\{(.*?)\}", js, re.DOTALL)
        assert click_handler_match, "Could not find click handler in RECORDER_JS"
        click_body = click_handler_match.group(1)
        # The click handler should check for input-like elements and skip them
        assert "INPUT" in click_body or "input" in click_body.lower()
        assert "TEXTAREA" in click_body or "textarea" in click_body.lower()
        assert "SELECT" in click_body or "select" in click_body.lower()

    def test_click_handler_has_early_return_for_inputs(self):
        """Click handler should have a return statement that skips input elements."""
        import re

        js = mod.RECORDER_JS
        click_handler_match = re.search(r"addEventListener\('click',\s*function\(e\)\s*\{(.*?)\}", js, re.DOTALL)
        assert click_handler_match, "Could not find click handler in RECORDER_JS"
        click_body = click_handler_match.group(1)
        # Should have a guard that returns before recording the click
        # Pattern: check tag includes input-like elements, then return
        assert "return" in click_body


class TestDetectServersCustomPorts:
    """detect-servers CLI should accept a --ports flag to override default ports."""

    def test_custom_ports_flag_accepted(self):
        """Parser should accept --ports without error."""
        stdout_lines = []

        def fake_urlopen(url, timeout=None):
            if ":9999" in url:
                return MagicMock()
            raise ConnectionRefusedError("refused")

        with (
            patch.object(mod.urllib.request, "urlopen", side_effect=fake_urlopen),
            patch.object(mod.sys, "argv", ["drive-browser.py", "detect-servers", "--ports", "9999,4444"]),
            patch("builtins.print", side_effect=lambda *a, **kw: stdout_lines.append(str(a[0]) if a else "")),
        ):
            main()

        output = "\n".join(stdout_lines)
        result = json.loads(output)
        assert any(s["port"] == 9999 for s in result)

    def test_custom_ports_only_checks_specified_ports(self):
        """When --ports is provided, only those ports should be checked, not defaults."""
        urlopen_calls = []

        def fake_urlopen(url, timeout=None):
            urlopen_calls.append(url)
            raise ConnectionRefusedError("refused")

        with (
            patch.object(mod.urllib.request, "urlopen", side_effect=fake_urlopen),
            patch.object(mod.sys, "argv", ["drive-browser.py", "detect-servers", "--ports", "1234,5678"]),
            patch("builtins.print", side_effect=lambda *a, **kw: None),
        ):
            main()

        # Should only check ports 1234 and 5678, not the defaults
        assert len(urlopen_calls) == 2
        assert any(":1234" in url for url in urlopen_calls)
        assert any(":5678" in url for url in urlopen_calls)


class TestRecorderJSScrollRecording:
    """RECORDER_JS should capture scroll events for replay."""

    def test_recorder_js_has_scroll_handler(self):
        """RECORDER_JS should listen for scroll events."""
        js = mod.RECORDER_JS
        assert "scroll" in js.lower()

    def test_recorder_js_emits_scroll_action(self):
        """Scroll handler should emit a {scroll: selector} action."""
        import re

        js = mod.RECORDER_JS
        # Should have a scroll event listener
        assert re.search(r"addEventListener\(['\"]scroll['\"]", js) or "scroll" in js
        # Should produce a scroll action that's compatible with execute_actions
        assert '"scroll"' in js or "'scroll'" in js or "{scroll:" in js


@pytest.fixture
def linux_x86_64(monkeypatch):
    monkeypatch.setattr(mod.platform, "system", lambda: "Linux")
    monkeypatch.setattr(mod.platform, "machine", lambda: "x86_64")


@pytest.mark.usefixtures("linux_x86_64")
class TestResolveRelease:
    def test_major_version_resolves_to_its_release(self):
        assert mod.resolve_release("chromium", "102") == ("1.22.0", "3.10", "2022-05-13")

    def test_newest_release_wins_when_several_ship_the_version(self):
        assert mod.resolve_release("chromium", "101").release == "1.21.0"

    def test_webkit_matches_major_minor(self):
        assert mod.resolve_release("webkit", "15.4").release == "1.23.1"

    def test_patch_release_with_its_own_browser(self):
        assert mod.resolve_release("chromium", "158").release == "1.65.1"

    def test_full_version_reduces_to_major(self):
        assert mod.resolve_release("chromium", "102.0.5005.40").release == "1.22.0"

    def test_below_floor_names_oldest(self):
        with pytest.raises(ValueError, match=r"not available locally.*oldest is 91"):
            mod.resolve_release("firefox", "52")

    def test_unshipped_version_names_neighbours(self):
        with pytest.raises(ValueError, match=r"nearest are 94 and 96"):
            mod.resolve_release("chromium", "95")

    def test_webkit_major_alone_is_not_a_version(self):
        with pytest.raises(ValueError, match="not available locally"):
            mod.resolve_release("webkit", "15")

    def test_unknown_engine(self):
        with pytest.raises(ValueError, match="Unknown browser"):
            mod.resolve_release("safari", "11")


class _StatusResponse:
    def __init__(self, browser):
        self._body = json.dumps({"viewport": {"width": 1280, "height": 720, "dpr": 1}, "browser": browser}).encode()

    def read(self):
        return self._body


@pytest.fixture
def spawn(tmp_path, monkeypatch):
    monkeypatch.setattr(mod, "SESSIONS_DIR", tmp_path / "sessions")
    monkeypatch.setattr(mod, "_worktree", lambda: tmp_path)
    monkeypatch.delenv("BROWSERSTACK_ACCESS_KEY", raising=False)
    monkeypatch.setattr(mod.shutil, "which", lambda name: "/usr/bin/uv" if name == "uv" else None)
    popen = MagicMock()
    popen.return_value.pid = 4321
    popen.return_value.poll.return_value = None
    monkeypatch.setattr(mod.subprocess, "Popen", popen)
    browser = {"engine": "firefox", "version": "91.0", "playwright": "1.14.1"}
    monkeypatch.setattr(mod.urllib.request, "urlopen", lambda *a, **k: _StatusResponse(browser))
    return popen


@pytest.mark.usefixtures("linux_x86_64")
class TestStartBrowserSelection:
    def test_versioned_start_runs_daemon_under_pinned_playwright(self, spawn):
        mod.session_start("s", port=19876, browser="firefox", version="91")
        cmd = spawn.call_args.args[0]
        env = spawn.call_args.kwargs["env"]
        assert cmd[:2] == ["/usr/bin/uv", "run"]
        assert cmd[cmd.index("--python") + 1] == "3.10"
        assert cmd[cmd.index("--exclude-newer") + 1] == "2021-08-24T23:59:59Z"
        assert cmd[cmd.index("--with") + 1] == "playwright==1.14.1"
        assert cmd[cmd.index("--browser") + 1] == "firefox"
        assert cmd[cmd.index("--expect-version") + 1] == "91"
        assert env["PLAYWRIGHT_DOWNLOAD_HOST"] == "https://cdn.playwright.dev/dbazure/download/playwright"

    def test_unversioned_engine_uses_own_playwright(self, spawn):
        mod.session_start("s", port=19876, browser="firefox")
        cmd = spawn.call_args.args[0]
        assert cmd[0] == mod.sys.executable
        assert cmd[cmd.index("--browser") + 1] == "firefox"
        assert "--expect-version" not in cmd

    def test_cdp_port_needs_chromium(self, spawn):
        with pytest.raises(SystemExit):
            mod.session_start("s", port=19876, cdp_port=19877, browser="firefox")
        spawn.assert_not_called()

    def test_control_port_avoids_cdp_port(self, spawn):
        cdp_port = mod._find_available_port()
        mod.session_start("s", cdp_port=cdp_port)
        cmd = spawn.call_args.args[0]
        assert cmd[cmd.index("--cdp-port") + 1] == str(cdp_port)
        assert cmd[cmd.index("--port") + 1] != str(cdp_port)

    def test_touch_and_scrollbars_reach_the_daemon(self, spawn):
        mod.session_start("s", port=19876, touch=True, show_scrollbars=True)
        cmd = spawn.call_args.args[0]
        assert "--touch" in cmd
        assert "--show-scrollbars" in cmd

    def test_show_scrollbars_needs_chromium(self, spawn, capsys):
        with pytest.raises(SystemExit):
            mod.session_start("s", port=19876, browser="firefox", show_scrollbars=True)
        assert "--show-scrollbars needs --browser chromium" in capsys.readouterr().err
        spawn.assert_not_called()

    def test_versioned_start_needs_uv(self, spawn, monkeypatch):
        monkeypatch.setattr(mod.shutil, "which", lambda name: None)
        with pytest.raises(SystemExit):
            mod.session_start("s", port=19876, browser="firefox", version="91")
        spawn.assert_not_called()

    def test_unavailable_version_exits_before_spawning(self, spawn, capsys):
        with pytest.raises(SystemExit):
            mod.session_start("s", port=19876, browser="chromium", version="90")
        spawn.assert_not_called()
        assert "oldest is 94" in capsys.readouterr().err

    def test_start_prints_browser(self, spawn, capsys):
        mod.session_start("s", port=19876, browser="firefox", version="91")
        assert "Browser: firefox 91.0 (Playwright 1.14.1)" in capsys.readouterr().out

    def test_state_records_browser(self, spawn):
        mod.session_start("s", port=19876, browser="firefox", version="91")
        assert mod._load_state("s")["browser"] == {"engine": "firefox", "playwright": "1.14.1"}

    def test_daemon_exit_prints_its_log(self, spawn, monkeypatch, capsys):
        def refuse(*a, **k):
            (mod._session_dir("s") / "daemon.log").write_text("Host system is missing dependencies")
            raise ConnectionRefusedError

        monkeypatch.setattr(mod.urllib.request, "urlopen", refuse)
        spawn.return_value.poll.return_value = 1
        with pytest.raises(SystemExit):
            mod.session_start("s", port=19876, browser="webkit")
        assert "Host system is missing dependencies" in capsys.readouterr().err

    def test_startup_timeout_kills_process_group(self, spawn, monkeypatch):
        monkeypatch.setattr(mod, "STARTUP_TIMEOUT", 0)
        killpg = MagicMock()
        monkeypatch.setattr(mod.os, "killpg", killpg)
        with pytest.raises(SystemExit):
            mod.session_start("s", port=19876)
        killpg.assert_called_once_with(4321, mod.signal.SIGKILL)


def test_stop_kills_process_group(tmp_path, monkeypatch):
    monkeypatch.setattr(mod, "SESSIONS_DIR", tmp_path / "sessions")
    mod._save_state("s", 4321, 19876)
    monkeypatch.setattr(mod, "_is_process_alive", lambda pid: True)
    monkeypatch.setattr(mod.time, "monotonic", MagicMock(side_effect=[0, mod.STOP_TIMEOUT + 1]))
    killpg = MagicMock()
    monkeypatch.setattr(mod.os, "killpg", killpg)
    mod.session_stop("s")
    killpg.assert_called_once_with(4321, mod.signal.SIGKILL)


class TestServeBrowser:
    def _playwright(self, version="91.0"):
        pw = MagicMock()
        for engine in mod.BROWSER_ENGINES:
            getattr(pw, engine).launch.return_value.version = f"{engine}-{version}"
        pw.firefox.launch.return_value.version = version
        return pw

    def _serve(self, monkeypatch, pw, **kwargs):
        monkeypatch.setattr(mod, "sync_playwright", lambda: MagicMock(start=lambda: pw))
        server = MagicMock()
        monkeypatch.setattr(mod, "SessionServer", server)
        mod._serve("s", 0, 1280, 720, engine="firefox", **kwargs)
        return server

    def test_launches_requested_engine(self, monkeypatch):
        pw = self._playwright()
        server = self._serve(monkeypatch, pw, expect_version="91")
        pw.chromium.launch.assert_not_called()
        assert server.call_args.kwargs["browser_info"]["engine"] == "firefox"
        assert server.call_args.kwargs["browser_info"]["version"] == "91.0"

    def test_touch_and_scrollbars(self, monkeypatch):
        pw = self._playwright()
        server = self._serve(monkeypatch, pw, touch=True, show_scrollbars=True)
        browser = pw.firefox.launch.return_value
        assert pw.firefox.launch.call_args.kwargs["ignore_default_args"] == ["--hide-scrollbars"]
        assert browser.new_context.call_args.kwargs["has_touch"] is True
        assert server.call_args.kwargs["has_touch"] is True

    def test_scrollbars_hidden_by_default(self, monkeypatch):
        pw = self._playwright()
        self._serve(monkeypatch, pw)
        assert "ignore_default_args" not in pw.firefox.launch.call_args.kwargs

    def test_version_mismatch_exits(self, monkeypatch):
        pw = self._playwright(version="92.0")
        with pytest.raises(SystemExit) as exc:
            self._serve(monkeypatch, pw, expect_version="91")
        assert "91" in str(exc.value.code) and "92.0" in str(exc.value.code)


_RE_SIGNED = "<title>re-signed</title>"


@pytest.fixture(scope="module")
def re_signed_site(tmp_path_factory):
    tls = tmp_path_factory.mktemp("tls")
    subprocess.run(
        ["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1", "-subj", "/CN=docs.test"]
        + ["-keyout", str(tls / "key.pem"), "-out", str(tls / "cert.pem")],
        check=True,
        capture_output=True,
    )
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Site)
    server.pages = {"/": (_RE_SIGNED, {})}
    context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    context.load_cert_chain(tls / "cert.pem", tls / "key.pem")
    server.socket = context.wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


class _AuthenticatingProxy(http.server.BaseHTTPRequestHandler):
    def do_CONNECT(self):
        if self.headers.get("Proxy-Authorization") != self.server.expected:
            self.send_response(407)
            self.send_header("Proxy-Authenticate", 'Basic realm="sandbox"')
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        upstream = socket.create_connection(("127.0.0.1", self.server.site_port))
        self.send_response(200)
        self.end_headers()
        sockets = [self.connection, upstream]
        while True:
            readable, _, _ = select.select(sockets, [], [], 5)
            if not readable:
                break
            for source in readable:
                data = source.recv(65536)
                if not data:
                    upstream.close()
                    return
                (upstream if source is self.connection else self.connection).sendall(data)
        upstream.close()

    def log_message(self, format, *args):
        pass


@pytest.fixture
def sandbox_proxy(re_signed_site):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _AuthenticatingProxy)
    server.expected = "Basic " + base64.b64encode(b"nono:t@ken").decode()
    server.site_port = re_signed_site.server_port
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


class TestSandboxProxy:
    def _env(self, proxy):
        return {"HTTPS_PROXY": f"http://nono:t%40ken@127.0.0.1:{proxy.server_port}", "SSL_CERT_FILE": "/ca.pem"}

    def test_a_page_loads_through_a_proxy_that_authenticates_and_re_signs_tls(self, chromium, sandbox_proxy):
        pw, _ = chromium
        launch, context = mod._proxy_options(self._env(sandbox_proxy))
        browser = pw.chromium.launch(**launch)
        try:
            page = browser.new_context(**context).new_page()
            page.goto("https://docs.test/", timeout=10000)
            assert _RE_SIGNED in page.content()
        finally:
            browser.close()

    def test_a_proxy_url_without_credentials_changes_nothing(self):
        assert mod._proxy_options({"HTTPS_PROXY": "http://127.0.0.1:3128", "SSL_CERT_FILE": "/ca.pem"}) == ({}, {})


class TestEnsureBrowser:
    def test_installs_requested_engine(self, monkeypatch):
        run = MagicMock(return_value=mod.subprocess.CompletedProcess([], 0, "", ""))
        monkeypatch.setattr(mod.subprocess, "run", run)
        mod._ensure_browser("firefox")
        assert run.call_args.args[0][-2:] == ["install", "firefox"]

    def test_failed_install_surfaces_stderr(self, monkeypatch):
        run = MagicMock(return_value=mod.subprocess.CompletedProcess([], 1, "", "download failed: 404"))
        monkeypatch.setattr(mod.subprocess, "run", run)
        with pytest.raises(RuntimeError, match="download failed: 404"):
            mod._ensure_browser("firefox")


def test_status_reports_browser():
    info = {"engine": "firefox", "version": "91.0", "playwright": "1.14.1"}
    page = MagicMock(url="about:blank")
    server = SessionServer(0, MagicMock(), MagicMock(), MagicMock(), page, (1280, 720), browser_info=info)
    try:
        assert server.dispatch("status", {})["browser"] == info
    finally:
        server.server_close()


def test_version_without_browser_is_an_error():
    with (
        patch.object(mod, "session_start") as mock_start,
        patch.object(mod.sys, "argv", ["drive-browser.py", "start", "--session", "x", "--version", "91"]),
        pytest.raises(SystemExit) as exc,
    ):
        main()
    assert exc.value.code == 2
    mock_start.assert_not_called()


def test_start_routes_browser_and_version():
    argv = ["drive-browser.py", "start", "--session", "x", "--browser", "firefox", "--version", "91"]
    with patch.object(mod, "session_start") as mock_start, patch.object(mod.sys, "argv", argv):
        main()
    assert mock_start.call_args.kwargs["browser"] == "firefox"
    assert mock_start.call_args.kwargs["version"] == "91"


def test_resolve_release_needs_linux_x86_64(monkeypatch):
    monkeypatch.setattr(mod.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(mod.platform, "machine", lambda: "arm64")
    with pytest.raises(ValueError, match="Linux x86_64"):
        mod.resolve_release("chromium", "102")


# --- Session infrastructure tests ---


class TestSessionState:
    """State helpers: save, load, remove, list."""

    def test_save_and_load(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mod, "SESSIONS_DIR", tmp_path / "sessions")
        mod._save_state("test1", 1234, 9222)
        state = mod._load_state("test1")
        assert state["session_id"] == "test1"
        assert state["pid"] == 1234
        assert state["port"] == 9222
        assert "started_at" in state

    def test_load_nonexistent_returns_none(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mod, "SESSIONS_DIR", tmp_path / "sessions")
        assert mod._load_state("nope") is None

    def test_remove_state(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mod, "SESSIONS_DIR", tmp_path / "sessions")
        mod._save_state("test1", 1234, 9222)
        mod._remove_state("test1")
        assert mod._load_state("test1") is None

    def test_list_sessions(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mod, "SESSIONS_DIR", tmp_path / "sessions")
        mod._save_state("a", 1, 9222)
        mod._save_state("b", 2, 9223)
        sessions = mod._list_sessions()
        assert len(sessions) == 2
        ids = {s["session_id"] for s in sessions}
        assert ids == {"a", "b"}
        # Both have "alive" key
        assert all("alive" in s for s in sessions)

    def test_list_sessions_empty(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mod, "SESSIONS_DIR", tmp_path / "sessions")
        assert mod._list_sessions() == []


class TestPortHelpers:
    """Port availability and auto-assignment."""

    def test_is_port_available_on_unused_port(self):
        """An ephemeral port should be available."""
        import socket as sock

        # Find a port the OS considers free
        with sock.socket(sock.AF_INET, sock.SOCK_STREAM) as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        # After closing, it should be available
        assert mod._is_port_available(port) is True

    def test_is_port_available_on_used_port(self):
        """A port in use should not be available."""
        import socket as sock

        with sock.socket(sock.AF_INET, sock.SOCK_STREAM) as s:
            s.bind(("127.0.0.1", 0))
            s.listen(1)
            port = s.getsockname()[1]
            assert mod._is_port_available(port) is False

    def test_find_available_port(self):
        """Should return a usable port."""
        port = mod._find_available_port(start=19000)
        assert 19000 <= port < 19100
        assert mod._is_port_available(port)


class TestGetSessionId:
    """_get_session_id from args or env."""

    def test_from_args(self):
        args = MagicMock()
        args.session = "myapp"
        assert mod._get_session_id(args) == "myapp"

    def test_from_env(self, monkeypatch):
        monkeypatch.setenv("DRIVE_BROWSER_SESSION", "envapp")
        args = MagicMock()
        args.session = None
        assert mod._get_session_id(args) == "envapp"

    def test_defaults_to_worktree_name(self, monkeypatch):
        monkeypatch.delenv("DRIVE_BROWSER_SESSION", raising=False)
        monkeypatch.setattr(mod, "_worktree", lambda: Path("/src/kolibri-pr"))
        args = MagicMock()
        args.session = None
        assert mod._get_session_id(args) == "kolibri-pr"


class _Reply:
    def __init__(self, body):
        self._body = json.dumps(body).encode()

    def read(self):
        return self._body


class TestWorktreeSessions:
    @pytest.fixture
    def worktrees(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mod, "SESSIONS_DIR", tmp_path / "sessions")
        monkeypatch.delenv("DRIVE_BROWSER_SESSION", raising=False)
        trees = []
        for name in ("a", "b"):
            (tmp_path / name / "sub").mkdir(parents=True)
            subprocess.run(["git", "init", "-q", str(tmp_path / name)], check=True)
            trees.append(tmp_path / name)
        return trees

    @pytest.fixture
    def daemons(self, monkeypatch):
        real_popen = subprocess.Popen
        daemon = MagicMock(pid=4321)
        daemon.poll.return_value = None
        monkeypatch.setattr(
            mod.subprocess, "Popen", lambda cmd, *a, **k: real_popen(cmd, *a, **k) if cmd[0] == "git" else daemon
        )
        monkeypatch.setattr(mod, "_is_process_alive", lambda pid: True)
        sent = []

        def urlopen(req, timeout):
            sent.append(req.full_url)
            browser = {"engine": "chromium", "version": "1", "playwright": "1"}
            return _Reply({"viewport": {"width": 1280, "height": 720, "dpr": 1}, "browser": browser, "clicked": "#x"})

        monkeypatch.setattr(mod.urllib.request, "urlopen", urlopen)
        return sent

    def _run(self, *argv):
        with patch.object(mod.sys, "argv", ["drive-browser.py", *argv]):
            main()

    def test_worktree_is_git_toplevel(self, worktrees, monkeypatch):
        monkeypatch.chdir(worktrees[0] / "sub")
        assert mod._worktree() == worktrees[0].resolve()

    def test_worktree_outside_git_is_cwd(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        assert mod._worktree() == tmp_path.resolve()

    def test_same_name_in_two_worktrees_is_two_sessions(self, worktrees, daemons, monkeypatch, capsys):
        for tree, port in zip(worktrees, ("19801", "19802")):
            monkeypatch.chdir(tree / "sub")
            self._run("start", "--session", "test", "--port", port)
        for tree, port in zip(worktrees, ("19801", "19802")):
            monkeypatch.chdir(tree)
            daemons.clear()
            self._run("click", "--session", "test", "#x")
            assert daemons == [f"http://127.0.0.1:{port}"]
        capsys.readouterr()
        self._run("status")
        listed = json.loads(capsys.readouterr().out)
        assert sorted((s["session_id"], s["worktree"]) for s in listed) == [
            ("test", str(worktrees[0].resolve())),
            ("test", str(worktrees[1].resolve())),
        ]

    def test_env_session_name_is_scoped_too(self, worktrees, daemons, monkeypatch):
        monkeypatch.setenv("DRIVE_BROWSER_SESSION", "shared")
        monkeypatch.chdir(worktrees[0])
        self._run("start", "--port", "19801")
        monkeypatch.chdir(worktrees[1])
        with pytest.raises(SystemExit):
            self._run("click", "#x")
        assert len(daemons) == 1


class TestSessionServerDispatch:
    """SessionServer.dispatch routes commands correctly."""

    def _make_server(self):
        """Create a SessionServer with mock Playwright objects."""
        page = MagicMock()
        page.url = "about:blank"
        page.title.return_value = ""
        context = MagicMock()
        browser = MagicMock()
        pw = MagicMock()
        # Use port 0 so HTTPServer picks an ephemeral port
        server = SessionServer(0, pw, browser, context, page, (1280, 720))
        return server, page, context, browser, pw

    def test_dispatch_unknown_command(self):
        server, *_ = self._make_server()
        result = server.dispatch("nonexistent", {})
        assert "error" in result
        assert "Unknown command" in result["error"]

    def test_dispatch_status(self):
        server, page, *_ = self._make_server()
        page.url = "http://localhost:8000/"
        page.title.return_value = "Test Page"
        result = server.dispatch("status", {})
        assert result["url"] == "http://localhost:8000/"
        assert result["title"] == "Test Page"
        assert result["recording"] is False

    def test_dispatch_stop(self):
        server, *_ = self._make_server()
        result = server.dispatch("stop", {})
        assert result["stopped"] is True

    def test_dispatch_exception_returns_error(self):
        server, page, *_ = self._make_server()
        # title() is called as a method, so side_effect works
        page.title.side_effect = RuntimeError("boom")
        result = server.dispatch("status", {})
        assert "error" in result
        assert "boom" in result["error"]


class TestSessionLifecycleCLI:
    """CLI subcommands start/stop/status should be registered."""

    def test_start_subcommand_exists(self):
        with (
            patch.object(mod.sys, "argv", ["drive-browser.py", "start", "--help"]),
            pytest.raises(SystemExit) as exc_info,
        ):
            main()
        assert exc_info.value.code == 0

    def test_stop_subcommand_exists(self):
        with (
            patch.object(mod.sys, "argv", ["drive-browser.py", "stop", "--help"]),
            pytest.raises(SystemExit) as exc_info,
        ):
            main()
        assert exc_info.value.code == 0

    def test_status_subcommand_exists(self):
        with (
            patch.object(mod.sys, "argv", ["drive-browser.py", "status", "--help"]),
            pytest.raises(SystemExit) as exc_info,
        ):
            main()
        assert exc_info.value.code == 0

    def test_start_calls_session_start(self):
        with (
            patch.object(mod, "session_start") as mock_start,
            patch.object(mod.sys, "argv", ["drive-browser.py", "start", "--session", "foo"]),
        ):
            main()
        mock_start.assert_called_once_with(
            "foo", port=None, width=1280, height=720, headful=False, cdp_port=None, **NO_TARGET
        )

    def test_stop_calls_session_stop(self):
        with (
            patch.object(mod, "session_stop") as mock_stop,
            patch.object(mod.sys, "argv", ["drive-browser.py", "stop", "--session", "bar"]),
        ):
            main()
        mock_stop.assert_called_once_with("bar")

    def test_status_without_session_lists_all(self):
        with (
            patch.object(mod, "session_status") as mock_status,
            patch.object(mod.sys, "argv", ["drive-browser.py", "status"]),
        ):
            main()
        mock_status.assert_called_once_with(None)

    def test_start_with_port(self):
        with (
            patch.object(mod, "session_start") as mock_start,
            patch.object(mod.sys, "argv", ["drive-browser.py", "start", "--session", "x", "--port", "5555"]),
        ):
            main()
        mock_start.assert_called_once_with(
            "x", port=5555, width=1280, height=720, headful=False, cdp_port=None, **NO_TARGET
        )

    def test_start_with_cdp_port(self):
        with (
            patch.object(mod, "session_start") as mock_start,
            patch.object(mod.sys, "argv", ["drive-browser.py", "start", "--session", "x", "--cdp-port", "9333"]),
        ):
            main()
        mock_start.assert_called_once_with(
            "x", port=None, width=1280, height=720, headful=False, cdp_port=9333, **NO_TARGET
        )


class TestSendCommand:
    """_send_command client helper."""

    def test_no_state_exits(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mod, "SESSIONS_DIR", tmp_path / "sessions")
        with pytest.raises(SystemExit):
            mod._send_command("nosession", "status")

    def test_dead_process_cleans_up(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mod, "SESSIONS_DIR", tmp_path / "sessions")
        mod._save_state("dead", 999999, 19999)
        with pytest.raises(SystemExit):
            mod._send_command("dead", "status")
        # State should be cleaned up
        assert mod._load_state("dead") is None

    def test_error_prints_its_snapshot_on_stderr(self, tmp_path, monkeypatch, capsys):
        monkeypatch.setattr(mod, "SESSIONS_DIR", tmp_path / "sessions")
        mod._save_state("s", os.getpid(), 19999)
        reply = {"error": "Timeout 5000ms exceeded", "focus": "none", "snapshot": '[button] "Save" -> #save'}
        monkeypatch.setattr(mod.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(json.dumps(reply).encode()))
        with pytest.raises(SystemExit) as exc_info:
            mod._send_command("s", "click", selector="#gone")
        assert exc_info.value.code == 1
        out, err = capsys.readouterr()
        assert out == ""
        assert err.splitlines() == ["Error: Timeout 5000ms exceeded", "focus: none", '[button] "Save" -> #save']


class TestSessionCommands:
    """Test server dispatch methods for all session commands."""

    def _make_server(self):
        """Create a SessionServer with mock Playwright objects."""
        page = MagicMock()
        page.url = "http://localhost:8000/"
        page.title.return_value = "Test Page"
        page.content.return_value = "<html><body>Hello</body></html>"
        context = MagicMock()
        browser = MagicMock()
        pw = MagicMock()
        server = SessionServer(0, pw, browser, context, page, (1280, 720))
        return server, page, context, browser, pw

    def test_cmd_open(self):
        server, page, *_ = self._make_server()
        page.url = "http://localhost:8000/new"
        result = server.dispatch("open", {"url": "http://localhost:8000/new"})
        page.goto.assert_called_once_with("http://localhost:8000/new")
        page.wait_for_load_state.assert_called_once_with("networkidle")
        assert result["url"] == "http://localhost:8000/new"

    def test_cmd_click(self):
        server, page, *_ = self._make_server()
        result = server.dispatch("click", {"selector": "#btn"})
        # Should NOT use native page.click — uses synthetic dispatch
        page.click.assert_not_called()
        # Should use locator().evaluate() to dispatch synthetic events
        page.locator.assert_called_once_with("#btn")
        page.locator.return_value.evaluate.assert_called_once()
        # The JS should contain the synthetic event sequence
        js_code = page.locator.return_value.evaluate.call_args[0][0]
        assert "pointerdown" in js_code
        assert "mousedown" in js_code
        assert "pointerup" in js_code
        assert "mouseup" in js_code
        assert "click" in js_code
        assert result["clicked"] == "#btn"

    def test_cmd_click_native_uses_playwright_click(self):
        """click with native=True should use Playwright's native click."""
        server, page, *_ = self._make_server()
        result = server.dispatch("click", {"selector": "#btn", "native": True})
        page.click.assert_called_once_with("#btn", timeout=5000)
        page.locator.return_value.evaluate.assert_not_called()
        assert result["clicked"] == "#btn"

    def test_cmd_fill(self):
        server, page, *_ = self._make_server()
        result = server.dispatch("fill", {"selector": "#input", "value": "hello"})
        page.fill.assert_called_once_with("#input", "hello", timeout=5000)
        assert result["filled"] == "#input"

    def test_cmd_hover(self):
        server, page, *_ = self._make_server()
        result = server.dispatch("hover", {"selector": ".tip"})
        page.hover.assert_called_once_with(".tip", timeout=5000)
        assert result["hovered"] == ".tip"

    def test_cmd_press_reports_focus_after_each_key(self):
        server, page, *_ = self._make_server()
        focus = iter(['[menuitem] "Bold" focused', '[menuitem] "Italic" focused'])
        page.evaluate.side_effect = lambda js, *a: (
            next(focus) if js == mod.FOCUS_JS else {"tree": "[menu]", "focus": "x"}
        )
        result = server.dispatch("press", {"keys": ["Enter", "ArrowDown"]})
        assert [c.args for c in page.keyboard.press.call_args_list] == [("Enter",), ("ArrowDown",)]
        assert result["steps"] == [
            {"key": "Enter", "focus": '[menuitem] "Bold" focused'},
            {"key": "ArrowDown", "focus": '[menuitem] "Italic" focused'},
        ]
        assert result["snapshot"] == "[menu]"
        assert "focus" not in result

    def test_cmd_scroll(self):
        server, page, *_ = self._make_server()
        result = server.dispatch("scroll", {"selector": "#footer"})
        page.locator.assert_called_once_with("#footer")
        page.locator.return_value.scroll_into_view_if_needed.assert_called_once()
        assert result["scrolled"] == "#footer"

    def test_cmd_wait_default_timeout(self):
        server, page, *_ = self._make_server()
        result = server.dispatch("wait", {"selector": ".loaded"})
        assert page.wait_for_selector.call_args.kwargs == {"state": "visible", "timeout": 30000}
        assert result["visible"] == ".loaded"

    def test_cmd_screenshot(self, tmp_path):
        server, page, *_ = self._make_server()
        output = str(tmp_path / "shot.png")
        result = server.dispatch("screenshot", {"output": output, "full_page": True})
        page.screenshot.assert_called_once_with(path=output, full_page=True)
        assert result["screenshot"] == output
        assert result["url"] == "http://localhost:8000/"
        assert result["title"] == "Test Page"
        assert "console" in result

    def test_cmd_screenshot_default_output_is_absolute(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        server, page, *_ = self._make_server()
        shot = Path(server.dispatch("screenshot", {})["screenshot"])
        assert shot.parent == tmp_path
        assert shot.name.startswith("capture_")
        assert shot.suffix == ".png"

    def test_cmd_screenshot_drains_console(self):
        server, page, *_ = self._make_server()
        server.console_messages.append({"type": "error", "text": "oops", "location": {}})
        result = server.dispatch("screenshot", {})
        assert len(result["console"]) == 1
        assert result["console"][0]["text"] == "oops"
        # Console should be drained after screenshot
        assert len(server.console_messages) == 0

    def test_cmd_screenshot_defaults_to_errors_and_warnings(self):
        server, page, *_ = self._make_server()
        for kind in ["log", "error", "info", "warning", "log", "startGroup"]:
            server.console_messages.append({"type": kind, "text": kind, "location": {}})
        result = server.dispatch("screenshot", {})
        assert [m["type"] for m in result["console"]] == ["error", "warning"]
        assert result["console_omitted"] == {"log": 2, "info": 1, "startGroup": 1}
        assert server.console_messages == []

    def test_cmd_screenshot_reports_viewport(self):
        server, page, *_ = self._make_server()
        page.evaluate.return_value = {"width": 1366, "height": 900, "dpr": 2}
        result = server.dispatch("screenshot", {})
        assert result["viewport"] == {"width": 1366, "height": 900, "dpr": 2}

    def test_cmd_console_level_all_returns_everything(self):
        server, page, *_ = self._make_server()
        server.console_messages.extend([{"type": "log", "text": "a"}, {"type": "error", "text": "b"}])
        result = server.dispatch("console", {"level": "all"})
        assert len(result["console"]) == 2
        assert "console_omitted" not in result

    def test_cmd_console_level_filters(self):
        server, page, *_ = self._make_server()
        server.console_messages.extend([{"type": "log", "text": "a"}, {"type": "error", "text": "b"}])
        result = server.dispatch("console", {"level": "error"})
        assert result["console"] == [{"type": "error", "text": "b"}]
        assert result["console_omitted"] == {"log": 1}

    def test_cmd_console_keep_with_level_keeps_everything(self):
        server, page, *_ = self._make_server()
        server.console_messages.extend([{"type": "log", "text": "a"}, {"type": "error", "text": "b"}])
        server.dispatch("console", {"level": "error", "keep": True})
        assert len(server.console_messages) == 2

    def test_cmd_console_unknown_level_errors(self):
        server, page, *_ = self._make_server()
        server.console_messages.append({"type": "error", "text": "b"})
        result = server.dispatch("console", {"level": "warn"})
        assert "warn" in result["error"]
        assert len(server.console_messages) == 1

    def test_cmd_text(self):
        server, page, *_ = self._make_server()
        page.locator.return_value.text_content.return_value = "Hello World"
        result = server.dispatch("text", {"selector": "h1"})
        page.locator.assert_called_once_with("h1")
        assert result["text"] == "Hello World"

    def test_cmd_html_with_selector(self):
        server, page, *_ = self._make_server()
        page.locator.return_value.inner_html.return_value = "<span>Hi</span>"
        result = server.dispatch("html", {"selector": "#content"})
        page.locator.assert_called_once_with("#content")
        assert result["html"] == "<span>Hi</span>"

    def test_cmd_html_full_page(self):
        server, page, *_ = self._make_server()
        result = server.dispatch("html", {})
        page.content.assert_called_once()
        assert result["html"] == "<html><body>Hello</body></html>"

    def test_cmd_js(self):
        server, page, *_ = self._make_server()
        page.evaluate.return_value = {"count": 42}
        result = server.dispatch("js", {"expression": "document.querySelectorAll('a').length"})
        page.evaluate.assert_called_once_with("document.querySelectorAll('a').length")
        assert result["result"] == {"count": 42}

    def test_cmd_auth(self):
        server, page, *_ = self._make_server()
        with patch.object(mod, "authenticate") as mock_auth:
            result = server.dispatch(
                "auth",
                {
                    "auth_url": "http://localhost/login",
                    "username": "admin",
                    "password": "secret",
                },
            )
        mock_auth.assert_called_once_with(page, "http://localhost/login", "admin", "secret")
        assert result["authenticated"] == "http://localhost/login"


class TestSnapshotModes:
    def _make_server(self, *trees):
        page = MagicMock()
        page.url = "http://localhost:8000/"
        snapshots = iter([{"tree": t, "focus": '[button] "Menu" focused'} for t in trees])
        page.evaluate.side_effect = lambda *a: next(snapshots)
        page.locator.return_value.first.evaluate.side_effect = lambda *a, **k: next(snapshots)
        return SessionServer(0, MagicMock(), MagicMock(), MagicMock(), page, (1280, 720)), page

    def test_full_includes_focus(self):
        server, _ = self._make_server("[main]")
        result = server.dispatch("hover", {"selector": "#a"})
        assert result["snapshot"] == "[main]"
        assert result["focus"] == '[button] "Menu" focused'

    def test_scope_snapshots_the_first_match(self):
        server, page = self._make_server("[menu]")
        result = server.dispatch("hover", {"selector": "#a", "scope": "[role=menu]"})
        page.locator.assert_any_call("[role=menu]")
        js = page.locator.return_value.first.evaluate.call_args[0][0]
        assert js == mod.PAGE_SNAPSHOT_JS
        assert result["snapshot"] == "[menu]"

    def test_scope_matching_nothing_reports_in_snapshot(self):
        server, page = self._make_server()
        page.locator.return_value.first.evaluate.side_effect = mod.PlaywrightTimeout("timeout")
        page.evaluate.side_effect = lambda *a: '[button] "Menu" focused'
        result = server.dispatch("hover", {"selector": "#a", "scope": ".gone"})
        assert result["snapshot"] == "(--scope .gone matched nothing)"
        assert result["focus"] == '[button] "Menu" focused'

    def test_diff_without_baseline_returns_full_snapshot(self):
        server, _ = self._make_server("[main]")
        result = server.dispatch("hover", {"selector": "#a", "snapshot": "diff"})
        assert result["snapshot"] == "[main]"
        assert "diff" not in result

    def test_diff_returns_only_changed_lines(self):
        before = '[main]\n  [button] "Menu" -> text=Menu\n  [link] "Home" -> text=Home'
        after = '[main]\n  [button] "Menu" expanded -> text=Menu\n  [link] "Home" -> text=Home\n[menu] id=m1'
        server, _ = self._make_server(before, after)
        server.dispatch("hover", {"selector": "#a"})
        result = server.dispatch("click", {"selector": "#a", "snapshot": "diff"})
        assert result["diff"].splitlines() == [
            '-  [button] "Menu" -> text=Menu',
            '+  [button] "Menu" expanded -> text=Menu',
            "+[menu] id=m1",
        ]
        assert "snapshot" not in result

    def test_diff_with_no_change(self):
        server, _ = self._make_server("[main]", "[main]")
        server.dispatch("hover", {"selector": "#a"})
        result = server.dispatch("hover", {"selector": "#a", "snapshot": "diff"})
        assert result["diff"] == "(no change)"

    def test_diff_baselines_are_per_scope(self):
        server, _ = self._make_server("[main]", "[menu]", "[main]")
        server.dispatch("hover", {"selector": "#a"})
        server.dispatch("hover", {"selector": "#a", "scope": ".menu"})
        result = server.dispatch("hover", {"selector": "#a", "snapshot": "diff"})
        assert result["diff"] == "(no change)"

    def test_focus_mode_omits_tree(self):
        server, _ = self._make_server("[main]")
        result = server.dispatch("hover", {"selector": "#a", "snapshot": "focus"})
        assert result["focus"] == '[button] "Menu" focused'
        assert "snapshot" not in result

    def test_none_mode_skips_evaluation(self):
        server, page = self._make_server()
        result = server.dispatch("hover", {"selector": "#a", "snapshot": "none"})
        page.evaluate.assert_not_called()
        assert set(result) == {"hovered"}


class TestFrames:
    """--frame targeting, frames listing, and js --all-frames."""

    def _make_server(self):
        page = MagicMock()
        page.url = "http://localhost:8000/main"
        main_frame = MagicMock(url="http://localhost:8000/main", parent_frame=None)
        main_frame.name = ""
        sandbox = MagicMock(url="http://127.0.0.1:8000/sandbox", parent_frame=main_frame)
        sandbox.name = "sandbox"
        content = MagicMock(url="http://localhost:8000/content", parent_frame=sandbox)
        content.name = "content"
        page.frames = [main_frame, sandbox, content]
        server = SessionServer(0, MagicMock(), MagicMock(), MagicMock(), page, (1280, 720))
        return server, page, main_frame, sandbox, content

    def test_frames_lists_name_url_parent(self):
        server, *_ = self._make_server()
        result = server.dispatch("frames", {})
        assert result["frames"] == [
            {"index": 0, "name": "", "url": "http://localhost:8000/main", "parent": None},
            {"index": 1, "name": "sandbox", "url": "http://127.0.0.1:8000/sandbox", "parent": 0},
            {"index": 2, "name": "content", "url": "http://localhost:8000/content", "parent": 1},
        ]

    def test_frame_by_name(self):
        server, page, _, sandbox, _ = self._make_server()
        sandbox.evaluate.return_value = True
        result = server.dispatch("js", {"expression": "!!window.API", "frame": "sandbox"})
        sandbox.evaluate.assert_called_once_with("!!window.API")
        page.evaluate.assert_not_called()
        assert result["result"] is True

    def test_frame_by_url_substring(self):
        server, _, _, _, content = self._make_server()
        content.locator.return_value.text_content.return_value = "hi"
        result = server.dispatch("text", {"selector": "#b", "frame": "/content"})
        content.locator.assert_called_once_with("#b")
        assert result["text"] == "hi"

    def test_name_match_beats_url_match(self):
        server, _, _, sandbox, content = self._make_server()
        content.url = "http://localhost:8000/sandbox-content"
        server.dispatch("js", {"expression": "1", "frame": "sandbox"})
        sandbox.evaluate.assert_called_once_with("1")
        content.evaluate.assert_not_called()

    def test_ambiguous_frame_errors(self):
        server, *_ = self._make_server()
        result = server.dispatch("js", {"expression": "1", "frame": "localhost"})
        assert "ambiguous" in result["error"]

    def test_unknown_frame_errors(self):
        server, *_ = self._make_server()
        result = server.dispatch("js", {"expression": "1", "frame": "nope"})
        assert "No frame matches" in result["error"]

    def test_click_in_frame_snapshots_that_frame(self):
        server, page, _, _, content = self._make_server()
        content.evaluate.return_value = {"tree": "[button] hi", "focus": "none"}
        result = server.dispatch("click", {"selector": "#b", "frame": "content"})
        content.locator.return_value.evaluate.assert_called_once()
        page.locator.assert_not_called()
        assert result["snapshot"] == "[button] hi"

    def test_fill_in_frame(self):
        server, page, _, _, content = self._make_server()
        server.dispatch("fill", {"selector": "#q", "value": "x", "frame": "content"})
        content.fill.assert_called_once_with("#q", "x", timeout=5000)
        page.fill.assert_not_called()

    def test_wait_in_frame(self):
        server, _, _, _, content = self._make_server()
        server.dispatch("wait", {"selector": ".ready", "frame": "content"})
        content.wait_for_selector.assert_called_once()

    def test_html_full_frame(self):
        server, _, _, _, content = self._make_server()
        content.content.return_value = "<html>c</html>"
        result = server.dispatch("html", {"frame": "content"})
        assert result["html"] == "<html>c</html>"

    def test_js_all_frames_reports_value_or_error(self):
        server, _, main_frame, sandbox, content = self._make_server()
        main_frame.evaluate.return_value = False
        sandbox.evaluate.return_value = True
        content.evaluate.side_effect = RuntimeError("detached")
        result = server.dispatch("js", {"expression": "!!window.API", "all_frames": True})
        assert result["result"] == [
            {"name": "", "url": "http://localhost:8000/main", "value": False},
            {"name": "sandbox", "url": "http://127.0.0.1:8000/sandbox", "value": True},
            {"name": "content", "url": "http://localhost:8000/content", "error": "detached"},
        ]


class TestA11yCommand:
    """Test a11y accessibility auditing command on SessionServer."""

    AXE_CDN_URL = "https://cdn.jsdelivr.net/npm/axe-core@latest/axe.min.js"

    # Realistic axe-core response for test fixtures
    SAMPLE_AXE_RESULTS = {
        "violations": [
            {
                "id": "color-contrast",
                "impact": "serious",
                "description": "Elements must have sufficient color contrast",
                "tags": ["cat.color", "wcag2aa", "wcag143", "ACT"],
                "nodes": [
                    {"target": ["#header h1"]},
                    {"target": [".nav-link"]},
                ],
            },
            {
                "id": "image-alt",
                "impact": "critical",
                "description": "Images must have alternate text",
                "tags": ["cat.text-alternatives", "wcag2a", "wcag111"],
                "nodes": [
                    {"target": ["img.hero"]},
                ],
            },
            {
                "id": "link-in-text-block",
                "impact": "serious",
                "description": "Links must be distinguishable without relying on color",
                "tags": ["cat.color", "wcag2aaa", "wcag141"],
                "nodes": [
                    {"target": ["a.subtle-link"]},
                ],
            },
            {
                "id": "region",
                "impact": "minor",
                "description": "All page content should be contained by landmarks",
                "tags": ["cat.keyboard", "best-practice"],
                "nodes": [
                    {"target": ["div.wrapper"]},
                ],
            },
        ],
        "passes": [{"id": "html-has-lang", "impact": None, "tags": ["wcag2a"]}],
        "incomplete": [],
        "inapplicable": [{"id": "aria-hidden-focus", "tags": ["wcag2a"]}],
    }

    AXE_SOURCE = "/* axe-core */"

    @pytest.fixture(autouse=True)
    def axe_cache(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mod, "AXE_CACHE_PATH", tmp_path / "axe-core.min.js")
        mod.AXE_CACHE_PATH.write_text(self.AXE_SOURCE)

    def _make_server(self):
        """Create a SessionServer with mock Playwright objects."""
        page = MagicMock()
        page.url = "http://localhost:8000/"
        page.title.return_value = "Test Page"
        page.evaluate.return_value = self.SAMPLE_AXE_RESULTS
        context = MagicMock()
        browser = MagicMock()
        pw = MagicMock()
        server = SessionServer(0, pw, browser, context, page, (1280, 720))
        return server, page, context, browser, pw

    def _serve_axe_source(self):
        return patch.object(mod.urllib.request, "urlopen", return_value=io.BytesIO(self.AXE_SOURCE.encode()))

    def _injected_sources(self, page):
        return [c.args[0] for c in page.evaluate.call_args_list if c.args[0] != "axe.run()"]

    def _write_stale_cache(self):
        mod.AXE_CACHE_PATH.write_text("stale")
        day_old = time.time() - mod.AXE_CACHE_MAX_AGE_SECONDS - 60
        os.utime(mod.AXE_CACHE_PATH, (day_old, day_old))

    def test_injects_cached_axe_core_without_a_script_tag(self):
        server, page, *_ = self._make_server()
        with patch.object(mod.urllib.request, "urlopen") as fetch:
            server.dispatch("a11y", {})
        fetch.assert_not_called()
        page.add_script_tag.assert_not_called()
        assert [c.args[0] for c in page.evaluate.call_args_list] == [self.AXE_SOURCE, "axe.run()"]

    def test_downloads_missing_cache_once(self):
        mod.AXE_CACHE_PATH.unlink()
        server, page, *_ = self._make_server()
        with self._serve_axe_source() as fetch:
            server.dispatch("a11y", {})
            server.dispatch("a11y", {})
        fetch.assert_called_once_with(self.AXE_CDN_URL, timeout=30)
        assert self._injected_sources(page) == [self.AXE_SOURCE, self.AXE_SOURCE]

    def test_redownloads_cache_older_than_a_day(self):
        server, page, *_ = self._make_server()
        self._write_stale_cache()
        with self._serve_axe_source():
            server.dispatch("a11y", {})
        assert self._injected_sources(page) == [self.AXE_SOURCE]

    def test_uses_stale_cache_when_offline(self, tmp_path):
        server, page, *_ = self._make_server()
        self._write_stale_cache()
        with patch.object(mod.urllib.request, "urlopen", side_effect=urllib.error.URLError("offline")):
            result = server.dispatch("a11y", {})
        assert "error" not in result
        assert self._injected_sources(page) == ["stale"]
        assert list(tmp_path.iterdir()) == [mod.AXE_CACHE_PATH]

    def test_surfaces_non_network_error_despite_stale_cache(self):
        server, page, *_ = self._make_server()
        self._write_stale_cache()
        with patch.object(mod.urllib.request, "urlopen", side_effect=TypeError("bug")):
            result = server.dispatch("a11y", {})
        assert "error" in result
        assert self._injected_sources(page) == []

    def test_interrupted_download_leaves_no_cache(self, tmp_path):
        mod.AXE_CACHE_PATH.unlink()
        server, _, *_ = self._make_server()
        with patch.object(mod.urllib.request, "urlopen", side_effect=http.client.IncompleteRead(b"")):
            result = server.dispatch("a11y", {})
        assert "error" in result
        assert list(tmp_path.iterdir()) == []

    def test_csp_page_logs_no_error(self, live, site):
        mod.AXE_CACHE_PATH.write_text("window.axe = {run: async () => ({violations: []})}")
        url = _page(site, "/", "<p>strict</p>", {"Content-Security-Policy": "script-src 'self'"})
        live.dispatch("open", {"url": url})
        assert live.dispatch("a11y", {}) == {"url": url, "violations_count": 0, "violations": []}
        assert live.dispatch("console", {})["console"] == []

    def test_compact_output_structure(self):
        server, page, *_ = self._make_server()
        result = server.dispatch("a11y", {})
        assert result["url"] == "http://localhost:8000/"
        assert "violations_count" in result
        assert "violations" in result
        assert isinstance(result["violations"], list)

    def test_compact_violation_fields(self):
        server, page, *_ = self._make_server()
        result = server.dispatch("a11y", {})
        for v in result["violations"]:
            assert "id" in v
            assert "impact" in v
            assert "description" in v
            assert "wcag" in v
            assert "nodes_count" in v
            assert "selectors" in v

    def test_default_filters_aa_and_moderate(self):
        """Default --level AA --severity moderate: excludes AAA-only and minor violations."""
        server, page, *_ = self._make_server()
        result = server.dispatch("a11y", {})
        ids = [v["id"] for v in result["violations"]]
        assert "color-contrast" in ids
        assert "image-alt" in ids
        assert "link-in-text-block" not in ids
        assert "region" not in ids
        assert result["violations_count"] == 2

    # --- Filter edge case tests (Task 3) ---

    def test_level_a_excludes_aa_and_aaa(self):
        server, page, *_ = self._make_server()
        result = server.dispatch("a11y", {"level": "A", "severity": "minor"})
        ids = [v["id"] for v in result["violations"]]
        assert "image-alt" in ids
        assert "color-contrast" not in ids
        assert "link-in-text-block" not in ids

    def test_level_aaa_includes_all_wcag(self):
        server, page, *_ = self._make_server()
        result = server.dispatch("a11y", {"level": "AAA", "severity": "minor"})
        ids = [v["id"] for v in result["violations"]]
        assert "image-alt" in ids
        assert "color-contrast" in ids
        assert "link-in-text-block" in ids
        assert "region" not in ids

    def test_severity_critical_only(self):
        server, page, *_ = self._make_server()
        result = server.dispatch("a11y", {"level": "AAA", "severity": "critical"})
        ids = [v["id"] for v in result["violations"]]
        assert "image-alt" in ids
        assert "color-contrast" not in ids

    def test_severity_minor_includes_all(self):
        server, page, *_ = self._make_server()
        result = server.dispatch("a11y", {"level": "AA", "severity": "minor"})
        ids = [v["id"] for v in result["violations"]]
        assert "image-alt" in ids
        assert "color-contrast" in ids
        assert "region" not in ids

    # --- Verbose mode tests (Task 4) ---

    def test_verbose_returns_full_response(self):
        server, page, *_ = self._make_server()
        result = server.dispatch("a11y", {"verbose": True})
        assert result["url"] == "http://localhost:8000/"
        assert "results" in result
        assert "violations" in result["results"]
        assert "passes" in result["results"]
        assert "incomplete" in result["results"]
        assert "inapplicable" in result["results"]

    def test_verbose_skips_filtering(self):
        server, page, *_ = self._make_server()
        result = server.dispatch("a11y", {"verbose": True})
        assert len(result["results"]["violations"]) == 4


class TestSessionCommandsCLI:
    """CLI subcommands for session commands should exist and route correctly."""

    def test_open_subcommand_exists(self):
        with (
            patch.object(mod.sys, "argv", ["drive-browser.py", "open", "--help"]),
            pytest.raises(SystemExit) as exc_info,
        ):
            main()
        assert exc_info.value.code == 0

    def test_click_subcommand_exists(self):
        with (
            patch.object(mod.sys, "argv", ["drive-browser.py", "click", "--help"]),
            pytest.raises(SystemExit) as exc_info,
        ):
            main()
        assert exc_info.value.code == 0

    def test_screenshot_subcommand_exists(self):
        with (
            patch.object(mod.sys, "argv", ["drive-browser.py", "screenshot", "--help"]),
            pytest.raises(SystemExit) as exc_info,
        ):
            main()
        assert exc_info.value.code == 0

    def test_open_routes_to_send_command(self):
        with (
            patch.object(mod, "_send_command", return_value={"url": "http://localhost/"}) as mock_send,
            patch.object(mod.sys, "argv", ["drive-browser.py", "open", "--session", "s1", "http://localhost/"]),
        ):
            main()
        mock_send.assert_called_once_with(
            "s1", "open", url="http://localhost/", timeout=None, no_wait_for_idle=False, scope=None, snapshot="full"
        )

    def test_click_routes_to_send_command(self):
        with (
            patch.object(mod, "_send_command", return_value={"clicked": "#btn"}) as mock_send,
            patch.object(mod.sys, "argv", ["drive-browser.py", "click", "--session", "s1", "#btn"]),
        ):
            main()
        mock_send.assert_called_once_with(
            "s1", "click", selector="#btn", native=False, timeout=5000, frame=None, scope=None, snapshot="full"
        )

    def test_click_snapshot_options_route(self):
        with (
            patch.object(mod, "_send_command", return_value={"clicked": "#btn"}) as mock_send,
            patch.object(
                mod.sys,
                "argv",
                [
                    "drive-browser.py",
                    "click",
                    "--session",
                    "s1",
                    "--scope",
                    "[role=menu]",
                    "--snapshot",
                    "diff",
                    "#btn",
                ],
            ),
        ):
            main()
        mock_send.assert_called_once_with(
            "s1", "click", selector="#btn", native=False, timeout=5000, frame=None, scope="[role=menu]", snapshot="diff"
        )

    def test_snapshot_rejects_unknown_mode(self):
        with (
            patch.object(mod.sys, "argv", ["drive-browser.py", "click", "--session", "s1", "--snapshot", "x", "#b"]),
            pytest.raises(SystemExit) as exc_info,
        ):
            main()
        assert exc_info.value.code == 2

    def test_press_routes_key_sequence(self):
        with (
            patch.object(mod, "_send_command", return_value={"steps": []}) as mock_send,
            patch.object(
                mod.sys, "argv", ["drive-browser.py", "press", "--session", "s1", "Enter", "ArrowDown", "ArrowDown"]
            ),
        ):
            main()
        mock_send.assert_called_once_with(
            "s1", "press", keys=["Enter", "ArrowDown", "ArrowDown"], scope=None, snapshot="full"
        )

    def test_press_prints_focus_after_each_key(self, capsys):
        result = {
            "steps": [
                {"key": "Enter", "focus": '[menuitem] "Bold" focused'},
                {"key": "ArrowDown", "focus": '[menuitem] "Italic" focused'},
            ],
            "snapshot": "[menu]",
        }
        with (
            patch.object(mod, "_send_command", return_value=result),
            patch.object(mod.sys, "argv", ["drive-browser.py", "press", "--session", "s1", "Enter", "ArrowDown"]),
        ):
            main()
        assert capsys.readouterr().out.splitlines() == [
            'Enter -> [menuitem] "Bold" focused',
            'ArrowDown -> [menuitem] "Italic" focused',
            "[menu]",
        ]

    def test_interaction_prints_focus_then_diff(self, capsys):
        with (
            patch.object(
                mod, "_send_command", return_value={"clicked": "#b", "focus": "[button] focused", "diff": "+ [menu]"}
            ),
            patch.object(mod.sys, "argv", ["drive-browser.py", "click", "--session", "s1", "--snapshot", "diff", "#b"]),
        ):
            main()
        assert capsys.readouterr().out.splitlines() == ["#b", "focus: [button] focused", "+ [menu]"]

    def test_click_native_routes_correctly(self):
        with (
            patch.object(mod, "_send_command", return_value={"clicked": "#btn"}) as mock_send,
            patch.object(mod.sys, "argv", ["drive-browser.py", "click", "--session", "s1", "--native", "#btn"]),
        ):
            main()
        mock_send.assert_called_once_with(
            "s1", "click", selector="#btn", native=True, timeout=5000, frame=None, scope=None, snapshot="full"
        )

    def test_fill_routes_to_send_command(self):
        with (
            patch.object(mod, "_send_command", return_value={"filled": "#input"}) as mock_send,
            patch.object(mod.sys, "argv", ["drive-browser.py", "fill", "--session", "s1", "#input", "hello"]),
        ):
            main()
        mock_send.assert_called_once_with(
            "s1", "fill", selector="#input", value="hello", timeout=5000, frame=None, scope=None, snapshot="full"
        )

    def test_screenshot_routes_to_send_command(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        with (
            patch.object(
                mod,
                "_send_command",
                return_value={"screenshot": "out.png", "url": "http://localhost/", "title": "T", "console": []},
            ) as mock_send,
            patch.object(
                mod.sys,
                "argv",
                [
                    "drive-browser.py",
                    "screenshot",
                    "--session",
                    "s1",
                    "--output",
                    "out.png",
                    "--full-page",
                ],
            ),
        ):
            main()
        mock_send.assert_called_once_with(
            "s1", "screenshot", output=str(tmp_path / "out.png"), full_page=True, level="error,warning"
        )

    def test_console_routes_level(self):
        with (
            patch.object(mod, "_send_command", return_value={"url": "u", "console": []}) as mock_send,
            patch.object(mod.sys, "argv", ["drive-browser.py", "console", "--session", "s1", "--level", "error"]),
        ):
            main()
        mock_send.assert_called_once_with("s1", "console", keep=False, level="error")

    def test_console_level_defaults_to_all(self):
        with (
            patch.object(mod, "_send_command", return_value={"url": "u", "console": []}) as mock_send,
            patch.object(mod.sys, "argv", ["drive-browser.py", "console", "--session", "s1"]),
        ):
            main()
        mock_send.assert_called_once_with("s1", "console", keep=False, level="all")

    def test_auth_routes_to_send_command(self):
        with (
            patch.object(mod, "_send_command", return_value={"authenticated": "http://localhost/login"}) as mock_send,
            patch.object(
                mod.sys,
                "argv",
                [
                    "drive-browser.py",
                    "auth",
                    "--session",
                    "s1",
                    "--auth-url",
                    "http://localhost/login",
                    "--username",
                    "admin",
                    "--password",
                    "secret",
                ],
            ),
        ):
            main()
        mock_send.assert_called_once_with(
            "s1",
            "auth",
            auth_url="http://localhost/login",
            username="admin",
            password="secret",
            scope=None,
            snapshot="full",
        )

    def test_js_routes_to_send_command(self):
        with (
            patch.object(mod, "_send_command", return_value={"result": 42}) as mock_send,
            patch.object(mod.sys, "argv", ["drive-browser.py", "js", "--session", "s1", "1+1"]),
        ):
            main()
        mock_send.assert_called_once_with("s1", "js", expression="1+1", frame=None, all_frames=False)

    def test_js_frame_routes_to_send_command(self):
        with (
            patch.object(mod, "_send_command", return_value={"result": 42}) as mock_send,
            patch.object(mod.sys, "argv", ["drive-browser.py", "js", "--session", "s1", "--frame", "content", "1+1"]),
        ):
            main()
        mock_send.assert_called_once_with("s1", "js", expression="1+1", frame="content", all_frames=False)

    def test_js_frame_and_all_frames_are_exclusive(self):
        with (
            patch.object(
                mod.sys, "argv", ["drive-browser.py", "js", "--session", "s1", "--frame", "a", "--all-frames", "1"]
            ),
            pytest.raises(SystemExit) as exc_info,
        ):
            main()
        assert exc_info.value.code == 2

    def test_frames_routes_to_send_command(self):
        with (
            patch.object(mod, "_send_command", return_value={"frames": []}) as mock_send,
            patch.object(mod.sys, "argv", ["drive-browser.py", "frames", "--session", "s1"]),
        ):
            main()
        mock_send.assert_called_once_with("s1", "frames")

    def test_start_recording_routes_to_send_command(self):
        with (
            patch.object(mod, "_send_command", return_value={"recording": True}) as mock_send,
            patch.object(
                mod.sys,
                "argv",
                [
                    "drive-browser.py",
                    "start-recording",
                    "--session",
                    "s1",
                    "--output",
                    "vid.webm",
                ],
            ),
        ):
            main()
        mock_send.assert_called_once_with(
            "s1", "start_recording", output=os.path.abspath("vid.webm"), audio=False, audio_only=False
        )

    @pytest.mark.parametrize("flag", ["--audio", "--audio-only"])
    def test_start_recording_routes_audio(self, flag):
        with (
            patch.object(mod, "_send_command", return_value={"recording": True}) as mock_send,
            patch.object(mod.sys, "argv", ["drive-browser.py", "start-recording", "--session", "s1", flag]),
        ):
            main()
        mock_send.assert_called_once_with(
            "s1", "start_recording", output=None, audio=flag == "--audio", audio_only=flag == "--audio-only"
        )

    def test_stop_recording_raw_keeps_still_stretches(self, capsys):
        with (
            patch.object(mod, "_send_command", return_value={"video": "vid.webm"}),
            patch.object(mod, "cap_stills") as mock_cap,
            patch.object(mod.sys, "argv", ["drive-browser.py", "stop-recording", "--session", "s1", "--raw"]),
        ):
            main()
        mock_cap.assert_not_called()
        assert json.loads(capsys.readouterr().out) == {"video": "vid.webm"}

    def test_stop_recording_routes_to_send_command(self, capsys):
        with (
            patch.object(mod, "_send_command", return_value={"video": "vid.webm"}) as mock_send,
            patch.object(mod, "cap_stills", return_value={"seconds": 3.0}) as mock_cap,
            patch.object(mod.sys, "argv", ["drive-browser.py", "stop-recording", "--session", "s1"]),
        ):
            main()
        mock_send.assert_called_once_with("s1", "stop_recording")
        mock_cap.assert_called_once_with(Path("vid.webm"))
        assert json.loads(capsys.readouterr().out) == {"video": "vid.webm", "seconds": 3.0}


class TestA11yCLI:
    """CLI subparser for a11y command should exist and route correctly."""

    def test_a11y_subcommand_exists(self):
        with (
            patch.object(mod.sys, "argv", ["drive-browser.py", "a11y", "--help"]),
            pytest.raises(SystemExit) as exc_info,
        ):
            main()
        assert exc_info.value.code == 0

    def test_a11y_routes_with_defaults(self):
        with (
            patch.object(
                mod,
                "_send_command",
                return_value={"url": "http://localhost/", "violations_count": 0, "violations": []},
            ) as mock_send,
            patch.object(mod.sys, "argv", ["drive-browser.py", "a11y", "--session", "s1"]),
        ):
            main()
        mock_send.assert_called_once_with("s1", "a11y", level="AA", severity="moderate", verbose=False)

    def test_a11y_routes_with_custom_args(self):
        with (
            patch.object(
                mod,
                "_send_command",
                return_value={"url": "http://localhost/", "violations_count": 0, "violations": []},
            ) as mock_send,
            patch.object(
                mod.sys,
                "argv",
                [
                    "drive-browser.py",
                    "a11y",
                    "--session",
                    "s1",
                    "--level",
                    "AAA",
                    "--severity",
                    "critical",
                    "--verbose",
                ],
            ),
        ):
            main()
        mock_send.assert_called_once_with("s1", "a11y", level="AAA", severity="critical", verbose=True)


STORAGE_JS = "[document.cookie, localStorage.getItem('l'), sessionStorage.getItem('s'), sessionStorage.length]"

TICKER_HTML = "<script>window.tag = Math.random(); setInterval(() => console.log('tick ' + tag), 10);</script>"


class TestVideoRecording:
    def test_recording_carries_cookies_and_storage(self, live, site, tmp_path):
        url = _page(site, "/learn/", "<p>page</p>")
        live.dispatch("open", {"url": url})
        live.dispatch("js", {"expression": "document.cookie = 'c=1'; localStorage.l = '2'; sessionStorage.s = '3'"})
        expected = ["c=1", "2", "3", 1]
        assert live.dispatch("start_recording", {"output": str(tmp_path / "clip.webm")}) == {"recording": True}
        assert live.page.video is not None
        assert live.dispatch("js", {"expression": STORAGE_JS})["result"] == expected
        assert live.dispatch("stop_recording", {})["video"] == str(tmp_path / "clip.webm")
        assert live.page.video is None
        assert live.page.url == url
        assert live.dispatch("js", {"expression": STORAGE_JS})["result"] == expected
        assert [p.name for p in tmp_path.iterdir()] == ["clip.webm"]
        assert (tmp_path / "clip.webm").stat().st_size > 0

    def test_switch_closes_the_old_page_and_keeps_its_console(self, live, site, tmp_path):
        live.dispatch("open", {"url": _page(site, "/", TICKER_HTML)})
        live.dispatch("js", {"expression": "console.log('before switch')"})
        old_page, old_tag = live.page, live.dispatch("js", {"expression": "tag"})["result"]
        live.dispatch("start_recording", {"output": str(tmp_path / "clip.webm")})
        assert old_page.is_closed()
        assert "before switch" in [m["text"] for m in live.dispatch("console", {})["console"]]
        time.sleep(0.1)
        new_tag = live.dispatch("js", {"expression": "tag"})["result"]
        ticks = {m["text"] for m in live.dispatch("console", {})["console"]}
        assert f"tick {new_tag}" in ticks
        assert f"tick {old_tag}" not in ticks
        live.dispatch("stop_recording", {})

    def test_stop_recording_caps_still_stretches(self, live, site, tmp_path):
        url = _page(site, "/", '<p id=p>0</p><button onclick="p.textContent++">+</button>')
        live.dispatch("open", {"url": url})
        live.dispatch("start_recording", {"output": str(tmp_path / "clip.webm")})
        live.dispatch("click", {"selector": "button"})
        time.sleep(4)
        live.dispatch("click", {"selector": "button"})
        video = Path(live.dispatch("stop_recording", {})["video"])
        with patch.object(mod, "MAX_STILL_SECONDS", 1):
            result = mod.cap_stills(video)
        assert result["recorded_seconds"] - result["seconds"] > 2.5
        assert result["seconds"] > 1
        assert [p.name for p in tmp_path.iterdir()] == ["clip.webm"]
        assert mod._video_seconds(mod._ffmpeg(), video) == result["seconds"]

    def test_audio_records_from_the_video_s_start(self, live, site, tmp_path):
        live.dispatch("open", {"url": _page(site, "/", "<p>page</p>")})
        before = time.time_ns() // 1_000_000
        with patch.object(mod, "_mic_input", lambda ffmpeg: ["-re", "-f", "lavfi", "-i", "sine=frequency=440"]):
            live.dispatch("start_recording", {"output": str(tmp_path / "clip.webm"), "audio": True})
            time.sleep(1.5)
            result = live.dispatch("stop_recording", {})
        stopped = time.time() * 1000
        assert result["audio"] == str(tmp_path / "clip.wav")
        assert before <= result["audio_started"] <= result["video_started"] <= stopped
        assert result["video_started"] - result["audio_started"] < 1000
        audio_ms = mod._video_seconds(mod._ffmpeg(), Path(result["audio"])) * 1000
        assert stopped - result["audio_started"] - 1000 < audio_ms <= stopped - result["audio_started"]

    def test_audio_only_keeps_the_page(self, live, site, tmp_path):
        live.dispatch("open", {"url": _page(site, "/", "<p>page</p>")})
        page = live.page
        with patch.object(mod, "_mic_input", lambda ffmpeg: ["-re", "-f", "lavfi", "-i", "sine=frequency=440"]):
            live.dispatch("start_recording", {"output": str(tmp_path / "mic.wav"), "audio_only": True})
            time.sleep(0.5)
            result = live.dispatch("stop_recording", {})
        assert live.page is page
        assert result.keys() == {"audio", "audio_started"}
        assert result["audio"] == str(tmp_path / "mic.wav")
        assert [p.name for p in tmp_path.iterdir()] == ["mic.wav"]

    def test_audio_without_ffmpeg_starts_nothing(self, live, site, tmp_path):
        live.dispatch("open", {"url": _page(site, "/", "<p>page</p>")})
        with patch.object(mod, "_ffmpeg", lambda: None):
            result = live.dispatch("start_recording", {"output": str(tmp_path / "clip.webm"), "audio": True})
        assert "ffmpeg" in result["error"]
        assert not live.recording

    @pytest.mark.parametrize("level", ["0", "-1"])
    def test_audio_from_a_flat_mic_starts_nothing(self, live, site, tmp_path, level):
        live.dispatch("open", {"url": _page(site, "/", "<p>page</p>")})
        with patch.object(mod, "_mic_input", lambda ffmpeg: ["-re", "-f", "lavfi", "-i", f"aevalsrc={level}"]):
            result = live.dispatch("start_recording", {"output": str(tmp_path / "clip.webm"), "audio": True})
        assert "microphone" in result["error"]
        assert not live.recording
        assert not live._mic

    @pytest.mark.parametrize(
        ("platform", "expected"),
        [("linux", ["-f", "pulse", "-i", "default"]), ("darwin", ["-f", "avfoundation", "-i", ":default"])],
    )
    def test_mic_input_per_platform(self, platform, expected):
        with patch.object(mod.sys, "platform", platform):
            assert mod._mic_input("ffmpeg") == expected

    def test_mic_input_on_windows_takes_the_first_audio_device(self):
        listing = (
            '[dshow @ 0] "Integrated Camera" (video)\n'
            '[dshow @ 0] "Microphone Array (Realtek(R) Audio)" (audio)\n'
            '[dshow @ 0] "Stereo Mix" (audio)\n'
        )
        with (
            patch.object(mod.sys, "platform", "win32"),
            patch.object(mod.subprocess, "run", return_value=MagicMock(stderr=listing)),
        ):
            assert mod._mic_input("ffmpeg") == ["-f", "dshow", "-i", "audio=Microphone Array (Realtek(R) Audio)"]

    def test_ffmpeg_falls_back_to_imageio_ffmpeg(self):
        which = mod.shutil.which
        with patch.object(mod.shutil, "which", lambda name: None if name == "ffmpeg" else which(name)):
            ffmpeg = mod._ffmpeg()
        assert "imageio_ffmpeg" in ffmpeg
        assert subprocess.run([ffmpeg, "-hide_banner", "-filters"], capture_output=True, text=True).stdout.count(
            "mpdecimate"
        )

    def test_start_recording_while_already_recording(self):
        server = SessionServer(0, MagicMock(), MagicMock(), MagicMock(), MagicMock(), (1280, 720))
        server.recording = True
        assert server.dispatch("start_recording", {}) == {"error": "Already recording"}

    def test_stop_recording_when_not_recording(self):
        server = SessionServer(0, MagicMock(), MagicMock(), MagicMock(), MagicMock(), (1280, 720))
        assert server.dispatch("stop_recording", {}) == {"error": "Not recording"}


class TestActionRecording:
    """Test action recording commands on SessionServer."""

    def _make_server(self):
        page = MagicMock()
        page.url = "http://localhost:8000/"
        page.title.return_value = "Test"
        context = MagicMock()
        browser = MagicMock()
        pw = MagicMock()
        server = SessionServer(0, pw, browser, context, page, (1280, 720))
        return server, page, context, browser, pw

    def test_cmd_record_starts_recording(self):
        server, page, context, *_ = self._make_server()
        result = server.dispatch("record", {})
        assert result["recording_actions"] is True
        assert server.recording_actions is True
        context.add_init_script.assert_called_once()
        # evaluate called 3 times: clear sessionStorage + reset guard + inject RECORDER_JS
        assert page.evaluate.call_count == 3

    def test_cmd_record_with_output(self):
        server, *_ = self._make_server()
        result = server.dispatch("record", {"output": "actions.json"})
        assert result["recording_actions"] is True
        assert server._record_output == "actions.json"

    def test_cmd_record_while_already_recording(self):
        server, *_ = self._make_server()
        server.recording_actions = True
        result = server.dispatch("record", {})
        assert "error" in result
        assert "Already recording" in result["error"]

    def test_cmd_stop_record_returns_actions(self):
        server, page, *_ = self._make_server()
        server.recording_actions = True
        page.evaluate.return_value = {"actions": [{"click": "#btn"}, {"fill": ["#input", "hello"]}], "snapshots": []}
        result = server.dispatch("stop_record", {})
        assert result["count"] == 2
        assert result["actions"] == [{"click": "#btn"}, {"fill": ["#input", "hello"]}]
        assert server.recording_actions is False

    def test_cmd_stop_record_with_accumulated_actions(self):
        """Actions drained before navigation should be included."""
        server, page, *_ = self._make_server()
        server.recording_actions = True
        server._accumulated_actions = [{"goto": "http://localhost:8000/page2"}]
        page.evaluate.return_value = {"actions": [{"click": "#btn"}], "snapshots": []}
        result = server.dispatch("stop_record", {})
        assert result["count"] == 2
        assert result["actions"][0] == {"goto": "http://localhost:8000/page2"}
        assert result["actions"][1] == {"click": "#btn"}

    def test_cmd_stop_record_saves_to_file(self, tmp_path):
        server, page, *_ = self._make_server()
        server.recording_actions = True
        page.evaluate.return_value = {"actions": [{"click": "#btn"}], "snapshots": []}
        output = str(tmp_path / "actions.json")
        server._record_output = output
        result = server.dispatch("stop_record", {})
        assert result["count"] == 1
        saved = json.loads(Path(output).read_text())
        assert saved == [{"click": "#btn"}]

    def test_cmd_stop_record_when_not_recording(self):
        server, *_ = self._make_server()
        result = server.dispatch("stop_record", {})
        assert "error" in result
        assert "Not recording" in result["error"]

    def test_drain_collects_from_page(self):
        server, page, *_ = self._make_server()
        server.recording_actions = True
        page.evaluate.return_value = {"actions": [{"click": "#a"}, {"click": "#b"}], "snapshots": []}
        server._drain_recorded_actions()
        assert len(server._accumulated_actions) == 2
        assert server._accumulated_actions[0] == {"click": "#a"}

    def test_drain_noop_when_not_recording(self):
        server, page, *_ = self._make_server()
        server.recording_actions = False
        server._drain_recorded_actions()
        page.evaluate.assert_not_called()

    def test_open_drains_before_navigation(self):
        """cmd_open should drain recorded actions before navigating."""
        server, page, *_ = self._make_server()
        server.recording_actions = True
        page.evaluate.side_effect = [{"actions": [{"click": "#btn"}], "snapshots": []}, None]
        server.dispatch("open", {"url": "http://localhost:8000/new"})
        assert len(server._accumulated_actions) == 1
        page.goto.assert_called_once_with("http://localhost:8000/new")

    def test_install_recorder_injects_js(self):
        server, page, context, *_ = self._make_server()
        server._install_recorder()
        context.add_init_script.assert_called_once()
        # evaluate called twice: reset guard + inject RECORDER_JS
        assert page.evaluate.call_count == 2

    def test_status_includes_recording_actions(self):
        server, *_ = self._make_server()
        server.recording_actions = True
        result = server.dispatch("status", {})
        assert result["recording_actions"] is True


SAVE_HTML = (
    "<button onclick=\"setTimeout(() => document.body.insertAdjacentHTML('beforeend', '<h2>Saved</h2>'), 50)\">"
    "Save</button>"
)


def _state_at(snapshots: list, t: int) -> str:
    return [s for s in snapshots if s["t"] <= t][-1]["tree"]


class TestRecordedTimeline:
    def test_actions_carry_their_time(self, live, site):
        live.dispatch("open", {"url": _page(site, "/", "<button>Go</button>")})
        live.dispatch("record", {})
        before = time.time_ns() // 1_000_000
        live.dispatch("click", {"selector": "button"})
        [action] = live.dispatch("stop_record", {})["actions"]
        assert action["click"] == 'text="Go"'
        assert before <= action["t"] <= time.time() * 1000

    def test_a_shared_testid_records_the_link_text(self, live, site):
        links = "<a data-testid='nav' href='#a'>Maths</a><a data-testid='nav' href='#b'>Science</a>"
        live.dispatch("open", {"url": _page(site, "/", links)})
        live.dispatch("record", {})
        live.page.evaluate("document.querySelectorAll('a')[1].click()")
        assert [a["click"] for a in live.dispatch("stop_record", {})["actions"]] == ['text="Science"']

    def test_snapshots_hold_the_page_at_an_action_and_after_it_settles(self, live, site, tmp_path):
        live.dispatch("open", {"url": _page(site, "/", SAVE_HTML)})
        live.dispatch("record", {"output": str(tmp_path / "actions.json"), "snapshots": True})
        live.dispatch("click", {"selector": "button"})
        time.sleep(1)
        result = live.dispatch("stop_record", {})
        assert result["snapshots"] == str(tmp_path / "actions.snapshots.json")
        assert [a.keys() - {"t"} for a in json.loads((tmp_path / "actions.json").read_text())] == [{"click"}]
        snapshots = json.loads((tmp_path / "actions.snapshots.json").read_text())
        [click] = result["actions"]
        assert '"Save"' in _state_at(snapshots, click["t"])
        assert "Saved" not in _state_at(snapshots, click["t"])
        assert "Saved" in snapshots[-1]["tree"]
        assert not any("Recording" in s["tree"] for s in snapshots)

    def test_scrolling_is_snapshotted(self, live, site, tmp_path):
        html = "<div style='height:3000px'>Top</div><h2>End</h2>"
        live.dispatch("open", {"url": _page(site, "/", html)})
        live.dispatch("record", {"output": str(tmp_path / "actions.json"), "snapshots": True})
        live.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(1)
        live.dispatch("stop_record", {})
        snapshots = json.loads((tmp_path / "actions.snapshots.json").read_text())
        assert "End" not in snapshots[0]["tree"]
        assert "End" in snapshots[-1]["tree"]

    def test_constant_change_is_snapshotted_at_most_once_a_second(self, live, site, tmp_path):
        html = "<h1 id=n>0</h1><script>setInterval(() => n.textContent++, 50)</script>"
        live.dispatch("open", {"url": _page(site, "/", html)})
        live.dispatch("record", {"output": str(tmp_path / "actions.json"), "snapshots": True})
        time.sleep(3)
        live.dispatch("stop_record", {})
        snapshots = json.loads((tmp_path / "actions.snapshots.json").read_text())
        assert 3 <= len(snapshots) <= 5

    def test_snapshots_need_an_output(self, live, site):
        live.dispatch("open", {"url": _page(site, "/", "<p>page</p>")})
        assert "--output" in live.dispatch("record", {"snapshots": True})["error"]

    def test_recording_survives_a_page_load_by_the_user(self, live, site, tmp_path):
        url = _page(site, "/b", "<button>There</button>")
        live.dispatch("open", {"url": _page(site, "/a", f"<a href='{url}'>Next</a>")})
        live.dispatch("record", {"output": str(tmp_path / "actions.json"), "snapshots": True})
        with live.page.expect_navigation():
            live.page.evaluate("document.querySelector('a').click()")
        live.page.evaluate("document.querySelector('button').click()")
        result = live.dispatch("stop_record", {})
        assert [a.get("click") for a in result["actions"]] == ['text="Next"', 'text="There"']
        trees = [s["tree"] for s in json.loads((tmp_path / "actions.snapshots.json").read_text())]
        assert any("There" in t for t in trees)

    def test_idle_server_drains_the_page(self, live, site):
        live.dispatch("open", {"url": _page(site, "/", "<button>Go</button>")})
        live.dispatch("record", {})
        live.page.evaluate("document.querySelector('button').click()")
        with patch.object(mod, "DRAIN_SECONDS", 0):
            live.service_actions()
        assert [a["click"] for a in live._accumulated_actions] == ['text="Go"']


class TestResizeCommand:
    """resize command should change viewport without restarting session."""

    def _make_server(self):
        page = MagicMock()
        page.url = "http://localhost:8000/"
        page.title.return_value = "Test"
        context = MagicMock()
        browser = MagicMock()
        pw = MagicMock()
        server = SessionServer(0, pw, browser, context, page, (1280, 720))
        return server, page, context, browser, pw

    def test_resize_reports_measured_viewport(self):
        server, page, *_ = self._make_server()
        measured = {"width": 412, "height": 900, "dpr": 2}
        page.evaluate.side_effect = lambda js, *a: measured if js == mod.VIEWPORT_JS else {"tree": "", "focus": "none"}
        result = server.dispatch("resize", {"width": 412, "height": 915})
        page.set_viewport_size.assert_called_once_with({"width": 412, "height": 915})
        assert result["viewport"] == measured

    def test_resize_updates_stored_viewport(self):
        server, page, *_ = self._make_server()
        assert server.viewport == (1280, 720)
        server.dispatch("resize", {"width": 375, "height": 812})
        assert server.viewport == (375, 812)

    def test_resize_preserves_page(self):
        """Resize should not create a new page or context."""
        server, page, context, browser, *_ = self._make_server()
        server.dispatch("resize", {"width": 412, "height": 915})
        browser.new_context.assert_not_called()
        context.new_page.assert_not_called()

    def test_status_reports_measured_viewport(self):
        server, page, *_ = self._make_server()
        page.evaluate.return_value = {"width": 1440, "height": 838, "dpr": 2}
        result = server.dispatch("status", {})
        page.evaluate.assert_called_once_with(mod.VIEWPORT_JS)
        assert result["viewport"] == {"width": 1440, "height": 838, "dpr": 2}


class TestResizeCLI:
    """CLI resize subcommand should exist and route correctly."""

    def test_resize_subcommand_exists(self):
        with (
            patch.object(mod.sys, "argv", ["drive-browser.py", "resize", "--help"]),
            pytest.raises(SystemExit) as exc_info,
        ):
            main()
        assert exc_info.value.code == 0

    def test_resize_routes_to_send_command(self):
        with (
            patch.object(
                mod, "_send_command", return_value={"viewport": {"width": 412, "height": 915, "dpr": 1}}
            ) as mock_send,
            patch.object(
                mod.sys,
                "argv",
                ["drive-browser.py", "resize", "--session", "s1", "--width", "412", "--height", "915"],
            ),
        ):
            main()
        mock_send.assert_called_once_with("s1", "resize", width=412, height=915, scope=None, snapshot="full")


class TestFormatViewport:
    def test_matching_viewport(self):
        assert mod._format_viewport({"width": 1366, "height": 900, "dpr": 1}, 1366, 900) == "Viewport: 1366x900 @ DPR 1"

    def test_mismatch_names_requested_size(self):
        line = mod._format_viewport({"width": 1440, "height": 838, "dpr": 2}, 1366, 900)
        assert line == "Viewport: 1440x838 @ DPR 2 (requested 1366x900)"


class TestEnhancedScroll:
    """scroll command should support container targeting and pixel offsets."""

    def _make_server(self):
        page = MagicMock()
        page.url = "http://localhost:8000/"
        page.title.return_value = "Test"
        context = MagicMock()
        browser = MagicMock()
        pw = MagicMock()
        server = SessionServer(0, pw, browser, context, page, (1280, 720))
        return server, page, context, browser, pw

    def test_scroll_element_into_view_unchanged(self):
        """Default scroll behavior (positional selector only) should be preserved."""
        server, page, *_ = self._make_server()
        result = server.dispatch("scroll", {"selector": "#footer"})
        page.locator.assert_called_once_with("#footer")
        page.locator.return_value.scroll_into_view_if_needed.assert_called_once()
        assert result["scrolled"] == "#footer"

    def test_scroll_container_with_top(self):
        """--container with --top should set scrollTop on the container."""
        server, page, *_ = self._make_server()
        result = server.dispatch("scroll", {"container": ".wrapper", "top": 1600})
        page.locator.assert_called_once_with(".wrapper")
        page.locator.return_value.evaluate.assert_called_once()
        js_code = page.locator.return_value.evaluate.call_args[0][0]
        assert "scrollTop" in js_code
        assert result["scrolled"] == ".wrapper"
        assert result["top"] == 1600

    def test_scroll_container_with_by(self):
        """--container with --by should increment scrollTop."""
        server, page, *_ = self._make_server()
        result = server.dispatch("scroll", {"container": ".wrapper", "by": 500})
        page.locator.assert_called_once_with(".wrapper")
        page.locator.return_value.evaluate.assert_called_once()
        js_code = page.locator.return_value.evaluate.call_args[0][0]
        assert "scrollTop" in js_code
        assert result["scrolled"] == ".wrapper"
        assert result["by"] == 500

    def test_scroll_container_default_to_top_zero(self):
        """--container without --top or --by should scroll to top."""
        server, page, *_ = self._make_server()
        result = server.dispatch("scroll", {"container": ".wrapper"})
        page.locator.assert_called_once_with(".wrapper")
        page.locator.return_value.evaluate.assert_called_once()
        assert result["top"] == 0


class TestEnhancedScrollCLI:
    """CLI scroll command should support --container, --top, --by flags."""

    def test_scroll_container_top_routes_correctly(self):
        with (
            patch.object(mod, "_send_command", return_value={"scrolled": ".wrapper", "top": 1600}) as mock_send,
            patch.object(
                mod.sys,
                "argv",
                ["drive-browser.py", "scroll", "--session", "s1", "--container", ".wrapper", "--top", "1600"],
            ),
        ):
            main()
        mock_send.assert_called_once_with(
            "s1",
            "scroll",
            container=".wrapper",
            top=1600,
            by=None,
            wheel=None,
            selector=None,
            frame=None,
            scope=None,
            snapshot="full",
        )

    def test_scroll_container_by_routes_correctly(self):
        with (
            patch.object(mod, "_send_command", return_value={"scrolled": ".wrapper", "by": 500}) as mock_send,
            patch.object(
                mod.sys,
                "argv",
                ["drive-browser.py", "scroll", "--session", "s1", "--container", ".wrapper", "--by", "500"],
            ),
        ):
            main()
        mock_send.assert_called_once_with(
            "s1",
            "scroll",
            container=".wrapper",
            top=None,
            by=500,
            wheel=None,
            selector=None,
            frame=None,
            scope=None,
            snapshot="full",
        )

    def test_scroll_element_routes_correctly(self):
        with (
            patch.object(mod, "_send_command", return_value={"scrolled": "#footer"}) as mock_send,
            patch.object(mod.sys, "argv", ["drive-browser.py", "scroll", "--session", "s1", "#footer"]),
        ):
            main()
        mock_send.assert_called_once_with(
            "s1",
            "scroll",
            container=None,
            top=None,
            by=None,
            wheel=None,
            selector="#footer",
            frame=None,
            scope=None,
            snapshot="full",
        )


class TestOpenTimeout:
    """open command should support configurable timeout and no-wait-for-idle."""

    def _make_server(self):
        page = MagicMock()
        page.url = "http://localhost:8000/"
        page.title.return_value = "Test"
        context = MagicMock()
        browser = MagicMock()
        pw = MagicMock()
        server = SessionServer(0, pw, browser, context, page, (1280, 720))
        return server, page, context, browser, pw

    def test_open_default_waits_for_networkidle(self):
        """Default open should wait for networkidle (existing behavior)."""
        server, page, *_ = self._make_server()
        server.dispatch("open", {"url": "http://localhost:8000/"})
        page.goto.assert_called_once_with("http://localhost:8000/")
        page.wait_for_load_state.assert_called_once_with("networkidle")

    def test_open_with_custom_timeout(self):
        """open with timeout should pass it to goto."""
        server, page, *_ = self._make_server()
        server.dispatch("open", {"url": "http://localhost:8000/", "timeout": 60000})
        page.goto.assert_called_once_with("http://localhost:8000/", timeout=60000)

    def test_open_no_wait_for_idle(self):
        """open with no_wait_for_idle should use domcontentloaded instead of networkidle."""
        server, page, *_ = self._make_server()
        server.dispatch("open", {"url": "http://localhost:8000/", "no_wait_for_idle": True})
        page.wait_for_load_state.assert_called_once_with("domcontentloaded")

    def test_open_timeout_and_no_wait_together(self):
        """Both flags can be used together."""
        server, page, *_ = self._make_server()
        server.dispatch("open", {"url": "http://localhost:8000/", "timeout": 60000, "no_wait_for_idle": True})
        page.goto.assert_called_once_with("http://localhost:8000/", timeout=60000)
        page.wait_for_load_state.assert_called_once_with("domcontentloaded")


class TestOpenTimeoutCLI:
    """CLI open command should support --timeout and --no-wait-for-idle."""

    def test_open_with_timeout(self):
        with (
            patch.object(mod, "_send_command", return_value={"url": "http://localhost/"}) as mock_send,
            patch.object(
                mod.sys,
                "argv",
                ["drive-browser.py", "open", "--session", "s1", "--timeout", "60000", "http://localhost/"],
            ),
        ):
            main()
        mock_send.assert_called_once_with(
            "s1", "open", url="http://localhost/", timeout=60000, no_wait_for_idle=False, scope=None, snapshot="full"
        )

    def test_open_with_no_wait_for_idle(self):
        with (
            patch.object(mod, "_send_command", return_value={"url": "http://localhost/"}) as mock_send,
            patch.object(
                mod.sys,
                "argv",
                ["drive-browser.py", "open", "--session", "s1", "--no-wait-for-idle", "http://localhost/"],
            ),
        ):
            main()
        mock_send.assert_called_once_with(
            "s1", "open", url="http://localhost/", timeout=None, no_wait_for_idle=True, scope=None, snapshot="full"
        )


class TestReload:
    def test_reload_drops_js_edits_that_open_on_a_hash_url_keeps(self, live, site):
        url = _page(site, "/learn/", "<p id='p'>served</p>") + "#/topics"
        live.dispatch("open", {"url": url})
        live.dispatch("js", {"expression": "document.getElementById('p').textContent = 'edited'"})
        live.dispatch("open", {"url": url})
        assert live.dispatch("text", {"selector": "#p"})["text"] == "edited"
        assert live.dispatch("reload", {"snapshot": "none"}) == {"url": url}
        assert live.dispatch("text", {"selector": "#p"})["text"] == "served"

    def test_reload_routes_load_options(self):
        argv = ["drive-browser.py", "reload", "--session", "s1", "--no-wait-for-idle", "--snapshot", "diff"]
        with (
            patch.object(mod, "_send_command", return_value={"url": "http://localhost/"}) as mock_send,
            patch.object(mod.sys, "argv", argv),
        ):
            main()
        mock_send.assert_called_once_with(
            "s1", "reload", timeout=None, no_wait_for_idle=True, scope=None, snapshot="diff"
        )


def test_snapshot_text_hint_matches_only_the_exact_label(live, site):
    snapshot = live.dispatch(
        "open", {"url": _page(site, "/", "<button>Generate log</button><button>Generate</button>")}
    )["snapshot"]
    hint = next(line.split("-> ")[1] for line in snapshot.splitlines() if '[button] "Generate" ' in line)
    assert hint == 'text="Generate"'
    live.dispatch("click", {"selector": hint, "native": True})
    assert live.dispatch("js", {"expression": "document.activeElement.textContent"})["result"] == "Generate"


def test_snapshot_hint_skips_a_shared_testid(live, site):
    links = "<a data-testid='nav' href='#a'>Maths</a><a data-testid='nav' href='#b'>Science</a>"
    snapshot = live.dispatch("open", {"url": _page(site, "/", links)})["snapshot"]
    assert '[link] "Science" -> text="Science"' in snapshot


def test_snapshot_lists_a_transparent_checkbox_by_its_label(live, site):
    body = "<label><input type='checkbox' style='opacity:0'> Show hints</label>"
    snapshot = live.dispatch("open", {"url": _page(site, "/", body)})["snapshot"]
    assert '[checkbox] "Show hints" -> text="Show hints"' in snapshot


class TestFailedSelector:
    @pytest.mark.parametrize(
        "command, args",
        [
            ("click", {"timeout": 100}),
            ("click", {"timeout": 100, "native": True}),
            ("fill", {"timeout": 100, "value": "x"}),
            ("hover", {"timeout": 100}),
            ("wait", {"timeout": 100}),
        ],
    )
    def test_error_carries_the_whole_snapshot(self, live, site, command, args):
        live.dispatch("open", {"url": _page(site, "/", "<main><button>Save</button></main>")})
        result = live.dispatch(command, {"selector": "#gone", "snapshot": "none", "scope": "#gone", **args})
        assert "Timeout 100ms exceeded" in result["error"]
        assert '[button] "Save" -> text="Save"' in result["snapshot"]

    def test_ambiguous_click_carries_the_snapshot(self, live, site):
        live.dispatch("open", {"url": _page(site, "/", "<button>Edit</button><button>Edit</button>")})
        result = live.dispatch("click", {"selector": "button", "snapshot": "none"})
        assert "strict mode violation" in result["error"]
        assert result["snapshot"].count('[button] "Edit"') == 2

    def test_error_in_a_frame_carries_that_frame_s_snapshot(self, live, site):
        _page(site, "/inner", "<button>Inner</button>")
        url = _page(site, "/", "<button>Outer</button><iframe name='box' src='/inner'></iframe>")
        live.dispatch("open", {"url": url})
        result = live.dispatch("click", {"selector": "#gone", "frame": "box", "timeout": 100})
        assert "Inner" in result["snapshot"]
        assert "Outer" not in result["snapshot"]

    def test_tap_honours_timeout(self, chromium, site):
        pw, browser = chromium
        context = browser.new_context(has_touch=True)
        server = SessionServer(0, pw, browser, context, context.new_page(), (1280, 720), has_touch=True)
        try:
            server.dispatch("open", {"url": _page(site, "/", "<button>Save</button>")})
            result = server.dispatch("tap", {"selector": "#gone", "timeout": 100})
            assert "Timeout 100ms exceeded" in result["error"]
        finally:
            server.server_close()
            context.close()

    def test_timeout_routes_from_the_command_line_and_batch(self):
        for argv, stdin in (
            (["click", "--session", "s1", "--timeout", "900", "#b"], ""),
            (["batch", "--session", "s1"], "click #b --timeout 900\n"),
        ):
            with (
                patch.object(mod, "_send_command", return_value={"clicked": "#b"}) as mock_send,
                patch.object(mod.sys, "argv", ["drive-browser.py", *argv]),
                patch.object(mod.sys, "stdin", io.StringIO(stdin)),
            ):
                main()
            assert mock_send.call_args.kwargs["timeout"] == 900


class TestWait:
    def test_several_visible_matches(self, live, site):
        live.dispatch("open", {"url": _page(site, "/", "<p>Question</p><p>Question</p>")})
        result = live.dispatch("wait", {"selector": 'text="Question"', "timeout": 1000, "snapshot": "none"})
        assert result == {"visible": 'text="Question"'}

    def test_visible_match_after_a_hidden_one(self, live, site):
        live.dispatch("open", {"url": _page(site, "/", "<p hidden>Question</p><p>Question</p>")})
        result = live.dispatch("wait", {"selector": "p", "timeout": 1000, "snapshot": "none"})
        assert result == {"visible": "p"}

    def test_hidden_waits_for_every_match(self, live, site):
        live.dispatch("open", {"url": _page(site, "/", "<p hidden>Loading</p><p id='b'>Loading</p>")})
        args = {"selector": "p", "hidden": True, "snapshot": "none"}
        assert "Timeout 100ms exceeded" in live.dispatch("wait", {**args, "timeout": 100})["error"]
        live.dispatch("js", {"expression": "setTimeout(() => { b.hidden = true }, 200)"})
        assert live.dispatch("wait", {**args, "timeout": 2000}) == {"hidden": "p"}


# KDS UiPopover opens on Space's keyup and attaches its Escape listener in a setTimeout(0).
POPOVER_HTML = """
<button id='b'>Menu</button><div id='pop' hidden>open</div>
<script>
const pop = document.getElementById('pop');
function esc(e) { if (e.key === 'Escape') pop.hidden = true; }
document.getElementById('b').addEventListener('keyup', e => {
  if (e.key !== ' ') return;
  pop.hidden = false;
  setTimeout(() => document.addEventListener('keydown', esc), 0);
});
</script>
"""


def test_press_lets_a_key_s_timers_run_before_the_next_key(live, site):
    url = _page(site, "/", POPOVER_HTML)
    for _ in range(5):
        live.dispatch("open", {"url": url})
        live.dispatch("js", {"expression": "document.getElementById('b').focus()"})
        live.dispatch("press", {"keys": ["Space", "Escape"], "snapshot": "none"})
        assert live.dispatch("js", {"expression": "document.getElementById('pop').hidden"})["result"] is True


RECORD_EVENTS_JS = """
<script>
window.seen = [];
for (const type of ['pointerdown', 'pointermove', 'pointerup', 'touchstart', 'wheel', 'focus']) {
  document.addEventListener(type, e => seen.push([type, e.isTrusted, e.target.id || null]), true);
}
</script>
"""


class TestUserInput:
    def _seen(self, server, *types):
        return [e for e in server.dispatch("js", {"expression": "seen"})["result"] if e[0] in types]

    def test_click_does_not_move_focus_but_native_click_does(self, live, site):
        live.dispatch("open", {"url": _page(site, "/", "<button id='b'>B</button>")})
        live.dispatch("click", {"selector": "#b"})
        assert live.dispatch("js", {"expression": "document.activeElement.id"})["result"] == ""
        live.dispatch("click", {"selector": "#b", "native": True})
        assert live.dispatch("js", {"expression": "document.activeElement.id"})["result"] == "b"

    def test_drag_moves_a_trusted_pointer_in_steps(self, live, site):
        html = "<div id='a' style='height:40px'>A</div><div id='b' style='height:40px;margin-top:200px'>B</div>"
        live.dispatch("open", {"url": _page(site, "/", html + RECORD_EVENTS_JS)})
        result = live.dispatch("drag", {"source": "#a", "target": "#b", "snapshot": "none"})
        assert result == {"dragged": "#a", "to": "#b"}
        events = self._seen(live, "pointerdown", "pointermove", "pointerup")
        down = events.index(["pointerdown", True, "a"])
        moves = events[down + 1 : -1]
        assert len(moves) >= mod.DRAG_STEPS
        assert all(trusted for _, trusted, _ in moves)
        assert events[-1] == ["pointerup", True, "b"]

    def test_wheel_scrolls_the_page_with_a_trusted_wheel_event(self, live, site):
        live.dispatch("open", {"url": _page(site, "/", "<div style='height:5000px'></div>" + RECORD_EVENTS_JS)})
        result = live.dispatch("scroll", {"wheel": 400, "snapshot": "none"})
        assert result == {"wheel": 400, "at": None}
        assert live.dispatch("js", {"expression": "scrollY"})["result"] == 400
        assert self._seen(live, "wheel")[0][1] is True

    def test_wheel_over_a_container_scrolls_it(self, live, site):
        html = "<div id='list' style='height:200px;overflow:auto'><div style='height:2000px'></div></div>"
        live.dispatch("open", {"url": _page(site, "/", html + "<div style='height:5000px'></div>")})
        live.dispatch("scroll", {"container": "#list", "wheel": 300, "snapshot": "none"})
        assert live.dispatch("js", {"expression": "[list.scrollTop, scrollY]"})["result"] == [300, 0]

    def test_tap_needs_touch(self, live):
        assert live.dispatch("tap", {"selector": "#b"}) == {"error": "tap needs a session started with --touch"}

    def test_tap_touches_in_a_touch_session(self, chromium, site):
        pw, browser = chromium
        context = browser.new_context(has_touch=True)
        server = SessionServer(0, pw, browser, context, context.new_page(), (1280, 720), has_touch=True)
        try:
            server.dispatch("open", {"url": _page(site, "/", "<button id='b'>B</button>" + RECORD_EVENTS_JS)})
            assert server.dispatch("tap", {"selector": "#b", "snapshot": "none"}) == {"tapped": "#b"}
            assert self._seen(server, "touchstart") == [["touchstart", True, "b"]]
        finally:
            server.server_close()
            context.close()

    def test_ignoring_hide_scrollbars_shows_them(self, chromium, site):
        url = _page(site, "/", "<div style='height:5000px'></div>")
        widths = []
        for options in ({}, {"ignore_default_args": ["--hide-scrollbars"]}):
            browser = chromium[0].chromium.launch(**options)
            page = browser.new_page()
            page.goto(url)
            widths.append(page.evaluate("innerWidth - document.documentElement.clientWidth"))
            browser.close()
        assert widths[0] == 0
        assert widths[1] > 0

    def test_input_commands_route(self):
        lines = "drag #a #b --frame content\ntap #b --snapshot none\nscroll --container #list --wheel 300\n"
        with (
            patch.object(mod, "_send_command", return_value={}) as mock_send,
            patch.object(mod.sys, "argv", ["drive-browser.py", "batch", "--session", "s1"]),
            patch.object(mod.sys, "stdin", io.StringIO(lines)),
        ):
            main()
        assert mock_send.call_args_list == [
            (("s1", "drag"), {"source": "#a", "target": "#b", "frame": "content"}),
            (("s1", "tap"), {"selector": "#b", "snapshot": "none"}),
            (("s1", "scroll"), {"container": "#list", "wheel": 300}),
        ]
        argv = ["drive-browser.py", "drag", "--session", "s1", "#a", "#b"]
        with (
            patch.object(mod, "_send_command", return_value={"dragged": "#a", "to": "#b"}) as mock_send,
            patch.object(mod.sys, "argv", argv),
        ):
            main()
        mock_send.assert_called_once_with(
            "s1", "drag", source="#a", target="#b", frame=None, scope=None, snapshot="full"
        )


def test_console_returns_messages_logged_after_the_last_command(live, site):
    live.dispatch("open", {"url": _page(site, "/", "<p>page</p>")})
    live.dispatch("js", {"expression": "setTimeout(() => console.log('late'), 50)"})
    time.sleep(0.3)
    assert [m["text"] for m in live.dispatch("console", {})["console"]] == ["late"]


TWO_STEP_LOGIN = """
<form onsubmit="event.preventDefault(); if (pw.value === 'right') document.body.innerHTML = '<p>home</p>'">
  <input name="username">
  <button type="button" class="login-btn" onclick="setTimeout(() => { step2.hidden = false }, 1200)">Next</button>
  <div id="step2" hidden><input type="password" id="pw"><button type="submit">Sign in</button></div>
</form>
"""


class TestAuth:
    @pytest.fixture(autouse=True)
    def short_timeout(self, monkeypatch):
        monkeypatch.setattr(mod, "AUTH_TIMEOUT_MS", 2000)

    def _auth(self, live, url, password="right"):
        return live.dispatch("auth", {"auth_url": url, "username": "u", "password": password, "snapshot": "none"})

    def test_two_step_waits_for_the_password_field(self, live, site):
        url = _page(site, "/login", TWO_STEP_LOGIN)
        assert self._auth(live, url) == {"authenticated": url}
        assert live.dispatch("text", {"selector": "p"})["text"] == "home"

    def test_form_still_shown_after_submit_errors(self, live, site):
        url = _page(site, "/login", TWO_STEP_LOGIN)
        assert "sign-in form still shown" in self._auth(live, url, password="wrong")["error"]

    def test_missing_field_is_named(self, live, site):
        url = _page(site, "/login", "<p>maintenance</p>")
        assert "no username field" in self._auth(live, url)["error"]


class TestBatchCommand:
    """batch command should execute commands from stdin sequentially."""

    def test_batch_subcommand_exists(self):
        with (
            patch.object(mod.sys, "argv", ["drive-browser.py", "batch", "--help"]),
            pytest.raises(SystemExit) as exc_info,
        ):
            main()
        assert exc_info.value.code == 0

    def test_batch_executes_commands_sequentially(self):
        """Batch should call _send_command for each line."""
        input_lines = "click #btn\nscreenshot --output shot.png\n"
        results = [
            {"clicked": "#btn"},
            {"screenshot": "shot.png", "url": "http://localhost/", "title": "T", "console": []},
        ]
        call_count = [0]

        def fake_send(sid, cmd, **kwargs):
            result = results[call_count[0]]
            call_count[0] += 1
            return result

        import io

        with (
            patch.object(mod, "_send_command", side_effect=fake_send) as mock_send,
            patch.object(mod.sys, "argv", ["drive-browser.py", "batch", "--session", "s1"]),
            patch.object(mod.sys, "stdin", io.StringIO(input_lines)),
        ):
            main()

        assert mock_send.call_count == 2
        mock_send.assert_any_call("s1", "click", selector="#btn")
        mock_send.assert_any_call("s1", "screenshot", output=os.path.abspath("shot.png"))

    def test_batch_wait_sleeps(self):
        """wait <ms> should sleep on the client side, not send a command."""
        input_lines = "wait 500\n"
        import io

        with (
            patch.object(mod, "_send_command") as mock_send,
            patch.object(mod.time, "sleep") as mock_sleep,
            patch.object(mod.sys, "argv", ["drive-browser.py", "batch", "--session", "s1"]),
            patch.object(mod.sys, "stdin", io.StringIO(input_lines)),
        ):
            main()

        mock_send.assert_not_called()
        mock_sleep.assert_called_once_with(0.5)

    def test_batch_skips_blank_lines_and_comments(self):
        """Blank lines and # comments should be skipped."""
        input_lines = "\n# This is a comment\nclick #btn\n\n"
        import io

        with (
            patch.object(mod, "_send_command", return_value={"clicked": "#btn"}) as mock_send,
            patch.object(mod.sys, "argv", ["drive-browser.py", "batch", "--session", "s1"]),
            patch.object(mod.sys, "stdin", io.StringIO(input_lines)),
        ):
            main()

        mock_send.assert_called_once()

    def test_batch_quoted_values(self):
        """Values with spaces should be handled via shlex quoting."""
        input_lines = 'fill #search "hello world"\n'
        import io

        with (
            patch.object(mod, "_send_command", return_value={"filled": "#search"}) as mock_send,
            patch.object(mod.sys, "argv", ["drive-browser.py", "batch", "--session", "s1"]),
            patch.object(mod.sys, "stdin", io.StringIO(input_lines)),
        ):
            main()

        mock_send.assert_called_once_with("s1", "fill", selector="#search", value="hello world")

    def test_batch_frame_flags(self):
        input_lines = "scroll #footer --frame content\njs --all-frames window.API\nframes\n"
        import io

        with (
            patch.object(mod, "_send_command", return_value={}) as mock_send,
            patch.object(mod.sys, "argv", ["drive-browser.py", "batch", "--session", "s1"]),
            patch.object(mod.sys, "stdin", io.StringIO(input_lines)),
        ):
            main()

        assert mock_send.call_args_list == [
            (("s1", "scroll"), {"selector": "#footer", "frame": "content"}),
            (("s1", "js"), {"all_frames": True, "expression": "window.API"}),
            (("s1", "frames"), {}),
        ]

    def test_batch_press_sequence_and_snapshot_flags(self):
        input_lines = (
            "press Tab Tab Enter --snapshot focus\nclick #b --scope .menu --snapshot diff\nconsole --level error\n"
            "reload --no-wait-for-idle\n"
        )
        import io

        with (
            patch.object(mod, "_send_command", return_value={}) as mock_send,
            patch.object(mod.sys, "argv", ["drive-browser.py", "batch", "--session", "s1"]),
            patch.object(mod.sys, "stdin", io.StringIO(input_lines)),
        ):
            main()

        assert mock_send.call_args_list == [
            (("s1", "press"), {"keys": ["Tab", "Tab", "Enter"], "snapshot": "focus"}),
            (("s1", "click"), {"selector": "#b", "scope": ".menu", "snapshot": "diff"}),
            (("s1", "console"), {"level": "error"}),
            (("s1", "reload"), {"no_wait_for_idle": True}),
        ]
