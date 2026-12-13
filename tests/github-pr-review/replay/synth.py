"""Build first-review core prompts with coding-agent's build_review_prompt, for cases whose transcripts are gone.
Run with coding-agent's venv python, CODING_AGENT set to its checkout (default ~/github/coding-agent).
usage: synth.py CASE..."""

import json
import os
import subprocess
import sys
from pathlib import Path

from paths import CASES
from paths import WORK

sys.path.insert(0, os.environ.get("CODING_AGENT", str(Path.home() / "github" / "coding-agent")))
from github_agent.prompts import SECURITY_DISCLAIMER  # noqa: E402
from github_agent.review_classify import test_lens_applies  # noqa: E402
from github_agent.tasks.review_prompts import build_review_prompt  # noqa: E402

CWD = "/SYNTH/RUN"
cases = json.loads(CASES.read_text())


def sh(*cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


for name in sys.argv[1:]:
    c = cases[name]
    full = f"learningequality/{c['repo']}"
    gd = ["git", "--git-dir", str(WORK / "repos" / f"{c['repo']}.git")]
    mb = sh(*gd, "merge-base", c["head_full"], c["base_tip"]).strip()
    stat = sh(*gd, "diff", "--stat=80", f"{mb}..{c['head_full']}")
    files = sh(*gd, "diff", "--name-only", f"{mb}..{c['head_full']}").split()
    refs = json.loads(sh("gh", "pr", "view", str(c["pr"]), "--repo", full, "--json", "closingIssuesReferences"))
    issues = [
        json.loads(sh("gh", "issue", "view", str(i["number"]), "--repo", full, "--json", "number,title,body"))
        for i in refs["closingIssuesReferences"]
    ]
    prompt = build_review_prompt(
        full,
        c["pr"],
        output_path=f"{CWD}/.reviews/core.md",
        disclaimer=SECURITY_DISCLAIMER,
        skill_content="(skill)",
        base_ref_name=c["base_branch"],
        diff_stat=stat,
        linked_issues=issues,
        ci_status="passing",
        test_value_lens="(lens)" if test_lens_applies(files) else "",
        shard_files=files,
        shard_index=1,
        shard_total=1,
    )
    (WORK / "fx" / name).mkdir(parents=True, exist_ok=True)
    (WORK / "fx" / name / "core.json").write_text(json.dumps({"prompt": prompt, "cwd": CWD, "synth": True}))
    print(name, len(files), "files", [i["number"] for i in issues], len(prompt))
