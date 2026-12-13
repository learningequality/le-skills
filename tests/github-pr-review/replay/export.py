"""Run on the agent host: python3 - REPO NUMBER SESSION ; JSON with the session's prompt, cwd, model and its Bash commands."""

import json
import sys
from pathlib import Path

repo, number, session = sys.argv[1], int(sys.argv[2]), sys.argv[3]
name = repo.split("/")[1]
path = next((Path.home() / ".claude" / "projects").glob(f"*-agent-workspace-{name}-pr-{number}/{session}.jsonl"))
out = {"prompt": None, "cwd": None, "model": None, "commands": [], "result": None}
for line in path.open():
    try:
        e = json.loads(line)
    except ValueError:
        continue
    msg = e.get("message") or {}
    if e.get("type") == "queue-operation" and e.get("content") and out["prompt"] is None:
        out["prompt"] = e["content"]
    if e.get("type") == "user":
        out["cwd"] = out["cwd"] or e.get("cwd")
        c = msg.get("content")
        if out["prompt"] is None:
            out["prompt"] = c if isinstance(c, str) else "".join(b.get("text", "") for b in c if isinstance(b, dict))
    if e.get("type") == "assistant":
        out["model"] = out["model"] or msg.get("model")
        for b in msg.get("content") or []:
            if b.get("type") == "tool_use":
                inp = b["input"]
                if b["name"] == "Bash":
                    out["commands"].append(inp.get("command", ""))
                elif b["name"] == "Write":
                    out["result"] = inp.get("content")
print(json.dumps(out))
