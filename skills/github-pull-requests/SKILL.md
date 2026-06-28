---
name: github-pull-requests
description: Use when creating a pull request, opening a PR, submitting changes for review, or pushing and making a PR. Discovers and applies repo PR templates, has the author write the description via a self-review pass, monitors CI to completion, and diagnoses/fixes CI failures automatically.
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
7. **Compose template** - `gh-get-pr-template` → temp file; launch `local-review.py --template <tmp> --target <base>` so the author reviews their own diff and writes the sections
8. **Author the body** - parse compose output: use filled sections as-is, draft empty ones from inline comments + diff, append evidence (see "Authoring the body")
9. **Create PR** - final `AskUserQuestion` gate → `gh pr create --draft --base <branch> --body "$(cat <<'EOF' ... EOF)"`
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
- In Reviewer guidance, name what to check and give reproducible steps — not your methodology ("I ran it 200×"), speculative "also check…" concerns, or a restatement of the fix
- Do NOT pad sections to look thorough — empty sections are better than filler
- Link to the issue for background instead of restating it
- The reader acts only on what changes: cut "X is unchanged" notes and out-of-scope/deferred mentions from every section you draft

**If a sentence restates something visible in the diff, delete it.**

#### Verbosity Rationalization Red Flags

| Thought | Reality |
|---------|---------|
| "Reviewers need to understand the implementation approach" | For routine changes, they'll read the diff. Only explain approach for genuinely novel patterns. |
| "This is a novel approach" | Is it actually new to the codebase, or just new to you? Check for existing patterns first. |
| "I should explain what I verified" | Describe test steps in Reviewer guidance, not your tooling/methodology. "Toggle the side panel and check the component doesn't remount" not "I injected a MutationObserver to confirm no remount." |
| "I'll describe the root cause in detail" | One sentence on root cause, link to the issue. The fix is in the diff. |
| "The AI usage section should explain my process in detail" | Keep it to 1-2 sentences: what tool, what you did, how you verified. |

## Authoring the body

**The author writes the Summary; you assist with the rest.** The author reviews their own diff in the compose UI and writes the sections that carry the WHY. You draft only the sections they leave empty, and append generated evidence.

**PROHIBITION: never originate the first/Summary section.** Do not draft it, do not infer the motivation from the diff and present it for approval, do not pre-fill it "to save a step." The compose UI locks submit until the author writes it. If you find yourself composing the WHY, stop — that is the author's job.

### Interactive default (a human is present)

1. **Launch the UI.** `gh-get-pr-template` → temp file. `local-review.py --template <tmp> --target <base>`. Wait. Check the exit code.
2. **Parse the output** (`## Section:` blocks + `## Inline comments`):
   - **Filled section** → use the author's text as-is. Tighten lightly (cut diff-restating sentences) but NEVER re-originate substance — least of all the first/Summary section.
   - **Empty section** (`_(empty — Claude drafts this section)_`) → draft it from that section's inline comments + the diff, per template guidance.
   - **Append evidence** (screenshots / a11y / risky-area scan) into the relevant sections per "Reviewer-Aware Content".
3. **Surface blocking comments.** If any inline comment is `blocking` severity: "you flagged these during self-review — fix before PR, or note as open questions?"
4. **Final gate.** `AskUserQuestion`:
   - **Confirm and create PR** → `gh pr create --draft`.
   - **Edit body in browser** → `le-skills:requesting-markdown-edit`. Exit 0 → use returned content, address sidecar comments, re-present. Exit 2 → say cancelled, re-present with original body.
   - **Describe changes** → revise the relevant sections, re-present.
   - Do not create the PR until the author picks "Confirm and create PR".

### Fallbacks

- **Exit 2 (tab closed)** → NOT approval. Offer: retry the UI, or build the body in chat.
- **Autonomous/headless (no interactive user)** → skip the UI. Draft the whole body as today, with documented assumptions about motivation. You are both drafter and reviewer: draft each section, then critically review it from a reviewer's perspective; review the assembled body before creating the PR. Same screenshot/a11y bar — no shortcuts because "no one is watching."
- **User declines the UI** → chat fallback. ELICIT the Summary ("what's the motivation — why this change, why now?"); use their words. Never originate the WHY yourself. Draft only the sections they delegate.

### Override (narrow)

The author may insist you draft the Summary. Honor it only when they EXPLICITLY say so — never assume it from "handle it" or session momentum. Offer to defer the PR instead.

#### PR Authoring Rationalization Red Flags

If you catch yourself thinking any of these, STOP — you are about to originate the author's content:

| Thought | Reality |
|---------|---------|
| "I wrote the code so I know the motivation" | You know what changed. The author owns why it matters and how to frame it. Have them write it. |
| "I'll draft the Summary and they can tweak it" | A drafted Summary anchors them to your framing — the cognitive-debt failure this exists to prevent. They write it; you don't pre-fill it. |
| "The user said 'just write it up' / 'just open the PR'" | That means run the flow, not author the WHY. Launch the compose UI; the author writes the Summary there. |
| "I have all the context, the UI is friction" | Technical context ≠ authorship. Skipping the UI for a present human is the exact gap this fixes. Launch it. |
| "The motivation is obvious from the diff" | Then it costs the author nothing to type it. Inferring the WHY from the diff and presenting it for approval IS the failure. |
| "I'll infer the why and let them approve it" | Approval is not authorship. Re-deriving the motivation is the author's job; do not hand them a conclusion to rubber-stamp. |
| "This is a straightforward PR, I'll just fill it in" | Simple PRs still need the author's voice on the WHY. The flow is fast when there's little to say. |
| "The user has been saying yes all session" | Implementation momentum does not transfer to authorship. Launch the UI. |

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
- Drafting the first/Summary section yourself instead of having the author write it in the compose UI
- Inferring the WHY from the diff and presenting it for the author to approve
- Skipping the compose UI for an interactive human because you "have all the context"
- Skipping the compose UI and hand-authoring the whole body when a human is present
- Running `gh pr create` before the author has explicitly approved the complete body
- Treating "handle it" or "just open the PR" as permission to originate the Summary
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
- Embedding design specs, mockups, or issue images in the Screenshots section (even labeled "as reference")
- Claiming an environment blocker without documenting resolution attempts and their output
