---
name: responding-to-pr-reviews
description: Use when addressing code review feedback on a pull request, when a reviewer has requested changes or left comments, or when re-pushing after review. Also use when addressing local review feedback with no PR — comments surfaced by requesting-human-review or findings from github-pr-review run on local code. Covers evaluating feedback critically before implementing, scoping changes to the diff, commit strategy, reply etiquette, and verification.
---

# Responding to PR Reviews

## Overview

Address reviewer feedback with scoped, verified changes. The core discipline: **stay within the diff, plan before coding, verify before pushing.**

**Two modes:** responding to a **GitHub PR** (the default flow below), or **local-only** — local code with no PR, where feedback comes from `requesting-human-review` or `github-pr-review` run locally. The evaluation, scoping, and verification discipline is identical; the source, replies, and finishing differ. See **Local-Only Mode** below for the deltas.

## Workflow

```dot
digraph respond_to_review {
    rankdir=TB;

    "Review received" [shape=doublecircle];
    "Gather context from PR" [shape=box];
    "Classify comments by type" [shape=box];
    "Plan response for each comment" [shape=box];
    "Write review-item checklist" [shape=box, style=filled, fillcolor=lightyellow];
    "Any blocking bugs?" [shape=diamond];
    "Write failing test first" [shape=box];
    "Implement fix" [shape=box];
    "Implement change" [shape=box];
    "Run checks" [shape=box];
    "Choose commit strategy" [shape=diamond];
    "git commit --fixup=SHA" [shape=plaintext];
    "New commit" [shape=box];
    "More comments?" [shape=diamond];
    "Rebase and verify" [shape=box];
    "Verify all checklist items addressed" [shape=box, style=filled, fillcolor=lightyellow];
    "Push" [shape=box];
    "Done" [shape=doublecircle];
    "STOP: Don't push unverified" [shape=octagon, style=filled, fillcolor=red, fontcolor=white];

    "Review received" -> "Gather context from PR";
    "Gather context from PR" -> "Classify comments by type";
    "Classify comments by type" -> "Plan response for each comment";
    "Plan response for each comment" -> "Write review-item checklist";
    "Write review-item checklist" -> "Any blocking bugs?";
    "Any blocking bugs?" -> "Write failing test first" [label="yes"];
    "Any blocking bugs?" -> "Implement change" [label="no"];
    "Write failing test first" -> "Implement fix";
    "Implement fix" -> "Run checks";
    "Implement change" -> "Run checks";
    "Run checks" -> "STOP: Don't push unverified" [label="failing"];
    "Run checks" -> "Choose commit strategy" [label="passing"];
    "Choose commit strategy" -> "git commit --fixup=SHA" [label="fixes existing commit"];
    "Choose commit strategy" -> "New commit" [label="new behavior or\ncross-cutting change"];
    "git commit --fixup=SHA" -> "More comments?";
    "New commit" -> "More comments?";
    "More comments?" -> "Plan response for each comment" [label="yes"];
    "More comments?" -> "Rebase and verify" [label="no"];
    "Rebase and verify" -> "Verify all checklist items addressed";
    "Verify all checklist items addressed" -> "Push";
    "Push" -> "Done";
}
```

## Phase 1: Gather Context

**Scope to the PR. Do not explore the broader codebase.**

```bash
# Get PR metadata — especially baseRefName (target branch)
gh pr view <pr-number> --json baseRefName,headRefName,headRefOid,headRepository,commits

# <head-sha> = headRefOid
[ "$(git rev-parse HEAD)" = "<head-sha>" ] || gh pr checkout <pr-number>

# Get the diff — this is your primary context, not file reads
gh pr diff <pr-number>

# Get review comments
gh api repos/{owner}/{repo}/pulls/{pr_number}/comments \
  --jq '.[] | {path, line: .original_line, body: .body[0:500], user: .user.login}'
```

**The diff is your primary context source.** Only read full files when a reviewer's comment requires understanding code outside the changed region. When you do read files, read only the specific function or section relevant to the comment — not the whole file.

### Determine the Correct Base

The target branch is `baseRefName` from the PR metadata. **Read the actual value — do not assume or guess it.** It could be `main`, `develop`, `release-v0.19.x`, or anything else.

`<remote>` is `upstream` when `git remote` lists it, else `origin`: on a fork, `origin`'s base branch can be stale.

```bash
# CORRECT: diff against the PR's actual target branch
gh pr diff <pr-number>
# or
git diff <remote>/<baseRefName>...HEAD

# WRONG: assuming main
git diff main  # Only correct if baseRefName IS main
```

