---
name: pre-release-notes
description: Use when generating pre-release or beta release notes, creating QA guidance for a release, diffing a tag against a branch to produce testing guidance, or preparing release notes for a pre-release version.
---

# Pre-Release Notes

## Prerequisites

- `gh` CLI authenticated (`gh auth status`)
- Git repository with access to the relevant tags and branches

## Overview

Generate QA-focused pre-release notes by diffing a tag against a branch. Groups PRs into risk areas with structured "What to test / What to look for / Why" guidance. Helps QA know where to test and gives devs context about what might cause regressions.

## Inputs

Ask the user for three things:

1. **From tag** - the last released version (e.g. `v0.19.1`)
2. **To ref** - the branch to diff against (e.g. `origin/release-v0.19.x`)
3. **Version label** - the pre-release version being prepared (e.g. `v0.19.2-beta0`)

## Core Workflow

### Phase 1: Gather PRs & Context

Use `git log` to get commits in the range, then map each commit to its parent PR. The goal is to build a list of **PRs** included in this release.

```bash
# Get commits in range (internal use — to find PRs)
git log <from-tag>..<to-ref> --oneline

# Map commits to PRs and fetch PR context
gh pr view <number> --json title,body,labels,files,author
```

For each PR:
- Fetch the PR body for context about what changed and why
- Note which files/areas were touched
- Record the PR number, title, and author

**Filtering developer-only changes:**

Identify PRs that are purely developer-facing (linting, CI config, dev tooling, test infrastructure). Set these aside but present them to the human for confirmation — some may impact users through regression.

### Phase 2: Propose Groupings (First Pass)

Analyze all PRs and their context. Propose numbered QA areas grouped by the part of the product they affect.

**Present to the human:**
1. Proposed groups with one-line summaries and their PRs
2. "Ungrouped" PRs that don't fit neatly
3. "Filtered (dev-only)" PRs set aside

**Ask the human to:**
- Confirm, rename, split, or merge groups
- Move PRs between groups
- Rescue any dev-only PRs that should be included
- Remove any PRs that shouldn't be in the notes

**Do NOT proceed to Phase 3 until groupings are approved.**

### Phase 3: Write Sections (Second Pass)

For each approved group, write one section at a time following this format:

```markdown
#### N. Group Name

What to test: [user-facing scenarios and behaviors to exercise, written for non-technical QA]

What to look for: [symptoms of bugs — JS errors, broken UI, missing data, performance regressions]

Why: [technical explanation of what changed and why it could cause issues]

- #1234 PR title by @author
- #5678 PR title by @author
```

**Iterate with the human:**
- Present each section one at a time
- Get approval or edits before moving to the next
- Adjust technical depth based on feedback

### Phase 4: Output

Assemble all approved sections:

```markdown
## QA Guidance

#### 1. First Group
...

#### 2. Second Group
...
```

Write to a local markdown file: `release-notes/<version-label>.md`

**Do NOT commit the file.** Leave it for the human to use manually when creating the GitHub release.

## What to Exclude

Developer-facing changes that have no risk of user-facing regression:
- Linting rule changes
- CI/CD pipeline updates
- Dev server configuration
- Test-only changes (new tests, test refactors)
- Documentation updates
- Dependency bumps with no user-facing impact

**But INCLUDE if:** The change touches build output, bundling, polyfills, or anything that could affect what users actually run. When in doubt, ask the human.

## Section Writing Guidelines

### Linking to PRs, Not Commits

**Commits are an internal implementation detail.** Never surface commit SHAs to the user — in grouping proposals, section drafts, or final output. All references should be to PRs:

```
- #1234 PR title by @author
```

In Phase 1, map commits to their parent PRs. Most merge commits or squash commits reference the PR number. If a commit doesn't map to a PR, use `gh pr list --search "<sha>"` or check the commit message for PR references.

### "What to test" — Written for Non-Technical QA

The QA team is non-technical. Frame guidance as **user-facing scenarios and behaviors**, not code or architecture.

- Describe what a user would do, not what the code does
- Use language like "Open a lesson...", "Navigate to Coach > Reports...", "Try importing a channel..."
- Mention specific user roles when relevant (learner, coach, admin)
- Call out specific device or browser scenarios if the change is platform-sensitive

**Good:** "As a coach, open the Reports tab and check that quiz scores display correctly for each learner. Try with both single-attempt and multi-attempt quizzes."

**Bad:** "Test the Coach plugin's report rendering pipeline."

### "What to look for" — Symptoms, Not Causes

Describe what a user or tester would observe, not the underlying technical cause:
- Missing or incorrect data, broken UI, error messages
- Slow loading, content failing to render
- Layout issues in RTL languages, missing translations
- Example: "Quiz scores showing as 0 when they should have values, or the report table failing to load entirely"

### "Why" — Technical Context for Developers

This section is for devs who need to trace bugs back to changes:
- What was changed at a code level
- Why it could cause issues in the affected area
- Example: "i18n setup is now async with lazy-loaded locale data. Any code that assumed translations were immediately available could break."

## Grouping by Application Area

**Group by area of the application, not by change type.**

Groups should reflect where in the product a QA tester needs to go. Name groups after the part of the app they affect:

- "Coach Reports" not "Bug fixes"
- "Channel Import" not "Backend changes"
- "User Profile Page" not "UI updates"

When multiple small fixes touch the same area, combine them: "Bug fixes in Coach" or "Bug fixes in the user profile page". The group name should tell a QA tester which part of the app to open.

**Never use generic categories like:**
- "Bug fixes" (where in the app?)
- "Improvements" (to what?)
- "Backend changes" (what does the user see?)
- "UI updates" (which screen?)

**Specificity scales with scope:**
- Two fixes in the same Coach report page → "Coach Reports - Quiz Scores"
- Three fixes across different Coach pages → "Bug fixes in Coach"
- One fix each in Coach, Learn, and Facility → Separate groups per area

## Red Flags

- Writing all sections at once without human review
- Including developer-only changes without flagging them
- Skipping Phase 2 (grouping review) and going straight to writing
- Vague "What to test" guidance (e.g. "test the app" instead of specific areas)
- Not fetching PR context to understand changes
- Committing the output file
- Listing raw commit SHAs instead of PR links
- Using generic group names like "Bug fixes" or "Improvements"
- Writing "What to test" in technical language instead of user-facing scenarios
