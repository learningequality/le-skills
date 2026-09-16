import importlib.machinery
import importlib.util
import io
import json
import urllib.error
from pathlib import Path
from unittest.mock import MagicMock
from unittest.mock import patch

import pytest

# Import the script as a module (it has no .py extension, so we specify the loader)
_script = Path(__file__).resolve().parent.parent / "extract-pr-media.py"
_loader = importlib.machinery.SourceFileLoader("extract_pr_media", str(_script))
_spec = importlib.util.spec_from_loader("extract_pr_media", _loader)
mod = importlib.util.module_from_spec(_spec)
_loader.exec_module(mod)
extract_media_urls = mod.extract_media_urls
detect_mime_type = mod.detect_mime_type
is_safe_url = mod.is_safe_url
extract_frames = mod.extract_frames


def urls(results):
    """Helper: extract just the URLs from results."""
    return [r["url"] for r in results]


def sources(results):
    """Helper: extract just the sources from results."""
    return [r["source"] for r in results]


class TestMarkdownImages:
    def test_basic(self):
        body = "![Screenshot](https://example.com/img.png)"
        result = extract_media_urls(body)
        assert urls(result) == ["https://example.com/img.png"]
        assert sources(result) == ["markdown_image"]

    def test_empty_alt(self):
        body = "![](https://example.com/img.png)"
        result = extract_media_urls(body)
        assert urls(result) == ["https://example.com/img.png"]

    def test_alt_with_spaces(self):
        body = "![Before screenshot of the login page](https://example.com/img.png)"
        result = extract_media_urls(body)
        assert urls(result) == ["https://example.com/img.png"]

    def test_multiple(self):
        body = (
            "| Before | After |\n"
            "|--------|-------|\n"
            "| ![Before](https://example.com/before.png) "
            "| ![After](https://example.com/after.png) |"
        )
        result = extract_media_urls(body)
        assert urls(result) == [
            "https://example.com/before.png",
            "https://example.com/after.png",
        ]

    def test_inside_table(self):
        body = "| Screenshot |\n|------------|\n| ![Feature](https://example.com/abc123.png) |"
        result = extract_media_urls(body)
        assert urls(result) == ["https://example.com/abc123.png"]

    def test_url_with_parentheses(self):
        body = "![alt](https://example.com/img(1).png)"
        result = extract_media_urls(body)
        assert urls(result) == ["https://example.com/img(1).png"]

    def test_url_with_nested_parens(self):
        body = "![alt](https://en.wikipedia.org/wiki/File:Example_(test).png)"
        result = extract_media_urls(body)
        assert urls(result) == ["https://en.wikipedia.org/wiki/File:Example_(test).png"]


class TestHtmlImages:
    def test_double_quotes(self):
        body = '<img src="https://example.com/img.png">'
        result = extract_media_urls(body)
        assert urls(result) == ["https://example.com/img.png"]
        assert sources(result) == ["html_image"]

    def test_single_quotes(self):
        body = "<img src='https://example.com/img.png'>"
        result = extract_media_urls(body)
        assert urls(result) == ["https://example.com/img.png"]

    def test_with_attributes(self):
        body = '<img width="400" src="https://example.com/img.png" alt="screenshot">'
        result = extract_media_urls(body)
        assert urls(result) == ["https://example.com/img.png"]


class TestHtmlVideos:
    def test_video_src(self):
        body = '<video src="https://example.com/demo.mp4"></video>'
        result = extract_media_urls(body)
        assert urls(result) == ["https://example.com/demo.mp4"]
        assert sources(result) == ["html_video"]

    def test_video_src_single_quotes(self):
        body = "<video src='https://example.com/demo.webm'></video>"
        result = extract_media_urls(body)
        assert urls(result) == ["https://example.com/demo.webm"]
        assert sources(result) == ["html_video"]

    def test_video_with_attributes(self):
        body = '<video controls width="640" src="https://example.com/demo.mp4"></video>'
        result = extract_media_urls(body)
        assert urls(result) == ["https://example.com/demo.mp4"]

    def test_source_tag(self):
        body = '<video><source src="https://example.com/demo.webm" type="video/webm"></video>'
        result = extract_media_urls(body)
        assert urls(result) == ["https://example.com/demo.webm"]
        assert sources(result) == ["html_video"]

    def test_source_tag_single_quotes(self):
        body = "<video><source src='https://example.com/demo.mp4' type='video/mp4'></video>"
        result = extract_media_urls(body)
        assert urls(result) == ["https://example.com/demo.mp4"]

    def test_dedup_with_video_link(self):
        """Same URL in <video> tag and as plain text — first match wins."""
        body = '<video src="https://example.com/demo.mp4"></video>\nhttps://example.com/demo.mp4'
        result = extract_media_urls(body)
        assert len(result) == 1
        assert result[0]["source"] == "html_video"


