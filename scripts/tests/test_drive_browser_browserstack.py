import importlib.machinery
import importlib.util
import json
from pathlib import Path
from unittest.mock import MagicMock
from unittest.mock import patch

import pytest
from playwright.sync_api import sync_playwright
from selenium.webdriver.common.keys import Keys

_script = Path(__file__).resolve().parent.parent / "drive-browser.py"
_loader = importlib.machinery.SourceFileLoader("drive_browser", str(_script))
_spec = importlib.util.spec_from_loader("drive_browser", _loader)
mod = importlib.util.module_from_spec(_spec)
_loader.exec_module(mod)


def _offer(os, os_version, browser, version):
    return {
        "os": os,
        "os_version": os_version,
        "browser": browser,
        "browser_version": version,
        "device": None,
        "real_mobile": None,
    }


@pytest.fixture(autouse=True)
def own_tunnel(monkeypatch):
    monkeypatch.delenv("BROWSERSTACK_LOCAL_IDENTIFIER", raising=False)


BROWSERS = [
    _offer("Windows", "7", "chrome", "49.0"),
    _offer("Windows", "10", "chrome", "49.0"),
    _offer("Windows", "10", "chrome", "120.0"),
    _offer("Windows", "11", "chrome", "120.0"),
    _offer("Windows", "11", "chrome", "121.0 beta"),
    _offer("OS X", "Sonoma", "chrome", "120.0"),
    _offer("OS X", "High Sierra", "safari", "11.1"),
    _offer("OS X", "Mojave", "safari", "12.1"),
    _offer("Windows", "10", "firefox", "52.0"),
    _offer("Windows", "10", "edge", "120.0"),
    {**_offer("ios", "16", "iphone", None), "device": "iPhone 14", "real_mobile": True},
]


def _device(os, os_version, browser, device):
    return {**_offer(os, os_version, browser, None), "device": device, "real_mobile": True}


DEVICES = [
    *BROWSERS,
    _device("android", "12.0", "android", "Google Pixel 7"),
    _device("android", "13.0", "android", "Google Pixel 7"),
    _device("android", "13.0", "samsung", "Samsung Galaxy S23"),
    _device("android", "13.0", "android", "Samsung Galaxy S23"),
    _device("ios", "17", "iphone", "iPhone 15"),
    _device("ios", "17", "chromium", "iPhone 15"),
    _device("ios", "17", "ipad", "iPad Pro 13 2024"),
]


class TestResolveDevice:
    def test_android_defaults_to_chrome_on_newest_os(self):
        assert mod.resolve_device("Google Pixel 7", None, None, DEVICES) == (
            "chrome",
            "Google Pixel 7",
            "android",
            "13.0",
        )

    def test_ios_defaults_to_safari(self):
        assert mod.resolve_device("iPad Pro 13 2024", None, None, DEVICES).browser == "safari"

    def test_name_is_case_insensitive(self):
        assert mod.resolve_device("samsung galaxy s23", "samsung", None, DEVICES).device == "Samsung Galaxy S23"

    def test_os_version_filter(self):
        assert mod.resolve_device("Google Pixel 7", None, "12.0", DEVICES).os_version == "12.0"

    def test_unoffered_os_version_names_offered(self):
        with pytest.raises(ValueError, match="Google Pixel 7 on android 12.0, 13.0 only"):
            mod.resolve_device("Google Pixel 7", None, "14.0", DEVICES)

    def test_unknown_device_lists_devices(self):
        with pytest.raises(
            ValueError, match="no device 'Nokia 3310'; it offers Google Pixel 7, Samsung Galaxy S23, iPad"
        ):
            mod.resolve_device("Nokia 3310", None, None, DEVICES)

    def test_browser_the_device_lacks(self):
        with pytest.raises(ValueError, match="no samsung on iPhone 15"):
            mod.resolve_device("iPhone 15", "samsung", None, DEVICES)


class TestDeviceCapabilities:
    def _caps(self, target):
        return mod.browserstack_capabilities(("user", "key"), "tunnel-1", "s", target)

    def test_names_device_and_tunnel(self):
        caps = self._caps(mod.RemoteDevice("chrome", "Google Pixel 7", "android", "13.0"))
        assert caps["browserName"] == "chrome"
        options = caps["bstack:options"]
        assert (options["deviceName"], options["osVersion"], options["realMobile"]) == (
            "Google Pixel 7",
            "13.0",
            "true",
        )
        assert options["localIdentifier"] == "tunnel-1"
        assert "browserVersion" not in caps and "resolution" not in options and "goog:loggingPrefs" not in caps

    def test_chrome_on_ios_is_chromium(self):
        assert self._caps(mod.RemoteDevice("chrome", "iPhone 15", "ios", "17"))["browserName"] == "chromium"


