---
name: github-pr-review
description: Use when reviewing a PR, reviewing code changes, giving feedback on a pull request, checking a PR for issues, looking over a diff, or reviewing dependabot dependency update PRs. Performs question-driven code review with severity labels and submits findings as a pending GitHub review. For dependabot PRs, replaces code review with dependency-specific risk analysis.
---

# GitHub PR Review

## Prerequisites

- `gh` CLI authenticated (`gh auth status`)

## Overview

Review PRs using a multi-phase process that mirrors human engineering review practices:

1. **Context Phase** - Understand what the PR is trying to accomplish
2. **Code Review Phase** - Technical review with question-driven analysis
3. **UI Verification Phase** - Visual inspection and design conformance of UI changes. **REQUIRED when UI files are changed — do not skip, even if code review found blocking issues.**
   - **Manual QA** - Interactive testing of UI changes (web and native)
4. **Completeness Phase** - Verify the PR is whole and CI passes

**Dependabot PRs:** If the PR author is `app/dependabot`, follow [reviewing-dependabot-prs.md](reviewing-dependabot-prs.md) instead of Phases 2-3. It replaces code review with dependency-specific risk analysis (semver classification, changelog extraction, compatibility checks).

**Headless harness note:** when this skill is injected into a coding-agent
review session, Phases 3 (UI verification / manual QA) run as SEPARATE
orchestrated phases with their own sessions — do not attempt them yourself,
and do not let their absence block Phase 2 or 4. Your output contract (a
findings JSON file, specified in the session prompt) overrides this skill's
pending-review submission instructions.

By default, output is a pending GitHub review that the user edits before publishing. When explicitly instructed to submit autonomously, the review can be published directly.

## Local-only review (no PR)

Use this to review **local code** with no GitHub PR — e.g. before pushing, or to review uncommitted work.

- **Diff source:** `git diff <base>...HEAD` (committed work) or `git diff` (working tree) instead of `gh pr diff`. Find `<base>` with `gh-get-target-branch` (falls back to the repo default). Use `nl -ba` on changed regions for line numbers, exactly as in PR mode.
- **All review phases apply** — context, code review, UI verification / manual QA, completeness — with the same severity labels and the same evidence bar.
- **Output:** instead of submitting a GitHub pending review, write findings to `.reviews/<timestamp>.md` in the standard artifact format — `### file:line` then `**[severity]** body` (severities `blocking`/`suggestion`/`nitpick`/`pre-existing`/`praise`). This is the same format `local-review.py` emits, so the handoff is uniform. A review with no findings writes the single line `No findings.`
- **Handoff:** the `.reviews/` artifact is the input for addressing the findings; nothing is pushed or replied to on GitHub.

The rest of this skill (phases, severity calibration, UI verification) applies to both PR and local-only reviews.

## Phase 1: Context Gathering

Before reviewing code, understand the PR's purpose.

```bash
# Get PR metadata including linked issues
gh pr view <pr-number> --json number,title,body,baseRefName,headRefName,headRefOid,url,milestone,closingIssuesReferences

# For each linked issue, fetch details
gh issue view <issue-number> --json title,body,labels

# Get the repo's default branch
gh api repos/{owner}/{repo} --jq '.default_branch'
```

### Implementation Constraints

Issue bodies frequently reference other issues, PRs, or codebase locations that constrain **how** the work should be done — not just what. These are implementation constraints:

- **Cross-references** (`#1234`, `PR #567`): Fetch and read. They describe algorithms, interfaces, or prior decisions the PR must be consistent with.
- **Codebase pointers** ("follow the pattern in X", "reuse the logic from Y"): Note the file paths for Phase 2.

Save these alongside acceptance criteria. In Phase 2, verify the PR's approach is consistent with each constraint — a reimplementation that produces the same output is not the same as reusing the specified code.

Summarize your understanding:
- What is this PR trying to accomplish?
- What issues/bugs does it address?
- What branch is it targeting? What is the repo's default branch?
- Are there acceptance criteria?
- What implementation constraints exist? (cross-referenced issues, specified patterns, code to reuse)

If PR description is empty and no issues are linked, note this as a finding.

### Design Mockups

If linked issues contain images (design mockups, wireframes, UI specs), extract and download them:

```bash
gh issue view <issue-number> --json body --jq .body | extract-pr-media.py --output-dir /tmp/issue-media
```

View each downloaded image with the harness's image-capable tool (Read tool in Claude Code, `read` in Pi, `view_image` in Codex, `read_file` in Vibe, `view_file` in agy). These are the **visual acceptance criteria** for Phase 3 — the reference against which you compare the actual rendered UI during manual QA. Save the paths for use in Phase 3.