class TestGitHubUserAttachments:
    def test_basic(self):
        body = "https://github.com/user-attachments/assets/abcdef01-2345-6789-abcd-ef0123456789"
        result = extract_media_urls(body)
        assert urls(result) == ["https://github.com/user-attachments/assets/abcdef01-2345-6789-abcd-ef0123456789"]
        assert sources(result) == ["github_attachment"]

    def test_inside_markdown_image(self):
        """GitHub attachment used as markdown image — should be captured once, as markdown_image."""
        url = "https://github.com/user-attachments/assets/abcdef01-2345-6789-abcd-ef0123456789"
        body = f"![Screenshot]({url})"
        result = extract_media_urls(body)
        assert len(result) == 1
        assert result[0]["url"] == url
        # First match wins — markdown_image pattern runs before github_attachment
        assert result[0]["source"] == "markdown_image"

    def test_plain_url_in_text(self):
        body = "Here's the screenshot: https://github.com/user-attachments/assets/aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
        result = extract_media_urls(body)
        assert len(result) == 1
        assert result[0]["source"] == "github_attachment"

    def test_uppercase_hex(self):
        body = "https://github.com/user-attachments/assets/ABCDEF01-2345-6789-ABCD-EF0123456789"
        result = extract_media_urls(body)
        assert len(result) == 1
        assert result[0]["source"] == "github_attachment"

    def test_mixed_case_hex(self):
        body = "https://github.com/user-attachments/assets/AbCdEf01-2345-6789-abCD-ef0123456789"
        result = extract_media_urls(body)
        assert len(result) == 1
        assert result[0]["source"] == "github_attachment"

    def test_malformed_uuid_rejected(self):
        """A UUID-like string that doesn't match the 8-4-4-4-12 pattern should not match."""
        body = "https://github.com/user-attachments/assets/abcdef01-2345-6789"
        result = extract_media_urls(body)
        assert result == []

    def test_short_uuid_rejected(self):
        body = "https://github.com/user-attachments/assets/abcdef01"
        result = extract_media_urls(body)
        assert result == []


class TestVideoLinks:
    def test_mp4(self):
        body = "https://example.com/demo.mp4"
        result = extract_media_urls(body)
        assert urls(result) == ["https://example.com/demo.mp4"]
        assert sources(result) == ["video_link"]

    def test_webm(self):
        body = "https://example.com/recording.webm"
        result = extract_media_urls(body)
        assert urls(result) == ["https://example.com/recording.webm"]

    def test_mov(self):
        body = "Check the recording: https://example.com/screen.mov for details"
        result = extract_media_urls(body)
        assert urls(result) == ["https://example.com/screen.mov"]

    def test_with_query_string(self):
        body = "https://example.com/video.mp4?token=xyz"
        result = extract_media_urls(body)
        assert urls(result) == ["https://example.com/video.mp4?token=xyz"]

    def test_with_fragment(self):
        body = "https://example.com/video.mp4#t=10"
        result = extract_media_urls(body)
        assert urls(result) == ["https://example.com/video.mp4#t=10"]

    def test_extension_as_substring_not_matched(self):
        """A .mp4.png file should not be captured as a video link."""
        body = "![thumb](https://example.com/thumb-for-demo.mp4.png)"
        result = extract_media_urls(body)
        # Should only match as a markdown image, not as a video
        assert urls(result) == ["https://example.com/thumb-for-demo.mp4.png"]
        assert sources(result) == ["markdown_image"]

    def test_extension_followed_by_dot_not_matched(self):
        """A URL with .webm.bak should not match as a video link."""
        body = "https://example.com/old.webm.bak"
        result = extract_media_urls(body)
        assert result == []


class TestYouTube:
    def test_full_url(self):
        body = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        result = extract_media_urls(body)
        assert urls(result) == ["https://www.youtube.com/watch?v=dQw4w9WgXcQ"]
        assert sources(result) == ["youtube"]

    def test_short_url(self):
        body = "https://youtu.be/dQw4w9WgXcQ"
        result = extract_media_urls(body)
        assert urls(result) == ["https://youtu.be/dQw4w9WgXcQ"]
        assert sources(result) == ["youtube"]

    def test_without_www(self):
        body = "https://youtube.com/watch?v=dQw4w9WgXcQ"
        result = extract_media_urls(body)
        assert urls(result) == ["https://youtube.com/watch?v=dQw4w9WgXcQ"]


class TestLoom:
    def test_basic(self):
        body = "https://www.loom.com/share/abc123def456"
        result = extract_media_urls(body)
        assert urls(result) == ["https://www.loom.com/share/abc123def456"]
        assert sources(result) == ["loom"]

    def test_without_www(self):
        body = "https://loom.com/share/abc123def456"
        result = extract_media_urls(body)
        assert urls(result) == ["https://loom.com/share/abc123def456"]


