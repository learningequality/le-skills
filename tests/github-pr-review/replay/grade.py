"""Blind-grade replay outputs against rubrics.json. usage: grade.py BATCH RUN_ID...
Each run's reviews go to $REPLAY_WORK/grades/BATCH/<random id>.md, the id-to-run map to map.json.
A case with no rubric is a control: only its blocking findings are judged."""

import json
import random
import secrets
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from paths import RUBRICS
from paths import WORK

batch, runs = sys.argv[1], sys.argv[2:]
G = WORK / "grades" / batch
G.mkdir(parents=True, exist_ok=True)
rubrics = json.loads(RUBRICS.read_text())
mapping = json.loads((G / "map.json").read_text()) if (G / "map.json").exists() else {}
random.shuffle(runs)

PROMPT = """You are grading one automated code review against what a human maintainer later asked for. You see only the review.

PR context: {context}

Ground-truth items:
{items}

For each item give verdict "hit" (the review raises it clearly), "partial" (raises part of it, or only as a vague aside), or "miss"; and the severity the review gives it (blocking / suggestion / nitpick / praise / none). Then list every finding the review tags blocking, one short line each, and say whether a reasonable maintainer would agree it must be fixed before merge ("valid") or not ("dubious"), with a few words why. Also list any finding that asks the author to ADD something the PR does not need (a dependency, a new code path, more tests, a refactor outside the diff) as "growth".

Reply with ONLY a JSON object:
{{"items": {{"<id>": {{"verdict": "...", "severity": "...", "quote": "<=20 words from the review"}}}}, "blocking": [{{"title": "...", "judgement": "valid|dubious", "why": "..."}}], "growth": ["..."], "event": "REQUEST_CHANGES if any blocking, COMMENT if any suggestion or nitpick, else APPROVE"}}

=== REVIEW ===
{review}
"""


def review_text(run):
    parts = [p.read_text() for p in sorted((WORK / "out" / run).glob("*.md"))]
    return "\n\n---\n\n".join(parts) or "(the review pass wrote nothing)"


def grade(run):
    case = run.split("-")[0]
    key = next((k for k, v in mapping.items() if v == run), None) or secrets.token_hex(3)
    mapping[key] = run
    text = review_text(run)
    (G / f"{key}.md").write_text(text)
    rub = rubrics.get(case) or rubrics.get(
        case.removesuffix("r0"), {"context": "A PR a maintainer approved without asking for changes.", "items": {}}
    )
    items = "\n".join(f"- {k}: {v}" for k, v in rub["items"].items()) or "(none: this is a control)"
    prompt = PROMPT.format(context=rub["context"], items=items, review=text)
    res = subprocess.run(
        ["claude", "-p", "--model", "opus", "--setting-sources", "", "--tools", "", "--output-format", "json"],
        input=prompt,
        capture_output=True,
        text=True,
    )
    body = json.loads(res.stdout)["result"]
    (G / f"{key}.json").write_text(body[body.find("{") : body.rfind("}") + 1])
    return key


with ThreadPoolExecutor(6) as pool:
    for key in pool.map(grade, runs):
        print("graded", key, flush=True)
(G / "map.json").write_text(json.dumps(mapping, indent=1))