**Check for a Design Checklist.** If the linked issue has a "Design Checklist" section (structured visual acceptance criteria), save it alongside the design mockups. This checklist is the primary verification target for Phase 3 — it converts subjective "does it look right?" into mechanical "does each property match?"

### CI Status (check early)

With `<head-sha>` = `headRefOid`:

```bash
gh-ci status <head-sha>
# If any failures:
gh-ci failures <head-sha>
```

Check CI early so failures inform your code review. Failing tests point to specific code paths worth scrutinizing in Phase 2. Note the CI status in your summary.

Exit code 4 means the runs await a maintainer's approval (a fork PR): CI has not run. Say so in the summary; it is not a finding, and not a pass.

### Acceptance Criteria Checklist

After gathering context, list each acceptance criterion from linked issues as a checklist:

> Acceptance criteria for #<issue>:
> - [ ] Criterion 1 — will verify in Phase 2
> - [ ] Criterion 2 — will verify in Phase 2

Check off each criterion during Phase 2. Any unchecked criterion at Phase 4 becomes a **blocking** finding (failure to meet stated acceptance criteria).

**Approach, not just presence:** When a criterion specifies *how* something should work (an algorithm, a data source, a code path to reuse), verifying it means reading the referenced code and confirming the PR's implementation is consistent with it. "Does this feature exist?" is not sufficient — "Does it work the way the spec says it should?" is the bar.

The same holds for a criterion that asks for a test: quote its wording and check the test's assertions against each part of it. A test that exercises the right code but asserts less than the wording asks for leaves the criterion unmet. When the wording says one output matches another ("the same fields and values as X returns"), the test must compare the two outputs whole, so it fails when X gains a field the other drops; checking a list of fields the test names does not meet it.

If no issues are linked or no acceptance criteria are stated, note this and proceed.

**Re-reviews (delta reviews):** When re-reviewing a PR after the author has pushed new commits in response to a prior review, you MUST read and follow [delta-review.md](delta-review.md) between Phase 1 and Phase 2. It provides finding-resolution classification (RESOLVED, CONTESTED, ACKNOWLEDGED, UNADDRESSED), severity-based persistence policy, and the required preamble format (grouped bullet lists by status — not tables). Skip for first-time reviews.

## Phase 2: Code Review

### Setup

With `<head-sha>` = Phase 1's `headRefOid`:

```bash
[ "$(git rev-parse HEAD)" = "<head-sha>" ] || gh pr checkout <pr-number>
gh pr diff <pr-number> --name-only
```

### Classify Changed Files

Classify changed files into:
- **Source files**: non-test changed files
- **Test files**: files matching `*test*`, `*spec*`, `tests/`, `__tests__/`
- **Docs/config**: documentation, CI configs, package.json, etc.

For each changed file, read with line numbers:
```bash
nl -ba path/to/file
```

Never infer line numbers from diff output. Always use `nl -ba`.

### Read Around the Change

Before the checklist, for each class or module the diff changes, and each class in the changed files that calls the changed code or that the changed code calls:
1. Read its base-branch version: `git show <merge-base>:path/to/file`. Get `<merge-base>` in PR mode with `git fetch <remote> <baseRefName>`, then `git merge-base HEAD <remote>/<baseRefName>`; in local-only mode with `git merge-base HEAD <base>`.
2. Write one line per class or module in your notes, not the review: what it was responsible for on the base branch, and what the diff adds to it.

A responsibility the diff adds to one class that another class held on the base branch is a finding: name that class. Still review the moved code for bugs. Before suggesting a fix that adds state to a class, check that class held the responsibility on the base branch; if another class did, suggest the fix there.

### Dimension Lenses

Each lens below is a focused pass over the files it matches, run in addition to the Phase 2 checklist rather than merged into it — keyed off the classification above:
- Python files, tests included: apply [backend-review.md](backend-review.md)
- Vue/JS frontend files, tests included: apply [frontend-review.md](frontend-review.md)
- Any file in the **Test files** class: apply [test-value.md](test-value.md) alongside whichever dimension lens ran; if no dimension lens matches (e.g. a shell test, a non-Vue JS test), apply it on its own

### Scope Verification

If the PR has linked issues (from Phase 1), verify scope in two dimensions:

**File scope:** Compare the changed file list against the scope described in those issues — title, body, acceptance criteria, and any explicit file lists. Grade each change to a file outside that scope by the first row that matches:

| Out-of-scope change | Severity |
|---|---|
| PR targets a non-default branch (e.g. a release branch) | **blocking**: remove it; it belongs on the default branch |
| Fixes a bug on a code path the in-scope change runs, with a test that fails without the fix | not a finding |
| Changes behavior: output, ordering, API, stored data | **suggestion**: move it to its own PR |
| Behavior-preserving (rename, typo, dead code, unused import) in its own commit | not a finding |
| Behavior-preserving, inside a commit that also does in-scope work | **nitpick**: split it into its own commit |

**Feature scope:** judged once over the whole diff in Phase 4, by [proportion-review.md](proportion-review.md).

If no issues are linked, skip scope verification — there is nothing to compare against.

### Large PRs (20+ source files)

For PRs with more than 20 changed source files:
1. Group files by directory
2. Focus `nl -ba` reads on changed regions rather than full files — use `gh pr diff <pr-number> -- path/to/file` to identify changed line ranges, then read those regions with surrounding context
3. Prioritize source files over docs/config and import-only changes

### Question-Driven Analysis

For each section of code, explicitly surface questions you're investigating:

> "Looking at `handleUserLogin` on line 42..."
> - Question: Does this handle the case where `user` is null?
> - Answer: No, it would throw. Flagging as blocking.

Questions you cannot answer from the code become PR comments asking the author.

When investigating code outside the diff (callers, called functions, library internals), default to phrasing findings as questions rather than assertions. Behavior you have not verified by reading the source should be expressed at **suggestion** severity — e.g., "Does `parseInput` handle empty strings here? If not, this could throw." Do not elevate to **blocking** unless you have read the relevant source and confirmed the problem.

### Review Checklist

Work through these criteria. If the project has a code quality guide or AGENTS.md, also review against its project-specific conventions.

**Correctness:**
- Does any code look buggy?
- Does it have sufficient defensive logic against edge cases?
- Does the code depend on undocumented behavior (implicit ordering, unspecified defaults, internal structure of third-party objects)?
- Is HTML, XML or Markdown structure (tags, attributes, headings, links, bold paragraphs) read with a parser? Regex over markup is a **suggestion** naming an input it misreads: a quoted `>`, a lookalike attribute (`data-src`, `alt='src="x"'`), a construct it never matches (`**Manual QA.**` where it expects `## Manual QA`). The fix it asks for is a parser (`html.parser`, `DOMParser`, a CommonMark parser), never a tighter pattern.
- Are resources (files, connections, timers, event listeners) released by the same scope that acquires them?
- Are credentials, URLs, ports, or thresholds externalized to configuration rather than hardcoded?
- Do try/catch blocks have specific recovery actions, or do they just log and rethrow? Errors should propagate to the layer that can handle them.
- For each potential bug, state the specific code evidence (file, line, behavior) that confirms the issue. "I think X could happen" without code proof is not sufficient for **blocking** severity — use **suggestion** and phrase as a question instead.
- **Evidence requirement:** For each potential bug, state the specific evidence from the codebase (callers, imports, related functions — not just the diff) that confirms the behavior is wrong. If you cannot point to concrete code evidence, downgrade to **suggestion** and phrase as a question: "This looks like it might [bug description] — can you confirm whether [specific assumption]?"
- When a bug is found in changed code, check whether the same pattern exists in related files (siblings in the same directory, callers, or files sharing the same base function). If it does, raise each instance outside the diff as **pre-existing**.
- On a bug-fix PR, does the change fix where the bad state originates, or guard where it surfaces (a null check, a catch, a retry at the crash site)? Trace the bad value back to its source. A guard at the symptom is a **suggestion** naming the source you traced; **blocking** when another caller still reaches the bad state through that source.

**Scope of credentials and files** — each a **blocking** finding with a repro:
- Do credentials configured for a host reach only that host and scheme? Follow a redirect to another host and an https→http downgrade; neither may carry them. Stripping on redirect removes only what was added for the previous host, not a session-wide header of the same name.
- Is a per-request credential (`auth=`) used for that request's redirects, not the session's?
- Is a caller-supplied path confined to the root the docs promise? Normalize it; reject an absolute path or a leading `..`.
- Does a delete or reset of shared state (a cache, a lock directory) check every process using it, not only the caller's?
- Does a CI change need a secret or deploy key? Fork PRs receive none. Fetch over HTTPS with the workflow's read-only `GITHUB_TOKEN` instead.