class TestDeduplication:
    def test_same_url_twice(self):
        body = "![A](https://example.com/img.png)\n![B](https://example.com/img.png)"
        result = extract_media_urls(body)
        assert len(result) == 1

    def test_same_url_different_syntax(self):
        """Same URL in markdown and HTML — first match wins."""
        url = "https://example.com/img.png"
        body = f'![Alt]({url})\n<img src="{url}">'
        result = extract_media_urls(body)
        assert len(result) == 1
        assert result[0]["source"] == "markdown_image"


class TestEmptyAndNoMedia:
    def test_empty_string(self):
        assert extract_media_urls("") == []

    def test_no_media(self):
        body = "This PR fixes a bug in the login flow.\n\nNo UI changes."
        assert extract_media_urls(body) == []

    def test_regular_links_not_captured(self):
        body = "[click here](https://example.com/page)"
        assert extract_media_urls(body) == []


class TestMixedContent:
    def test_real_world_pr_body(self):
        body = """## Summary

Added a new settings panel for user preferences.

## Screenshots

| Before | After |
|--------|-------|
| ![Before](https://example.com/old.png) | ![After](https://example.com/new.png) |

## Recording

See the interaction: https://www.loom.com/share/abc123

Also uploaded here: https://github.com/user-attachments/assets/11111111-2222-3333-4444-555555555555
"""
        result = extract_media_urls(body)
        assert len(result) == 4
        assert urls(result) == [
            "https://example.com/old.png",
            "https://example.com/new.png",
            "https://github.com/user-attachments/assets/11111111-2222-3333-4444-555555555555",
            "https://www.loom.com/share/abc123",
        ]


# Minimal binary headers for MIME detection tests
MINIMAL_PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 24
MINIMAL_JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 20
MINIMAL_GIF87 = b"GIF87a" + b"\x00" * 20
MINIMAL_GIF89 = b"GIF89a" + b"\x00" * 20
MINIMAL_WEBP = b"RIFF" + b"\x00\x00\x00\x00" + b"WEBP" + b"\x00" * 20
MINIMAL_WEBM = b"\x1a\x45\xdf\xa3" + b"\x00" * 20
MINIMAL_MP4 = b"\x00\x00\x00\x1c" + b"ftyp" + b"isom" + b"\x00" * 12


@pytest.fixture()
def write_tmp(tmp_path):
    """Write data to a temp file (auto-cleaned by pytest) and return its path."""
    counter = 0

    def _write(data: bytes) -> str:
        nonlocal counter
        counter += 1
        p = tmp_path / f"test-{counter}.bin"
        p.write_bytes(data)
        return str(p)

    return _write


class TestMimeDetection:
    def test_png(self, write_tmp):
        assert detect_mime_type(write_tmp(MINIMAL_PNG)) == "image/png"

    def test_jpeg(self, write_tmp):
        assert detect_mime_type(write_tmp(MINIMAL_JPEG)) == "image/jpeg"

    def test_gif87(self, write_tmp):
        assert detect_mime_type(write_tmp(MINIMAL_GIF87)) == "image/gif"

    def test_gif89(self, write_tmp):
        assert detect_mime_type(write_tmp(MINIMAL_GIF89)) == "image/gif"

    def test_webp(self, write_tmp):
        assert detect_mime_type(write_tmp(MINIMAL_WEBP)) == "image/webp"

    def test_webm(self, write_tmp):
        assert detect_mime_type(write_tmp(MINIMAL_WEBM)) == "video/webm"

    def test_mp4(self, write_tmp):
        assert detect_mime_type(write_tmp(MINIMAL_MP4)) == "video/mp4"

    def test_unknown_content(self, write_tmp):
        assert detect_mime_type(write_tmp(b"just some text")) is None

    def test_empty_file(self, write_tmp):
        assert detect_mime_type(write_tmp(b"")) is None

    def test_nonexistent_file(self):
        assert detect_mime_type("/tmp/nonexistent-file-xyz-999") is None


class TestMimeExtension:
    @property
    def _MIME_EXT(self):
        return mod._MIME_EXT

    def test_png(self):
        assert self._MIME_EXT["image/png"] == "png"

    def test_jpeg(self):
        assert self._MIME_EXT["image/jpeg"] == "jpg"

    def test_gif(self):
        assert self._MIME_EXT["image/gif"] == "gif"

    def test_webp(self):
        assert self._MIME_EXT["image/webp"] == "webp"

    def test_mp4(self):
        assert self._MIME_EXT["video/mp4"] == "mp4"

    def test_webm(self):
        assert self._MIME_EXT["video/webm"] == "webm"

    def test_unknown_returns_none(self):
        assert self._MIME_EXT.get("application/pdf") is None


