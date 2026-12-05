#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "starlette",
#     "uvicorn",
#     "jinja2",
# ]
# ///
"""Local code review tool — shows a GitHub-like diff UI for reviewing local changes."""

import argparse
import re
import subprocess
import sys
import webbrowser
from datetime import datetime
from pathlib import Path


def get_git_root() -> str:
    """Get the root directory of the current git repository."""
    result = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def git_diff(target: str, *args: str) -> str:
    """Diff from merge-base(target, HEAD): to HEAD in compose mode, to the index in review mode."""

    def git(*cmd: str) -> str:
        return subprocess.run(["git", *cmd], capture_output=True, text=True, check=True, cwd=_repo_root).stdout

    base = git("merge-base", target, "HEAD").strip()
    scope = [base, "HEAD"] if _mode == "compose" else ["--cached", base]
    return git("diff", *args, *scope)


def get_diff(target: str) -> str:
    return git_diff(target, "--src-prefix=a/", "--dst-prefix=b/")


def get_changed_files(target: str) -> list[dict]:
    files = []
    for line in git_diff(target, "--name-status").splitlines():
        status, *paths = line.split("\t")
        files.append({"status": status, "name": paths[-1]})
    return files


def parse_diff_stats(diff: str) -> dict:
    """Parse a unified diff string to count files, additions, and deletions."""
    files = 0
    additions = 0
    deletions = 0
    for line in diff.split("\n"):
        if line.startswith("diff --git"):
            files += 1
        elif line.startswith("+") and not line.startswith("+++"):
            additions += 1
        elif line.startswith("-") and not line.startswith("---"):
            deletions += 1
    return {"files": files, "additions": additions, "deletions": deletions}


def parse_template(text: str) -> list[dict]:
    """Split a PR-template markdown string into sections."""

    def slug(heading: str) -> str:
        return re.sub(r"[^a-z0-9]+", "-", heading.lower()).strip("-")

    def strip_comments(s: str) -> str:
        return re.sub(r"<!--.*?-->", "", s, flags=re.DOTALL).strip()

    # Split into raw sections by scanning for headings
    sections = []
    current_heading = None
    current_lines: list[str] = []

    for line in text.split("\n"):
        m = re.match(r"^#{1,6}\s+(.+)$", line)
        if m:
            sections.append((current_heading, "\n".join(current_lines)))
            current_heading = m.group(1)
            current_lines = []
        else:
            current_lines.append(line)
    sections.append((current_heading, "\n".join(current_lines)))

    # Drop the leading section if it has no heading and no authorable body —
    # whitespace or a comment-only preamble (e.g. a template's top instructions).
    if sections and sections[0][0] is None and not strip_comments(sections[0][1]):
        sections = sections[1:]

    result = []
    for index, (heading, raw) in enumerate(sections):
        h = heading if heading is not None else ""
        s = slug(h) if h else "section"
        section_id = f"{s}-{index}"
        guidance = "\n\n".join(m.strip() for m in re.findall(r"<!--(.*?)-->", raw, re.DOTALL))
        body = strip_comments(raw)
        result.append(
            {
                "id": section_id,
                "heading": h,
                "guidance": guidance,
                "body": body,
                "humanLocked": index == 0,
            }
        )

    if not result:
        return [{"id": "section-0", "heading": "", "guidance": "", "body": "", "humanLocked": True}]

    return result


# --- Global state ---
_target: str = "HEAD"
_repo_root: str = "."
_shutdown_event = None
_output_path: str | None = None
_cancelled: bool = False
_mode: str = "review"
_sections: list[dict] = []


async def diff_endpoint(request):
    """Return the unified diff and stats."""
    from starlette.responses import JSONResponse

    diff = get_diff(_target)
    stats = parse_diff_stats(diff)
    files = get_changed_files(_target)
    payload = {
        "target": _target,
        "diff": diff,
        "files": files,
        "stats": stats,
    }
    if _mode == "compose":
        payload["mode"] = "compose"
        payload["sections"] = _sections
    return JSONResponse(payload)


def format_comment(c: dict) -> list[str]:
    line = c.get("line", "?")
    start = c.get("start_line")
    location = f"{start}-{line}" if start is not None and start != line else line
    severity = c.get("severity", "suggestion")
    label = f"**[{severity}]** " if severity else ""
    return [f"### {c['file']}:{location}", f"{label}{c['body']}", ""]


def format_compose_markdown(sections: list[dict], comments: list[dict], target: str) -> str:
    """Format compose sections and inline comments as a Markdown document."""
    lines = [f"# PR Compose: {target}...HEAD", ""]
    for s in sections:
        lines.append(f"## Section: {s['heading']}")
        lines.append("")
        text = s.get("text", "")
        lines.append(text if text else "_(empty — Claude drafts this section)_")
        lines.append("")
    if comments:
        lines += ["## Inline comments", ""]
        for c in comments:
            lines += format_comment(c)
    return "\n".join(lines)


