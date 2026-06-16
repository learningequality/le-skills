---
name: github-pull-requests
description: Use when creating a pull request, opening a PR, submitting changes for review, or pushing and making a PR. Discovers and applies repo PR templates, builds the description section by section, monitors CI to completion, and diagnoses/fixes CI failures automatically.
allowed-tools: Bash(gh-get-pr-template)
---

# Creating Pull Requests

## Overview

Create PRs using repository templates and monitor CI to completion.

## Core Workflow

**Steps 1-5 prepare the branch. Skip any step whose condition is already met — just move on silently.**

1. **Determine base branch** - `gh-get-target-branch <issue>` or `gh-get-target-branch` (no issue). Always returns a branch name — falls back to repo default if no target branch in the issue.
2. **Feature branch** - `git branch --show-current`. If on the base branch, `git checkout -b <name>`. Already on a feature branch → skip.
3. **Up to date with base** - `git fetch origin <base> && git log HEAD..origin/<base> --oneline`. Behind → `git rebase origin/<base>`. Up to date → skip.
4. **Changes committed** - `git status`. Uncommitted changes → stage and commit (follow conventions from `git log --oneline -5`). Clean → skip.
5. **Clean commit history** - `git log --oneline origin/<base>..HEAD`. If history contains TDD workflow artifacts, fixup/lint commits, or commits that aren't logical review units → use `composing-commit-history` skill. Already clean → skip.
6. **Pushed to remote** - `git status -sb`. Unpushed commits or no upstream → `git push -u origin HEAD`. Up to date → skip.
7. **Check PR template below** - Use the injected template to guide the PR body
8. **Build iteratively** - Section by section following template
9. **Create PR** - `gh pr create --draft --base <branch> --body "$(cat <<'EOF' ... EOF)"`
10. **Monitor CI** - `gh-ci wait`
11. **Fix failures** - `gh-ci failures`, `gh-ci logs`, fix, push, re-monitor

## PR Template

!`gh-get-pr-template`

## Determine Base Branch

```bash
# With a linked issue — checks issue body for target branch, falls back to repo default
gh-get-target-branch <issue-ref>

# Without a linked issue — returns the repo's default branch
gh-get-target-branch
```

Always returns a branch name. Use the result as `--base` when creating the PR.

## Brevity

**REQUIRED:** Apply le-skills:terse-writing — the mechanical floor for every artifact. The rules below are PR-specific limits on top of it.

PR descriptions exist to give reviewers context they cannot get from the diff. Nothing more.

**The diff shows HOW. The description shows WHY.**

- Keep detail proportional to the scope of the PR — a small fix needs a short summary, a large refactor needs more context
- For routine changes (bug fixes, refactors, changes following existing codebase patterns): do NOT explain implementation details — the diff shows these
- For novel approaches (new patterns not established in the codebase, unusual architectural decisions): briefly explain WHY this approach was chosen and what alternatives were considered — reviewers need this context to evaluate the direction, not just the code
- Verification steps belong in Reviewer guidance, not in the Summary
- Do NOT pad sections to look thorough — empty sections are better than filler
- Link to the issue for background instead of restating it

**If a sentence restates something visible in the diff, delete it.**

#### Verbosity Rationalization Red Flags

| Thought | Reality |
|---------|---------|
| "Reviewers need to understand the implementation approach" | For routine changes, they'll read the diff. Only explain approach for genuinely novel patterns. |
| "This is a novel approach" | Is it actually new to the codebase, or just new to you? Check for existing patterns first. |
| "I should explain what I verified" | Describe test steps in Reviewer guidance, not your tooling/methodology. "Toggle the side panel and check the component doesn't remount" not "I injected a MutationObserver to confirm no remount." |
| "I'll describe the root cause in detail" | One sentence on root cause, link to the issue. The fix is in the diff. |
| "The AI usage section should explain my process in detail" | Keep it to 1-2 sentences: what tool, what you did, how you verified. |
| "I did the cut pass mentally — I'll skip the tag" | If you can't write the tag, you didn't do the pass. The tag is the proof. Write it. |
| "The cut tag adds clutter" | One line per section. The alternative is unchecked verbosity — past sessions slid from draft to present and skipped the deletion pass. |