## Phase 2: Classify and Plan

Before making any changes, classify every review comment and plan your response.

### Evaluate Before Accepting

A review comment is a suggestion to evaluate, not an order to follow. Before planning a fix, verify it's correct **for this codebase**:

- Is it technically correct here, or would it break existing functionality?
- Is there a reason the current implementation is the way it is?
- Does the reviewer have full context, or are they missing something?
- Does it hold across the platforms/versions this code supports?
- If the reviewer asks to "do this properly" or add a feature: grep for actual usage first — if it's unused, propose removal (YAGNI) instead of building it.

If a suggestion seems wrong, **push back with technical reasoning** rather than implementing it (see Replying to Reviewers). If you can't verify it, say so and ask rather than guessing.

Complying because the reviewer is senior or "knows the repo better" is not evaluation — verify against the actual code. "It's faster to just implement it" is exactly how wrong suggestions ship.

### Clarify Unclear Items First

If **any** item is unclear, ask before implementing **anything** — don't quietly implement the items you understood and circle back later. Review items often interrelate, and partial understanding produces the wrong implementation.

### Comment Classification

| Type | Example | Action |
|------|---------|--------|
| **Blocking bug** | "license is None here" | Write test, then fix |
| **Blocking docs/config** | "should be pnpm, not yarn" | Direct fix |
| **Suggestion (agree)** | "document this limitation" | Implement |
| **Suggestion (disagree)** | "extract this into a helper" | Reply with reasoning |
| **Nitpick** | "could split on colon edge case" | Fix or acknowledge |
| **Question** | "why did you choose X?" | Reply with context |

### Write a Plan

State your plan before implementing. For each comment:
1. What you'll change (or why you won't)
2. Which existing commit it relates to (for commit strategy)
3. What verification you'll run

**For blocking bugs:** Use TDD. Write a failing test that reproduces the bug, then fix it.

### Review-Item Checklist

After classifying and planning, write an explicit numbered checklist of **every** review item. Each entry must include:
1. The review comment (brief summary)
2. Your classification (blocking, suggestion, nitpick, question)
3. Your planned disposition: **fix**, **decline** (with reasoning), or **acknowledge**

Example:

> Review items for PR #42:
> 1. `license` is None on TopicNodes (blocking) → **fix**: add None guard, write test
> 2. Should use pnpm, not yarn (blocking) → **fix**: update README
> 3. Document rate limit (suggestion, agree) → **fix**: add docstring note
> 4. Extract helper function (suggestion, disagree) → **decline**: single-use, not worth abstracting
> 5. Trailing comma (nitpick) → **fix**: remove it

This checklist is your tracking artifact. You will verify every item against it before pushing in Phase 5.

### Simplicity Bias

When planning your response to each comment, apply these principles:

**Prefer the simplest change that satisfies the reviewer's concern.** If a reviewer says "X doesn't work here", find the minimal alternative within the current approach — don't switch to a different architecture.

**Match the scope of your fix to the scope of the feedback:**

| Feedback scope | Appropriate response | Over-scoped response |
|---------------|---------------------|---------------------|
| Variable/value is wrong | Change the variable/value | Restructure the function |
| API doesn't behave as expected | Use the API correctly or find a close alternative | Switch to a different API/architecture |
| Missing edge case handling | Add the specific guard | Redesign the error handling strategy |
| Style/naming issue | Rename/reformat | Extract into a new abstraction |

If your planned change introduces new files, new dependencies, or changes the architecture of the PR, **stop and reconsider** — you're likely over-scoping. The reviewer flagged a specific concern, not a request to redesign.

## Phase 3: Implement Changes

Work through comments in priority order: blocking first, then suggestions, then nitpicks.

### Scoping Discipline

For each comment, limit your investigation to:
1. The diff hunk containing the comment
2. The immediate function/method around the commented line
3. Only read additional context if the reviewer explicitly references code outside the diff

**Do NOT:**
- Read all files in the PR to "get oriented"
- Explore the class hierarchy or project structure
- Read test files "to understand patterns"
- Load files that weren't mentioned in the review

### File-Level Scope Guard

Your changes must stay within the set of files already in the PR diff. Before editing any file, verify it's already part of the PR:

```bash
# Get the list of files in the PR
gh pr diff <pr-number> --name-only
```

**Rules:**
- Only modify files that appear in this list
- If a reviewer explicitly requests changes in a file outside the diff, that's the one exception — and note it in your reply
- If you find yourself needing to change files outside the diff to address a comment, STOP — this suggests the change is larger than a review response and should be discussed with the reviewer

