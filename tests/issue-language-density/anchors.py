#!/usr/bin/env python3
"""Fetch the human-authored anchor issue for each scenario into anchors/.

Usage: ./anchors.py [--check]

  (no args)  fetch and write anchors/<scenario-id>.md
  --check    verify every anchor exists and report its scored length
"""
import json
import pathlib
import re
import subprocess
import sys

REPO = "learningequality/kolibri"
HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "anchors"

ANCHORS = {
    "class-deletion-orphan": 13640,
    "lod-signout-error": 13542,
    "copied-quiz-assignment": 13422,
    "undo-button-order": 13592,
    "bulk-user-creation": 13410,
    "resource-preview": 12988,
    "quiz-mode-switching": 13105,
    "table-renderer-refactor": 13850,
}

# The org's contribution banner is boilerplate injected by the template, not
# authored prose, and it would otherwise be scored as the author's writing.
BANNER = re.compile(
    r"❌\s*\*\*This issue is not open for contribution.*?guidelines</a>\*\*[^\n]*\n",
    re.S)
STRIP = [
    (re.compile(r"<!--.*?-->", re.S), ""),
    (re.compile(r"<img[^>]*>"), ""),
    (BANNER, ""),
    (re.compile(r"\n{3,}"), "\n\n"),
]


def fetch(num):
    res = subprocess.run(
        ["gh", "issue", "view", str(num), "--repo", REPO, "--json", "number,title,body"],
        capture_output=True, text=True)
    if res.returncode != 0:
        sys.exit(f"gh failed on #{num}\n{res.stderr}")
    r = json.loads(res.stdout)
    body = r["body"] or ""
    for pat, repl in STRIP:
        body = pat.sub(repl, body)
    return r["title"], body.strip()


def main():
    if "--check" in sys.argv:
        missing = [s for s in ANCHORS if not (OUT / f"{s}.md").exists()]
        for s in sorted(ANCHORS):
            p = OUT / f"{s}.md"
            n = len(re.findall(r"\b[A-Za-z][A-Za-z'-]*\b", p.read_text())) if p.exists() else 0
            print(f"{'ok ' if p.exists() else 'MISSING'} {s}: {n} words")
        sys.exit(1 if missing else 0)

    OUT.mkdir(exist_ok=True)
    for scenario, num in ANCHORS.items():
        title, body = fetch(num)
        (OUT / f"{scenario}.md").write_text(body + "\n", encoding="utf-8")
        print(f"{scenario}: #{num} {title}")


if __name__ == "__main__":
    main()
