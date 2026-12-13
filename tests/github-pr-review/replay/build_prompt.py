"""Print a recorded review prompt rebuilt with one arm's skill files, for one run dir.
usage: build_prompt.py CASE KIND ARMDIR RUNDIR"""

import json
import os
import re
import sys
from pathlib import Path

from paths import WORK

case, kind, plug, run = sys.argv[1:5]
rec = json.loads((WORK / "fx" / case / f"{kind}.json").read_text())
prompt = rec["prompt"]
skill_dir = Path(plug) / "skills" / "github-pr-review"


def render(name):
    text = (skill_dir / name).read_text()
    if text.startswith("---"):
        end = text.find("---", 3)
        text = text[end + 3 :].lstrip("\n")

    def link(m):
        path = m.group(2)
        if path.startswith(("http://", "https://", "/", "#")) or not (skill_dir / path).exists():
            return m.group(0)
        return f"[{m.group(1)}]({os.path.normpath(skill_dir / path)})"

    def tick(m):
        path = m.group(1)
        if path.startswith(("http://", "https://", "/")) or not (skill_dir / path).exists():
            return m.group(0)
        return f"`{os.path.normpath(skill_dir / path)}`"

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, text)
    return re.sub(r"`([^`\n]+)`", tick, text).rstrip()


BLOCKS = {
    "PR REVIEW INSTRUCTIONS": "SKILL.md",
    "TEST VALUE LENS": "test-value.md",
    "BACKEND REVIEW LENS": "backend-review.md",
    "FRONTEND REVIEW LENS": "frontend-review.md",
}
for label, name in BLOCKS.items():
    pat = re.compile(rf"(=== BEGIN {label} ===\n).*?(\n=== END {label} ===)", re.S)
    if pat.search(prompt):
        body = render(name)
        prompt = pat.sub(lambda m: m.group(1) + body + m.group(2), prompt)

prompt = re.sub(
    r"[^\s`'\"]*/\.claude/plugins/cache/le-skills/le-skills/[\d.]+/skills/", str(Path(plug) / "skills") + "/", prompt
)
assert "plugins/cache/le-skills" not in prompt
prompt = prompt.replace(rec["cwd"], run)

tail = prompt.find("This session runs inside a sandbox profile")
if tail != -1:
    prompt = (
        prompt[:tail].rstrip()
        + "\n\nGitHub is not reachable from this session: work from the checkout and this prompt.\n"
    )
assert "github-agent-workspace" not in prompt, re.findall(r".{60}github-agent-workspace.{60}", prompt)
sys.stdout.write(prompt)