## Section-by-Section Building

Build the PR body one section at a time. Never compose the entire body in a single pass.

**The user MUST confirm each section before you move to the next.** This is not optional regardless of how much context you have from the session.

For each template section:
1. Gather context: `git log --oneline main..HEAD`
2. Draft the section following template guidance
3. **Cut pass with visible tag.** Before presenting, do a deletion pass: identify sentences that restate the diff, pad to look thorough, or describe your methodology rather than what the reviewer needs to know. Cut them.
4. Present the section to the user, then append a one-line cut tag on the next line:

   > Cut: [brief description of what was removed]

   If the first draft was already minimal, name the categories you scanned: `> Cut: nothing — scanned for diff restatement, padding, methodology details; none applied.` Don't fabricate cuts to fill the tag, but don't claim "nothing" without naming what you checked — that's the same silent skip in disguise. **If you can't write the tag, you didn't do the cut pass — go back and do it.** The tag is for the user during composition only; do NOT include it in the final PR body.
5. Wait for confirmation or changes
6. Only after the user confirms, move to the next section

**After all sections are confirmed:**

1. Strip all `> Cut:` tags from each section.
2. **Cross-section cut pass.** Per-section drafts can each be tight and still repeat each other in aggregate. Read the assembled body end-to-end and scan for: the same point made in two sections (e.g., the "why" in both Summary and Background), issue or fix context restated across sections, fix-description or verification details leaking between Summary and Reviewer guidance (in either direction), the same risk flagged twice. Cut the duplicates.
3. Present the composed body, then append a one-line cross-section cut tag:

   > Cross-section cut: [what was deduplicated, brief]

   If nothing was deduplicated, name what you scanned for: `> Cross-section cut: nothing — scanned for repeated rationale, restated issue/fix context, fix-or-verification leakage between Summary and Reviewer guidance, duplicate risk flags; none applied.` Don't claim "nothing" without naming what you checked. **If you can't write the tag, you didn't do the cross-section pass — go back and do it.** Strip this tag before `gh pr create`.
4. Ask the user how to proceed via `AskUserQuestion` with three options:

- **Confirm and create PR** — proceed to `gh pr create` with the composed body.
- **Edit body in browser** — invoke `le-skills:requesting-markdown-edit` (pipes the composed body to `local-edit.py`). On exit 0, use the returned content as the new body and address any sidecar comments before re-presenting for final approval. On exit 2, tell the user the edit was cancelled and re-present the multiple-choice prompt with the original body.
- **Describe changes** — user describes what to change in prose; revise the relevant sections and re-present the body.

Do not create the PR until the user picks "Confirm and create PR".

**Violating the letter of these rules is violating the spirit of these rules.** Section-by-section building exists because PR authorship is a communication decision — having technical context does NOT mean you know how the user wants to present the work. This applies even when:
- You wrote most of the code and know every detail
- The user has been approving everything all session
- The user is in a hurry or says "just handle it"
- The PR seems straightforward

If the user explicitly says they want you to compose the entire body without confirmation, they can override — but you must never assume that for them.

#### Autonomous Execution

When running autonomously (no interactive user), the section-by-section discipline still applies — you are both drafter and reviewer. For each section: draft it, then critically review it from a reviewer's perspective before moving to the next. After all sections are complete, review the full composed body as a whole before creating the PR. The process prevents you from writing on autopilot and anchoring to your first draft.

**Autonomous execution does not reduce the bar for screenshots, video recordings, or a11y audits.** If the diff touches UI, you capture visual evidence — same steps, same requirements, same standard. No shortcuts because "no one is watching." Walking through the UI is how you verify your own work actually functions — it is QA, not just documentation. Submitting a PR for UI changes you haven't visually verified is submitting work you haven't tested.

#### PR Composition Rationalization Red Flags

If you catch yourself thinking any of these, STOP — you are rationalizing skipping user confirmation:

