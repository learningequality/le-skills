"""Export each case's recorded review prompts from the agent host into $REPLAY_WORK/fx/<case>/<kind>.json.
usage: AGENT_HOST=<ssh host> pull_prompts.py [CASE...]"""

import json
import os
import subprocess
import sys

from paths import CASES
from paths import HERE
from paths import WORK

host = os.environ["AGENT_HOST"]
cases = json.loads(CASES.read_text())
for name in sys.argv[1:] or cases:
    c = cases[name]
    out = WORK / "fx" / name
    out.mkdir(parents=True, exist_ok=True)
    for kind, session in c["sessions"].items():
        dest = out / f"{kind}.json"
        if session == "synth" or dest.exists():
            continue
        data = subprocess.run(
            [
                "ssh",
                "-o",
                "BatchMode=yes",
                host,
                "python3",
                "-",
                f"learningequality/{c['repo']}",
                str(c["pr"]),
                session,
            ],
            stdin=(HERE / "export.py").open(),
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        dest.write_text(data)
        print(name, kind, len(json.loads(data)["prompt"] or ""))