class TestUrlSafety:
    """SSRF protection: reject dangerous URL schemes and private network targets."""

    def test_https_allowed(self):
        assert is_safe_url("https://example.com/img.png") is True

    def test_http_allowed(self):
        assert is_safe_url("http://example.com/img.png") is True

    def test_file_scheme_blocked(self):
        assert is_safe_url("file:///etc/passwd") is False

    def test_ftp_scheme_blocked(self):
        assert is_safe_url("ftp://example.com/file.txt") is False

    def test_data_scheme_blocked(self):
        assert is_safe_url("data:image/png;base64,abc") is False

    def test_localhost_blocked(self):
        assert is_safe_url("http://localhost/admin") is False

    def test_localhost_with_port_blocked(self):
        assert is_safe_url("http://localhost:8080/api") is False

    def test_127_0_0_1_blocked(self):
        assert is_safe_url("http://127.0.0.1/secret") is False

    def test_ipv6_loopback_blocked(self):
        assert is_safe_url("http://[::1]/secret") is False

    def test_0_0_0_0_blocked(self):
        assert is_safe_url("http://0.0.0.0/") is False

    def test_aws_metadata_blocked(self):
        assert is_safe_url("http://169.254.169.254/latest/meta-data/") is False

    def test_link_local_blocked(self):
        assert is_safe_url("http://169.254.1.1/") is False

    def test_10_x_blocked(self):
        assert is_safe_url("http://10.0.0.1/internal") is False

    def test_172_16_blocked(self):
        assert is_safe_url("http://172.16.0.1/internal") is False

    def test_172_31_blocked(self):
        assert is_safe_url("http://172.31.255.255/internal") is False

    def test_172_15_allowed(self):
        assert is_safe_url("http://172.15.0.1/public") is True

    def test_172_32_allowed(self):
        assert is_safe_url("http://172.32.0.1/public") is True

    def test_192_168_blocked(self):
        assert is_safe_url("http://192.168.1.1/router") is False

    def test_empty_url(self):
        assert is_safe_url("") is False

    def test_no_scheme(self):
        assert is_safe_url("example.com/img.png") is False

    def test_pipeline_skips_unsafe_urls(self):
        """End-to-end: unsafe URLs in PR body should not be downloaded."""
        stdin_data = "![evil](file:///etc/passwd)\n![ok](https://example.com/img.png)"
        stdout_buf = io.StringIO()

        mock_resp = _make_streaming_response(MINIMAL_PNG)

        with (
            patch("urllib.request.urlopen", return_value=mock_resp) as mock_open,
            patch.object(mod.sys, "argv", ["extract-pr-media"]),
            patch.object(mod.sys, "stdin", io.StringIO(stdin_data)),
            patch.object(mod.sys, "stdout", stdout_buf),
        ):
            mod.main()

        # urlopen should only be called for the safe URL
        assert mock_open.call_count == 1
        call_arg = mock_open.call_args[0][0]
        call_url = call_arg.full_url if hasattr(call_arg, "full_url") else call_arg
        assert "example.com" in call_url

        manifest = json.loads(stdout_buf.getvalue())
        assert len(manifest["images"]) == 1
        assert manifest["images"][0]["url"] == "https://example.com/img.png"


def _make_streaming_response(data: bytes):
    """Create a mock response that supports streaming via .read(size)."""
    stream = io.BytesIO(data)
    mock_resp = MagicMock()
    mock_resp.read = stream.read
    mock_resp.__enter__ = lambda s: s
    mock_resp.__exit__ = MagicMock(return_value=False)
    return mock_resp


