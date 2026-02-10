#!/usr/bin/env python3
"""Extract media (images/videos) from PR body text.

Reads PR body from stdin, downloads media to a temp directory,
detects content types, extracts video frames if ffmpeg is available.

Requires Python 3.10+ (uses X | Y union syntax and list[T] generics).

Outputs a JSON manifest to stdout.

Usage:
    echo "$pr_body" | extract-pr-media.py
    gh pr view 123 --json body --jq .body | extract-pr-media.py
    gh pr view 123 --json body --jq .body | extract-pr-media.py --output-dir /tmp/pr-media
"""

import argparse
import hashlib
import ipaddress
import json
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse


def extract_media_urls(body: str) -> list[dict]:
    """Extract media URLs from markdown/HTML text."""
    urls = []
    seen = set()

    def add(url, source_type):
        if url not in seen:
            seen.add(url)
            urls.append({"url": url, "source": source_type})

    # Markdown images: ![alt](url) — handles balanced parentheses in URLs
    for m in re.finditer(r"!\[[^\]]*\]\(([^()\s]*(?:\([^()]*\)[^()\s]*)*)\)", body):
        add(m.group(1), "markdown_image")

    # HTML images: <img src="url">
    for m in re.finditer(r'<img[^>]+src=["\']([^"\']+)["\']', body):
        add(m.group(1), "html_image")

    # HTML videos: <video src="url"> and <source src="url">
    for m in re.finditer(r'<(?:video|source)[^>]+src=["\']([^"\']+)["\']', body):
        add(m.group(1), "html_video")

    # GitHub user-attachments (may appear as plain URLs outside markdown syntax)
    for m in re.finditer(
        r"https://github\.com/user-attachments/assets/[a-fA-F0-9]{8}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{12}",
        body,
    ):
        add(m.group(0), "github_attachment")

    # Direct video URLs (extension must not be followed by another .ext segment)
    for m in re.finditer(r"https?://[^\s)>]+\.(?:mp4|webm|mov)(?=[?#\s)>]|$)(?:[?#][^\s)>]*)?", body):
        add(m.group(0), "video_link")

    # YouTube
    for m in re.finditer(r"https?://(?:www\.)?(?:youtube\.com/watch\?v=|youtu\.be/)[^\s)>]+", body):
        add(m.group(0), "youtube")

    # Loom
    for m in re.finditer(r"https?://(?:www\.)?loom\.com/share/[^\s)>]+", body):
        add(m.group(0), "loom")

    return urls


def is_safe_url(url: str) -> bool:
    """Reject URLs that target local files or private networks (SSRF protection).

    Limitations (accepted risks — PR authors already have CI access):

    1. DNS rebinding: A hostname like ``private.attacker.com`` that resolves to
       127.0.0.1 would pass. Full mitigation requires resolving the hostname and
       checking the IP before connecting, which ``urllib.request.urlopen`` does
       not support natively.
    2. Open redirects: ``urllib.request.urlopen`` follows HTTP 302 redirects, so
       a URL could pass validation then redirect to a private IP.
    """
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    if parsed.scheme not in ("http", "https"):
        return False
    hostname = parsed.hostname
    if not hostname:
        return False
    if hostname in ("localhost", "0.0.0.0"):
        return False
    try:
        addr = ipaddress.ip_address(hostname.strip("[]"))
        if addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_reserved:
            return False
    except ValueError:
        pass  # Not an IP literal — hostname is fine
    return True


_MIME_EXT = {
    "image/png": "png",
    "image/jpeg": "jpg",
    "image/gif": "gif",
    "image/webp": "webp",
    "video/mp4": "mp4",  # Also matches .mov files (same ftyp container)
    "video/webm": "webm",
}


