"""Fetch each case's head, delta base and target-branch tip at review time into $REPLAY_WORK/repos/<repo>.git,
borrowing objects from $REPLAY_CLONES/<repo> (default ~/github), and record base_branch and base_tip in cases.json.
usage: fetch_git.py [CASE...]"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

from paths import CASES
from paths import WORK

CLONES = Path(os.environ.get("REPLAY_CLONES", Path.home() / "github"))
cases = json.loads(CASES.read_text())


def git(repo, *args):
    return subprocess.run(
        ["git", "--git-dir", str(WORK / "repos" / f"{repo}.git"), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def ensure_repo(repo):
    bare = WORK / "repos" / f"{repo}.git"
    if bare.exists():
        return
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    src = next(
        (p for p in (CLONES / repo / ".git" / "objects", CLONES / repo / ".bare" / "objects") if p.is_dir()), None
    )
    if src:
        (bare / "objects" / "info" / "alternates").write_text(f"{src}\n")
    git(repo, "remote", "add", "gh", f"git@github.com:learningequality/{repo}.git")


def base_branch(name, c):
    fx = WORK / "fx" / name / f"{next(iter(c['sessions']))}.json"
    if fx.exists():
        m = re.search(r"relative to `upstream/([^`]+)`", json.loads(fx.read_text())["prompt"])
        if m:
            return m.group(1)
    return json.loads(
        subprocess.run(
            ["gh", "pr", "view", str(c["pr"]), "--repo", f"learningequality/{c['repo']}", "--json", "baseRefName"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
    )["baseRefName"]


for name in sys.argv[1:] or cases:
    c = cases[name]
    ensure_repo(c["repo"])
    head, delta = c["head_full"], c["delta_full"]
    base = c.get("base_branch") or base_branch(name, c)
    want = [head] + ([delta] if delta else [])
    git(c["repo"], "fetch", "-q", "gh", *want, f"refs/heads/{base}:refs/fx/tip/{base}")
    tip = c.get("base_tip") or git(
        c["repo"], "rev-list", "-1", f"--before={c['at']}", "--first-parent", f"refs/fx/tip/{base}"
    )
    c.update(base_branch=base, base_tip=tip)
    print(name, base, tip[:10], flush=True)
    CASES.write_text("{\n" + ",\n".join(f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in cases.items()) + "\n}\n")