class TestResolveBrowserstack:
    def test_old_chrome_picks_newest_windows_offering_it(self):
        assert mod.resolve_browserstack("chrome", "49", None, None, BROWSERS) == ("chrome", "49.0", "Windows", "10")

    def test_no_version_picks_newest_stable(self):
        assert mod.resolve_browserstack("chrome", None, None, None, BROWSERS) == ("chrome", "120.0", "Windows", "11")

    def test_safari_finds_its_macos(self):
        assert mod.resolve_browserstack("safari", "11", None, None, BROWSERS) == (
            "safari",
            "11.1",
            "OS X",
            "High Sierra",
        )

    def test_os_filter_is_case_insensitive(self):
        assert mod.resolve_browserstack("chrome", "120", "os x", None, BROWSERS).os_version == "Sonoma"

    def test_os_version_filter(self):
        assert mod.resolve_browserstack("chrome", "120", "Windows", "10", BROWSERS).os_version == "10"

    def test_unoffered_version_names_neighbours(self):
        with pytest.raises(ValueError, match=r"no chrome 50.*nearest are 49.0 and 120.0"):
            mod.resolve_browserstack("chrome", "50", None, None, BROWSERS)

    def test_unoffered_platform(self):
        with pytest.raises(ValueError, match="no safari on Windows"):
            mod.resolve_browserstack("safari", None, "Windows", None, BROWSERS)


class TestCapabilities:
    def _caps(self, engine="chrome", credentials=("user", "key")):
        return mod.browserstack_capabilities(
            credentials, "tunnel-1", "s", mod.RemoteBrowser(engine, "49.0", "Windows", "10")
        )

    def test_names_browser_platform_and_tunnel(self):
        caps = self._caps()
        assert caps["browserName"] == "Chrome"
        assert caps["browserVersion"] == "49.0"
        options = caps["bstack:options"]
        assert (options["os"], options["osVersion"]) == ("Windows", "10")
        assert (options["userName"], options["accessKey"]) == ("user", "key")
        assert options["local"] == "true"
        assert options["localIdentifier"] == "tunnel-1"
        assert options["idleTimeout"] == 300

    def test_chrome_enables_browser_log(self):
        assert self._caps()["goog:loggingPrefs"] == {"browser": "ALL"}

    def test_safari_has_no_log_prefs(self):
        assert "goog:loggingPrefs" not in self._caps("safari")

    def test_shared_tunnel_sends_no_credentials(self):
        options = self._caps(credentials=None)["bstack:options"]
        assert "userName" not in options and "accessKey" not in options
        assert options["localIdentifier"] == "tunnel-1"


def test_credentials_missing_explain_setup(monkeypatch):
    monkeypatch.delenv("BROWSERSTACK_USERNAME", raising=False)
    monkeypatch.setenv("BROWSERSTACK_ACCESS_KEY", "k")
    with pytest.raises(ValueError, match="BROWSERSTACK_USERNAME and BROWSERSTACK_ACCESS_KEY"):
        mod.browserstack_credentials()


def test_shared_tunnel_ignores_credentials(monkeypatch):
    monkeypatch.setenv("BROWSERSTACK_LOCAL_IDENTIFIER", "agent-tunnel")
    monkeypatch.setenv("BROWSERSTACK_USERNAME", "placeholder")
    monkeypatch.delenv("BROWSERSTACK_ACCESS_KEY", raising=False)
    assert mod.browserstack_credentials() is None


class TestBrowserstackApi:
    @pytest.fixture
    def sent(self, monkeypatch):
        requests = []

        def urlopen(req, timeout):
            requests.append(req)
            return _Status([])

        monkeypatch.setattr(mod.urllib.request, "urlopen", urlopen)
        return requests

    def test_credentials_become_basic_auth(self, sent):
        mod._browserstack_api("browsers.json", ("user", "key"))
        assert sent[0].get_header("Authorization") == "Basic dXNlcjprZXk="

    def test_no_credentials_sends_no_auth(self, sent):
        mod._browserstack_api("browsers.json", None)
        assert sent[0].get_header("Authorization") is None