def detect_mime_type(path: str) -> str | None:
    """Detect MIME type from file magic bytes. Returns None if unrecognized."""
    try:
        with open(path, "rb") as f:
            header = f.read(12)
    except (OSError, FileNotFoundError):
        return None
    if len(header) < 4:
        return None
    if header[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if header[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if header[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "image/webp"
    if header[:4] == b"\x1a\x45\xdf\xa3":
        return "video/webm"
    if header[4:8] == b"ftyp":
        return "video/mp4"
    return None


MAX_DOWNLOAD_SIZE = 200 * 1024 * 1024  # 200 MB


_USER_AGENT = "extract-pr-media/1.0 (github.com PR review tool)"


def download(url: str, dest: str, timeout: int = 30) -> str | None:
    """Download a URL to a local file via streaming.

    Returns the MD5 hex digest of the content on success, None on failure.
    Aborts and cleans up if the response exceeds MAX_DOWNLOAD_SIZE.
    """
    dest_path = Path(dest)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            downloaded = 0
            md5 = hashlib.md5(usedforsecurity=False)
            with open(dest_path, "wb") as f:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    downloaded += len(chunk)
                    if downloaded > MAX_DOWNLOAD_SIZE:
                        dest_path.unlink(missing_ok=True)
                        return None
                    f.write(chunk)
                    md5.update(chunk)
        return md5.hexdigest()
    except (urllib.error.URLError, TimeoutError, OSError):
        dest_path.unlink(missing_ok=True)
        return None


def has_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None


def extract_frames(video_path: str, output_dir: str, prefix: str, max_frames: int = 20) -> list[str]:
    """Extract evenly-spaced frames from video.

    Probes video duration and adjusts sample rate so that at most max_frames
    are produced, spread across the full video.  Falls back to 1 frame per
    2 seconds when duration cannot be determined.
    """
    fps = 0.5  # default: 1 frame per 2 seconds
    try:
        probe = subprocess.run(
            ["ffprobe", "-v", "quiet", "-show_entries", "format=duration", "-of", "csv=p=0", video_path],
            capture_output=True,
            text=True,
        )
        if probe.returncode == 0:
            duration = float(probe.stdout.strip())
            if duration > 0:
                fps = min(0.5, max_frames / duration)
    except (ValueError, TypeError, OSError):
        pass  # ffprobe unavailable or output unparseable

    pattern = str(Path(output_dir) / f"{prefix}-frame-%03d.png")
    result = subprocess.run(
        ["ffmpeg", "-i", video_path, "-vf", f"fps={fps}", pattern],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return []
    frames = sorted(Path(output_dir).glob(f"{prefix}-frame-*.png"))
    return [str(f) for f in frames]


def main():
    parser = argparse.ArgumentParser(
        prog="extract-pr-media",
        description="Extract media (images/videos) from PR body text. "
        "Reads PR body from stdin, downloads media, outputs a JSON manifest.",
    )
    parser.add_argument(
        "--output-dir",
        help="Directory for downloaded files (created if missing). Defaults to a new /tmp/pr-media-* directory.",
    )
    args = parser.parse_args()

    body = sys.stdin.read()
    media_urls = extract_media_urls(body)

    if not media_urls:
        # ffmpeg_available hardcoded to False: no media to process, so the
        # shutil.which("ffmpeg") check is irrelevant and we skip it.
        json.dump(
            {"images": [], "videos": [], "external_videos": [], "failed": [], "ffmpeg_available": False},
            sys.stdout,
        )
        return

    if args.output_dir:
        workdir = args.output_dir
        Path(workdir).mkdir(parents=True, exist_ok=True)
    else:
        # /tmp is auto-cleaned by the OS (tmpwatch/systemd-tmpfiles)
        workdir = tempfile.mkdtemp(prefix="pr-media-")
    ffmpeg_ok = has_ffmpeg()

    images = []
    videos = []
    external_videos = []
    failed = []

    download_index = 0

    for entry in media_urls:
        url = entry["url"]
        source = entry["source"]

        # Non-downloadable video links
        if source in ("youtube", "loom"):
            external_videos.append({"url": url, "source": source})
            continue

        if not is_safe_url(url):
            continue

        # Download to temp file
        tmp_path = str(Path(workdir) / f"download-{download_index}")
        download_index += 1

        content_hash = download(url, tmp_path)
        if content_hash is None:
            failed.append({"url": url, "reason": "download_failed"})
            continue

        mime = detect_mime_type(tmp_path)
        ext = _MIME_EXT.get(mime) if mime else None

        if not ext:
            Path(tmp_path).unlink(missing_ok=True)
            failed.append({"url": url, "reason": "unrecognized_type"})
            continue

        # Content-addressable filename: identical content → same file
        final_path = str(Path(workdir) / f"{content_hash}.{ext}")
        if Path(tmp_path).resolve() != Path(final_path).resolve():
            Path(tmp_path).replace(final_path)

        if mime.startswith("image/"):
            images.append({"path": final_path, "url": url})

        elif mime.startswith("video/"):
            frames = []
            if ffmpeg_ok:
                frames = extract_frames(final_path, workdir, content_hash)

            videos.append(
                {
                    "path": final_path,
                    "url": url,
                    "frames": frames,
                }
            )

    manifest = {
        "images": images,
        "videos": videos,
        "external_videos": external_videos,
        "failed": failed,
        "ffmpeg_available": ffmpeg_ok,
    }
    json.dump(manifest, sys.stdout, indent=2)


if __name__ == "__main__":
    main()