**Design:**
- Could the code be simplified? Every layer, class, and indirection should justify its existence — don't design for speculative future requirements.
- Are there worthwhile optimizations?
- Does the code fit within the project's established patterns, conventions, and domain vocabulary? Are names specific and intention-revealing?
- If the issue identified specific files or patterns to follow (from Phase 1 implementation constraints), read those files now and compare. Does the PR reuse existing code where directed, or does it reimplement? Reimplementation where reuse was specified is a **blocking** finding — it creates divergence between codepaths that should stay in sync.
- Could it be more readable?
- Does it have sufficient comments where needed?
- Were existing comments preserved and updated to reflect changes, not stripped to "clean up"?
- Does each claim in changed docs and comments hold against the code? Check every signature against its definition, every list that reads as complete against the source, every diagram against the prose beside it, and every stated consequence against the operation that causes it ("removing a format orphans its index entries", not "any change breaks it"). A false claim is **blocking**.
- Are new fields or state derivable from existing data? Prefer computed properties over stored redundancy.
- Does it depart from familiar structure unnecessarily?

**Architecture:**
- Does each concern (validation, permissions, error handling) live at exactly one layer, not reimplemented across multiple?
- Are interfaces minimal? If something can be private, it should be.
- Does code tell objects what to do, or does it inspect their state, make decisions, then update them externally?
- Is behavior shared through composition and delegation rather than class inheritance?
- At system boundaries, are shared representations generated from a single source of truth rather than manually duplicated?

**Testing:**
- Do tests assert behavior (inputs and outputs) rather than implementation details?
- Do tests use the doubles and helpers the repo's tests already use for a dependency (`__mocks__/` modules, mock factories, fixtures) rather than a new fake? Where the repo has none, are mocks limited to hard boundaries (network, filesystem, external services), not used to isolate internal modules?
- Are unit tests achieving accurate coverage (not hacking to make tests pass)?
- Does a test sleep or depend on timing? It must cause the condition it tests (disconnect, stall, process exit) directly rather than wait for a timeout to fire, and a poll must wait for the exact state it then asserts, not an earlier signal. Widening a timing bound to silence a flake is a finding: ask which run failed and why.
- Were any existing tests modified, weakened, or deleted? If so, was the underlying behavior intentionally changed, or were tests loosened to accommodate the new code?
- A test can pass every check above and still not be worth its cost — see [test-value.md](test-value.md).

**Principles:**
- DRY - Can anything be consolidated? But identical code is only duplication if it changes for the same reason — don't extract shared code that merely looks similar.
- SRP - Should anything be separated?
- Rule of Three - Is there premature abstraction? Wait for three occurrences before extracting.

### Severity Labels

Every finding gets a severity:

- **blocking** - Must fix before merge:
  - Bugs, security issues, missing error handling
  - **Failure to meet stated acceptance criteria** (e.g., missing required tests, missing required functionality). A criterion the base commit already meets is met by that observation: a missing test of it is not a finding, whatever the issue says about tests
  - A test assertion that cannot fail: it passes with the code under test deleted. Holds on re-reviews too, whatever severity an earlier round gave it
  - A part of the diff no acceptance criterion or caller needs ([proportion-review.md](proportion-review.md))
- **suggestion** - Should seriously consider (design improvements, potential issues)
- **nitpick** - Take it or leave it (style preferences, minor readability)
- **pre-existing** - A bug in code this PR neither changed nor introduced: a sibling file with the same pattern, a latent bug on the path the change runs. Never blocks and never withholds `APPROVE`; the author may fix it here or leave it
- **praise** - Optional. Specific positive feedback tied to review criteria (e.g., good defensive coding, elegant design choice, thorough error handling)

Ask: "Was this here before the PR?" → pre-existing. "Does this violate acceptance criteria or introduce bugs?" → blocking. "Is this a worthwhile improvement but not required?" → suggestion. "Is this something done well that I want to highlight?" → praise.

Every **blocking** finding MUST include actionable guidance that helps the author understand and resolve the issue. This can take several forms: explaining why the current code is problematic, pointing to an existing pattern in the codebase to follow, linking to relevant documentation, or providing an illustrative code example. The goal is to instruct and guide, not to dictate a specific fix. If you cannot provide enough guidance for the author to act on, downgrade to **suggestion** and phrase as a question.

**Do not raise as findings:**
- Trailing newlines or missing EOF newlines (linters catch these)
- Whitespace-only differences (linters catch these)
- Import ordering (linters catch these)
- Trivial formatting that the project's pre-commit hooks or CI linting would catch

If the project has pre-commit hooks or CI linting, trust those tools for formatting enforcement. Reserve **nitpick** severity for style choices that require human judgment (naming, code organization, comment clarity).

