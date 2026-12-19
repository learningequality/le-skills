---
name: github-pull-requests
description: Use when creating a pull request, opening a PR, submitting changes for review, or pushing and making a PR. Discovers and applies repo PR templates, has the author write the description via a self-review pass, monitors CI to completion, and diagnoses/fixes CI failures automatically.
allowed-tools: Bash(gh-get-pr-template)
---

# Creating Pull Requests

## Core Workflow

**Steps 1-5 prepare the branch. Skip any step whose condition is already met — just move on silently.**

`<remote>` is `upstream` when `git remote` lists it, else `origin`: on a fork, `origin`'s base branch can be stale.

1. **Determine base branch** - `gh-get-target-branch <issue>` or `gh-get-target-branch` (no issue). Always returns a branch name — falls back to repo default if no target branch in the issue.
2. **Feature branch** - `git branch --show-current`. If on the base branch, `git checkout -b <name>`. Already on a feature branch → skip.
3. **Up to date with base** - `git fetch <remote> <base> && git log HEAD..<remote>/<base> --oneline`. Behind → `git rebase <remote>/<base>`. Up to date → skip.
4. **Changes committed** - `git status`. Uncommitted changes → stage and commit (follow conventions from `git log --oneline -5`). Clean → skip.
5. **Clean commit history** - `git log --oneline <remote>/<base>..HEAD`. If history contains TDD workflow artifacts, fixup/lint commits, or commits that aren't logical review units → use `composing-commit-history` skill. Already clean → skip.
   - **One PR or a stack** - if the commits split into changes a reviewer could review and merge on their own, ask the author whether to open one PR or a stack, even when running autonomously; with no one to ask, open one PR. A stack is one branch per PR, each based on the branch below it, created bottom-up with `--base` set to that branch; steps 6-11 run once per PR.
6. **Compose template** - `gh-get-pr-template` → temp file; launch `local-review.py --template <tmp> --target <remote>/<base>` so the author reviews the committed `<remote>/<base>...HEAD` diff and writes the sections. This is the human review of the change: nothing is pushed before it. Output that opens `# Code Review:` means the author submitted comments only — stop here, no push, no PR (see "Authoring the body")
7. **Author the body** - parse compose output: use filled sections as-is, draft empty ones from inline comments + diff, append evidence (see "Authoring the body")
8. **Pushed to remote** - `git status -sb`. Unpushed commits or no upstream → `git push -u origin HEAD`. Up to date → skip.
9. **Create PR** - final gate: assembled body, then the Body contract verdict lines, then the ask (`AskUserQuestion` / `request_user_input` / `ask_user_question` / `ask_question`, else numbered options) → `gh pr create --draft --base <branch> --body "$(cat <<'EOF' ... EOF)"`
10. **Monitor CI** - `gh-ci wait`
11. **Fix failures** - `gh-ci failures`, `gh-ci logs`, fix, push, re-monitor

## PR Template

If the next line shows a command in backticks instead of its output, run that command and use its output.
!`gh-get-pr-template`

## Determine Base Branch

```bash
# With a linked issue — checks issue body for target branch, falls back to repo default
gh-get-target-branch <issue-ref>

# Without a linked issue — returns the repo's default branch
gh-get-target-branch
```

Always returns a branch name. Use the result as `--base` when creating the PR.

## Body contract

**REQUIRED:** Apply terse-writing — the mechanical floor for every artifact. The contract below is the PR-specific shape on top of it.

The description gives reviewers what they cannot get from the diff. Every fact appears in exactly one section. Draft each section AT its budget from the start — a section is done when it matches its contract, not when it feels thorough. The contract applies to every section you draft, whether a human authored the others or you are drafting the whole body.