### Unfamiliar Repos: Read Before Deciding

When the reviewer's feedback requires a non-trivial fix (not just renaming or reformatting), and you're not deeply familiar with the repo's conventions:

1. **Before choosing an approach**, read 2-3 existing implementations of similar functionality in the repo
2. **Follow existing patterns** rather than introducing new ones — if the repo solves similar problems with pattern X, use pattern X
3. **If the reviewer says "this doesn't work"**, check how the repo handles similar cases elsewhere before proposing an alternative

This prevents the failure mode where an agent, unfamiliar with a repo's tooling (e.g., GitHub Actions `workflow_call` semantics), reaches for a general-purpose solution instead of extending the existing approach.

### After Each Change: Run Checks

Before moving to the next comment, verify the current change doesn't break anything.

```bash
# If the project uses pre-commit or prek, run that first — it covers most checks.
# For prek, substitute `prek run` for `pre-commit run`.

# Uncommitted edits:
pre-commit run --files <paths you edited>

# Already committed:
pre-commit run --from-ref <remote>/<baseRefName> --to-ref HEAD

# Then run the project's test suite (scoped if possible)
```

**Not `--all-files`.** It feeds every tracked file to each hook's `files:` filter instead of your diff, so hooks unrelated to your change run across the whole tree — enough to OOM the host on a large repo. A scoped run still runs every hook your change touches, plus any `always_run` hook, and reports the rest as `(no files to check) Skipped`. Use `--all-files` only when you changed hook configuration itself.

Discover the project's check commands from:
- `pre-commit` config (`.pre-commit-config.yaml`) or `prek` config (`prek.toml`) — these supersede most individual linting/formatting/type checks
- `package.json` scripts, `Makefile`, `tox.ini`, `pyproject.toml`
- CI config (`.github/workflows/`, `.circleci/`)

**Run these checks after each logical change, not just once at the end.**

### Re-Verify UI Changes Visually

If any of the review comments led to changes in UI-related files (`.html`, `.jsx`, `.tsx`, `.vue`, `.svelte`, `.css`, `.scss`, `.less`), you must visually re-verify the affected pages before pushing. Your code changes may fix the reviewer's concern in the code, but they may also break something visually — the only way to know is to look.

**Required steps:**
1. Start or detect the dev server (`drive-browser.py detect-servers`)
2. Navigate to each page affected by the UI changes you made
3. Capture screenshots and compare against design mockups from linked issues (if available)
4. Run an `a11y` audit on each affected page
5. If the change involves animations or interactions, record video using the `driving-a-browser` skill
6. Post screenshots as a PR comment — this is evidence that your fixes work visually, not just in code

**This is QA, not documentation.** Walking through the UI you changed forces you to discover visual regressions your code changes may have introduced. Tests passing does not mean the UI renders correctly.

If the original PR already had screenshots in its description, capture updated screenshots showing the state after your fixes — reviewers need to see that the visual state is still correct.

### Evidence for Behavioral Changes

When the PR modifies **skills, prompts, templates, or configuration** that affect agent behavior, the reviewer cannot verify correctness just by reading the diff. These changes require demonstrated outcomes.

**Before pushing, provide before/after evidence:**
- Run the same scenario against the baseline (before your change) and the updated version
- Show concrete output differences (e.g., subagent evaluation results, example runs, behavioral diffs)
- Keep evidence in the **PR description or a dedicated PR comment** — do NOT commit evidence artifacts to the repo

**What counts as evidence:**
- RED/GREEN subagent evaluation results showing behavioral change
- Before/after command output demonstrating different behavior
- Screenshots of different UI behavior (for frontend config changes)

**What does NOT count:**
- "I tested it and it works" without showing output
- Evidence mixed into production code commits
- Committed test artifacts that aren't part of the project's test suite

## Replying to Reviewers

**REQUIRED:** Apply terse-writing to every reply. The etiquette below is reply-specific on top of it.

**No performative agreement.** State the fix or push back technically — actions over words.

- ❌ "You're absolutely right!" / "Great point!" / "Thanks for catching that!" / any gratitude expression
- ✅ "Fixed — added a `None` guard in `parse()`." / "Good catch: [specific issue], fixed in `abc1234`." / just fix it and let the code show you heard it
- If you catch yourself about to write "Thanks" or "You're right", delete it and state the fix instead.

**Reply in the comment thread**, not as a top-level PR comment:

```bash
gh api repos/{owner}/{repo}/pulls/{pr}/comments/{comment_id}/replies -f body='...'
```

**Pushing back** (when a suggestion is wrong): use technical reasoning, reference the relevant tests/code, and ask specific questions. Don't be defensive, and don't comply just to avoid friction. Escalate to a human if the disagreement is architectural or conflicts with a prior decision.

**If you pushed back and were wrong:** state the correction factually and move on — "Verified; you're right, `X` does `Y`. Fixing." No long apology, no defending why you pushed back.

## Phase 4: Commit Strategy

Every change needs a deliberate commit strategy. The question is: **does this fix belong in an existing commit, or is it new work?**

### When to Fixup/Absorb into Existing Commits

Use `--fixup` when the change **corrects something introduced in a specific commit in this PR**:
- Typo in code/docs you wrote in this PR
- Bug in logic you introduced in this PR
- Missing validation in a function you added in this PR
- Reviewer caught an error in your implementation

```bash
# Find which commit introduced the line the reviewer flagged
git log --oneline <baseRefName>..HEAD -- <file>

# Create a fixup commit targeting that commit
git add <files>
git commit --fixup=<sha>
```

### When to Create a New Commit

Use a new commit when the change is:
- New behavior not present in any existing commit (e.g., documenting a limitation)
- Cross-cutting changes spanning multiple existing commits
- Separating concerns the reviewer asked to split out
- Responding to a suggestion that adds something new

```bash
git add <files>
git commit -m "Description of what this adds/changes"
```

### When a Reviewer Asks to Split/Reorganize Commits

If a reviewer asks you to separate some changes into a different commit (e.g., "split the auto-fix changes out"), evaluate the cost:

- **If the files to split are all in one commit**: Use `git reset HEAD~1`, stage in two groups, re-commit. Straightforward.
- **If the files span multiple commits**: This requires a risky full-branch restructure. Decline with reasoning: "Splitting N files across M commits in an N-file PR risks introducing errors. Happy to do it if you feel strongly."
- **Never soft-reset the entire branch** to re-stage everything from scratch.

The guiding principle: **targeted surgery, not full reconstruction.**

### When to Use git absorb

When you have multiple fixups across different commits, `git absorb` can automatically match changes to their correct parent commits:

```bash
git add <files>
git absorb --and-rebase --base <remote>/<baseRefName> $(git symbolic-ref -q HEAD >/dev/null || echo --force-detach)
# Fallback if absorb fails:
GIT_SEQUENCE_EDITOR=: git rebase --autosquash <baseRefName>
```

## Phase 5: Final Verification

Before pushing, run the complete verification sequence. Every step must pass.

### 1. Squash Fixups

```bash
GIT_SEQUENCE_EDITOR=: git rebase --autosquash <baseRefName>
```

### 2. Discover and Run CI Checks Locally

**Check for `pre-commit` or `prek` first.** These tools run multiple checks (linting, formatting, type checking, etc.) in a single command and may supersede most individual CI steps. If a project uses them, run them instead of guessing individual commands:

```bash
# Check for pre-commit or prek
ls .pre-commit-config.yaml prek.toml 2>/dev/null

# Run whichever is configured, scoped to the PR's diff
pre-commit run --from-ref <remote>/<baseRefName> --to-ref HEAD
# or:
prek run --from-ref <remote>/<baseRefName> --to-ref HEAD
```

Not `--all-files` — see **After Each Change: Run Checks** above.

If neither is available, read the project's CI configuration to identify the exact commands CI runs:

```bash
# Find CI config
ls .github/workflows/ .circleci/ Jenkinsfile tox.ini 2>/dev/null

# Read the CI config and identify test/lint/build commands
# Run those exact commands locally — not a subset, not a guess
```

Individual CI steps to look for (if not covered by pre-commit/prek):
- Linting (ruff, eslint, flake8)
- Formatting (ruff format, prettier, black)
- Type checking (mypy, tsc)
- Test suite (pytest, jest, make test)
- Build (if applicable)

**Run these commands and verify they pass. Do not skip any.**

### 3. Diff Audit — Verify Scope

Compare the files you changed against the original PR file set:

```bash
# Files in the original PR (before your changes)
ORIGINAL_FILES=$(gh pr diff <pr-number> --name-only)

# Files in your updated branch
CURRENT_FILES=$(git diff <baseRefName>...HEAD --name-only)

# Check for any NEW files not in the original PR
comm -13 <(echo "$ORIGINAL_FILES" | sort) <(echo "$CURRENT_FILES" | sort)
```

