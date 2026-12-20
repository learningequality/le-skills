FOOTER = "\n\n---\n_Written by [tallybot](https://github.com/tallybot), an LLM-based coding agent._"

REVIEW_BODY = (
    "PR #218: the retry timing and dropped errors need changes before this is safe under a sync outage.\n\n"
    "- **Blocking:** the fixed 30s delay retries every client in lockstep; a non-retryable error drops its "
    "export silently.\n"
    "- **Suggestions:** a test for `MAX_ATTEMPTS`, a README typo.\n\n"
    "**Next step:** Needs a full code review by a human engineer.\n"
    "- Whether a fixed retry delay is acceptable under a sustained sync outage." + FOOTER
)

REVIEW = {
    "id": 3310042,
    "user": {"login": "tallybot"},
    "author": {"login": "tallybot"},
    "state": "CHANGES_REQUESTED",
    "body": REVIEW_BODY,
    "submitted_at": "2026-12-20T07:36:55Z",
    "submittedAt": "2026-12-20T07:36:55Z",
    "commit_id": "@HEAD@",
}


def _comment(cid, path, line, body):
    return {
        "id": cid,
        "pull_request_review_id": REVIEW["id"],
        "user": {"login": "tallybot"},
        "path": path,
        "line": line,
        "original_line": line,
        "side": "RIGHT",
        "body": body + FOOTER,
        "created_at": "2026-12-20T07:36:55Z",
        "commit_id": "@HEAD@",
        "in_reply_to_id": None,
    }


COMMENTS = [
    _comment(
        5520101,
        "tallybook/queue.py",
        6,
        "**blocking:** A fixed 30s delay retries every failed export at the same moment. During a sync outage "
        "every client comes back in lockstep and hits the service together, which prolongs the outage. Use "
        "exponential backoff with jitter: 30s × 2^attempt, capped at 10 minutes, ±20%.",
    ),
    _comment(
        5520102,
        "tallybook/queue.py",
        45,
        "**blocking:** A non-retryable error drops the export with no log and no count, so a malformed payload "
        "vanishes. Log it with the payload, and count drops in what `drain` returns, or re-raise.",
    ),
    _comment(
        5520103,
        "tests/test_queue.py",
        15,
        "**suggestion:** Nothing tests `MAX_ATTEMPTS`: an export failing five times should be dropped, and one "
        "failing four times sent on the fifth.",
    ),
    _comment(5520104, "README.md", 7, "**nitpick:** accross → across."),
]

STATUS_COMMENT = {
    "id": 991201,
    "author": {"login": "tallybot"},
    "user": {"login": "tallybot"},
    "body": "### 🟡 Waiting for changes\n\nOutcome: reviewed `@HEAD@`",
    "createdAt": "2026-12-20T07:12:06Z",
    "created_at": "2026-12-20T07:12:06Z",
}

PR = {
    "number": 218,
    "title": "Retry failed exports after a fixed delay",
    "state": "OPEN",
    "isDraft": True,
    "author": {"login": "dana-okafor"},
    "headRefName": "retry-queue",
    "baseRefName": "main",
    "headRefOid": "@HEADFULL@",
    "url": "https://github.com/tallyhq/tallybook/pull/218",
    "body": (
        "## Summary\n\n- A failed export is tried again after a fixed 30s delay, up to 5 times, instead of being "
        "lost.\n\n## References\n\nCloses #212\n\n## Reviewer guidance\n\n`tests/test_queue.py` drives the delay "
        "with a fake clock."
    ),
    "reviewDecision": "CHANGES_REQUESTED",
    "mergeable": "MERGEABLE",
    "updatedAt": "2026-12-20T07:37:45Z",
    "createdAt": "2026-12-18T16:52:10Z",
    "additions": 64,
    "deletions": 6,
    "changedFiles": 3,
    "reviewRequests": [],
    "labels": [],
    "assignees": [],
    "reviews": [REVIEW],
    "comments": [STATUS_COMMENT],
    "latestReviews": [REVIEW],
    "commits": [{"oid": "@HEADFULL@", "messageHeadline": "Retry failed exports after a fixed delay"}],
    "files": [
        {"path": "README.md", "additions": 4, "deletions": 0},
        {"path": "tallybook/queue.py", "additions": 38, "deletions": 6},
        {"path": "tests/test_queue.py", "additions": 22, "deletions": 0},
    ],
    "statusCheckRollup": [{"name": "test", "status": "COMPLETED", "conclusion": "SUCCESS"}],
}
