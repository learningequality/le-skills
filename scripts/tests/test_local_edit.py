import importlib.machinery
import importlib.util
import io
from pathlib import Path

import pytest

_script = Path(__file__).resolve().parent.parent / "local-edit.py"
_loader = importlib.machinery.SourceFileLoader("local_edit", str(_script))
_spec = importlib.util.spec_from_loader("local_edit", _loader)
mod = importlib.util.module_from_spec(_spec)
_loader.exec_module(mod)


class TestEmptyStdin:
    """Script must error out when stdin is empty."""

    def test_read_stdin_raises_on_empty(self):
        with pytest.raises(SystemExit) as exc_info:
            mod.read_stdin(io.StringIO(""))
        assert exc_info.value.code == 1

    def test_read_stdin_returns_content(self):
        result = mod.read_stdin(io.StringIO("# Hello\n\nBody"))
        assert result == "# Hello\n\nBody"

    def test_read_stdin_pass_through_trailing_newline(self):
        result = mod.read_stdin(io.StringIO("content\n"))
        assert result == "content\n"


class TestFormatEditMarkdown:
    """Sidecar markdown format function: original + edited + comments."""

    def test_no_comments(self):
        out = mod.format_edit_markdown(
            original="# Hi\n",
            edited="# Hi!\n",
            comments=[],
        )
        assert "## Original" in out
        assert "# Hi\n" in out
        assert "## Edited" in out
        assert "# Hi!\n" in out
        assert "## Comments" in out
        assert "_No comments._" in out

    def test_with_comments(self):
        out = mod.format_edit_markdown(
            original="# Hi\n\nBody.\n",
            edited="# Hello\n\nBody.\n",
            comments=[
                {"line": 1, "body": "consider a friendlier greeting"},
                {"line": 3, "body": "needs a citation"},
            ],
        )
        assert "**L1:** consider a friendlier greeting" in out
        assert "**L3:** needs a citation" in out

    def test_multiline_comment_body(self):
        out = mod.format_edit_markdown(
            original="x",
            edited="y",
            comments=[{"line": 1, "body": "line one\nline two"}],
        )
        assert "**L1:** line one\nline two" in out


class TestContentEndpoint:
    """GET /api/content returns the original content as JSON."""

    def test_returns_content(self):
        from starlette.testclient import TestClient

        mod._original_content = "# Hello\n\nBody."
        app = mod.create_app()
        with TestClient(app) as client:
            resp = client.get("/api/content")
            assert resp.status_code == 200
            assert resp.json() == {"content": "# Hello\n\nBody."}


class TestSubmitEndpoint:
    """POST /api/submit writes sidecar and signals shutdown."""

    def test_submit_writes_sidecar_and_signals_shutdown(self, tmp_path):
        import asyncio

        from starlette.testclient import TestClient

        mod._original_content = "# Hi\n"
        mod._output_path = str(tmp_path / "edit.md")
        mod._repo_root = str(tmp_path)
        mod._shutdown_event = asyncio.Event()
        mod._cancelled = True  # will be flipped to False on submit

        app = mod.create_app()
        with TestClient(app) as client:
            resp = client.post(
                "/api/submit",
                json={
                    "edited": "# Hello\n",
                    "comments": [{"line": 1, "body": "friendlier"}],
                },
            )
            assert resp.status_code == 200
            assert resp.json()["status"] == "ok"

        assert mod._shutdown_event.is_set()
        assert mod._cancelled is False
        sidecar = Path(mod._output_path)
        assert sidecar.exists()
        content = sidecar.read_text()
        assert "# Hello" in content
        assert "**L1:** friendlier" in content

    def test_submit_default_path_uses_edits_dir(self, tmp_path):
        import asyncio

        from starlette.testclient import TestClient

        mod._original_content = "x"
        mod._output_path = None
        mod._repo_root = str(tmp_path)
        mod._shutdown_event = asyncio.Event()
        mod._cancelled = True

        app = mod.create_app()
        with TestClient(app) as client:
            client.post("/api/submit", json={"edited": "y", "comments": []})

        edits_dir = tmp_path / ".edits"
        assert edits_dir.is_dir()
        files = list(edits_dir.glob("*.md"))
        assert len(files) == 1


class TestCancelEndpoint:
    """POST /api/cancel signals shutdown with cancelled=True."""

    def test_cancel_sets_cancelled_flag_and_shutdown(self):
        import asyncio

        from starlette.testclient import TestClient

        mod._original_content = "x"
        mod._shutdown_event = asyncio.Event()
        mod._cancelled = False

        app = mod.create_app()
        with TestClient(app) as client:
            resp = client.post("/api/cancel")
            assert resp.status_code == 200

        assert mod._shutdown_event.is_set()
        assert mod._cancelled is True
