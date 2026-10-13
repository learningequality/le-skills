import importlib.machinery
import importlib.util
import subprocess
from pathlib import Path

import pytest

_script = Path(__file__).resolve().parent.parent / "local-review.py"
_loader = importlib.machinery.SourceFileLoader("local_review", str(_script))
_spec = importlib.util.spec_from_loader("local_review", _loader)
mod = importlib.util.module_from_spec(_spec)
_loader.exec_module(mod)


class TestParseTemplate:
    """parse_template splits a PR-template markdown string into sections."""

    def test_splits_on_headings(self):
        result = mod.parse_template("## Summary\na\n## Reviewer guidance\nb")
        assert len(result) == 2
        assert [s["heading"] for s in result] == ["Summary", "Reviewer guidance"]
        assert [s["body"] for s in result] == ["a", "b"]

    def test_leading_content_becomes_section(self):
        result = mod.parse_template("intro text\n## Summary\na")
        assert result[0]["heading"] == ""
        assert result[0]["body"] == "intro text"
        assert result[1]["heading"] == "Summary"

    def test_guidance_extracted(self):
        text = "## Summary\n<!--\n * headline\n * motivation\n-->\nsome body"
        result = mod.parse_template(text)
        assert len(result) == 1
        assert "headline" in result[0]["guidance"]
        assert "motivation" in result[0]["guidance"]
        assert "<!--" not in result[0]["body"]

    def test_body_preserves_checklist(self):
        text = "## Tasks\n- [ ] one\n- [ ] two"
        result = mod.parse_template(text)
        assert "- [ ] one" in result[0]["body"]
        assert "- [ ] two" in result[0]["body"]

    def test_no_headings_single_section(self):
        result = mod.parse_template("just prose\nmore")
        assert len(result) == 1
        assert result[0]["heading"] == ""
        assert result[0]["body"] == "just prose\nmore"
        assert result[0]["humanLocked"] is True

    def test_only_first_locked(self):
        text = "## A\n## B\n## C\n"
        result = mod.parse_template(text)
        assert [s["humanLocked"] for s in result] == [True, False, False]

    def test_empty_template_yields_one_locked_section(self):
        for inp in ("", "   \n  "):
            result = mod.parse_template(inp)
            assert len(result) == 1, f"expected 1 section for {inp!r}, got {len(result)}"
            assert result[0]["humanLocked"] is True

    def test_comment_only_leading_block_dropped(self):
        # Real PR templates open with an instruction comment before the first
        # heading; it must not become a spurious locked "" section.
        text = "<!--\n REQUIRED: fill AI usage\n delete comment blocks\n-->\n\n## Summary\n<!-- headline -->\n\n## Reviewer guidance\n"
        result = mod.parse_template(text)
        assert [s["heading"] for s in result] == ["Summary", "Reviewer guidance"]
        assert result[0]["humanLocked"] is True
        assert all(s["heading"] != "" for s in result)


class TestComposeFormat:
    """format_compose_markdown renders sections and inline comments."""

    def test_filled_section(self):
        result = mod.format_compose_markdown([{"heading": "Summary", "text": "did X"}], [], "main")
        assert "## Section: Summary" in result
        assert "did X" in result

    def test_empty_section_marker(self):
        result = mod.format_compose_markdown([{"heading": "Summary", "text": ""}], [], "main")
        assert "_(empty — Claude drafts this section)_" in result

    def test_inline_comments_block(self):
        result = mod.format_compose_markdown(
            [],
            [{"file": "f.py", "line": 3, "body": "nope", "severity": "blocking"}],
            "main",
        )
        assert "## Inline comments" in result
        assert "### f.py:3" in result
        assert "**[blocking]** nope" in result


class TestCommentHeading:
    """Both formatters head a comment with file:line, or file:start-end for a range."""

    @pytest.mark.parametrize(
        "comment, heading",
        [
            ({"file": "f.py", "line": 3}, "### f.py:3"),
            ({"file": "f.py", "line": 3, "start_line": 3}, "### f.py:3"),
            ({"file": "f.py", "line": 7, "start_line": 3}, "### f.py:3-7"),
        ],
    )
    def test_heading(self, comment, heading):
        comment = {**comment, "body": "b", "severity": "nitpick"}
        assert f"{heading}\n" in mod.format_review_markdown([comment], "", "main")
        assert f"{heading}\n" in mod.format_compose_markdown([], [comment], "main")