Formatting no hook checks is yours. In changed prose (`.rst`, `.md`), compare line wrapping, heading markup and list style with the rest of the file; a mismatch is a **suggestion** quoting a line from each.

#### Blocking Verification

Before classifying any finding as **blocking**, confirm all four:

1. I have read the relevant source code beyond the diff (callers, called functions, library internals)
2. I have traced the call chain to verify my assumption about runtime behavior
3. My finding is about verified behavior, not hypothetical behavior inferred from function names
4. I can state specific evidence from the code (not just the diff) that confirms this behavior is wrong — if my evidence is "I think X could happen" without code proof, I must downgrade to **suggestion** and phrase as a question

Findings about library or framework internals **must** be verified by reading the library source. If the behavior cannot be verified (source unavailable, too deep to trace), downgrade to **suggestion** and phrase as a question: "This looks like it might [description] — can you confirm whether [assumption]?"

#### Large Blocking Changes

When a blocking finding requires changes at many call sites (>5 locations):
1. Show one concrete before/after example
2. Suggest starting with a small subset (e.g., "Convert the 3 zoom tests first to demonstrate the pattern, then address the rest")
3. Note the total scope so the author knows the full extent

## Phase 3: UI Verification

**REQUIRED when UI files are changed. Do not skip.**

If the file classification from Phase 2 includes UI-related files, this phase is mandatory — even if Phase 2 found blocking code issues. Code issues and UI issues are independent concerns; blocking code findings do not excuse skipping visual verification. Skip this phase ONLY when no UI files were changed.