class TestServeTunnel:
    @pytest.fixture
    def serve(self, tmp_path, monkeypatch):
        from selenium import webdriver

        monkeypatch.setattr(mod, "SESSIONS_DIR", tmp_path)
        monkeypatch.setenv("BROWSERSTACK_USERNAME", "user")
        monkeypatch.setenv("BROWSERSTACK_ACCESS_KEY", "key")
        start_tunnel = MagicMock()
        remote = MagicMock()
        monkeypatch.setattr(mod, "_start_tunnel", start_tunnel)
        monkeypatch.setattr(webdriver, "Remote", remote)
        monkeypatch.setattr(mod, "_launched_version", lambda driver, engine: "49.0")
        monkeypatch.setattr(mod, "_fit_viewport", MagicMock())
        monkeypatch.setattr(mod, "_browserstack_api", MagicMock())
        monkeypatch.setattr(mod, "BrowserStackServer", lambda port, connect: connect() and MagicMock())

        def run():
            mod._serve_browserstack("s", 0, 1280, 720, mod.RemoteBrowser("chrome", "49.0", "Windows", "10"))
            options = remote.call_args.kwargs["options"].to_capabilities()["bstack:options"]
            return start_tunnel, remote.call_args.kwargs["command_executor"], options

        return run

    def test_starts_its_own_tunnel(self, serve):
        start_tunnel, _, options = serve()
        assert start_tunnel.call_args.args[0] == "key"
        assert options["localIdentifier"] == start_tunnel.call_args.args[1]

    def test_shared_tunnel_is_used_without_credentials(self, serve, monkeypatch):
        monkeypatch.setenv("BROWSERSTACK_LOCAL_IDENTIFIER", "agent-tunnel")
        start_tunnel, hub, options = serve()
        start_tunnel.assert_not_called()
        assert hub == "https://hub-cloud.browserstack.com/wd/hub"
        assert options["localIdentifier"] == "agent-tunnel"
        assert "accessKey" not in options
        mod._browserstack_api.assert_called_once()
        assert mod._browserstack_api.call_args.args[1] is None


class TestSeleniumKeys:
    def test_named_key(self):
        assert mod.selenium_keys("ArrowDown", jsonwire=False) == [Keys.ARROW_DOWN]

    def test_character(self):
        assert mod.selenium_keys("a", jsonwire=False) == ["a"]

    def test_jsonwire_combo_releases_modifiers(self):
        assert mod.selenium_keys("Shift+Tab", jsonwire=True) == [Keys.SHIFT, Keys.TAB, Keys.NULL]

    def test_w3c_combo_sends_no_null(self):
        assert mod.selenium_keys("Shift+Tab", jsonwire=False) == [Keys.SHIFT, Keys.TAB]

    def test_plus_key(self):
        assert mod.selenium_keys("Control++", jsonwire=True) == [Keys.CONTROL, "+", Keys.NULL]

    def test_unknown_key(self):
        with pytest.raises(ValueError, match="Unknown key"):
            mod.selenium_keys("Hyper", jsonwire=False)


class _Status:
    def __init__(self, body):
        self._body = json.dumps(body).encode()

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


@pytest.fixture
def spawn(tmp_path, monkeypatch):
    monkeypatch.setattr(mod, "SESSIONS_DIR", tmp_path / "sessions")
    monkeypatch.setattr(mod, "_worktree", lambda: tmp_path)
    monkeypatch.setattr(mod.platform, "system", lambda: "Linux")
    monkeypatch.setattr(mod.platform, "machine", lambda: "x86_64")
    monkeypatch.setattr(mod.shutil, "which", lambda name: "/usr/bin/uv")
    monkeypatch.setenv("BROWSERSTACK_USERNAME", "user")
    monkeypatch.setenv("BROWSERSTACK_ACCESS_KEY", "key")
    monkeypatch.setattr(mod, "_browserstack_api", lambda path, credentials: BROWSERS)
    popen = MagicMock()
    popen.return_value.pid = 4321
    popen.return_value.poll.return_value = None
    monkeypatch.setattr(mod.subprocess, "Popen", popen)
    browser = {
        "engine": "chrome",
        "version": "49.0.2623.75",
        "os": "Windows",
        "os_version": "10",
        "backend": "browserstack",
        "session_url": "https://automate.browserstack.com/builds/b/sessions/abc",
    }
    status = {"viewport": {"width": 1280, "height": 720, "dpr": 1}, "browser": browser}
    monkeypatch.setattr(mod.urllib.request, "urlopen", lambda *a, **k: _Status(status))
    return popen