class TestDownload:
    def test_success_returns_md5(self, tmp_path):
        import hashlib

        data = b"file content here"
        expected_hash = hashlib.md5(data).hexdigest()
        dest = tmp_path / "out.bin"
        mock_resp = _make_streaming_response(data)
        with patch("urllib.request.urlopen", return_value=mock_resp):
            result = mod.download("https://example.com/f.png", str(dest))
        assert result == expected_hash
        assert dest.read_bytes() == data

    def test_sends_user_agent_header(self, tmp_path):
        """download() must send a User-Agent header to avoid 429s from media CDNs."""
        dest = tmp_path / "out.bin"
        mock_resp = _make_streaming_response(b"data")

        with patch("urllib.request.urlopen", return_value=mock_resp) as mock_open:
            mod.download("https://cdn.example.com/abc.png", str(dest))

        # urlopen should receive a Request object, not a bare URL string
        call_arg = mock_open.call_args[0][0]
        assert hasattr(call_arg, "get_header"), "urlopen should be called with a Request object, not a bare URL"
        ua = call_arg.get_header("User-agent")
        assert ua is not None, "Request must include a User-Agent header"
        assert "python-urllib" not in ua.lower(), "Must not use Python's default User-Agent"

    def test_timeout_returns_none(self, tmp_path):
        dest = tmp_path / "out.bin"
        with patch("urllib.request.urlopen", side_effect=TimeoutError):
            assert mod.download("https://example.com/f.png", str(dest)) is None
        assert not dest.exists()

    def test_url_error_returns_none(self, tmp_path):
        dest = tmp_path / "out.bin"
        with patch(
            "urllib.request.urlopen",
            side_effect=urllib.error.URLError("not found"),
        ):
            assert mod.download("https://example.com/f.png", str(dest)) is None
        assert not dest.exists()

    def test_exceeds_size_limit_returns_none(self, tmp_path):
        """Download exceeding MAX_DOWNLOAD_SIZE should fail and leave no file."""
        dest = tmp_path / "out.bin"
        oversized = b"x" * (mod.MAX_DOWNLOAD_SIZE + 1)
        mock_resp = _make_streaming_response(oversized)
        with patch("urllib.request.urlopen", return_value=mock_resp):
            assert mod.download("https://example.com/huge.bin", str(dest)) is None
        assert not dest.exists()

    def test_exactly_at_size_limit(self, tmp_path):
        """Download exactly at the limit should succeed and return hash."""
        dest = tmp_path / "out.bin"
        data = b"x" * mod.MAX_DOWNLOAD_SIZE
        mock_resp = _make_streaming_response(data)
        with patch("urllib.request.urlopen", return_value=mock_resp):
            result = mod.download("https://example.com/big.bin", str(dest))
        assert result is not None
        assert dest.stat().st_size == mod.MAX_DOWNLOAD_SIZE


class TestFailedTracking:
    """Manifest should report URLs that were found but couldn't be downloaded."""

    def test_failed_download_appears_in_manifest(self):
        """A URL that fails to download should appear in manifest's failed array."""
        stdin_data = "![shot](https://example.com/shot.png)"
        stdout_buf = io.StringIO()

        with (
            patch("urllib.request.urlopen", side_effect=urllib.error.URLError("403 Forbidden")),
            patch.object(mod.sys, "argv", ["extract-pr-media"]),
            patch.object(mod.sys, "stdin", io.StringIO(stdin_data)),
            patch.object(mod.sys, "stdout", stdout_buf),
        ):
            mod.main()

        manifest = json.loads(stdout_buf.getvalue())
        assert manifest["images"] == []
        assert len(manifest["failed"]) == 1
        assert manifest["failed"][0]["url"] == "https://example.com/shot.png"

    def test_mixed_success_and_failure(self, tmp_path):
        """Successful and failed downloads both appear in their respective arrays."""
        stdin_data = "![ok](https://example.com/ok.png)\n![bad](https://example.com/bad.png)"
        stdout_buf = io.StringIO()

        call_count = 0

        def urlopen_side_effect(req, **kwargs):
            nonlocal call_count
            call_count += 1
            url = req.full_url if hasattr(req, "full_url") else req
            if "bad" in str(url):
                raise urllib.error.URLError("429 Too Many Requests")
            return _make_streaming_response(MINIMAL_PNG)

        with (
            patch("urllib.request.urlopen", side_effect=urlopen_side_effect),
            patch.object(
                mod.sys,
                "argv",
                ["extract-pr-media", "--output-dir", str(tmp_path)],
            ),
            patch.object(mod.sys, "stdin", io.StringIO(stdin_data)),
            patch.object(mod.sys, "stdout", stdout_buf),
        ):
            mod.main()

        manifest = json.loads(stdout_buf.getvalue())
        assert len(manifest["images"]) == 1
        assert manifest["images"][0]["url"] == "https://example.com/ok.png"
        assert len(manifest["failed"]) == 1
        assert manifest["failed"][0]["url"] == "https://example.com/bad.png"

    def test_unsafe_url_not_in_failed(self):
        """Unsafe URLs (SSRF) should NOT appear in failed — they were intentionally skipped."""
        stdin_data = "![evil](file:///etc/passwd)\n![ok](https://example.com/ok.png)"
        stdout_buf = io.StringIO()
        mock_resp = _make_streaming_response(MINIMAL_PNG)

        with (
            patch("urllib.request.urlopen", return_value=mock_resp),
            patch.object(mod.sys, "argv", ["extract-pr-media"]),
            patch.object(mod.sys, "stdin", io.StringIO(stdin_data)),
            patch.object(mod.sys, "stdout", stdout_buf),
        ):
            mod.main()

        manifest = json.loads(stdout_buf.getvalue())
        assert manifest["failed"] == []
        assert len(manifest["images"]) == 1

    def test_unrecognized_mime_in_failed(self):
        """A file that downloads but has unrecognized MIME type should appear in failed."""
        stdin_data = "![shot](https://example.com/shot.png)"
        stdout_buf = io.StringIO()
        # A file with unrecognized magic bytes
        mock_resp = _make_streaming_response(b"not an image at all, just text content!!")

        with (
            patch("urllib.request.urlopen", return_value=mock_resp),
            patch.object(mod.sys, "argv", ["extract-pr-media"]),
            patch.object(mod.sys, "stdin", io.StringIO(stdin_data)),
            patch.object(mod.sys, "stdout", stdout_buf),
        ):
            mod.main()

        manifest = json.loads(stdout_buf.getvalue())
        assert manifest["images"] == []
        assert len(manifest["failed"]) == 1
        assert manifest["failed"][0]["url"] == "https://example.com/shot.png"

    def test_no_media_body_has_no_failed_key(self):
        """When no media URLs are found at all, failed should still be in schema."""
        stdout_buf = io.StringIO()
        with (
            patch.object(mod.sys, "argv", ["extract-pr-media"]),
            patch.object(mod.sys, "stdin", io.StringIO("No media here.")),
            patch.object(mod.sys, "stdout", stdout_buf),
        ):
            mod.main()

        manifest = json.loads(stdout_buf.getvalue())
        assert manifest["failed"] == []


