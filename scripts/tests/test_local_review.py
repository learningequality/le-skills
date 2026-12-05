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

    def test_submit_without_sections_in_compose_mode_writes_a_review(self, tmp_path):
        import asyncio

        from starlette.testclient import TestClient

        mod._mode = "compose"
        mod._target = "main"
        mod._sections = [{"id": "summary-0", "heading": "Summary", "guidance": "", "body": "", "humanLocked": True}]
        mod._output_path = str(tmp_path / "out.md")
        mod._shutdown_event = asyncio.Event()

        with TestClient(mod.create_app()) as client:
            client.post(
                "/api/submit",
                json={
                    "summary": "not ready",
                    "comments": [{"file": "f.py", "line": 3, "body": "nope", "severity": "blocking"}],
                },
            )
        content = (tmp_path / "out.md").read_text()
        assert content.startswith("# Code Review: main...HEAD\n")
        assert "not ready" in content
        assert "### f.py:3\n**[blocking]** nope" in content
        assert "## Section:" not in content

    def test_compose_review_without_comments_is_not_an_approval(self):
        assert "LGTM" in mod.format_review_markdown([], "", "main")
        assert "LGTM" not in mod.format_review_markdown([], "not ready", "main", compose=True)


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


def _commit(repo, name, content=None):
    (repo / name).write_text(content or f"{name}\n")
    _git(repo, "add", name)
    _git(repo, "commit", "-qm", name)


def _names(target="base"):
    return {f["name"] for f in mod.get_changed_files(target)}


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """A review-mode git repo with one commit and a `base` branch at it, pointed at by mod._repo_root."""
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "t@t.t")
    _git(tmp_path, "config", "user.name", "t")
    _commit(tmp_path, "tracked.txt", "v1\n")
    _git(tmp_path, "branch", "base")
    monkeypatch.setattr(mod, "_repo_root", str(tmp_path))
    monkeypatch.setattr(mod, "_mode", "review")
    return tmp_path


class TestReviewScope:
    """Review mode shows commits since the merge-base plus staged changes, nothing else."""

    def test_staged_change_included(self, repo):
        (repo / "tracked.txt").write_text("v2\n")
        _git(repo, "add", "tracked.txt")

        assert _names() == {"tracked.txt"}
        assert "+v2" in mod.get_diff("base")

    def test_staged_new_file_included(self, repo):
        (repo / "new.py").write_text("x = 1\n")
        _git(repo, "add", "new.py")

        assert {"status": "A", "name": "new.py"} in mod.get_changed_files("base")

    def test_unstaged_and_untracked_excluded(self, repo):
        (repo / "tracked.txt").write_text("v2\n")
        (repo / "stray.lock").write_text("noise\n")

        assert _names() == set()
        assert mod.get_diff("base") == ""

    def test_commits_since_merge_base_included(self, repo):
        _commit(repo, "feature.py")

        assert _names() == {"feature.py"}

    def test_target_commits_after_branching_excluded(self, repo):
        _git(repo, "checkout", "-q", "base")
        _commit(repo, "upstream.py")
        _git(repo, "checkout", "-q", "-")
        _commit(repo, "feature.py")

        assert _names() == {"feature.py"}

    def test_rename_reports_new_name(self, repo):
        _git(repo, "mv", "tracked.txt", "renamed.txt")

        assert mod.get_changed_files("base") == [{"status": "R100", "name": "renamed.txt"}]


def test_compose_shows_only_committed_changes(repo, monkeypatch):
    monkeypatch.setattr(mod, "_mode", "compose")
    _commit(repo, "feature.py")
    (repo / "staged.py").write_text("x\n")
    _git(repo, "add", "staged.py")

    assert _names() == {"feature.py"}


@pytest.mark.parametrize("setting", ["diff.mnemonicPrefix", "diff.noprefix"])
def test_diff_headers_ignore_prefix_config(repo, setting):
    _git(repo, "config", setting, "true")
    _commit(repo, "feature.py")

    assert "diff --git a/feature.py b/feature.py\n" in mod.get_diff("base")