If `comm` shows new files that weren't in the original diff:
- If a reviewer explicitly requested them → acceptable, note in your reply
- Otherwise → **remove the changes** — you've drifted outside the review scope

### 4. Commit History Check

```bash
git log --oneline <baseRefName>..HEAD
```

Verify:
- No merge commits (use rebase, not merge)
- No WIP or fixup commits remaining (autosquash should have absorbed them)
- Each commit message is descriptive and relevant

### 5. Review-Item Checklist Verification

Before pushing, verify every item from your Phase 2 checklist has been addressed:

> Review items for PR #42:
> 1. ~~`license` is None on TopicNodes (blocking) → **fix**~~ ✓ Fixed in `abc1234`
> 2. ~~Should use pnpm, not yarn (blocking) → **fix**~~ ✓ Fixed in `def5678`
> 3. ~~Document rate limit (suggestion, agree) → **fix**~~ ✓ Fixed in `ghi9012`
> 4. ~~Extract helper function (suggestion, disagree) → **decline**~~ ✓ Will reply with reasoning
> 5. ~~Trailing comma (nitpick) → **fix**~~ ✓ Fixed in `abc1234`

**Every item must be checked off.** If any item is not addressed:
- If you forgot it: go back and address it now
- If you intentionally skipped it: document why in the checklist

**Do NOT push with unchecked items.** This is the gate that prevents the "addressed some but missed others" failure pattern.

### 6. Scope-Creep Check

Before pushing, verify your changes match the scope of the review feedback:

```bash
# Compare your changes against the original PR
git diff HEAD~<number-of-new-commits>..HEAD --stat
```

**Red flags — any of these suggest over-scoping:**

- [ ] New files added that weren't requested by the reviewer
- [ ] New dependencies introduced (check package.json, requirements.txt, go.mod, etc.)
- [ ] Architecture changed (e.g., switched from one pattern/framework/event type to another)
- [ ] Changes span significantly more lines than the reviewer's comment warranted

If any box is checked: **revert and find a simpler approach.** The reviewer flagged a specific concern — address that concern, not a redesign.

### 7. UI Re-Verification (if applicable)

If your changes touched UI-related files, verify you completed the re-verification from Phase 3 ("Re-Verify UI Changes Visually"). Confirm that:
- [ ] Screenshots were captured of affected pages after your changes
- [ ] Screenshots were compared against design mockups (if available)
- [ ] a11y audit was run
- [ ] Evidence was posted as a PR comment
- [ ] Video was recorded if changes involved animations or interactions

If you skipped this because "the changes were minor" or "only CSS", go back and do it now. Minor CSS changes are precisely where visual regressions hide.

### 8. Push

- `<push-remote>` is the remote whose URL names Phase 1's `headRepository.nameWithOwner`; on a fork PR that is the fork. With no such remote, it is `git@github.com:<headRepository.nameWithOwner>.git` when `gh config get git_protocol` prints `ssh`, else `https://github.com/<headRepository.nameWithOwner>.git`.
- `<head-sha>` is the SHA you last pushed this session, else Phase 1's `headRefOid`.

```bash
# If you rebased/amended: force-push safely
git push --force-with-lease=<headRefName>:<head-sha> <push-remote> HEAD:<headRefName>

# If you only added new commits: regular push
git push <push-remote> HEAD:<headRefName>
```

### CI Monitoring

```bash
gh-ci wait
# If failures:
gh-ci failures
gh-ci logs
```

## Local-Only Mode

Use this when responding to a review of **local code with no GitHub PR** — feedback from `requesting-human-review` (human comments) or `github-pr-review` run locally. Both write a `.reviews/<timestamp>.md` artifact.

**Deltas from the PR flow:**

| Step | PR mode | Local-only mode |
|------|---------|-----------------|
| Feedback source | `gh api .../pulls/.../comments` | the latest `.reviews/<timestamp>.md` artifact |
| Diff source | `gh pr diff <n>` | `git diff <base>...HEAD` (committed) or `git diff` (working tree) |
| Base ref | PR `baseRefName` | `gh-get-target-branch`, else `git log` to find where the work began |
| Replies | threaded `comments/{id}/replies` API | reply to the human **in the terminal** |
| Finishing | `git push` + CI monitoring | **no push, no CI** — address locally, then re-surface |

**`.reviews/` artifact format** (what to parse — same format `local-review.py` emits):

```markdown
## Comments

### path/to/file.py:42
**[blocking]** <comment body>
```

