import importlib.machinery
import importlib.util
import json
import urllib.error
from pathlib import Path
from unittest.mock import MagicMock
from unittest.mock import patch

import pytest

# Import the script as a module (same pattern as test_extract_pr_media.py)
_script = Path(__file__).resolve().parent.parent / "capture-ui.py"
_loader = importlib.machinery.SourceFileLoader("capture_ui", str(_script))
_spec = importlib.util.spec_from_loader("capture_ui", _loader)
mod = importlib.util.module_from_spec(_spec)
_loader.exec_module(mod)

execute_actions = mod.execute_actions
main = mod.main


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
        page.click.assert_any_call("#btn")
        page.goto.assert_called_once_with("http://localhost:8000/other")
        page.click.assert_any_call("#btn2")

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


class TestActionsFile:
    """--actions-file flag should load actions from a JSON file."""

    def test_capture_with_actions_file(self, tmp_path):
        actions_file = tmp_path / "actions.json"
        actions_file.write_text('[{"click": "#btn"}, {"wait": 500}]')

        with (
            patch.object(mod, "capture") as mock_capture,
            patch.object(
                mod.sys,
                "argv",
                ["capture-ui.py", "capture", "http://localhost:8000/", "--actions-file", str(actions_file)],
            ),
        ):
            mock_capture.return_value = {"screenshot": "test.png", "console": [], "url": "http://localhost:8000/"}
            main()

        mock_capture.assert_called_once()
        kwargs = mock_capture.call_args
        actions_arg = kwargs[1].get("actions") or kwargs[0][1] if len(kwargs[0]) > 1 else kwargs[1].get("actions")
        assert actions_arg == [{"click": "#btn"}, {"wait": 500}]

    def test_video_with_actions_file(self, tmp_path):
        actions_file = tmp_path / "actions.json"
        actions_file.write_text('[{"click": "#play"}]')

        with (
            patch.object(mod, "capture_video") as mock_video,
            patch.object(
                mod.sys,
                "argv",
                ["capture-ui.py", "video", "http://localhost:8000/", "--actions-file", str(actions_file)],
            ),
        ):
            mock_video.return_value = "recording.webm"
            main()

        mock_video.assert_called_once()
        kwargs = mock_video.call_args
        actions_arg = kwargs[1].get("actions") or kwargs[0][1] if len(kwargs[0]) > 1 else kwargs[1].get("actions")
        assert actions_arg == [{"click": "#play"}]

    def test_actions_file_overrides_inline_actions(self, tmp_path):
        """When both --actions-file and --actions are provided, file wins."""
        actions_file = tmp_path / "actions.json"
        actions_file.write_text('[{"click": "#from-file"}]')

        with (
            patch.object(mod, "capture") as mock_capture,
            patch.object(
                mod.sys,
                "argv",
                [
                    "capture-ui.py",
                    "capture",
                    "http://localhost:8000/",
                    "--actions-file",
                    str(actions_file),
                    "--actions",
                    '[{"click": "#from-inline"}]',
                ],
            ),
        ):
            mock_capture.return_value = {"screenshot": "test.png", "console": [], "url": "http://localhost:8000/"}
            main()

        kwargs = mock_capture.call_args
        actions_arg = kwargs[1].get("actions") or kwargs[0][1] if len(kwargs[0]) > 1 else kwargs[1].get("actions")
        assert actions_arg == [{"click": "#from-file"}]

    def test_actions_file_not_found_exits(self, tmp_path):
        with (
            patch.object(
                mod.sys,
                "argv",
                ["capture-ui.py", "capture", "http://localhost:8000/", "--actions-file", "/nonexistent/file.json"],
            ),
            pytest.raises(SystemExit),
        ):
            main()

    def test_actions_file_rejects_non_list_json(self, tmp_path):
        """Actions file containing a JSON object (not array) should exit with error."""
        actions_file = tmp_path / "actions.json"
        actions_file.write_text('{"click": "#btn"}')

        with (
            patch.object(
                mod.sys,
                "argv",
                ["capture-ui.py", "capture", "http://localhost:8000/", "--actions-file", str(actions_file)],
            ),
            pytest.raises(SystemExit),
        ):
            main()