| Section | What it is | Budget |
|---------|-----------|--------|
| Summary | A bulleted list, one sentence per bullet: the failure or need in behavior terms (1-2 bullets), then what the change does in behavior terms (1-2 bullets). The Summary opens with the behavior ("A post-PR task…", "Sync requests…") and contains no identifiers — every issue number, task/incident id, and PR link lives in References instead. | <=4 bullets |
| References | The single home for every identifier: the issue, the observed failure (task/incident id, live PR), prior PRs, docs. Bare links or `repo#N` with a two-word tag ("First seen:") — no prose around them. | 1-3 lines |
| Reviewer guidance | How to exercise the change, then what to question about it. **Verification steps first**: numbered, re-runnable from a fresh install, each naming where to start and what the reviewer should see. Numbered steps are for what CI cannot run — manual QA, UI walkthroughs, data setup. Where CI already exercises the change, the whole section is one line naming the check ("JS tests pass on CI.") and steps would be padding. Then, only where they exist — an approach a reviewer would reasonably expect to have gone the other way, and a risk still open. A bullet names the risk; it does not answer itself. `file:line` only where the reviewer could not otherwise find the code. | one line, or steps + 0-3 bullets |
| AI usage | REQUIRED wherever the template has it — never drop it when tightening. Exactly this shape: "Used <tool> to <role in the change>. Verified with <method names>." Method names are things like "the full test suite", "ruff", "manual QA in a browser" — never counts, timings, or a narration of the TDD cycle. | 2 sentences |
| Screenshots / evidence | Captured evidence in the table formats below. | tables only |

For template sections not listed here, map by purpose ("Description" -> Summary; "Testing" / "How to test" -> Reviewer guidance) — the mapped section inherits the target's shape. Where the repo's own template says what it wants in a section, that wins over the shape above. A section with nothing to carry stays empty — the template heading alone, no filler.

A body at budget looks like this (different change, same shape):

```markdown
## Summary
- Sync requests against a stale channel cache returned 404 for channels imported after startup.
- Invalidate the cache on channel import and re-read it per sync request.

## References
Fixes #4102. First seen: `org/deploy#88`.

## Reviewer guidance
1. Import a channel, then request a sync for it without restarting — the channel resolves instead of 404ing.
2. Interrupt an import partway, then sync — the resumed import still completes.

Open risk:
- Nothing serialises the per-request cache re-read against a concurrent import (`sync/handlers.py:61`); I could not make it race.

