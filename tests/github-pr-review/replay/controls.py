"""Print which of REPO:PR... are control candidates: merged, last bot review APPROVED, no later human CHANGES_REQUESTED."""

import json
import subprocess
import sys

BOT = "rtibblesbot"

for arg in sys.argv[1:]:
    repo, pr = arg.split(":")
    full = f"learningequality/{repo}"
    try:
        info = json.loads(
            subprocess.run(
                [
                    "gh",
                    "pr",
                    "view",
                    pr,
                    "--repo",
                    full,
                    "--json",
                    "state,author,headRefOid,title,files,closingIssuesReferences",
                ],
                check=True,
                capture_output=True,
                text=True,
            ).stdout
        )
        reviews = json.loads(
            subprocess.run(
                ["gh", "api", f"repos/{full}/pulls/{pr}/reviews"], check=True, capture_output=True, text=True
            ).stdout
        )
    except subprocess.CalledProcessError:
        continue
    if info["state"] != "MERGED" or info["author"]["login"] == BOT:
        continue
    bot = [r for r in reviews if r["user"]["login"] == BOT]
    if not bot or bot[-1]["state"] != "APPROVED":
        continue
    later = [r for r in reviews if r["user"]["login"] != BOT and r["submitted_at"] > bot[-1]["submitted_at"]]
    if any(r["state"] == "CHANGES_REQUESTED" for r in later):
        continue
    files = [f["path"] for f in info["files"]]
    print(
        json.dumps(
            {
                "pr": arg,
                "head": bot[-1]["commit_id"][:8],
                "same_head": bot[-1]["commit_id"] == info["headRefOid"],
                "rounds": len(bot),
                "issues": [i["number"] for i in info["closingIssuesReferences"]],
                "files": len(files),
                "tests": sum("test" in f for f in files),
                "title": info["title"],
            }
        )
    )