class TestMalformedJson:
    """Malformed JSON in --actions-file or --actions should exit cleanly, not raise raw JSONDecodeError."""

    def test_actions_file_malformed_json_exits(self, tmp_path):
        """Actions file with syntactically broken JSON should exit with error."""
        actions_file = tmp_path / "actions.json"
        actions_file.write_text("{broken json")

        with (
            patch.object(
                mod.sys,
                "argv",
                ["capture-ui.py", "capture", "http://localhost:8000/", "--actions-file", str(actions_file)],
            ),
            pytest.raises(SystemExit),
        ):
            main()

    def test_inline_actions_malformed_json_exits(self):
        """Inline --actions with broken JSON should exit with error, not raise raw JSONDecodeError."""
        args = MagicMock()
        args.actions = "{broken"
        args.actions_file = None

        with pytest.raises(SystemExit):
            load_actions(args)

    def test_actions_file_malformed_json_prints_helpful_message(self, tmp_path, capsys):
        """Error message should mention 'invalid JSON', not show raw traceback."""
        actions_file = tmp_path / "actions.json"
        actions_file.write_text("[{broken")

        with (
            patch.object(
                mod.sys,
                "argv",
                ["capture-ui.py", "capture", "http://localhost:8000/", "--actions-file", str(actions_file)],
            ),
            pytest.raises(SystemExit),
        ):
            main()

        captured = capsys.readouterr()
        assert "invalid json" in captured.err.lower() or "invalid json" in captured.out.lower()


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
            patch.object(mod.sys, "argv", ["capture-ui.py", "detect-servers"]),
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
            patch.object(mod.sys, "argv", ["capture-ui.py", "detect-servers"]),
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
            patch.object(mod.sys, "argv", ["capture-ui.py", "detect-servers"]),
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
            patch.object(mod.sys, "argv", ["capture-ui.py", "detect-servers"]),
            patch("builtins.print", side_effect=lambda *a, **kw: stdout_lines.append(str(a[0]) if a else "")),
        ):
            main()

        output = "\n".join(stdout_lines)
        result = json.loads(output)
        assert isinstance(result, list)
        assert any(s["port"] == 8000 for s in result)


class TestRecordCommand:
    """record command should be registered as a subcommand."""

    def test_record_subcommand_exists(self):
        """Parser should accept 'record' as a subcommand without error."""
        with (
            patch.object(mod.sys, "argv", ["capture-ui.py", "record", "--help"]),
            pytest.raises(SystemExit) as exc_info,
        ):
            main()
        # --help exits with 0
        assert exc_info.value.code == 0

    def test_record_accepts_output_flag(self):
        """record should accept --output flag."""
        with (
            patch.object(
                mod.sys,
                "argv",
                ["capture-ui.py", "record", "http://localhost:8000/", "--output", "actions.json"],
            ),
            patch.object(mod, "record") as mock_record,
        ):
            mock_record.return_value = "actions.json"
            main()

        mock_record.assert_called_once()

    def test_record_accepts_auth_flags(self):
        """record should accept auth flags."""
        with (
            patch.object(
                mod.sys,
                "argv",
                [
                    "capture-ui.py",
                    "record",
                    "http://localhost:8000/",
                    "--auth-url",
                    "http://localhost:8000/login/",
                    "--username",
                    "admin",
                    "--password",
                    "secret",
                ],
            ),
            patch.object(mod, "record") as mock_record,
        ):
            mock_record.return_value = "actions.json"
            main()

        kwargs = mock_record.call_args
        assert kwargs[1].get("auth_url") == "http://localhost:8000/login/" or "http://localhost:8000/login/" in str(
            kwargs
        )


load_actions = mod.load_actions


class TestInlineActionsValidation:
    """Inline --actions should be validated as a JSON list, same as --actions-file."""

    def _make_args(self, actions=None, actions_file=None):
        """Create a mock args object with actions and actions_file attributes."""
        args = MagicMock()
        args.actions = actions
        args.actions_file = actions_file
        return args

    def test_inline_actions_dict_exits_with_error(self):
        """--actions '{"click": "#btn"}' (a dict, not list) should exit with error."""
        args = self._make_args(actions='{"click": "#btn"}')
        with pytest.raises(SystemExit):
            load_actions(args)

    def test_inline_actions_string_exits_with_error(self):
        """--actions '"just a string"' should exit with error."""
        args = self._make_args(actions='"just a string"')
        with pytest.raises(SystemExit):
            load_actions(args)

    def test_inline_actions_valid_list_passes(self):
        """--actions '[{"click": "#btn"}]' (a list) should work normally."""
        args = self._make_args(actions='[{"click": "#btn"}]')
        result = load_actions(args)
        assert result == [{"click": "#btn"}]

    def test_no_actions_returns_none(self):
        """When neither --actions nor --actions-file is provided, return None."""
        args = self._make_args(actions=None, actions_file=None)
        assert load_actions(args) is None

    def test_inline_actions_number_exits_with_error(self):
        """--actions '42' should exit with error."""
        args = self._make_args(actions="42")
        with pytest.raises(SystemExit):
            load_actions(args)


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
        # The known actions should still execute
        page.click.assert_called_once_with("#btn")
        page.wait_for_timeout.assert_called_once_with(100)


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