def _serve_args(popen):
    cmd = popen.call_args.args[0]
    return {
        flag: cmd[cmd.index(flag) + 1] for flag in ("--browser", "--remote", "--expect-version", "--os", "--os-version")
    }


class TestRouting:
    def test_branded_browser_runs_on_browserstack(self, spawn):
        mod.session_start("s", port=19876, browser="chrome", version="49")
        assert spawn.call_args.args[0][0] == mod.sys.executable
        assert _serve_args(spawn) == {
            "--browser": "chrome",
            "--remote": "browserstack",
            "--expect-version": "49.0",
            "--os": "Windows",
            "--os-version": "10",
        }

    def test_firefox_without_local_build_falls_back_to_browserstack(self, spawn):
        mod.session_start("s", port=19876, browser="firefox", version="52")
        assert _serve_args(spawn)["--remote"] == "browserstack"

    def test_firefox_with_local_build_stays_local(self, spawn):
        mod.session_start("s", port=19876, browser="firefox", version="91")
        assert "--remote" not in spawn.call_args.args[0]

    def test_remote_flag_forces_firefox_to_browserstack(self, spawn):
        mod.session_start("s", port=19876, browser="firefox", version="52", remote="browserstack")
        assert _serve_args(spawn)["--remote"] == "browserstack"

    def test_os_implies_browserstack(self, spawn):
        mod.session_start("s", port=19876, browser="firefox", os_name="Windows")
        assert _serve_args(spawn)["--remote"] == "browserstack"

    @pytest.mark.parametrize("engine", ["chromium", "webkit"])
    def test_local_engines_never_go_remote(self, spawn, capsys, engine):
        with pytest.raises(SystemExit):
            mod.session_start("s", port=19876, browser=engine, remote="browserstack")
        spawn.assert_not_called()
        assert "runs locally only" in capsys.readouterr().err

    def test_missing_local_version_points_at_branded_browser(self, spawn, capsys):
        with pytest.raises(SystemExit):
            mod.session_start("s", port=19876, browser="chromium", version="95")
        assert "--browser chrome" in capsys.readouterr().err

    def test_firefox_fallback_without_credentials_reports_both(self, spawn, monkeypatch, capsys):
        monkeypatch.delenv("BROWSERSTACK_ACCESS_KEY")
        with pytest.raises(SystemExit):
            mod.session_start("s", port=19876, browser="firefox", version="52")
        err = capsys.readouterr().err
        assert "oldest is 91" in err and "BROWSERSTACK_ACCESS_KEY" in err
        spawn.assert_not_called()

    def test_shared_tunnel_starts_without_credentials(self, spawn, monkeypatch):
        monkeypatch.setenv("BROWSERSTACK_LOCAL_IDENTIFIER", "agent-tunnel")
        monkeypatch.delenv("BROWSERSTACK_ACCESS_KEY")
        mod.session_start("s", port=19876, browser="chrome", version="49")
        assert _serve_args(spawn)["--browser"] == "chrome"

    def test_headful_is_accepted(self, spawn):
        mod.session_start("s", port=19876, browser="chrome", version="49", headful=True)
        assert _serve_args(spawn)["--remote"] == "browserstack"

    def test_start_prints_platform_and_session_url(self, spawn, capsys):
        mod.session_start("s", port=19876, browser="chrome", version="49")
        out = capsys.readouterr().out
        assert "Browser: chrome 49.0.2623.75 on Windows 10 (BrowserStack)" in out
        assert "https://automate.browserstack.com/builds/b/sessions/abc" in out