## AI usage
Used Claude Code to diagnose the stale cache from server logs and write the fix. Verified with the full test suite and manual QA against a local server.
```

These shapes are load-bearing — match them exactly:

- A fact is one sentence. State it and stop.
  - ✅ "Pending PyPI publishers needed for the two newly-listed plugins."
  - ❌ "Both newly-listed plugins first-publish on the next develop push touching a `python_packages/*/pyproject.toml` — not on merging this. Pending PyPI publishers need registering before then."
  - The shape to catch in your own draft: assert, then justify, then pre-empt a misreading, then state the consequence. Only the assertion survives.
- A flag names the risk, not the place. The reviewer is already reading the code — say what could go wrong and when; the `file:line` anchor is optional context, never the content.
  - ✅ "Nothing serialises the cache re-read against a concurrent import."
  - ❌ "`sync/handlers.py:61` — worth a close look at the cache re-read."
- Verification names methods, nothing else.
  - ✅ "Verified with the full test suite and ruff."
  - ❌ "Verified with the full test suite (203 passed, 0 failed, 38s) and `ruff check`/`ruff format` — clean."
- An identifier has one home (References).
  - ✅ Summary: "A nightly sync task permanently failed on a transient connection drop." References: "First seen: task 8841."
  - ❌ Summary: "Task 8841 permanently failed…" and References: "…task 8841."
- The body describes the change; work that isn't in the diff isn't in the body.
  - ✅ "Batch lookups per page instead of per row."
  - ❌ "Batch lookups per page instead of per row. The per-row path is unchanged for exports." / ❌ "Follow-up: paginate the admin list too."
- A check is one verifiable action.
  - ✅ "Tap download twice quickly — exactly one task is queued."
  - ❌ "Tap download twice quickly and confirm one task is queued, the ring advances, and the button re-enables on completion."
- A step belongs if the reviewer can re-run it. A bullet belongs if the risk is still open.
  - ✅ "1. Device > Channels — import by token, then by a mistyped token. The second shows an inline error."
  - ❌ "Verified the mistyped-token path handles the 404." — only you can assert that; it is process narration.
  - **Running it yourself does not disqualify it.** Manual QA you performed is exactly what the steps are: the reviewer re-runs them. State the expected outcome, not that you confirmed it.
- Steps are grounded or they are not steps.
  - Write the path you actually took, or one you can point at in the code you changed.
  - ❌ Inventing a navigation path you never loaded. A step that dead-ends costs the reviewer more than an absent section, and they cannot tell which kind they have.
  - If the change has not been exercised yet and something later will exercise it, leave the steps to whatever does. Say what is unverified in prose instead.

Before presenting or creating anything, run these checks on the assembled body and print a verdict line for each; fix and re-check on any hit:

1. **Identifiers only in References** — search the body for each identifier (`#N`, task id, PR link). Each appears exactly once, in References.
2. **Verification is method names** — look at the verification sentence. Any digit in it is a hit.
3. **One section per fact** — take each fact and measurement in turn: a second statement of it anywhere is a hit.
4. **Sections at budget** — count the bullets or sentences in each section you drafted against its budget. Over budget is a hit: cut to budget before presenting, rather than presenting and waiting to be told. Ask whether the author would have written this many words for this section — they wrote "JS tests pass on CI."
5. **Flags are unclosable** — run this check in a subagent with no session context, one per flag bullet. Give it the body's path, the diff's path (`git diff <remote>/<base>...HEAD`), the bullet, and this check and the flags paragraph below it verbatim; it replies `hit` or `pass` with one reason. Without a subagent tool, run it yourself and say so in the verdict line. Name each flag bullet's reason: outside the issue, or not reproducible. A bullet with none is a hit: fix it on the branch, then re-run this check. A bullet that leaves a choice to the author is a hit, whether it asks ("Should the cache also expire on logout?") or states the choice's downside ("The cache does not expire on logout, so a shared device keeps it"): ask the author before creating the PR and build their answer; with no one to ask, make the choice and delete the bullet.

Each verdict line is `pass`, or the hit and what you changed:

```
Identifiers only in References — hit: "Fixes #4102" opened the Summary; moved to References
Verification is method names — hit: "412 passed in 51s"; cut to "the full test suite"
One section per fact — pass
Sections at budget — pass
Flags are unclosable — hit: "Should retries be capped?" left a choice to the author; asked before creating the PR
```

Write the verdicts by running the checks, not from memory of having drafted to the contract. Announcing that you will run them is not running them.

**The membership test for every line:** the reviewer acts on it, or it is not in the body. Your process — hypotheses ruled out, approaches considered, TDD order, tool runs — is session history, not body content; it appears only as the method names in AI usage's second sentence.

The membership test governs the flag bullets, not just the steps. A flag is a risk you cannot close in this PR: what could go wrong, under what conditions, and which reason stops you — it is outside the issue, or you could not reproduce it. A choice the author has not made is never a flag: it is a question for the author before `gh pr create`. A failure you have observed, or whose fix you can name, has none of these reasons; a bug in code this branch adds is never outside the issue. Fix it on the branch with a test before creating the PR; its check becomes a verification step. An author-facing to-do ("someone must register X before merge") is not a flag either, however important it is, and least of all when you have already said it in chat.

## Authoring the body

**The author writes the Summary; you assist with the rest.** The author reviews their own diff in the compose UI and writes the sections that carry the WHY. You draft only the sections they leave empty, and append generated evidence.

**PROHIBITION: never originate the first/Summary section.** Do not draft it, do not infer the motivation from the diff and present it for approval, do not pre-fill it "to save a step." The compose UI locks submit until the author writes it. If you find yourself composing the WHY, stop — that is the author's job.

### Interactive default (a human is present)

1. **Launch the UI.** `gh-get-pr-template` → temp file. `local-review.py --template <tmp> --target <base>`. Wait. Check the exit code.
2. **Comments only?** Output opening `# Code Review:` instead of `# PR Compose:` means the author pressed "Submit comments only": the change is not ready. Do not push or create the PR. Address each comment in the saved `.reviews/` file (`### file:line` then `**[severity]** body`), `blocking` first, asking about any you would not make as written. Commit as the author directs, then relaunch the UI from step 1.
3. **Parse the output** (`## Section:` blocks + `## Inline comments`):
   - **Filled section** → use the author's text as-is. Tighten lightly (cut diff-restating sentences) but NEVER re-originate substance — least of all the first/Summary section.
   - **Empty section** (`_(empty — Claude drafts this section)_`) → draft it from that section's inline comments + the diff, to the Body contract.
   - **Append evidence** (screenshots / a11y / risky-area scan) into the relevant sections per "Reviewer-Aware Content".
4. **Surface blocking comments.** If any inline comment is `blocking` severity: "you flagged these during self-review — fix before PR, or note as open questions?"
5. **Final gate.** The message has three parts, in this order, and is not ready to send without all three: the assembled body; a verdict line per Body contract check; the ask, via the harness's multiple-choice tool (`AskUserQuestion` in Claude Code, `request_user_input` in Codex, `ask_user_question` in Vibe, `ask_question` in agy); without one, numbered options in a message, then wait:
   - **Confirm and create PR** → `gh pr create --draft`.
   - **Edit body in browser** → pipe the body to `local-edit.py`. Exit 0 → use stdout as the body, read the `.edits/` sidecar named on stderr and address every `**L<n>:**` comment, re-present. Exit 2 → say cancelled, re-present with original body.
   - **Describe changes** → revise the relevant sections, re-present.
   - Do not create the PR until the author picks "Confirm and create PR".

### Fallbacks

- **Exit 2 (tab closed)** → NOT approval. Offer: retry the UI, or build the body in chat.
- **Autonomous/headless (no interactive user)** → skip the UI. You are both drafter and reviewer: draft every section to the Body contract, then print the Body contract verdict lines before creating the PR. Motivation you inferred from the issue and diff goes in the Summary's first bullet — the body carries no assumptions list. A choice nobody made, you make: the body states the behaviour, and no bullet asks about it or names its downside. A user who said "autonomously" is still interactive: ask them a choice they haven't made before `gh pr create`. Same screenshot/a11y bar — no shortcuts because "no one is watching."
- **User declines the UI** → chat fallback. ELICIT the Summary ("what's the motivation — why this change, why now?"); use their words. Never originate the WHY yourself. Draft only the sections they delegate.

### Override (narrow)

The author may insist you draft the Summary. Honor it only when they EXPLICITLY say so — never assume it from "handle it", "just open the PR" or session momentum. Offer to defer the PR instead.

## Reviewer-Aware Content

### UI Changes → Screenshots AND Accessibility Audit Required

Detect UI changes by scanning diff for:
- Template files (`.html`, `.jsx`, `.tsx`, `.vue`)
- CSS/styling changes
- Frontend component modifications

**If UI changes detected, you MUST attempt screenshots and a11y audit, autonomous or not.** `driving-a-browser` runs a headless browser in CLI sessions.

**Required steps:**
1. Run `drive-browser.py detect-servers` to find running dev servers
2. If no server detected, inspect `package.json`, `Makefile`, `manage.py`, `docker-compose.yml` for a dev server command and start it
3. If server needs data, search for seed/fixture commands before giving up: management commands (e.g., `manage.py generateuserdata`, `manage.py loaddata`), `fixtures/` directories, test factories, README/docs dev setup instructions, Makefile targets
4. Use `driving-a-browser` skill to navigate to affected pages and capture screenshots
5. **Capture whatever renders** — even an empty state or fallback UI is valuable evidence (proves the page loads without errors). Don't skip capture just because the ideal data isn't present.
6. Run `a11y` audit via `driving-a-browser` skill on each captured page — this is not optional
7. Reference the captured files by local path in the PR body (table format, see below) and pass each one to `gh pr create --attach`; include the a11y summary alongside

**Only skip if you hit a concrete, specific blocker AND you attempted to resolve it.** If you genuinely cannot capture, state in the PR body: (1) the exact error, (2) what resolution you attempted and its output, and (3) why the blocker is unresolvable. A vague "manual verification recommended" is never acceptable.

**Resolution attempts for environment blockers:** Before declaring a blocker unresolvable, try: alternative Python/Node versions (`python3.12`, `pyenv`, `nvm`), Docker/container-based dev servers, frontend-only dev servers (`npm run dev`), virtual environments. Document each attempt and its result.

**Screenshots must be captured by you from a running application.** The following do NOT count as screenshots and MUST NOT appear in the Screenshots section:
- Design specs, mockups, or wireframes from the issue or linked documents
- Images from any source other than your own browser capture of the running app
- Prose describing what the UI looks like

If you cannot capture actual screenshots, say so plainly with the blocker details. Do not substitute other images — not even "as reference" or "for context." Link to the issue for design context instead. A capture of stale assets is not a screenshot: rebuild until the page shows the change, or report the blocker.

### Attaching Screenshots and Recordings

`gh` uploads the files. Reference each capture by its local path in the body, then pass the same path to `--attach`; `gh` rewrites the reference to the uploaded asset URL.

```bash
gh pr create --title "..." --body-file /tmp/pr-body.md \
  --attach './before.png#List view before the change' \
  --attach './after.png#List view with the new filter bar'
```

- Repeat `--attach` per file, up to 50 per command; the same file can't be attached twice.
- Alt text follows the path after `#`. An alt text already written in the body wins.
- Anything attached but not referenced is appended to the end of the body — reference everything so the tables stay intact.
- Limits: images/GIFs 10MB, videos 10MB (100MB on paid plans). Video formats: MP4, MOV, WebM.
- Adding captures to an existing PR: `gh pr edit <n> --body-file ... --attach ...`.

### Screenshot Formatting

Never include screenshots as raw images in the PR body — they render too large. Always use a table to constrain their size.

**Updates to existing UI** — two-column before/after table:

```markdown
| Before | After |
|--------|-------|
| ![Before](./before.png) | ![After](./after.png) |
```

**Updates with multiple states** (e.g. empty, loaded, error) — three-column table with description:

```markdown
| State | Before | After |
|-------|--------|-------|
| Empty list | ![Before empty](./before-empty.png) | ![After empty](./after-empty.png) |
| With items | ![Before items](./before-items.png) | ![After items](./after-items.png) |
| Error | ![Before error](./before-error.png) | ![After error](./after-error.png) |
```

**Novel UI features** (no prior state to compare) — omit the Before column:

```markdown
| Screenshot |
|------------|
| ![Feature](./feature.png) |
```

Or with multiple states:

```markdown
| State | Screenshot |
|-------|------------|
| Default | ![Default](./default.png) |
| Active | ![Active](./active.png) |
```

### Screen Recordings for Interactive Elements

**You MUST record video** when the change involves animations, transitions, drag-and-drop, or multi-step interactions. Static screenshots cannot convey motion or interaction flow — a video is required, not optional. Capture a representative screenshot AND a video recording.

Use the `driving-a-browser` skill's `video` command to record, then attach the file like any screenshot.

**A video renders as a player only when its reference is the only content in its paragraph.** Put it on its own line below the screenshot table — inside a table cell it degrades to a plain link.

```markdown
| Screenshot |
|------------|
| ![Feature](./feature.png) |

![](./feature-demo.webm)
```

```bash
gh pr create --title "..." --body-file /tmp/pr-body.md \
  --attach './feature.png#Filter bar in its default state' \
  --attach ./feature-demo.webm
```

Videos take no alt text, so `--attach` for a recording carries no `#` suffix.

## Creating the PR

**Always create PRs as drafts.** The author marks it ready-for-review when they're satisfied, not the tool.

```bash
gh pr create --draft --base <base-branch> --title "Short descriptive title" --body "$(cat <<'EOF'
[Composed body from template sections]
EOF
)"
```

Add `--attach <path>#<alt text>` for every screenshot or recording the body references (see Attaching Screenshots and Recordings). If some attachments fail to upload the PR is still created with the rest, and `gh` exits non-zero while still printing the PR URL — check the body before reporting done.

## CI Monitoring

**`gh pr checks` is broken with fine-grained PATs.** Use helper scripts instead.

| Command | Purpose |
|---------|---------|
| `gh-ci status [sha\|branch]` | Check CI status for the commit |
| `gh-ci wait [sha\|branch] [attempts]` | Poll until all runs complete (default 60 × 10s) |
| `gh-ci failures [sha\|branch]` | Get failed job details |
| `gh-ci logs [sha\|branch] [lines]` | Get failure logs |

Queries are **SHA-scoped** (not branch-scoped), so results aren't contaminated by stale runs from earlier pushes to the same branch. Target defaults to HEAD. A "pass" requires every workflow run for the commit to be completed and success-like. Exit codes: `0`=success, `1`=failed, `2`=no runs yet or wait timed out, `3`=still running (status only), `4`=runs await a maintainer's approval (fork PR), so CI has not run: tell the user, don't wait.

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