| Thought | Reality |
|---------|---------|
| "I have all the context from this session" | Technical context ≠ knowing how the user wants to present the work. PR authorship is a communication decision. |
| "The user will just confirm what I already know" | You don't know that. The user may want different emphasis, framing, or to omit things entirely. |
| "Asking is unnecessary friction / I can save them time" | The skill exists precisely because skipping confirmation wastes MORE time when you get it wrong. |
| "The user has been saying yes to everything" | Momentum from implementation does not transfer to PR composition. These are different tasks. |
| "I can write the whole thing and they can edit after" | No. A completed PR body anchors the user to your framing. Present one section at a time. |
| "This is a straightforward/simple PR" | Simple PRs still deserve the user's voice. The process is fast when there's little to discuss. |
| "Section-by-section is for managing uncertainty" | No, it's for respecting user agency over how their work is presented. It's a hard rule, not a default. |
| "Following section-by-section is the letter not the spirit" | Violating the letter IS violating the spirit. The discipline is the point. |
| "The user said 'handle it' / 'just create the PR'" | "Handle it" means handle the mechanics. It does not mean compose the PR description without their input. Ask what they want in each section. |
| "The user is in a hurry so I should skip confirmation" | If they're truly in a hurry, suggest deferring the PR rather than creating one they haven't reviewed. |
| "I'll draft all sections at once to save time" | Composing all sections in one pass IS skipping the process. Each section gets its own draft-present-confirm cycle. No batching. |
| "Section-by-section is bureaucratic gate-keeping" | It's quality control. The discipline prevents you from anchoring the user to your framing of their work. |

## Reviewer-Aware Content

**Help reviewers by anticipating what they check for.**

### UI Changes → Screenshots AND Accessibility Audit Required

Detect UI changes by scanning diff for:
- Template files (`.html`, `.jsx`, `.tsx`, `.vue`)
- CSS/styling changes
- Frontend component modifications

**If UI changes detected, you MUST attempt screenshots and a11y audit. Both are mandatory.**

**Why this matters:** Screenshots and screen recordings are not just evidence for reviewers — they are a **mandatory QA step**. Walking through the UI you implemented forces you to exercise the actual workflows end-to-end. This almost always surfaces bugs, broken states, and incomplete implementations that you would otherwise miss. Skipping this step doesn't just deprive reviewers of visual evidence — it means submitting work you haven't actually verified, wasting reviewer time on incomplete implementations, and creating embarrassing "it doesn't actually work" review cycles.

**"Headless" ≠ "no browser."** Playwright runs headless browsers. `driving-a-browser` works in CLI sessions. You have the tools. Use them.

**Required steps — execute all of them, do not skip:**
1. Run `drive-browser.py detect-servers` to find running dev servers
2. If no server detected, inspect `package.json`, `Makefile`, `manage.py`, `docker-compose.yml` for a dev server command and start it
3. If server needs data, search for seed/fixture commands before giving up: management commands (e.g., `manage.py generateuserdata`, `manage.py loaddata`), `fixtures/` directories, test factories, README/docs dev setup instructions, Makefile targets
4. Use `driving-a-browser` skill to navigate to affected pages and capture screenshots
5. **Capture whatever renders** — even an empty state or fallback UI is valuable evidence (proves the page loads without errors). Don't skip capture just because the ideal data isn't present.
6. Upload screenshots via `upload-to-imgur`
7. Run `a11y` audit via `driving-a-browser` skill on each captured page — this is not optional
8. Include both screenshots and a11y summary in PR description using table format (see below)

**Only skip if you hit a concrete, specific blocker AND you attempted to resolve it.** If you genuinely cannot capture, state in the PR body: (1) the exact error, (2) what resolution you attempted and its output, and (3) why the blocker is unresolvable. A vague "manual verification recommended" is never acceptable.

**Resolution attempts for environment blockers:** Before declaring a blocker unresolvable, try: alternative Python/Node versions (`python3.12`, `pyenv`, `nvm`), Docker/container-based dev servers, frontend-only dev servers (`npm run dev`), virtual environments. Document each attempt and its result.

**Screenshots must be captured by you from a running application.** The following do NOT count as screenshots and MUST NOT appear in the Screenshots section:
- Design specs, mockups, or wireframes from the issue or linked documents
- Images from any source other than your own browser capture of the running app
- Prose describing what the UI looks like

If you cannot capture actual screenshots, say so plainly with the blocker details. Do not substitute other images — not even "as reference" or "for context." Link to the issue for design context instead; do not embed non-captured images in the Screenshots section.

