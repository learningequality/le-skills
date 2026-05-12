import importlib.machinery
import importlib.util
from pathlib import Path

_script = Path(__file__).resolve().parent.parent / "local-review.py"
_loader = importlib.machinery.SourceFileLoader("local_review", str(_script))
_spec = importlib.util.spec_from_loader("local_review", _loader)
mod = importlib.util.module_from_spec(_spec)
_loader.exec_module(mod)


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