**Why this gets skipped (and why you must not):** By Phase 3, you've already formed opinions from code review and are eager to submit. UI verification feels like extra work that won't change your recommendation. But design conformance issues are invisible to code review — a PR can have perfect code and completely wrong UI. The Kolibri attendance PR (#14382) had clean code but the save modal was missing its title pattern, body text, summary box, and had wrong button labels. Code review alone would have approved it.

### Detection

UI files match any of:
- **Extensions:** `.html`, `.jsx`, `.tsx`, `.vue`, `.svelte`, `.css`, `.scss`, `.less`, `.styled.ts`, `.styled.js`
- **Paths containing:** `frontend/`, `client/`, `components/`, `ui/`, `pages/`, `views/`, `layouts/`, `styles/`

### Extract and Download Media from PR Body

Use `extract-pr-media.py` to find, download, and classify all media from the PR body. It handles markdown images, HTML images, GitHub user-attachments (detecting their content type), direct video URLs, and YouTube/Loom links. For videos, it extracts sample frames via `ffmpeg` if available.

```bash
gh pr view <pr-number> --json body --jq .body | extract-pr-media.py --output-dir /tmp/pr-media
```

Output is a JSON manifest:
```json
{
  "images": [{"path": "/tmp/pr-media/a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4.png", "url": "https://..."}],
  "videos": [{"path": "/tmp/pr-media/d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1.mp4", "url": "https://...", "frames": ["/tmp/pr-media/d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1-frame-001.png"]}],
  "external_videos": [{"url": "https://youtube.com/...", "source": "youtube"}],
  "failed": [{"url": "https://...", "reason": "download_failed"}],
  "ffmpeg_available": true
}
```

If the manifest has any `failed` entries, note this in the review — media URLs were present but could not be downloaded (reason will be `download_failed` or `unrecognized_type`). Treat this as a **suggestion** asking the author to verify their screenshots are accessible.

If the manifest contains any `images`, `videos`, or `external_videos`, follow Path A. Otherwise (and no `failed` entries), follow Path B.

### Path A: Media IS Present

Read each image path from the manifest's `images` array with the same image-capable tool. For videos, read the paths in the `frames` array. If a video has no extracted frames (`ffmpeg_available` is false), note the video's presence but do not claim visual verification of it.

**Design mockups or a Design Checklist in linked issues?** Follow [design-verification.md](design-verification.md) — checklist mode if a checklist exists, comparison mode otherwise.

**General visual inspection (always, regardless of design specs):**
- Visual completeness — does the UI look finished, or are there missing elements?
- Consistency — does it match the visual patterns established in the codebase?
- Accessibility indicators — sufficient contrast, focus states visible, text readable? Run the `a11y` audit via `driving-a-browser` skill for axe-core verification (in harness mode this is mandatory; interactively, run it whenever a browser session is available).
- Responsive concerns — does the layout suggest it might break at other viewport sizes?

Cross-reference the visual state with the code changes from Phase 2.

### Path B: No Screenshots Present

Attempt to generate screenshots using `drive-browser.py` from the `driving-a-browser` skill.

**1. Determine the dev server URL:**
- Check `package.json` scripts for dev/start/serve commands and their ports
- Look for common port patterns in config files (vite.config, next.config, webpack.config)
- Check for `.env` or `.env.local` with `PORT` variables
- Look at route definitions in changed files to determine which pages to capture

**2. Generate screenshots:**

```bash
# Check if dev server is reachable
curl -sf http://localhost:<port>/ > /dev/null

# Capture each relevant page
drive-browser.py start --session review
drive-browser.py open --session review "http://localhost:<port>/<route>"
drive-browser.py screenshot --session review --output /tmp/ui-review-1.png
drive-browser.py stop --session review
```

**3. If generation succeeds:**
- View the generated screenshots with the image-capable tool for visual inspection (same checklist as Path A)
- Post as a **separate PR comment** (not part of the review) using table formatting. `gh pr comment --attach` uploads each file and rewrites the matching body reference; `gh pr review` has no `--attach`, which is why the evidence goes in a comment.

  For a single screenshot:
  ```bash
  gh pr comment <pr-number> --attach '/tmp/ui-review-1.png#Settings page' --body '| Screenshot |
  |------------|
  | ![Page](/tmp/ui-review-1.png) |

  *Screenshots generated during code review — no screenshots were included in the PR description.*'
  ```

  For multiple states:
  ```bash
  gh pr comment <pr-number> \
    --attach '/tmp/ui-review-1.png#Default state' \
    --attach '/tmp/ui-review-2.png#Active state' \
    --body '| State | Screenshot |
  |-------|------------|
  | Default | ![Default](/tmp/ui-review-1.png) |
  | Active | ![Active](/tmp/ui-review-2.png) |

  *Screenshots generated during code review — no screenshots were included in the PR description.*'
  ```

  For screenshots with a video recording — the video reference must stand alone in its own paragraph to render as a player, so keep it out of the table:
  ```bash
  gh pr comment <pr-number> \
    --attach '/tmp/ui-review-1.png#Feature after the change' \
    --attach /tmp/ui-review.webm \
    --body '| Screenshot |
  |------------|
  | ![Feature](/tmp/ui-review-1.png) |

  ![](/tmp/ui-review.webm)

  *Screenshots generated during code review — no screenshots were included in the PR description.*'
  ```

- Limits: images/GIFs 10MB, videos 10MB (100MB on paid plans); 50 attachments per command; the same file can't be attached twice.
- Use visual findings to inform the review — add inline comments with severity labels

**4. If generation fails:**

| Situation | Action |
|-----------|--------|
| No dev server URL detectable | **blocking** finding: request author add screenshots |
| Dev server not reachable | **blocking** finding: request author add screenshots |
| Playwright not installed | **blocking** finding: request author add screenshots |
| Upload rejected (over size limit, unsupported format) | Inspect locally, note the rejection in the review, **blocking** finding requesting author add screenshots |
| Auth required for pages | Check for test credentials in codebase; if not found, **blocking** finding |
| Many UI files changed (10+) | Prioritize user-facing pages over internal components, note partial coverage |

### Red Flags — Rationalizations for Skipping Phase 3

| Excuse | Reality |
|--------|---------|
| "I already found blocking code issues" | Code issues and UI issues are independent. A PR can have clean code and wrong UI. |
| "The screenshots look fine" | Glancing at screenshots is not verification. Run the multi-pass methodology. |
| "No design spec exists" | Still do general visual inspection. Flag the lack of spec as a **suggestion**. |
| "The UI changes are minor (just CSS)" | Minor CSS changes cause major visual regressions. Verify. |
| "I'll mention it in the summary" | Mentioning is not verifying. Do the work. |
| "Phase 2 took a long time, I should wrap up" | Thoroughness is the point. Don't shortchange UI review because code review was long. |

### Integration with Review Output

- Visual findings become inline comments on the relevant UI source files, using the same severity labels as Phase 2
- When this phase ran, the review summary (in the `body` of the review submission) includes a brief "Visual Inspection" note summarizing what was compared and the outcome. When it was skipped, say nothing about UI.

### Phase 3b: Manual QA

**REQUIRED when the PR contains UI-related files.** Do not skip it — not even when Phase 2 found blocking code issues.

Use the `driving-a-browser` skill to interactively test UI changes in a browser. Follow [manual-qa.md](manual-qa.md) for the QA-specific workflow: plan test scenarios from the PR context and acceptance criteria, execute them with screenshots and a11y audits, attribute findings to the PR vs pre-existing issues, and report as inline review comments.

Manual QA findings use the same severity labels as Phase 2.

## Phase 4: Completeness

### CI Status (re-check)

Re-check CI for any checks that were still running during Phase 1.

```bash
gh-ci status <head-sha>

# If failures found:
gh-ci failures <head-sha>

# If logs needed:
gh-ci logs <head-sha>
```

For any failing check, investigate and add a **blocking** comment with suggested resolution.

### Completeness Checklist

**Dependencies & Consistency:**
- Are any dependencies missing or at wrong versions?
- Does a config value or check repeat a value another file owns: a setting equal to the tool's default, an exact version pin copied into a check? It goes stale when the owner changes; **suggestion** to drop it or read the owner.
- If something was refactored, were all usages updated?
- Do API calls pass correct information?

**Tech Debt:**
- Does the code add tech debt?
- Could it be eliminated in this PR?
- If not, is the debt tracked in an issue?

**Interconnects:**
- Are connections between components properly handled?
- Should the code use existing caching or utilities?

**Internationalization & Accessibility:**
- Are strings properly internationalized?
- **Numbers inside strings, not outside:** Check the template/render layer for dynamic values (numbers, dates, currencies) displayed adjacent to translated strings. If the template composes them separately (e.g., `{{ count }} {{ $t('itemsLabel') }}`), the number MUST be moved inside the i18n string as an interpolation parameter. Numbers outside the string prevent pluralization, locale-aware formatting, and translator control of word order. This is **blocking**.
- **Interpolation syntax matches codebase conventions:** Read 2-3 existing i18n string definitions to identify the project's interpolation convention (ICU MessageFormat `{count, number}`, gettext `%(count)d`, Ruby `%{count}`, etc.). New strings must use the same syntax. Bare placeholders that skip the framework's formatting types (e.g., ICU `{count}` instead of `{count, number}`) miss locale-aware digit grouping and decimal separators.
- **No hardcoded format characters:** Format-sensitive characters (%, currency symbols, unit abbreviations) adjacent to placeholders must be handled by the i18n framework's formatting types (e.g., ICU `{score, number, percent}` not `{score}%`), since placement varies by locale.
- Are `aria-*` attributes present where needed?
- Does it support LTR and RTL languages?
- **Does this PR add new strings?**
  - If yes: Was adding strings specified in the linked issue?
  - If yes: Is the PR targeting the repo's default branch?
  - If either is no, flag as **blocking** - new strings on non-default branches are likely inappropriate

**Security:**
- Do API calls have appropriate authentication/permissions?
- Could submitted data be mishandled?
- Does the code bypass security practices (e.g., prepared SQL statements)?

**Breaking Changes:**
- Is this a breaking change?
- Does that fit within the PR's stated context?

### Proportion

Apply [proportion-review.md](proportion-review.md) to the whole diff and every finding.

### Pre-Submission Self-Check

Before constructing the review payload, pause and re-examine each **blocking** finding. For each one, ask:

- "Am I certain this is a bug, or am I making an assumption about behavior I haven't verified?"
- "Have I read the called function or library code, or am I inferring behavior from the function name?"
- "Is there project-specific context (framework behavior, data model invariants, established conventions) that makes this code correct?"
- "Can I cite specific lines of code (outside the diff) that prove this finding? If not, downgrade to **suggestion** and phrase as a question asking the author to confirm your assumption."

If any question reveals uncertainty, downgrade to **suggestion** and rephrase as a question.

## Submit Review

By default, submit as a **pending review** so the user can edit before publishing. Only submit autonomously when explicitly instructed to do so.

Submit findings and specific praise as comments. Generic praise ("looks good", "nice work") should stay in the summary, but specific praise tied to review criteria is valuable as inline comments (e.g., "Good defensive check for the null case here").

### Tone

Be constructive and direct:
- Acknowledge good work briefly, not effusively
- Don't pad with filler ("Looking forward to the updates", "Let me know if you have questions")
- One warm sentence is enough — the rest should be substance

### Conciseness

**REQUIRED:** Apply terse-writing to the summary and every comment. The rules below are review-specific limits on top of it.

The review summary and inline comments should be concise:
- **Summary body:** A brief opener (one sentence), then a bulleted list of findings by severity. Reference inline comments rather than restating them. Note CI status, and visual inspection and manual QA results when those phases ran, briefly to build trust (e.g., "CI passing.", "Screenshot checks out.") — but scale commentary to content: a PR with 20 screenshots warrants a sentence about what was visually verified, while a single screenshot needs only a phrase. Don't elaborate on any of these unless there's a problem.
- **Inline comments:** State the issue, the evidence, and (required for blocking) actionable guidance. Don't explain the codebase back to the author, restate the diff, or enumerate multiple hypothetical options when one clear recommendation suffices.
- **Comments on lines not in diff** (displaced into the review body): Same rules as inline comments — even stricter, since body space is shared. Format: `**file:line** — **severity:** [finding]`. One or two sentences max.
- **Cut ruthlessly:** If a sentence doesn't change the author's behavior, delete it.

### API Call

Omit the `event` field to create a pending review (default):

```bash
gh api repos/{owner}/{repo}/pulls/{pr_number}/reviews \
  --method POST \
  --input - << 'EOF'
{
  "body": "[One-sentence opener]\n\nCI passing. [Visual/branch notes as appropriate.]\n\n[Bulleted findings by severity, referencing inline comments]",
  "comments": [
    {"path": "src/foo.py", "line": 42, "side": "RIGHT", "body": "**blocking:** Null check needed - `user` could be undefined when..."},
    {"path": "src/bar.py", "line": 15, "side": "RIGHT", "body": "**suggestion:** This duplicates `utils/dates.formatTimestamp`."},
    {"path": "src/baz.py", "line": 8, "side": "RIGHT", "body": "**praise:** Good use of `monotonic()` here — immune to clock adjustments."}
  ]
}
EOF
```

**Autonomous submission:** When instructed to publish directly, add the `event` field to the JSON body. Choose based on findings:

| Findings | Event |
|----------|-------|
| Any **blocking** issues | `REQUEST_CHANGES` |
| Any **suggestions** or **nitpicks**, no blocking | `COMMENT` |
| Only **pre-existing** and/or **praise**, or none | `APPROVE` |

**Self-check before setting event:**
1. Count your inline comments by severity (excluding pre-existing and praise)
2. If you have ANY blocking findings → `REQUEST_CHANGES`
3. If you have suggestions or nitpicks but NO blocking → `COMMENT`
4. ONLY use `APPROVE` when you have zero suggestions, zero nitpicks, and zero blocking findings (pre-existing and praise are fine for APPROVE)

> **Common mistake:** Do NOT approve a PR "with suggestions." If you have suggestions, the event MUST be `COMMENT`, not `APPROVE`. The `COMMENT` event still signals a positive review — it just preserves your suggestions as actionable items rather than burying them under an approval.

### Calibrating to Project Norms

Before finalizing your review, re-evaluate each finding's severity against the project's established patterns:

1. **Check the PR's context for norms:** If the PR follows patterns used elsewhere in the codebase, a finding about that pattern is at most a **suggestion**, not blocking — even if the pattern is technically suboptimal.

2. **Withdraw gracefully when appropriate:** If during your review you realize a finding is less important than you initially thought, withdraw it explicitly rather than leaving it as a low-severity nitpick. Example: "On reflection, this is a rare edge case and not worth the added complexity — withdrawing this suggestion."

3. **Distinguish "could be better" from "should be changed":** A **suggestion** says "consider doing X"; it does NOT imply the current approach is wrong. Frame suggestions as options, not criticisms.

- `line`: a line inside a diff hunk for the chosen `side`. `nl -ba` file line numbers are not automatically valid — verify each line falls within a `@@ -os,oc +ns,nc @@` hunk range (`[ns, ns+nc-1]` for RIGHT, `[os, os+oc-1]` for LEFT) using `gh pr diff <pr-number> -- path/to/file` before submitting.
- `side`: `RIGHT` for additions/unchanged, `LEFT` for deletions
- Prefix each comment body with severity in bold

Note: The `body` field creates a pending comment, but may not prefill the "Finish your review" textbox in the GitHub UI. The user may need to copy/paste or rewrite the summary when submitting.

## Inform User

Provide:
1. Link to the PR
2. Summary of findings by severity
3. If pending: Instruction to go to PR -> Files changed -> "Finish your review" to edit, then submit or discard
4. If submitted autonomously: Confirm the review was published and what event was used

## Common Errors

- 422 "Line could not be resolved" / "line must be part of the diff" / "pull request review thread position is invalid": line not in diff. Move the finding to a "Comments on lines not in diff" section at the end of the review body. Keep it terse: `**file:line** — **severity:** [one-sentence finding]`. Do not retry by guessing different line numbers, and do not post test/probe reviews to the live PR to discover which lines are accepted — parse hunk headers locally instead.
- Auth error: run `gh auth login`