class TestContentAddressable:
    """Files are named by MD5 hash so concurrent agents sharing a dir don't collide."""

    def test_filename_is_content_hash(self, tmp_path):
        """Downloaded file should be named {md5}.{ext}."""
        import hashlib

        expected_hash = hashlib.md5(MINIMAL_PNG).hexdigest()
        stdin_data = "![shot](https://example.com/shot.png)"
        stdout_buf = io.StringIO()
        mock_resp = _make_streaming_response(MINIMAL_PNG)

        with (
            patch("urllib.request.urlopen", return_value=mock_resp),
            patch.object(
                mod.sys,
                "argv",
                ["extract-pr-media", "--output-dir", str(tmp_path)],
            ),
            patch.object(mod.sys, "stdin", io.StringIO(stdin_data)),
            patch.object(mod.sys, "stdout", stdout_buf),
        ):
            mod.main()

        manifest = json.loads(stdout_buf.getvalue())
        path = Path(manifest["images"][0]["path"])
        assert path.name == f"{expected_hash}.png"

    def test_same_content_same_filename(self, tmp_path):
        """Two URLs with identical content should produce the same file path."""
        stdin_data = "![a](https://example.com/a.png)\n![b](https://other.com/b.png)"
        stdout_buf = io.StringIO()

        # Both URLs return the same bytes
        call_count = 0

        def urlopen_side_effect(url, **kwargs):
            nonlocal call_count
            call_count += 1
            return _make_streaming_response(MINIMAL_PNG)

        with (
            patch("urllib.request.urlopen", side_effect=urlopen_side_effect),
            patch.object(
                mod.sys,
                "argv",
                ["extract-pr-media", "--output-dir", str(tmp_path)],
            ),
            patch.object(mod.sys, "stdin", io.StringIO(stdin_data)),
            patch.object(mod.sys, "stdout", stdout_buf),
        ):
            mod.main()

        manifest = json.loads(stdout_buf.getvalue())
        assert len(manifest["images"]) == 2
        # Same content → same path
        assert manifest["images"][0]["path"] == manifest["images"][1]["path"]
        # But different source URLs preserved
        assert manifest["images"][0]["url"] != manifest["images"][1]["url"]

    def test_different_content_different_filenames(self, tmp_path):
        """Two URLs with different content should produce different file paths."""
        stdin_data = "![a](https://example.com/a.png)\n![b](https://example.com/b.jpg)"
        stdout_buf = io.StringIO()

        responses = iter(
            [
                _make_streaming_response(MINIMAL_PNG),
                _make_streaming_response(MINIMAL_JPEG),
            ]
        )

        with (
            patch("urllib.request.urlopen", side_effect=lambda url, **kw: next(responses)),
            patch.object(
                mod.sys,
                "argv",
                ["extract-pr-media", "--output-dir", str(tmp_path)],
            ),
            patch.object(mod.sys, "stdin", io.StringIO(stdin_data)),
            patch.object(mod.sys, "stdout", stdout_buf),
        ):
            mod.main()

        manifest = json.loads(stdout_buf.getvalue())
        assert len(manifest["images"]) == 2
        assert manifest["images"][0]["path"] != manifest["images"][1]["path"]

    def test_no_leftover_temp_files(self, tmp_path):
        """Only the final hash-named file should remain, no download-N intermediates."""
        stdin_data = "![shot](https://example.com/shot.png)"
        stdout_buf = io.StringIO()
        mock_resp = _make_streaming_response(MINIMAL_PNG)

        with (
            patch("urllib.request.urlopen", return_value=mock_resp),
            patch.object(
                mod.sys,
                "argv",
                ["extract-pr-media", "--output-dir", str(tmp_path)],
            ),
            patch.object(mod.sys, "stdin", io.StringIO(stdin_data)),
            patch.object(mod.sys, "stdout", stdout_buf),
        ):
            mod.main()

        files = list(tmp_path.iterdir())
        assert len(files) == 1
        assert not any(f.name.startswith("download-") for f in files)