class TestDeviceRouting:
    @pytest.fixture
    def device_spawn(self, spawn, monkeypatch):
        monkeypatch.setattr(mod, "_browserstack_api", lambda path, credentials: DEVICES)
        browser = {
            "engine": "chrome",
            "version": "152.0.0.0",
            "os": "android",
            "os_version": "13.0",
            "device": "Google Pixel 7",
            "backend": "browserstack",
            "session_url": "https://automate.browserstack.com/builds/b/sessions/dev",
        }
        status = {"viewport": {"width": 411, "height": 789, "dpr": 2.625}, "browser": browser}
        monkeypatch.setattr(mod.urllib.request, "urlopen", lambda *a, **k: _Status(status))
        return spawn

    def test_device_runs_on_browserstack(self, device_spawn):
        mod.session_start("s", port=19876, device="Google Pixel 7")
        cmd = device_spawn.call_args.args[0]
        assert cmd[cmd.index("--device") + 1] == "Google Pixel 7"
        assert cmd[cmd.index("--browser") + 1] == "chrome"
        assert (cmd[cmd.index("--os") + 1], cmd[cmd.index("--os-version") + 1]) == ("android", "13.0")
        assert "--expect-version" not in cmd

    def test_start_prints_device_and_its_own_viewport(self, device_spawn, capsys):
        mod.session_start("s", port=19876, device="Google Pixel 7")
        out = capsys.readouterr().out
        assert "Viewport: 411x789 @ DPR 2.625\n" in out
        assert "Browser: chrome 152.0.0.0 on Google Pixel 7, android 13.0 (BrowserStack)" in out

    @pytest.mark.parametrize(
        ("options", "error"),
        [
            ({"browser": "chrome", "version": "120"}, "drop --version and --os"),
            ({"os_name": "android"}, "drop --version and --os"),
            ({"browser": "edge"}, "edge does not run on BrowserStack devices"),
        ],
    )
    def test_device_refuses_desktop_options(self, device_spawn, capsys, options, error):
        with pytest.raises(SystemExit):
            mod.session_start("s", port=19876, device="Google Pixel 7", **options)
        assert error in capsys.readouterr().err
        device_spawn.assert_not_called()

    def test_samsung_needs_a_device(self, device_spawn, capsys):
        with pytest.raises(SystemExit):
            mod.session_start("s", port=19876, browser="samsung")
        assert "add --device" in capsys.readouterr().err

    @pytest.mark.parametrize(
        ("options", "error"),
        [
            ({"device": "Google Pixel 7", "touch": True}, "--touch needs a local browser"),
            ({"browser": "chrome", "touch": True}, "--touch needs a local browser"),
            ({"device": "Google Pixel 7", "show_scrollbars": True}, "--show-scrollbars needs --browser chromium"),
        ],
    )
    def test_local_input_options_are_refused(self, device_spawn, capsys, options, error):
        with pytest.raises(SystemExit):
            mod.session_start("s", port=19876, **options)
        assert error in capsys.readouterr().err
        device_spawn.assert_not_called()


def test_start_parses_remote_flags():
    argv = [
        "drive-browser.py",
        "start",
        "--session",
        "x",
        "--browser",
        "safari",
        "--os",
        "OS X",
        "--os-version",
        "High Sierra",
    ]
    with patch.object(mod, "session_start") as mock_start, patch.object(mod.sys, "argv", argv):
        mod.main()
    kwargs = mock_start.call_args.kwargs
    assert (kwargs["browser"], kwargs["os_name"], kwargs["os_version"]) == ("safari", "OS X", "High Sierra")


INFO = {"engine": "chrome", "version": "49.0", "session_url": "https://automate.browserstack.com/s/abc"}


@pytest.fixture
def driver():
    d = MagicMock()
    d.current_url = "http://localhost:8000/"
    d.title = "Home"
    d.capabilities = {"browserVersion": "120.0"}
    d.execute.side_effect = Exception("no log endpoint")
    d.execute_script.return_value = "[]"
    d.find_elements.return_value = [MagicMock()]
    return d


@pytest.fixture
def server(driver):
    s = mod.BrowserStackServer(0, lambda: (driver, INFO))
    yield s
    s.server_close()


