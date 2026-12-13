"""Run on the agent host: python3 - REPO NUMBER ; one JSON line per review-pipeline transcript of that PR."""

import json
import re
import sys
from pathlib import Path

repo, number = sys.argv[1], int(sys.argv[2])
name = repo.split("/")[1]
KINDS = {
    "core": "=== BEGIN PR REVIEW INSTRUCTIONS ===",
    "backend": "=== BEGIN BACKEND REVIEW LENS ===",
    "frontend": "=== BEGIN FRONTEND REVIEW LENS ===",
    "comments": "=== BEGIN COMMENTS REVIEW LENS ===",
    "compose": "You are composing the FINAL review",
}


def first_prompt(path):
    for line in path.open():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "queue-operation" and e.get("content"):
            return e["content"], e.get("timestamp")
        if e.get("type") == "user":
            c = (e.get("message") or {}).get("content")
            text = c if isinstance(c, str) else "".join(b.get("text", "") for b in c if isinstance(b, dict))
            return text, e.get("timestamp")
    return None, None


for proj in (Path.home() / ".claude" / "projects").glob(f"*-agent-workspace-{name}-pr-{number}"):
    for path in proj.glob("*.jsonl"):
        prompt, ts = first_prompt(path)
        if not prompt:
            continue
        kinds = [k for k, m in KINDS.items() if m in prompt] or ["other:" + prompt[:60].replace("\n", " ")]
        delta = re.search(r"since `([0-9a-f]{7})`", prompt)
        print(
            json.dumps(
                {
                    "session": path.stem,
                    "ts": ts,
                    "kinds": kinds,
                    "delta_since": delta.group(1) if delta else None,
                    "len": len(prompt),
                }
            )
        )