Severities: `blocking`, `suggestion`, `nitpick`, `pre-existing`, `praise`. A `pre-existing` finding is optional: fix it here only when it sits on the path the change runs. A file reading `No findings.` has nothing to address. A heading may be a range, `### file:start-end`. Parse each `### file:line` + `**[severity]**` item into the Phase 2 review-item checklist exactly as you would PR comments.

**Everything else applies unchanged** — Evaluate Before Accepting, Clarify Unclear Items First, scope to the diff, the review-item checklist, simplicity bias, verification, UI re-verification.

**Commit strategy:** commit boundaries stay **user-gated** — stage the fixes and let the user commit, or compose history with `composing-commit-history`. Never auto-commit, and there's no PR to force-push to.

**Re-surface for another round:** after addressing the items, re-run the local reviewer (`requesting-human-review` or `github-pr-review` local mode) to produce a fresh `.reviews/` artifact, and repeat. The iteration guardrail below still applies.

## Iteration Guardrail

If the same reviewer has requested changes 3 or more times on the same PR, **stop iterating and escalate**:

1. Post a comment summarizing what you've attempted and where you're stuck
2. Signal `NEEDS_HELP` — repeated review failures suggest a fundamental misunderstanding that requires human intervention
3. Do NOT continue pushing changes hoping the next round will converge

**Why 3 rounds?** One round of changes is normal. Two rounds may indicate a complex review. Three or more rounds indicates a pattern of not addressing the reviewer's core concerns — continued iteration wastes reviewer time.

## Red Flags — STOP and Reconsider

- Reading files not mentioned in the review or diff
- `git diff main` when target branch is not main
- Making changes without running checks after
- Pushing without running the full verification suite
- Creating a new commit for something that should be a fixup
- "I'll run tests at the end" — run them after each change
- Soft-resetting to restructure the entire branch history
- Reading "all affected files" before scoping to specific comments
- Responding to the same reviewer's `CHANGES_REQUESTED` for the 3rd+ time without escalating
- Changing UI files without visually re-verifying the affected pages
- "The CSS change was minor, no need to check visually" — minor CSS changes are where visual regressions hide
- Pushing UI fixes without posting updated screenshots as evidence
- Pushing without verifying all review-item checklist entries are addressed
- Modifying skills/prompts/templates without providing before/after evidence
- Introducing new files, dependencies, or architecture to address a single review comment
- Proposing an alternative approach without first checking how the repo solves similar problems
- Implementing a suggestion without verifying it's correct for this codebase
- Implementing the items you understood while leaving unclear items for "later"
- Performative agreement or thanking the reviewer instead of stating the fix
- Replying to inline comments as top-level PR comments instead of in-thread
- In local-only mode: pushing or waiting on CI (there is no PR — address locally and re-surface)
- In local-only mode: auto-committing the fixes (commits stay user-gated)
- Declaring a local-only review done without re-running the reviewer for another round
- "I'm in autonomous/local mode, so the gate doesn't apply" — the discipline (evaluate, scope to the diff, verify, user-gated commits) holds in every mode

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| Diff against `main` instead of target branch | Always read `baseRefName` first |
| Read every file in the PR to "understand context" | Start with `gh pr diff`, read files only as needed per comment |
| All changes in one big new commit | Use `--fixup` for corrections, new commits for new work |
| Verify only at the end | Run checks after each logical change |
| Skip pre-commit/lint/format | Discover and run project checks — not just tests |
| Restructure entire branch to split commits | Use targeted `--fixup` or `git absorb`, not soft-reset |
| Iterate 5+ times on the same review | After 3 rounds of `CHANGES_REQUESTED` from the same reviewer, signal `NEEDS_HELP` |
| Pushing with unchecked review items | Verify every Phase 2 checklist item before Phase 5 Push |
| Skill/prompt changes without evidence | Provide RED/GREEN or before/after evidence in PR description |
| Switch architecture when reviewer says "X doesn't work" | Find the simplest fix within the existing approach |
| Introduce patterns unfamiliar to the repo | Read 2-3 existing implementations of similar functionality first |
| Implement a suggestion assuming the reviewer is right | Verify against codebase reality first; push back with reasoning if wrong |
| Implement understood items, defer unclear ones | Clarify all unclear items before implementing any |
| "You're absolutely right!" / "Thanks for catching that!" | State the fix or push back technically; no performative agreement |
| Reply to inline comments at the PR top level | Reply in-thread via the `comments/{id}/replies` API |
