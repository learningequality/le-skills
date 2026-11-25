import importlib.machinery
import importlib.util
from pathlib import Path

_script = Path(__file__).resolve().parent.parent / "update-browser-releases.py"
_loader = importlib.machinery.SourceFileLoader("update_browser_releases", str(_script))
_spec = importlib.util.spec_from_loader("update_browser_releases", _loader)
mod = importlib.util.module_from_spec(_spec)
_loader.exec_module(mod)


def _files(*times):
    return [{"upload_time_iso_8601": t} for t in times]


class TestNewReleases:
    def test_only_releases_after_last_in_numeric_order(self):
        pypi = {
            "1.9.0": _files("2026-01-01T00:00:00Z"),
            "1.65.2": _files("2026-11-14T00:00:00Z"),
            "1.66.0": _files("2026-12-01T00:00:00Z"),
            "1.100.0": _files("2027-06-01T00:00:00Z"),
        }
        assert [r for r, _ in mod.new_releases(pypi, "1.65.2")] == ["1.66.0", "1.100.0"]

    def test_date_is_earliest_upload_day(self):
        pypi = {"1.66.0": _files("2026-12-02T01:00:00Z", "2026-12-01T23:00:00Z")}
        assert mod.new_releases(pypi, "1.65.2") == [("1.66.0", "2026-12-01")]

    def test_skips_prereleases_and_releases_without_files(self):
        pypi = {"1.66.0a1": _files("2026-12-01T00:00:00Z"), "1.66.0": []}
        assert mod.new_releases(pypi, "1.65.2") == []


def _row(release, chromium, firefox="159.0", webkit="27.2"):
    return {"release": release, "chromium": chromium, "firefox": firefox, "webkit": webkit}


class TestMergeRelease:
    def test_same_browsers_replace_the_last_row(self):
        rows = [_row("1.64.1", "156.0"), _row("1.65.0", "158.0")]
        assert mod.merge_release(rows, _row("1.65.1", "158.0")) == [_row("1.64.1", "156.0"), _row("1.65.1", "158.0")]

    def test_changed_browser_appends(self):
        rows = [_row("1.65.1", "158.0")]
        assert mod.merge_release(rows, _row("1.65.2", "159.0")) == [_row("1.65.1", "158.0"), _row("1.65.2", "159.0")]
