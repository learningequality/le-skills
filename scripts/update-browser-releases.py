"""Append Playwright releases newer than the last row of drive-browser-releases.json.

Usage: python3 scripts/update-browser-releases.py

Releases before 1.22 have no browserVersion in browsers.json; their rows are the version each
build reported when launched on 2026-11-25. The release notes were wrong for Chromium in 1.20.1 and 1.21.0.
"""

from __future__ import annotations

import json
import subprocess
import sys
import urllib.request
from pathlib import Path

TABLE = Path(__file__).resolve().parent / "drive-browser-releases.json"
ENGINES = ("chromium", "firefox", "webkit")
PYTHONS = ("3.14", "3.13", "3.12", "3.11", "3.10")
READ_BROWSERS = (
    "import json, pathlib, playwright, playwright.sync_api;"
    "print((pathlib.Path(playwright.__file__).parent / 'driver/package/browsers.json').read_text())"
)


def _release_key(release: str) -> tuple:
    return tuple(int(p) for p in release.split("."))


def new_releases(pypi_releases: dict, last: str) -> list[tuple[str, str]]:
    found = [
        (release, min(f["upload_time_iso_8601"] for f in files)[:10])
        for release, files in pypi_releases.items()
        if files and all(p.isdigit() for p in release.split(".")) and _release_key(release) > _release_key(last)
    ]
    return sorted(found, key=lambda item: _release_key(item[0]))


def merge_release(rows: list[dict], row: dict) -> list[dict]:
    if all(rows[-1][e] == row[e] for e in ENGINES):
        return [*rows[:-1], row]
    return [*rows, row]


def probe(release: str, date: str) -> dict:
    for python in PYTHONS:
        proc = subprocess.run(
            [
                "uv",
                "run",
                "--no-project",
                "--python",
                python,
                "--exclude-newer",
                f"{date}T23:59:59Z",
                "--with",
                f"playwright=={release}",
                "python",
                "-c",
                READ_BROWSERS,
            ],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0:
            browsers = {b["name"]: b.get("browserVersion") for b in json.loads(proc.stdout)["browsers"]}
            missing = [e for e in ENGINES if not browsers.get(e)]
            if missing:
                raise RuntimeError(f"playwright {release} browsers.json has no browserVersion for {missing}")
            return {"release": release, "python": python, "date": date, **{e: browsers[e] for e in ENGINES}}
    raise RuntimeError(f"playwright {release} imports on none of {PYTHONS}")


def dump(rows: list[dict]) -> str:
    return "[\n" + ",\n".join("  " + json.dumps(row) for row in rows) + "\n]\n"


def main():
    rows = json.loads(TABLE.read_text())
    pypi = json.load(urllib.request.urlopen("https://pypi.org/pypi/playwright/json"))["releases"]
    for release, date in new_releases(pypi, rows[-1]["release"]):
        print(f"probing playwright {release}", file=sys.stderr)
        rows = merge_release(rows, probe(release, date))
    TABLE.write_text(dump(rows))


if __name__ == "__main__":
    main()