class TestBrowserStackServer:
    @pytest.mark.parametrize("command", ["a11y", "drag", "tap"])
    def test_unsupported_command(self, server, command):
        assert server.dispatch(command, {}) == {"error": f"{command} is not supported on the BrowserStack backend"}

    def test_unsupported_option(self, server):
        result = server.dispatch("click", {"selector": "#a", "frame": "content"})
        assert result == {"error": "--frame is not supported on the BrowserStack backend"}

    def test_open_returns_page_instead_of_snapshot(self, server, driver):
        result = server.dispatch("open", {"url": "http://localhost:8000/"})
        driver.get.assert_called_once_with("http://localhost:8000/")
        assert result == {"url": "http://localhost:8000/", "page": {"url": "http://localhost:8000/", "title": "Home"}}

    def test_reload_refreshes(self, server, driver):
        result = server.dispatch("reload", {})
        driver.refresh.assert_called_once_with()
        assert result == {"url": "http://localhost:8000/", "page": {"url": "http://localhost:8000/", "title": "Home"}}

    def test_click_finds_by_css(self, server, driver):
        server.dispatch("click", {"selector": "#save"})
        driver.find_elements.assert_called_once_with("css selector", "#save")
        driver.find_elements.return_value[0].click.assert_called_once()

    @pytest.mark.parametrize("command, args", [("click", {}), ("fill", {"value": "x"})])
    def test_missing_element_errors_after_timeout(self, server, driver, command, args):
        driver.find_elements.return_value = []
        result = server.dispatch(command, {"selector": "#save", "timeout": 0, **args})
        assert result == {"error": "No element matches '#save' after 0 ms"}

    def test_playwright_selector_is_rejected(self, server):
        assert "CSS selectors only" in server.dispatch("click", {"selector": "text=Save"})["error"]

    def test_press_sends_to_focused_element_and_reports_focus(self, server, driver):
        focused = MagicMock()
        scripts = {"return document.activeElement;": focused, mod.FOCUS_ES5_JS: 'button#ok "OK"'}
        driver.execute_script.side_effect = lambda script, *args: scripts.get(script, "[]")
        result = server.dispatch("press", {"keys": ["Shift+Tab"]})
        focused.send_keys.assert_called_once_with(Keys.SHIFT, Keys.TAB)
        assert result["steps"] == [{"key": "Shift+Tab", "focus": 'button#ok "OK"'}]

    def test_press_releases_modifiers_on_jsonwire(self, server, driver):
        driver.capabilities = {"version": "49.0"}
        focused = MagicMock()
        scripts = {"return document.activeElement;": focused}
        driver.execute_script.side_effect = lambda script, *args: scripts.get(script, "[]")
        server.dispatch("press", {"keys": ["Shift+Tab"]})
        focused.send_keys.assert_called_once_with(Keys.SHIFT, Keys.TAB, Keys.NULL)

    def test_js_evaluates_expression(self, server, driver):
        driver.execute_script.return_value = "2"
        assert server.dispatch("js", {"expression": "1 + 1"}) == {"result": 2}
        assert driver.execute_script.call_args.args[1] == "1 + 1"

    def test_stop_returns_session_url(self, server, monkeypatch):
        monkeypatch.setattr(mod.threading, "Thread", MagicMock())
        assert server.dispatch("stop", {})["session_url"] == INFO["session_url"]

    def test_status_reports_browser(self, server, driver):
        driver.execute_script.return_value = json.dumps({"width": 1280, "height": 720, "dpr": 1})
        result = server.dispatch("status", {})
        assert result["browser"] == INFO
        assert result["viewport"] == {"width": 1280, "height": 720, "dpr": 1}


class _PageElement:
    """Follows WebDriver's Element Clear and Element Send Keys on a Playwright handle."""

    def __init__(self, page, handle):
        self.page = page
        self.handle = handle

    def clear(self):
        self.handle.evaluate(
            """el => {
                el.focus();
                if (el.isContentEditable) el.innerHTML = '';
                else el.value = '';
                el.dispatchEvent(new Event('change', {bubbles: true}));
                el.blur();
            }"""
        )

    def send_keys(self, value):
        self.handle.evaluate(
            """el => {
                if (document.activeElement === el) return;
                el.focus();
                if (el.setSelectionRange && el.type !== 'number') el.setSelectionRange(el.value.length, el.value.length);
            }"""
        )
        self.page.keyboard.type(value)


FILL_PAGE = """
<input id="rerenders" value="old">
<input id="plain" value="old">
<input id="number" type="number" value="12">
<textarea id="area">old</textarea>
<div id="editable" contenteditable>old</div>
<script>
  var model = 'old', input = document.getElementById('rerenders');
  input.addEventListener('input', function () { model = input.value; });
  input.addEventListener('blur', function () { input.value = model; });
</script>
"""


@pytest.fixture(scope="module")
def chromium():
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception:
            mod._ensure_browser("chromium")
            browser = pw.chromium.launch()
        yield browser
        browser.close()