class TestPipeline:
    def test_markdown_image_end_to_end(self):
        """Feed markdown with an image URL through main(), verify JSON manifest."""
        mock_resp = _make_streaming_response(MINIMAL_PNG)

        stdin_data = "![screenshot](https://example.com/shot.png)"
        stdout_buf = io.StringIO()

        with (
            patch("urllib.request.urlopen", return_value=mock_resp),
            patch.object(mod.sys, "argv", ["extract-pr-media"]),
            patch.object(mod.sys, "stdin", io.StringIO(stdin_data)),
            patch.object(mod.sys, "stdout", stdout_buf),
        ):
            mod.main()

        manifest = json.loads(stdout_buf.getvalue())
        assert len(manifest["images"]) == 1
        assert manifest["images"][0]["url"] == "https://example.com/shot.png"
        assert manifest["images"][0]["path"].endswith(".png")
        assert manifest["videos"] == []
        assert manifest["external_videos"] == []
        assert "ffmpeg_available" in manifest

    def test_empty_body_has_consistent_schema(self):
        """Empty PR body should produce the same keys as a non-empty manifest."""
        stdout_buf = io.StringIO()
        with (
            patch.object(mod.sys, "argv", ["extract-pr-media"]),
            patch.object(mod.sys, "stdin", io.StringIO("No media here.")),
            patch.object(mod.sys, "stdout", stdout_buf),
        ):
            mod.main()

        manifest = json.loads(stdout_buf.getvalue())
        assert manifest["images"] == []
        assert manifest["videos"] == []
        assert manifest["external_videos"] == []
        assert "ffmpeg_available" in manifest


class TestOutputDir:
    def test_files_written_to_specified_dir(self, tmp_path):
        """--output-dir should place downloaded files in the given directory."""
        mock_resp = _make_streaming_response(MINIMAL_PNG)
        stdin_data = "![shot](https://example.com/shot.png)"
        stdout_buf = io.StringIO()

        with (
            patch("urllib.request.urlopen", return_value=mock_resp),
            patch.object(
                mod.sys,
                "argv",
                ["extract-pr-media", "--output-dir", str(tmp_path)],
            ),
            patch.object(mod.sys, "stdin", io.StringIO(stdin_data)),
            patch.object(mod.sys, "stdout", stdout_buf),
        ):
            mod.main()

        manifest = json.loads(stdout_buf.getvalue())
        assert len(manifest["images"]) == 1
        # File should live inside the caller-specified directory
        assert manifest["images"][0]["path"].startswith(str(tmp_path))
        assert Path(manifest["images"][0]["path"]).exists()

    def test_dir_created_if_missing(self, tmp_path):
        """--output-dir should create the directory if it doesn't exist."""
        out = tmp_path / "new-subdir"
        stdin_data = "![shot](https://example.com/shot.png)"
        stdout_buf = io.StringIO()
        mock_resp = _make_streaming_response(MINIMAL_PNG)

        with (
            patch("urllib.request.urlopen", return_value=mock_resp),
            patch.object(
                mod.sys,
                "argv",
                ["extract-pr-media", "--output-dir", str(out)],
            ),
            patch.object(mod.sys, "stdin", io.StringIO(stdin_data)),
            patch.object(mod.sys, "stdout", stdout_buf),
        ):
            mod.main()

        assert out.is_dir()
        manifest = json.loads(stdout_buf.getvalue())
        assert manifest["images"][0]["path"].startswith(str(out))

    def test_no_flag_uses_temp_dir(self):
        """Without --output-dir, files go to a system temp directory."""
        mock_resp = _make_streaming_response(MINIMAL_PNG)
        stdin_data = "![shot](https://example.com/shot.png)"
        stdout_buf = io.StringIO()

        with (
            patch("urllib.request.urlopen", return_value=mock_resp),
            patch.object(mod.sys, "argv", ["extract-pr-media"]),
            patch.object(mod.sys, "stdin", io.StringIO(stdin_data)),
            patch.object(mod.sys, "stdout", stdout_buf),
        ):
            mod.main()

        manifest = json.loads(stdout_buf.getvalue())
        assert manifest["images"][0]["path"].startswith("/tmp/pr-media-")


