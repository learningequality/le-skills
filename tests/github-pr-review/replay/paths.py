import json
import os
from pathlib import Path

HERE = Path(__file__).parent
WORK = Path(os.environ.get("REPLAY_WORK", Path.home() / ".cache" / "pr-review-replay"))
CASES = HERE / "cases.json"
RUBRICS = HERE / "rubrics.json"
PRIVATE_CASES = WORK / "cases.private.json"
PRIVATE_RUBRICS = WORK / "rubrics.private.json"


def _read(path):
    return json.loads(path.read_text()) if path.exists() else {}


def load_cases():
    return {**_read(CASES), **_read(PRIVATE_CASES)}


def load_rubrics():
    return {**_read(RUBRICS), **_read(PRIVATE_RUBRICS)}


def _dump(path, cases):
    path.write_text("{\n" + ",\n".join(f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in cases.items()) + "\n}\n")


def save_cases(cases):
    private = _read(PRIVATE_CASES)
    _dump(CASES, {k: v for k, v in cases.items() if k not in private})
    if private:
        _dump(PRIVATE_CASES, {k: cases[k] for k in private})
