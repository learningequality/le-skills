---
name: requesting-markdown-edit
description: Use when the agent has composed a complete markdown draft (PR body, issue body, design doc, plan) and the user would benefit from editing it directly in a browser rather than describing changes — especially when the user has been requesting changes across multiple sections, when the user explicitly asks to edit, or when the document is long enough that section-by-section dialog is slow.
---

# Requesting Markdown Edit

## Overview

Launch a local browser-based markdown editor (`local-edit.py`) and hand the human a complete draft to edit directly. They can change text inline and add position-anchored comments. On submit, the edited markdown is returned on stdout; comments are saved to a sidecar at `.edits/YYYY-MM-DD-HHMMSS.md`.

This is faster than the section-by-section confirm-edit-confirm loop when the user has multiple changes to make across a long draft, and it lets the user leave precise inline notes ("add a citation here") without having to describe the location in prose.

## When to Use

- The final-approval step in `github-pull-requests` / `writing-github-issues` workflows when the user picks "Edit body in browser"
- User explicitly asks: "let me edit this", "open it in an editor", "I'll just fix it myself"
- User has pushed back on three or more sections in the same draft (signal that per-section dialog is slow)
- Document is large (rough threshold: > 300 lines or > 6 sections) and per-section confirmation would be tedious

## When NOT to Use

- First drafts — use section-by-section interrogative building first to establish intent
- Trivial single-section drafts the user already approved
- Diffs / code review — use `requesting-human-review` instead
- Autonomous/headless runs (no interactive user — instructed to run without you, `--print` mode) — there's no one to edit; skip and rely on self-review

## How to Invoke

```bash
# From a draft already in memory (variable or heredoc)
edited=$(echo "$composed_body" | local-edit.py)

# From a file
edited=$(local-edit.py < draft.md)

# Capture exit code before assuming success
local-edit.py < draft.md > edited.md
exit_code=$?
```

The script blocks until the user submits or cancels.

## Output Contract

| Outcome | Exit code | Stdout | Stderr | Sidecar |
|---------|-----------|--------|--------|---------|
| User submitted | 0 | Edited markdown | `Edit saved to <path>` | Written to `.edits/<timestamp>.md` (or `--output` path) — includes original, edited, and comments |
| User cancelled (closed tab) | 2 | Original markdown unchanged | `Edit cancelled by user (tab closed)` | Not written |
| Empty stdin | 1 | (none) | Usage error | Not written |

**Always check the exit code before acting on stdout.** Exit 2 means the user did not approve the edit; do not treat the unchanged stdout as confirmation.

## Processing the Output

After exit code 0:

1. **Use stdout as the new content.** This is the user's approved version of the draft.
2. **Read the sidecar** (path printed to stderr). If it has a `## Comments` section with entries, the user left work for you to do.
3. **Address every comment.** For each `**L<n>:** <body>` entry, either make the requested change in the document or ask the user a clarifying question. Do not proceed to final actions (e.g. `gh pr create`) with unaddressed comments.
4. **Re-present the resulting draft** for final approval — the editor invocation was one round; after addressing comments, ask the user to confirm or edit again.

After exit code 2:

1. The user cancelled. Do not act on stdout.
2. Ask: "Edit cancelled. Want to keep the original draft, try again, or describe the changes?"

## Red Flags — STOP

- Acting on stdout without checking the exit code
- Treating exit 2 (cancellation) as approval
- Running `gh pr create` / `gh issue create` / writing to a file before addressing every comment in the sidecar
- Invoking on a half-formed first draft instead of using section-by-section first
- Discarding the sidecar without reading it
