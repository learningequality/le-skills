---
name: github-pr-review
description: Use when asked to review a PR, review code changes, or provide feedback on a GitHub pull request - gathers full context from linked issues, performs question-driven code review with severity labels, checks CI status, and submits findings as pending review for user to edit before publishing
---

# GitHub PR Review

## Prerequisites

- `gh` CLI authenticated (`gh auth status`)

## Overview

Review PRs using a three-phase process that mirrors human engineering review practices:

1. **Context Phase** - Understand what the PR is trying to accomplish
2. **Code Review Phase** - Technical review with question-driven analysis
3. **Completeness Phase** - Verify the PR is whole and CI passes

Output is a pending GitHub review that the user edits before publishing.

## Phase 1: Context Gathering

Before reviewing code, understand the PR's purpose.

```bash
# Get PR metadata including linked issues
gh pr view <pr-number> --json number,title,body,baseRefName,headRefName,url,milestone,closingIssuesReferences

# For each linked issue, fetch details
gh issue view <issue-number> --json title,body,labels
```

Summarize your understanding:
- What is this PR trying to accomplish?
- What issues/bugs does it address?
- What branch is it targeting?
- Are there acceptance criteria?

If PR description is empty and no issues are linked, note this as a finding.

## Phase 2: Code Review

### Setup

```bash
gh pr checkout <pr-number>
gh pr diff <pr-number> --name-only
```

For each changed file, read with line numbers:
```bash
nl -ba path/to/file
```

Never infer line numbers from diff output. Always use `nl -ba`.

### Question-Driven Analysis

For each section of code, explicitly surface questions you're investigating:

> "Looking at `handleUserLogin` on line 42..."
> - Question: Does this handle the case where `user` is null?
> - Answer: No, it would throw. Flagging as blocking.

Questions you cannot answer from the code become PR comments asking the author.

### Review Checklist

Work through these criteria:

**Correctness:**
- Does any code look buggy?
- Does it have sufficient defensive logic against edge cases?
- Are unit tests achieving accurate coverage (not hacking to make tests pass)?

**Design:**
- Could the code be simplified while still achieving its purpose?
- Are there worthwhile optimizations?
- Does the code fit within expected patterns and conventions?
- Could it be more readable?
- Does it have sufficient comments where needed?
- Does it depart from familiar structure unnecessarily?

**Principles:**
- DRY - Can anything be consolidated?
- SRP - Should anything be separated?
- Rule of Three - Is there premature abstraction?

### Severity Labels

Every finding gets a severity:

- **blocking** - Must fix before merge:
  - Bugs, security issues, missing error handling
  - **Failure to meet stated acceptance criteria** (e.g., missing required tests, missing required functionality)
- **suggestion** - Should seriously consider (design improvements, potential issues)
- **nitpick** - Take it or leave it (style preferences, minor readability)

Ask: "Does this violate acceptance criteria or introduce bugs?" → blocking. "Is this a worthwhile improvement but not required?" → suggestion.

## Phase 3: Completeness

### CI Status

```bash
gh pr checks <pr-number>
```

For any failing check, investigate and add a **blocking** comment with suggested resolution.

### Completeness Checklist

**Dependencies & Consistency:**
- Are any dependencies missing or at wrong versions?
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

## Submit Pending Review

Submit findings and specific praise as comments. Generic praise ("looks good", "nice work") should stay in the summary, but specific praise tied to review criteria is valuable as inline comments (e.g., "Good defensive check for the null case here").

### Tone

Be constructive and encouraging, especially for community contributors:
- Acknowledge good work: "This is a great start" or "Nice approach to X"
- Be direct about issues but not harsh
- End positively: "Looking forward to the updates" or "Let me know if you have questions"

### API Call

Omit the `event` field to create a pending review (the user can edit before publishing):

```bash
gh api repos/{owner}/{repo}/pulls/{pr_number}/reviews \
  --method POST \
  --input - << 'EOF'
{
  "body": "[Positive opener acknowledging the work]\n\nBlocking issues:\n- [Issue 1]\n- [Issue 2]\n\n[Encouraging closer]",
  "comments": [
    {"path": "src/foo.py", "line": 42, "side": "RIGHT", "body": "**blocking:** Null check needed - `user` could be undefined when..."},
    {"path": "src/bar.py", "line": 15, "side": "RIGHT", "body": "**suggestion:** This duplicates `utils/dates.formatTimestamp`."}
  ]
}
EOF
```

- `line`: absolute line number from `nl -ba`
- `side`: `RIGHT` for additions/unchanged, `LEFT` for deletions
- Prefix each comment body with severity in bold

Note: The `body` field creates a pending comment, but may not prefill the "Finish your review" textbox in the GitHub UI. The user may need to copy/paste or rewrite the summary when submitting.

## Inform User

Provide:
1. Link to the PR
2. Summary of findings by severity
3. Instruction: Go to PR -> Files changed -> "Finish your review" to edit, then submit or discard

## Common Errors

- 422 "line must be part of the diff": line not in changed region; verify with `gh pr diff`
- 422 "pull request review thread position is invalid": comment on line outside diff context
- Auth error: run `gh auth login`