def format_review_markdown(comments: list[dict], summary: str, target: str, compose: bool = False) -> str:
    """Format review comments as a Markdown document."""
    lines = [f"# Code Review: {target}{'...HEAD' if compose else '... + staged'}", ""]
    if summary:
        lines += ["## Summary", "", summary, ""]
    if comments:
        lines += ["## Comments", ""]
        for c in comments:
            lines += format_comment(c)
    elif not compose:
        lines += ["No comments — LGTM!", ""]
    return "\n".join(lines)


async def submit_endpoint(request):
    """Receive the review, write output, and shut down."""
    from starlette.responses import JSONResponse

    global _cancelled

    data = await request.json()
    comments = data.get("comments", [])

    if _mode == "compose" and "sections" in data:
        section_map = {s["id"]: s for s in _sections}
        resolved = [
            {"heading": section_map[s["id"]]["heading"], "text": s.get("text", "")}
            for s in data["sections"]
            if s["id"] in section_map
        ]
        out_md = format_compose_markdown(resolved, comments, _target)
    else:
        out_md = format_review_markdown(comments, data.get("summary", ""), _target, compose=_mode == "compose")

    # Write to stdout
    print(out_md, flush=True)

    # Write to file
    if _output_path:
        review_file = Path(_output_path)
        review_file.parent.mkdir(parents=True, exist_ok=True)
    else:
        reviews_dir = Path(_repo_root) / ".reviews"
        reviews_dir.mkdir(exist_ok=True)
        timestamp = datetime.now().strftime("%Y-%m-%d-%H%M%S")
        review_file = reviews_dir / f"{timestamp}.md"
    review_file.write_text(out_md)
    print(f"\nReview saved to {review_file}", file=sys.stderr, flush=True)

    _cancelled = False
    if _shutdown_event:
        _shutdown_event.set()

    return JSONResponse({"status": "ok", "file": str(review_file)})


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

    static_dir = Path(__file__).parent / "local-review-static"
    html = (static_dir / "index.html").read_text()
    return HTMLResponse(html)


def create_app():
    from starlette.applications import Starlette
    from starlette.routing import Mount
    from starlette.routing import Route
    from starlette.staticfiles import StaticFiles

    static_dir = Path(__file__).parent / "local-review-static"
    routes = [
        Route("/", index),
        Route("/api/diff", diff_endpoint),
        Route("/api/submit", submit_endpoint, methods=["POST"]),
        Route("/api/cancel", cancel_endpoint, methods=["POST"]),
        Mount("/static", StaticFiles(directory=str(static_dir)), name="static"),
    ]
    return Starlette(routes=routes)


def main():
    import asyncio

    import uvicorn

    parser = argparse.ArgumentParser(description="Local code review tool")
    parser.add_argument(
        "--target",
        default="HEAD",
        help="Base ref; shows commits since merge-base(ref, HEAD) plus staged changes (compose mode: commits only)",
    )
    parser.add_argument("--port", type=int, default=0, help="Port for the review server (default: auto-assign)")
    parser.add_argument("--no-open", action="store_true", help="Don't open browser automatically")
    parser.add_argument(
        "--output", "-o", help="Custom output path for the review file (default: .reviews/YYYY-MM-DD-HHMMSS.md)"
    )
    parser.add_argument("--template", help="PR template file → compose mode")
    args = parser.parse_args()

    global _target, _repo_root, _shutdown_event, _output_path, _mode, _sections
    _target = args.target
    _repo_root = get_git_root()
    _output_path = args.output
    if args.template:
        _sections = parse_template(Path(args.template).read_text())
        _mode = "compose"

    # Verify target ref exists
    result = subprocess.run(
        ["git", "rev-parse", "--verify", _target],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"Error: '{_target}' is not a valid git ref", file=sys.stderr)
        sys.exit(1)

    # Check if .gitignore exists but doesn't contain .reviews
    gitignore = Path(_repo_root) / ".gitignore"
    if gitignore.exists():
        content = gitignore.read_text()
        if ".reviews" not in content:
            print("Tip: Consider adding .reviews/ to .gitignore", file=sys.stderr)

    app = create_app()

    async def serve():
        global _shutdown_event
        _shutdown_event = asyncio.Event()

        config = uvicorn.Config(app, host="127.0.0.1", port=args.port, log_level="warning")
        server = uvicorn.Server(config)

        # Start server and discover the actual port
        serve_task = asyncio.create_task(server.serve())
        while not server.started:
            await asyncio.sleep(0.05)
        actual_port = server.servers[0].sockets[0].getsockname()[1]

        print(f"Review server running at http://127.0.0.1:{actual_port}", file=sys.stderr)
        print(f"Diffing against: {_target}", file=sys.stderr)

        if not args.no_open:
            webbrowser.open(f"http://127.0.0.1:{actual_port}")

        await _shutdown_event.wait()
        server.should_exit = True
        await serve_task

    asyncio.run(serve())

    if _cancelled:
        print("Review cancelled by user (tab closed)", file=sys.stderr, flush=True)
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()
