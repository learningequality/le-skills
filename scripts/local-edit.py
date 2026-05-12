#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "starlette",
#     "uvicorn",
#     "jinja2",
# ]
# ///
"""Local markdown editor — opens a browser editor for the human to revise a markdown draft."""

import argparse
import sys
from datetime import datetime
from pathlib import Path
from typing import TextIO

# --- Global state (populated by main(), read by endpoints) ---
_original_content: str = ""
_output_path: str | None = None
_repo_root: str = "."
_shutdown_event = None
_cancelled: bool = False


def read_stdin(stream: TextIO) -> str:
    """Read all content from stdin. Exit with code 1 if empty."""
    content = stream.read()
    if not content:
        print(
            "Error: empty stdin. Pipe markdown content in (e.g. `local-edit.py < draft.md`).",
            file=sys.stderr,
        )
        sys.exit(1)
    return content


def format_edit_markdown(original: str, edited: str, comments: list[dict]) -> str:
    """Format an edit record as a Markdown document for the sidecar file."""
    lines = ["# Markdown Edit", ""]
    lines += ["## Original", "", "```markdown", original.rstrip("\n"), "```", ""]
    lines += ["## Edited", "", "```markdown", edited.rstrip("\n"), "```", ""]
    lines += ["## Comments", ""]
    if comments:
        for c in comments:
            lines.append(f"**L{c['line']}:** {c['body']}")
            lines.append("")
    else:
        lines.append("_No comments._")
        lines.append("")
    return "\n".join(lines)


async def content_endpoint(request):
    """Return the original markdown content."""
    from starlette.responses import JSONResponse

    return JSONResponse({"content": _original_content})


async def submit_endpoint(request):
    """Receive the edited content + comments, write sidecar, print stdout, shut down."""
    from starlette.responses import JSONResponse

    global _cancelled

    data = await request.json()
    edited = data.get("edited", "")
    comments = data.get("comments", [])

    record = format_edit_markdown(_original_content, edited, comments)

    if _output_path:
        sidecar = Path(_output_path)
        sidecar.parent.mkdir(parents=True, exist_ok=True)
    else:
        edits_dir = Path(_repo_root) / ".edits"
        edits_dir.mkdir(exist_ok=True)
        timestamp = datetime.now().strftime("%Y-%m-%d-%H%M%S")
        sidecar = edits_dir / f"{timestamp}.md"
    sidecar.write_text(record)

    # Edited content to stdout (the agent's primary output)
    print(edited, end="" if edited.endswith("\n") else "\n", flush=True)
    print(f"Edit saved to {sidecar}", file=sys.stderr, flush=True)

    _cancelled = False
    if _shutdown_event:
        _shutdown_event.set()

    return JSONResponse({"status": "ok", "file": str(sidecar)})


async def cancel_endpoint(request):
    """User closed the tab — signal shutdown with cancelled flag set."""
    from starlette.responses import JSONResponse

    global _cancelled
    _cancelled = True
    if _shutdown_event:
        _shutdown_event.set()
    return JSONResponse({"status": "cancelled"})


async def index(request):
    """Serve the main HTML page."""
    from starlette.responses import HTMLResponse

    static_dir = Path(__file__).parent / "local-edit-static"
    html_path = static_dir / "index.html"
    if not html_path.exists():
        return HTMLResponse("<p>Editor frontend not built yet.</p>", status_code=501)
    return HTMLResponse(html_path.read_text())


def create_app():
    from starlette.applications import Starlette
    from starlette.routing import Mount
    from starlette.routing import Route
    from starlette.staticfiles import StaticFiles

    static_dir = Path(__file__).parent / "local-edit-static"
    routes = [
        Route("/", index),
        Route("/api/content", content_endpoint),
        Route("/api/submit", submit_endpoint, methods=["POST"]),
        Route("/api/cancel", cancel_endpoint, methods=["POST"]),
        Mount("/static", StaticFiles(directory=str(static_dir), check_dir=False), name="static"),
    ]
    return Starlette(routes=routes)


def main():
    import asyncio
    import subprocess
    import webbrowser

    import uvicorn

    parser = argparse.ArgumentParser(description="Local markdown editor")
    parser.add_argument("--port", type=int, default=0, help="Port for the editor server (default: auto-assign)")
    parser.add_argument("--no-open", action="store_true", help="Don't open browser automatically")
    parser.add_argument(
        "--output", "-o", help="Custom output path for the sidecar file (default: .edits/YYYY-MM-DD-HHMMSS.md)"
    )
    args = parser.parse_args()

    global _original_content, _output_path, _repo_root, _shutdown_event, _cancelled
    _original_content = read_stdin(sys.stdin)
    _output_path = args.output
    _cancelled = False

    # Discover repo root (tolerate non-git dirs by falling back to cwd)
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            check=True,
        )
        _repo_root = result.stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        _repo_root = "."

    gitignore = Path(_repo_root) / ".gitignore"
    if gitignore.exists() and ".edits" not in gitignore.read_text():
        print("Tip: Consider adding .edits/ to .gitignore", file=sys.stderr)

    app = create_app()

    async def serve():
        global _shutdown_event
        _shutdown_event = asyncio.Event()

        config = uvicorn.Config(app, host="127.0.0.1", port=args.port, log_level="warning")
        server = uvicorn.Server(config)

        serve_task = asyncio.create_task(server.serve())
        while not server.started:
            await asyncio.sleep(0.05)
        actual_port = server.servers[0].sockets[0].getsockname()[1]

        print(f"Editor running at http://127.0.0.1:{actual_port}", file=sys.stderr)

        if not args.no_open:
            webbrowser.open(f"http://127.0.0.1:{actual_port}")

        await _shutdown_event.wait()
        server.should_exit = True
        await serve_task

    asyncio.run(serve())

    if _cancelled:
        print(_original_content, end="" if _original_content.endswith("\n") else "\n", flush=True)
        print("Edit cancelled by user (tab closed)", file=sys.stderr, flush=True)
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()