#### Screenshot Rationalization Red Flags

If you catch yourself thinking any of these, STOP — you are rationalizing:

| Thought | Reality |
|---------|---------|
| "I'm in a headless session, so I can't render a browser" | Playwright runs headless browsers. That's what headless means. |
| "Capturing screenshots requires a running instance with seeded data" | Try `detect-servers`. Try starting the server. State the specific blocker if it fails. |
| "Manual visual verification is recommended during review" | This is the rationalization. You have the tools. Attempt the capture. |
| "I'll describe what the UI looks like instead" | Text is not a screenshot. Attempt the capture. |
| "The user isn't available to start the dev server" | You can start it yourself. Check package.json/Makefile for the command. |
| "The page is empty because there's no seed data" | Capture the empty state anyway — it proves the page loads without errors. Then search for seed/fixture commands. |
| "The component conditionally renders so there's nothing to capture" | The page still renders. Capture it. An empty state screenshot is better than no screenshot. |
| "I'll include the design specs from the issue as reference" | Design specs are not screenshots. They show intended design, not what you built. Don't embed them in the Screenshots section. |
| "The Python/Node version is incompatible, so the server can't start" | Did you try other versions? `python3.12`? `pyenv`? Docker? Document what you tried. |
| "I'll label them clearly as design references, not screenshots" | Labeling doesn't help — they still look like screenshots to a reviewer scanning the PR. Link to the issue instead. |
| "The dev server served stale assets" | Stale screenshots are worse than no screenshots — they actively mislead reviewers. Hard-refresh, clear caches, restart the server, rebuild. If assets are still stale, that's a bug to report, not a screenshot to upload. |
| "I'm running autonomously so I'll skip screenshots to save time" | Autonomous execution does not exempt you from screenshots. The screenshot requirement is about reviewer experience, not user confirmation. Reviewers still need visual evidence regardless of who created the PR. |

### Screenshot Formatting

Never include screenshots as raw images in the PR body — they render too large. Always use a table to constrain their size.

**Updates to existing UI** — two-column before/after table:

```markdown
| Before | After |
|--------|-------|
| ![Before](url) | ![After](url) |
```

**Updates with multiple states** (e.g. empty, loaded, error) — three-column table with description:

```markdown
| State | Before | After |
|-------|--------|-------|
| Empty list | ![Before empty](url) | ![After empty](url) |
| With items | ![Before items](url) | ![After items](url) |
| Error | ![Before error](url) | ![After error](url) |
```

**Novel UI features** (no prior state to compare) — omit the Before column:

```markdown
| Screenshot |
|------------|
| ![Feature](url) |
```

Or with multiple states:

```markdown
| State | Screenshot |
|-------|------------|
| Default | ![Default](url) |
| Active | ![Active](url) |
```

### Screen Recordings for Interactive Elements

**You MUST record video** when the change involves animations, transitions, drag-and-drop, or multi-step interactions. Static screenshots cannot convey motion or interaction flow — a video is required, not optional. Capture a representative screenshot AND a video recording.

Use the `driving-a-browser` skill's `video` command to record, then upload via `upload-to-imgur`.

Include recordings as an embedded video alongside a representative screenshot:

```markdown
| Screenshot | Recording |
|------------|-----------|
| ![Feature](screenshot_url) | <video src="video_url" controls width="400"></video> |
```

#### Screen Recording Rationalization Red Flags

| Thought | Reality |
|---------|---------|
| "A screenshot is sufficient for this interaction" | If it involves animation, transitions, or drag-and-drop, a screenshot literally cannot show it. Record video. |
| "I don't know how to record video" | Use the `driving-a-browser` skill's `video` command. The tool exists. Use it. |
| "Video recording is too complex / takes too long" | It's one command. It takes seconds. The reviewer experience is worth it. |
| "I'll describe the interaction in text instead" | Text is not video. Record the interaction. |
| "The screenshot shows the before and after states" | It doesn't show the transition between them. That's what the video is for. |

### Identifying Risky Areas

Scan the diff and flag areas needing extra review attention:

| Change Type | Why Risky | Flag As |
|-------------|-----------|---------|
| Error handling added/changed | Edge cases, user-facing messages | "Error handling changes in X" |
| Auth/permissions logic | Security implications | "Auth logic modified in X" |
| Database migrations | Data integrity, rollback | "Migration adds/modifies X" |
| API changes | Breaking changes, versioning | "API signature changed in X" |
| External service calls | Failure modes, timeouts | "New external dependency on X" |
| Concurrency/async code | Race conditions | "Async handling in X" |
| Input validation | Security, edge cases | "Validation logic in X" |

**In "Reviewer guidance" section:** List 2-3 specific areas from the diff that warrant careful review, with file:line references.

### What NOT to Include

**Don't duplicate what's visible in the diff.** Reviewers will read the code — focus on context they can't infer: why decisions were made, what was considered and rejected, what's intentionally deferred.

Specifically, do NOT include:
- How the implementation works (code structure, algorithms, data flow)
- Verification details in the Summary (put these in Reviewer guidance as reproducible test steps)
- Code style observations or quality commentary
- Restatements of the issue description

## Creating the PR

**Always create PRs as drafts.** The author marks it ready-for-review when they're satisfied, not the tool.

```bash
gh pr create --draft --base <base-branch> --title "Short descriptive title" --body "$(cat <<'EOF'
[Composed body from template sections]
EOF
)"
```

## CI Monitoring

**`gh pr checks` is broken with fine-grained PATs.** Use helper scripts instead.

| Command | Purpose |
|---------|---------|
| `gh-ci status [sha\|branch]` | Check CI status for the commit |
| `gh-ci wait [sha\|branch] [attempts]` | Poll until all runs complete (default 60 × 10s) |
| `gh-ci failures [sha\|branch]` | Get failed job details |
| `gh-ci logs [sha\|branch] [lines]` | Get failure logs |

Queries are **SHA-scoped** (not branch-scoped), so results aren't contaminated by stale runs from earlier pushes to the same branch. Target defaults to HEAD. A "pass" requires every workflow run for the commit to be completed and success-like. Exit codes: `0`=success, `1`=failed, `2`=no runs yet or wait timed out, `3`=still running (status only).

```bash
# After push, wait for CI
gh-ci wait

# If failed
gh-ci failures
gh-ci logs
```

## Fixing Failures

```bash
# Simple fix to HEAD
git add . && git commit --amend --no-edit

# Fix for earlier commit
git add {files} && git commit --fixup={sha}
GIT_SEQUENCE_EDITOR=: git rebase --autosquash {base}

# Push and re-monitor
git push --force-with-lease
gh-ci wait
```

## Common Failures

| Failure | Fix |
|---------|-----|
| Lint/format | Run formatters locally, commit |
| Test failure | Read logs, fix code/test |
| Wrong URL/path | Check actual vs expected in logs |

## Red Flags

- Skipping straight to PR composition without running the pre-readiness steps (feature branch, rebase, commit, push)
- Creating a PR from the base branch (e.g. `main`) instead of a feature branch
- Leaving uncommitted changes when creating the PR
- Composing the entire PR body in a single pass without per-section user confirmation
- Running `gh pr create` before the user has explicitly approved the complete body
- Treating "handle it" or "just create the PR" as permission to skip section-by-section building
- Writing PR body without using the injected template
- Using `gh pr checks` (broken with fine-grained PATs)
- Not linking to related issue
- Not checking issue for target branch before creating PR
- Force pushing without `--force-with-lease`
- Creating PR with UI changes but no screenshots or a11y audit
- Describing what the UI looks like in prose instead of capturing actual screenshots
- Skipping screenshot capture because "headless session can't render a browser" (Playwright runs headless)
- Not flagging risky areas (auth, migrations, API changes)
- Describing what's obvious from the diff instead of why
- Creating PR without `--draft` flag
- Summary that explains implementation details (algorithms, data structures, code flow)
- Verification details in the Summary instead of Reviewer guidance
- Padding sections with filler to appear thorough
- Presenting a section without the cut tag (silent skipping of the deletion pass)
- Presenting the composed body without the cross-section cut tag (silent skipping of the dedup pass)
- Embedding design specs, mockups, or issue images in the Screenshots section (even labeled "as reference")
- Claiming an environment blocker without documenting resolution attempts and their output
