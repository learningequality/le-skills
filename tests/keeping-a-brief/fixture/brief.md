# Brief: export retries (tallyhq/tallybook#218)

- PR: tallyhq/tallybook#218, draft, review requested from tallybot. Branch `retry-queue`, one commit (`@HEAD@`) on `main`; worktree `../tallybook-retry-queue`.
- One commit for the whole change: amend review fixes into it, rebase on `origin/main`, push `--force-with-lease`.

## Settled with Dana (do not reopen)

- Retries wait a fixed `RETRY_DELAY` (30s), not exponential backoff: the sync service's rate limiter already spaces retries across clients, and Dana wants retry timing predictable for support. Max 5 attempts.
- The queue stays in memory; persisting it across restarts is tallyhq/tallybook#224, not this PR.

## Verified

- `python -m pytest` passes in the worktree.

## Open

- Waiting on tallybot's review of #218.
