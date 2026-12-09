---
name: validating-an-issue
description: Use before drafting an issue that reports a flaw in code, and before work starts on an issue someone else filed
---

# Validating an issue

Each check is a search or a run, on the default branch. What it finds changes the issue: its scope, its approach, or whether it is filed at all. Scope and Claims apply to an issue reporting a flaw in code; Approach, Context and Overlap to every issue.

## Scope: the flaw, not the symptom

The error someone saw is one instance of a flaw: a missing check, an unguarded read, a wrong assumption. Name the flaw, then:

- Search the code for its other sites: the sibling views, handlers, pages and viewset methods doing the same thing, and the other models the same code serves.
- Try every role and entry point that reaches it, not only the one reported.
- Search the open issues for one that covers it.

Then:

- Other sites → one issue for the flaw, naming every site.
- A covering issue → add this to it, or file this as its sub-issue.
- The flaw lives in a shared library, another repository, or upstream code the repo bundles (the design system, Perseus, a vendored player) → file it there, or name that owner in the issue.

## Claims: run them

An implementer trusts an issue's claims without checking them, so each one is shown, not stated:

- **Current behaviour** ("already rejects", "already handled", "works for X"): run the request or command and read its whole output, the response body and not only the status code. A rejection for the wrong reason is a second bug, never a reason to scope one out.
- **Expected behaviour:** run it end to end, including any command it tells a user to run. A recovery step that fails on the same input is not an expected behaviour.
- **Premises from notes, plans or an earlier session:** check each against the code before it shapes the issue.

Where a claim cannot run, trace it through the code to what it returns. A claim neither run nor traced is cut.

## Approach: the codebase's own

Before the issue names a mechanism, search for how the codebase already solves the same problem: a composable, a helper, a pattern several files share. Name that. A new dependency, or a second pattern beside an existing one, is the wrong fix.

## Context: everything beyond the common stack

An implementer is assumed to know, or to look up for themselves, the technologies the project is built on throughout: its framework, its language's standard library, its database. Everything else the work needs is in the issue:

- **A spec or standard the work depends on:** what the code must do under it, stated in the issue so the implementer never opens the spec to learn it, each rule cited to its subsection. A citation is for checking the digest, never in place of it.
- **Work the issue depends on:** data, an account, an API not yet exposed, a change in another repository. When the implementer cannot do it or cannot reach it, it is a blocked-by relationship to the issue that does it, never a step left implied.

## Overlap: open work

- List the open PRs touching the files the issue names: `gh pr list --state open --limit 500 --json number,title,files`. A PR listing exactly 100 files has more: `gh api --paginate repos/OWNER/REPO/pulls/N/files --jq '.[].filename'`.
- A PR already doing the work → name it in the issue, or add to it instead of filing.
- Work that must land after another issue → a blocked-by relationship, never only a line in notes or the body.