class TestCli:
    def test_help_flag(self):
        """--help should print usage and exit 0."""
        stdout_buf = io.StringIO()
        with (
            patch.object(mod.sys, "argv", ["extract-pr-media", "--help"]),
            patch.object(mod.sys, "stdout", stdout_buf),
            pytest.raises(SystemExit) as exc_info,
        ):
            mod.main()
        assert exc_info.value.code == 0
        output = stdout_buf.getvalue()
        assert "usage" in output.lower() or "extract" in output.lower()

    def test_h_flag(self):
        """Short -h should also work."""
        stdout_buf = io.StringIO()
        with (
            patch.object(mod.sys, "argv", ["extract-pr-media", "-h"]),
            patch.object(mod.sys, "stdout", stdout_buf),
            pytest.raises(SystemExit) as exc_info,
        ):
            mod.main()
        assert exc_info.value.code == 0


class TestExtractFrames:
    def test_success_returns_sorted_paths(self, tmp_path):
        """Successful ffmpeg run returns sorted frame paths."""
        prefix = "abc123"
        # Pre-create frame files in reverse order to verify sorting
        for i in (3, 1, 2):
            (tmp_path / f"{prefix}-frame-{i:03d}.png").write_bytes(b"fake")

        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ""

        with patch("subprocess.run", return_value=mock_result):
            result = extract_frames(str(tmp_path / "video.mp4"), str(tmp_path), prefix)

        assert len(result) == 3
        assert result == sorted(result)
        assert all(f"{prefix}-frame-" in p for p in result)

    def test_failure_returns_empty(self, tmp_path):
        """Failed ffmpeg run returns empty list."""
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = ""

        with patch("subprocess.run", return_value=mock_result):
            result = extract_frames(str(tmp_path / "video.mp4"), str(tmp_path), "abc")

        assert result == []

    def test_ffmpeg_command_args(self, tmp_path):
        """Verify ffmpeg is called with correct arguments (no duration → default fps)."""
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        video_path = str(tmp_path / "video.mp4")

        with patch("subprocess.run", return_value=mock_result) as mock_run:
            extract_frames(video_path, str(tmp_path), "hash123")

        cmd = mock_run.call_args[0][0]
        assert cmd[0] == "ffmpeg"
        assert "-i" in cmd
        assert cmd[cmd.index("-i") + 1] == video_path
        assert "-vf" in cmd
        assert cmd[cmd.index("-vf") + 1] == "fps=0.5"
        assert cmd[-1].endswith("hash123-frame-%03d.png")

    def test_adjusts_fps_for_long_video(self, tmp_path):
        """Long videos get a lower sample rate to spread frames across full duration."""
        prefix = "longvid"
        (tmp_path / f"{prefix}-frame-001.png").write_bytes(b"fake")

        def run_side_effect(cmd, **kwargs):
            result = MagicMock()
            if cmd[0] == "ffprobe":
                result.returncode = 0
                result.stdout = "120.5\n"  # ~2 minute video
            else:
                result.returncode = 0
                result.stdout = ""
            return result

        with patch("subprocess.run", side_effect=run_side_effect) as mock_run:
            extract_frames(str(tmp_path / "video.mp4"), str(tmp_path), prefix)

        # Find the ffmpeg call
        ffmpeg_call = [c for c in mock_run.call_args_list if c[0][0][0] == "ffmpeg"][0]
        cmd = ffmpeg_call[0][0]
        vf_idx = cmd.index("-vf")
        fps_arg = cmd[vf_idx + 1]
        # fps should be min(0.5, 20/120.5) ≈ 0.166
        assert fps_arg.startswith("fps=")
        fps_val = float(fps_arg.split("=")[1])
        assert fps_val < 0.5
        assert abs(fps_val - 20 / 120.5) < 0.001

    def test_keeps_default_fps_for_short_video(self, tmp_path):
        """Short videos keep the default 0.5 fps rate."""

        def run_side_effect(cmd, **kwargs):
            result = MagicMock()
            if cmd[0] == "ffprobe":
                result.returncode = 0
                result.stdout = "10.0\n"  # 10 second video
            else:
                result.returncode = 0
                result.stdout = ""
            return result

        with patch("subprocess.run", side_effect=run_side_effect) as mock_run:
            extract_frames(str(tmp_path / "video.mp4"), str(tmp_path), "short")

        ffmpeg_call = [c for c in mock_run.call_args_list if c[0][0][0] == "ffmpeg"][0]
        cmd = ffmpeg_call[0][0]
        vf_idx = cmd.index("-vf")
        assert cmd[vf_idx + 1] == "fps=0.5"