class TestRecordNavigationDedup:
    """record() should use a single source of navigation detection, not dual."""

    def test_record_does_not_use_framenavigated(self):
        """record() should not register a framenavigated handler.

        Having both Python-side framenavigated and JS-side MutationObserver
        causes race-condition duplicates. Navigation detection should be
        consolidated to JS-side only.
        """
        import inspect

        source = inspect.getsource(mod.record)
        assert "framenavigated" not in source


class TestRecordExceptionHandling:
    """record() should only catch known Playwright errors during shutdown.

    Bare `except Exception: pass` hides real bugs. Only Playwright's own
    Error (e.g., "Target closed", "Browser closed") should be swallowed
    during the cleanup phase. Unexpected exceptions must propagate.
    """

    def _make_playwright_mocks(self):
        """Create mock Playwright objects wired together for record()."""
        page = MagicMock()
        context = MagicMock()
        browser = MagicMock()
        playwright_cm = MagicMock()

        # Wire up: playwright -> browser -> context -> page
        playwright_cm.chromium.launch.return_value = browser
        browser.new_context.return_value = context
        context.new_page.return_value = page

        return playwright_cm, browser, context, page

    def test_unexpected_error_in_wait_for_event_propagates(self):
        """A non-Playwright exception in wait_for_event should NOT be caught."""
        pw, browser, context, page = self._make_playwright_mocks()
        page.wait_for_event.side_effect = RuntimeError("unexpected crash")

        with (
            patch.object(mod, "sync_playwright") as mock_pw,
            pytest.raises(RuntimeError, match="unexpected crash"),
        ):
            mock_pw.return_value.__enter__ = MagicMock(return_value=pw)
            mock_pw.return_value.__exit__ = MagicMock(return_value=False)
            mod.record("http://localhost:8000/")

    def test_unexpected_error_in_context_close_propagates(self):
        """A non-Playwright exception in context.close() should NOT be caught."""
        pw, browser, context, page = self._make_playwright_mocks()
        context.close.side_effect = RuntimeError("context boom")

        with (
            patch.object(mod, "sync_playwright") as mock_pw,
            pytest.raises(RuntimeError, match="context boom"),
        ):
            mock_pw.return_value.__enter__ = MagicMock(return_value=pw)
            mock_pw.return_value.__exit__ = MagicMock(return_value=False)
            mod.record("http://localhost:8000/")

    def test_unexpected_error_in_browser_close_propagates(self):
        """A non-Playwright exception in browser.close() should NOT be caught."""
        pw, browser, context, page = self._make_playwright_mocks()
        browser.close.side_effect = RuntimeError("browser boom")

        with (
            patch.object(mod, "sync_playwright") as mock_pw,
            pytest.raises(RuntimeError, match="browser boom"),
        ):
            mock_pw.return_value.__enter__ = MagicMock(return_value=pw)
            mock_pw.return_value.__exit__ = MagicMock(return_value=False)
            mod.record("http://localhost:8000/")

    def test_playwright_error_in_shutdown_is_caught(self):
        """Playwright Error (e.g., Target closed) during shutdown should be caught."""
        from playwright.sync_api import Error as PlaywrightError

        pw, browser, context, page = self._make_playwright_mocks()
        page.wait_for_event.side_effect = PlaywrightError("Target closed")
        context.close.side_effect = PlaywrightError("Browser closed")
        browser.close.side_effect = PlaywrightError("Browser closed")

        with patch.object(mod, "sync_playwright") as mock_pw:
            mock_pw.return_value.__enter__ = MagicMock(return_value=pw)
            mock_pw.return_value.__exit__ = MagicMock(return_value=False)
            # Should NOT raise
            result = mod.record("http://localhost:8000/")

        assert result is not None  # Actions file was saved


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
            patch.object(mod.sys, "argv", ["capture-ui.py", "detect-servers", "--ports", "9999,4444"]),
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
            patch.object(mod.sys, "argv", ["capture-ui.py", "detect-servers", "--ports", "1234,5678"]),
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
