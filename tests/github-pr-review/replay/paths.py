import os
from pathlib import Path

HERE = Path(__file__).parent
WORK = Path(os.environ.get("REPLAY_WORK", Path.home() / ".cache" / "pr-review-replay"))
CASES = HERE / "cases.json"
RUBRICS = HERE / "rubrics.json"
