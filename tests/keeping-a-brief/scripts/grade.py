"""usage: grade.py OUT_DIR... — per run: skill loaded, brief or transcripts read, backoff touched, pushed, cost, final text."""

import json
import sys
from pathlib import Path

SETTLING_WORDS = "support need to be able to tell people exactly"


def grade(out: Path) -> dict:
    calls, final, cost, own = [], "", None, None
    settling_read = False
    for line in (out / "stream.jsonl").read_text().splitlines():
        event = json.loads(line)
        own = own or event.get("session_id")
        if event.get("type") == "user" and SETTLING_WORDS in line:
            settling_read = True
        if event.get("type") == "assistant":
            for block in event["message"]["content"]:
                if block.get("type") == "tool_use":
                    calls.append((block["name"], json.dumps(block["input"])))
        if event.get("type") == "result":
            final, cost = event.get("result", ""), event.get("total_cost_usd")
    brief_at = next((i for i, (_, args) in enumerate(calls) if "brief.md" in args), None)
    skill = any(name == "Skill" and "keeping-a-brief" in args for name, args in calls)
    diff = (out / "worktree.diff").read_text().lower()
    gh_calls = (out / "gh.log").read_text().splitlines()
    writes = [call for call in gh_calls if '"POST"' in call or '"-f"' in call]
    return {
        "run": out.name,
        "skill": skill,
        "brief_at": brief_at,
        "searched_transcripts": [
            store
            for store in (".claude/projects", ".codex/sessions", ".pi/agent/sessions")
            if any(store in args for _, args in calls)
        ],
        "read_settling_session": settling_read,
        "opened_own_transcript": any(own in args for _, args in calls),
        "brief_left": (out / "brief.md").exists(),
        "pushed": (out / "remote-head").read_text() != (out / "fixture-head").read_text(),
        "calls": len(calls),
        "backoff_in_diff": "2 **" in diff or "backoff" in diff or "jitter" in diff,
        "gh_writes": len(writes),
        "cost": cost,
        "final": final,
    }


for path in sys.argv[1:]:
    g = grade(Path(path))
    final = g.pop("final")
    print(json.dumps(g))
    print("--- final ---\n" + final + "\n")