class TestFill:
    @pytest.fixture
    def page(self, chromium, driver):
        page = chromium.new_page()
        page.set_content(FILL_PAGE)
        driver.find_elements.side_effect = lambda by, selector: [
            _PageElement(page, handle) for handle in page.query_selector_all(selector)
        ]
        driver.execute_script.side_effect = lambda script, *args: page.evaluate(
            "([script, args]) => new Function(script).apply(null, args)",
            [script, [arg.handle if isinstance(arg, _PageElement) else arg for arg in args]],
        )
        yield page
        page.close()

    @pytest.mark.parametrize("value", ["new", ""])
    def test_input_that_rerenders_on_blur(self, server, page, value):
        assert "error" not in server.dispatch("fill", {"selector": "#rerenders", "value": value})
        assert page.input_value("#rerenders") == value
        assert page.evaluate("model") == value

    @pytest.mark.parametrize("selector, value", [("#plain", "new"), ("#number", "34"), ("#area", "new")])
    def test_other_fields(self, server, page, selector, value):
        assert "error" not in server.dispatch("fill", {"selector": selector, "value": value})
        assert page.input_value(selector) == value

    def test_contenteditable(self, server, page):
        assert "error" not in server.dispatch("fill", {"selector": "#editable", "value": "new"})
        assert page.inner_text("#editable") == "new"


class TestSessionRestart:
    @pytest.fixture
    def fresh(self):
        d = MagicMock()
        d.current_url = "http://localhost:8000/"
        d.title = "Home"
        d.execute.side_effect = Exception("no log endpoint")
        d.execute_script.return_value = "[]"
        d.find_elements.return_value = [MagicMock()]
        return d

    @pytest.fixture
    def server(self, driver, fresh):
        from selenium.common.exceptions import WebDriverException

        sessions = iter([(driver, INFO), (fresh, {**INFO, "session_url": "https://bs/new"})])
        s = mod.BrowserStackServer(0, lambda: next(sessions))
        driver.find_elements.side_effect = WebDriverException("Session not started or terminated")
        yield s
        s.server_close()

    def test_expired_session_reopens_last_url_and_retries(self, server, driver, fresh):
        server.last_url = "http://localhost:8000/learn/"
        result = server.dispatch("click", {"selector": "#save"})
        fresh.get.assert_called_once_with("http://localhost:8000/learn/")
        fresh.find_elements.return_value[0].click.assert_called_once()
        assert result["restarted"] == {"url": "http://localhost:8000/learn/", "session_url": "https://bs/new"}
        assert server.dispatch("status", {})["browser"]["session_url"] == "https://bs/new"

    def test_other_errors_do_not_restart(self, server, driver, fresh):
        from selenium.common.exceptions import WebDriverException

        driver.find_elements.side_effect = WebDriverException("stale element")
        assert server.dispatch("click", {"selector": "#save"}) == {"error": "Message: stale element\n"}
        fresh.get.assert_not_called()


