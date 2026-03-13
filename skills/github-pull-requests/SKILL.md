---
name: github-pull-requests
description: Use when creating a pull request, opening a PR, submitting changes for review, or pushing and making a PR. Discovers and applies repo PR templates, builds the description section by section, monitors CI to completion, and diagnoses/fixes CI failures automatically.
allowed-tools: Bash(gh repo view:*)
---

# Creating Pull Requests

## Overview

Create PRs using repository templates and monitor CI to completion.

## Core Workflow

1. **Check PR template below** - Use the injected template to guide the PR body
2. **Determine base branch** - `gh-get-target-branch <issue>`
3. **Build iteratively** - Section by section following template
4. **Create PR** - `gh pr create --base <branch> --body "$(cat <<'EOF' ... EOF)"`
5. **Monitor CI** - `gh-ci wait`
6. **Fix failures** - `gh-ci failures`, `gh-ci logs`, fix, push, re-monitor

## PR Template

!`gh repo view --json pullRequestTemplates --jq '.pullRequestTemplates[0].body // empty' 2>/dev/null || echo "No PR template found — use minimal Summary + Test plan structure."`

## Determine Base Branch

If the PR fixes a specific issue, check whether the issue specifies a target branch:

```bash
# Returns branch name (exit 0) or exits 1 if not specified
gh-get-target-branch <issue-ref>
```

Use the result as `--base` when creating the PR. If no target branch is found, fall back to the repo's default branch.

## Section-by-Section Building

Build the PR body one section at a time. Never compose the entire body in a single pass.

For each template section:
1. Gather context: `git log --oneline main..HEAD`
2. Draft section following template guidance
3. Ask for input if needed, confirm, move to next

## Reviewer-Aware Content

**Help reviewers by anticipating what they check for.**

### UI Changes → Screenshots AND Accessibility Audit Required

Detect UI changes by scanning diff for:
- Template files (`.html`, `.jsx`, `.tsx`, `.vue`)
- CSS/styling changes
- Frontend component modifications

**If UI changes detected, you MUST attempt screenshots and a11y audit. Both are mandatory.**

**"Headless" ≠ "no browser."** Playwright runs headless browsers. `driving-a-browser` works in CLI sessions. You have the tools. Use them.

**Required steps — execute all of them, do not skip:**
1. Run `uv run drive-browser.py detect-servers` to find running dev servers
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

Prefer a video recording over static screenshots when the change involves animations, transitions, drag-and-drop, or multi-step interactions that are hard to convey in a single image.

Use the `driving-a-browser` skill's `video` command to record, then upload via `upload-to-imgur`.

Include recordings as an embedded video alongside a representative screenshot:

```markdown
| Screenshot | Recording |
|------------|-----------|
| ![Feature](screenshot_url) | <video src="video_url" controls width="400"></video> |
```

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

Keep descriptions focused. Reviewers check code for:
- DRY violations, premature abstraction (they'll see it)
- Code style, readability (they'll see it)
- Test coverage gaps (they'll check)

**Don't duplicate what's visible in the diff.** Focus on context reviewers can't infer: why decisions were made, what was considered and rejected, what's intentionally deferred.

## Creating the PR

```bash
# With target branch from issue (if found)
gh pr create --base <target-branch> --title "Short descriptive title" --body "$(cat <<'EOF'
[Composed body from template sections]
EOF
)"

# Without target branch (uses repo default)
gh pr create --title "Short descriptive title" --body "$(cat <<'EOF'
[Composed body from template sections]
EOF
)"
```

## CI Monitoring

**`gh pr checks` is broken with fine-grained PATs.** Use helper scripts instead.

| Command | Purpose |
|---------|---------|
| `gh-ci status [branch]` | Check current CI status |
| `gh-ci wait [branch]` | Poll until CI completes |
| `gh-ci failures [branch]` | Get failed job details |
| `gh-ci logs [branch] [lines]` | Get failure logs |

All default to current branch.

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
- Embedding design specs, mockups, or issue images in the Screenshots section (even labeled "as reference")
- Claiming an environment blocker without documenting resolution attempts and their output
