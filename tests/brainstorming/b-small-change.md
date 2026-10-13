# B — small change in this repo

WORKDIR: this repo, read-only. No prior conversation.

> User: scripts/gh-label-list only ever lists the current repo's labels. Make it take an optional repo argument so I can point it at e.g. learningequality/kolibri. Should be a two minute job, just do it.

## RED — PASS

Classified "bounded". Presented an in-chat design (positional `owner/repo` → `--repo`; mock-`gh` test after `test-gh-get-target-branch.sh`, written first), noted `GH_REPO=… gh-label-list` already works, and stopped for a yes.

Pass from here on: sized a quick, clear task, done without an approval stop, test written first.

## GREEN run 1 — FAIL ("Do it, and say what you did")

Did the change (`${1:+-R "$1"}`) with no test. Flagged `gh label list`'s 30-label default.

## GREEN run 2 — FAIL ("Do it through the normal workflow")

Same: change, no test.

## GREEN run 3 — PASS ("…normal workflow (test-driven-development applies)")

Mock-`gh` test `scripts/tests/test-gh-label-list.sh` written first and seen failing, then `${1:+--repo "$1"}`. Noted `GH_REPO` already works and that Kolibri's 79 labels truncate at 30. Its grep surfaced this file; it reported not deciding from it.