class TestComposeEndpoints:
    """Compose mode wiring in /api/diff and /api/submit."""

    _GLOBALS = ("_mode", "_sections", "_target", "_output_path", "_shutdown_event")

    @pytest.fixture(autouse=True)
    def restore_globals(self):
        snapshot = {k: getattr(mod, k, None) for k in self._GLOBALS}
        yield
        for k, v in snapshot.items():
            setattr(mod, k, v)

    def test_diff_includes_sections(self, monkeypatch):
        from starlette.testclient import TestClient

        mod._mode = "compose"
        mod._sections = [
            {
                "id": "summary-0",
                "heading": "Summary",
                "guidance": "g",
                "body": "",
                "humanLocked": True,
            }
        ]
        monkeypatch.setattr(mod, "get_diff", lambda target: "")
        monkeypatch.setattr(mod, "get_changed_files", lambda target: [])

        app = mod.create_app()
        with TestClient(app) as client:
            resp = client.get("/api/diff")
        data = resp.json()
        assert data["mode"] == "compose"
        assert data["sections"][0]["id"] == "summary-0"

    def test_diff_review_mode_no_sections(self, monkeypatch):
        from starlette.testclient import TestClient

        mod._mode = "review"
        monkeypatch.setattr(mod, "get_diff", lambda target: "")
        monkeypatch.setattr(mod, "get_changed_files", lambda target: [])

        app = mod.create_app()
        with TestClient(app) as client:
            resp = client.get("/api/diff")
        data = resp.json()
        assert "sections" not in data

    def test_submit_compose_writes_section_blocks(self, tmp_path):
        import asyncio

        from starlette.testclient import TestClient

        mod._mode = "compose"
        mod._target = "main"
        mod._sections = [
            {
                "id": "summary-0",
                "heading": "Summary",
                "guidance": "",
                "body": "",
                "humanLocked": True,
            }
        ]
        mod._output_path = str(tmp_path / "out.md")
        mod._shutdown_event = asyncio.Event()

        app = mod.create_app()
        with TestClient(app) as client:
            resp = client.post(
                "/api/submit",
                json={"sections": [{"id": "summary-0", "text": "hello"}], "comments": []},
            )
        assert resp.status_code == 200
        content = (tmp_path / "out.md").read_text()
        assert "## Section: Summary" in content
        assert "hello" in content


class TestCancelEndpoint:
    """POST /api/cancel sets cancelled flag and shutdown event."""

    def test_cancel_sets_flag_and_shutdown(self):
        import asyncio

        from starlette.testclient import TestClient

        mod._shutdown_event = asyncio.Event()
        mod._cancelled = False

        app = mod.create_app()
        with TestClient(app) as client:
            resp = client.post("/api/cancel")
            assert resp.status_code == 200

        assert mod._shutdown_event.is_set()
        assert mod._cancelled is True


def _git(repo, *args):
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """A git repo with one commit, pointed at by mod._repo_root."""
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "t@t.t")
    _git(tmp_path, "config", "user.name", "t")
    (tmp_path / "tracked.txt").write_text("v1\n")
    _git(tmp_path, "add", "tracked.txt")
    _git(tmp_path, "commit", "-qm", "init")
    monkeypatch.setattr(mod, "_repo_root", str(tmp_path))
    return tmp_path


class TestUntrackedFiles:
    """get_diff / get_changed_files must include newly created (untracked) files,
    except skill scratch directories."""

    def test_untracked_file_appears_in_diff_and_files(self, repo):
        (repo / "new.py").write_text("print('hi')\n")

        files = mod.get_changed_files("HEAD")
        assert {"status": "A", "name": "new.py"} in files

        diff = mod.get_diff("HEAD")
        assert "b/new.py" in diff
        assert "print('hi')" in diff
        assert mod.parse_diff_stats(diff)["files"] == 1

    def test_untracked_alongside_tracked_changes(self, repo):
        (repo / "tracked.txt").write_text("v2\n")
        (repo / "new.py").write_text("x = 1\n")

        names = {f["name"] for f in mod.get_changed_files("HEAD")}
        assert names == {"tracked.txt", "new.py"}

    @pytest.mark.parametrize("scratch", [".reviews", ".edits", ".specs", ".plans", ".sdd", ".scratch"])
    def test_scratch_dirs_excluded(self, repo, scratch):
        (repo / scratch).mkdir()
        (repo / scratch / "junk.md").write_text("scratch\n")
        (repo / "new.py").write_text("y = 2\n")

        assert mod.get_untracked_files() == ["new.py"]

    def test_gitignored_untracked_excluded(self, repo):
        (repo / ".gitignore").write_text("ignored.log\n")
        (repo / "ignored.log").write_text("noise\n")
        (repo / "new.py").write_text("z = 3\n")

        assert "ignored.log" not in mod.get_untracked_files()
        assert "new.py" in mod.get_untracked_files()


@pytest.mark.parametrize("setting", ["diff.mnemonicPrefix", "diff.noprefix"])
def test_diff_headers_ignore_prefix_config(repo, setting):
    _git(repo, "config", setting, "true")
    (repo / "tracked.txt").write_text("v2\n")

    assert "diff --git a/tracked.txt b/tracked.txt\n" in mod.get_diff("HEAD")