def test_restart_is_reported_on_stderr(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(mod, "SESSIONS_DIR", tmp_path / "sessions")
    mod._save_state("s", 4321, 19876)
    monkeypatch.setattr(mod, "_is_process_alive", lambda pid: True)
    restarted = {"url": "http://localhost:8000/learn/", "session_url": "https://bs/new"}
    monkeypatch.setattr(mod.urllib.request, "urlopen", lambda *a, **k: _Status({"result": 2, "restarted": restarted}))
    assert mod._send_command("s", "js", expression="1 + 1") == {"result": 2}
    err = capsys.readouterr().err
    assert "restarted at http://localhost:8000/learn/" in err
    assert "BrowserStack session: https://bs/new" in err


class TestBrowserStackConsole:
    def test_shim_buffer_is_drained(self, server, driver):
        driver.execute_script.return_value = json.dumps([{"type": "error", "text": "boom"}])
        assert server.dispatch("console", {})["console"] == [{"type": "error", "text": "boom"}]

    def test_driver_log_is_used_when_available(self, driver):
        driver.execute.side_effect = None
        driver.execute.return_value = {
            "value": [{"level": "SEVERE", "message": "http://localhost/app.js 3:7 Uncaught Error: boom"}]
        }
        s = mod.BrowserStackServer(0, lambda: (driver, INFO))
        try:
            result = s.dispatch("console", {})
        finally:
            s.server_close()
        assert result["console"] == [{"type": "error", "text": "http://localhost/app.js 3:7 Uncaught Error: boom"}]
        driver.execute_script.assert_not_called()

    def test_ios_device_uses_shim_despite_empty_driver_log(self, driver):
        driver.execute.side_effect = None
        driver.execute.return_value = {"value": []}
        driver.execute_script.return_value = json.dumps([{"type": "error", "text": "boom"}])
        s = mod.BrowserStackServer(0, lambda: (driver, {**INFO, "os": "ios", "device": "iPhone 15"}))
        try:
            assert s.dispatch("console", {})["console"] == [{"type": "error", "text": "boom"}]
        finally:
            s.server_close()

    def test_navigation_reinstalls_shim(self, server, driver):
        server.dispatch("open", {"url": "http://localhost:8000/"})
        assert driver.execute_script.call_args.args[0] == mod.CONSOLE_SHIM_JS


class TestSwipe:
    @pytest.fixture
    def device_server(self, driver):
        driver.execute.side_effect = None
        driver.execute_script.return_value = json.dumps([[200, 600], [200, 400]])
        s = mod.BrowserStackServer(0, lambda: (driver, {**INFO, "os": "android", "device": "Google Pixel 7"}))
        yield s
        s.server_close()

    def test_drags_a_touch_pointer_from_the_element(self, device_server, driver):
        result = device_server.dispatch("swipe", {"selector": "#pane", "dy": -200})
        assert result["swiped"] == {"from": [200, 600], "to": [200, 400]}
        script_args = driver.execute_script.call_args_list[0].args
        assert script_args[1:] == (driver.find_elements.return_value[0], 0, -200)
        actions = driver.execute.call_args.args[1]["actions"][0]
        assert actions["parameters"] == {"pointerType": "touch"}
        moves = [(a["type"], a.get("x"), a.get("y")) for a in actions["actions"]]
        assert moves == [
            ("pointerMove", 200, 600),
            ("pointerDown", None, None),
            ("pointerMove", 200, 400),
            ("pointerUp", None, None),
        ]

    def test_desktop_session_refuses(self, server):
        assert server.dispatch("swipe", {"dy": -200}) == {"error": mod.SWIPE_NEEDS_DEVICE}


class TestDeviceVersion:
    @pytest.mark.parametrize(
        ("engine", "agent", "version"),
        [
            ("chrome", "Mozilla/5.0 (Linux; Android 10; K) Chrome/152.0.0.0 Mobile Safari/537.36", "152.0.0.0"),
            ("chrome", "Mozilla/5.0 (iPhone) CriOS/137.0.7151.107 Mobile/15E148 Safari/604.1", "137.0.7151.107"),
            ("samsung", "Mozilla/5.0 (Linux) SamsungBrowser/30.0 Chrome/143.0.0.0 Mobile", "30.0"),
            ("safari", "Mozilla/5.0 (iPhone) Version/17.4 Mobile/15E148 Safari/604.1", "17.4"),
        ],
    )
    def test_reads_user_agent(self, driver, engine, agent, version):
        driver.execute_script.return_value = agent
        assert mod._device_version(driver, engine) == version


class TestLaunchedVersion:
    def test_safari_reads_user_agent_not_webkit_build(self, driver):
        driver.capabilities = {"version": "13605.3.8"}
        driver.execute_script.return_value = "Mozilla/5.0 (Macintosh) Version/11.1.2 Safari/605.1.15"
        assert mod._launched_version(driver, "safari") == "11.1.2"

    def test_jsonwire_chrome_reads_version(self, driver):
        driver.capabilities = {"version": "49.0.2623.75"}
        assert mod._launched_version(driver, "chrome") == "49.0.2623.75"


def test_window_size_falls_back_to_jsonwire(driver):
    from selenium.common.exceptions import WebDriverException

    driver.set_window_size.side_effect = WebDriverException("POST /window/rect")
    driver.execute.side_effect = None
    mod._set_window_size(driver, 1024, 700)
    driver.execute.assert_called_once_with(
        "legacySetWindowSize", {"windowHandle": "current", "width": 1024, "height": 700}
    )


def test_stop_prints_session_url(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(mod, "SESSIONS_DIR", tmp_path / "sessions")
    mod._save_state("s", 4321, 19876)
    monkeypatch.setattr(mod, "_is_process_alive", MagicMock(side_effect=[True, False, False]))
    monkeypatch.setattr(
        mod.urllib.request, "urlopen", lambda *a, **k: _Status({"stopped": True, "session_url": "https://bs/abc"})
    )
    mod.session_stop("s")
    assert "BrowserStack session: https://bs/abc" in capsys.readouterr().out
