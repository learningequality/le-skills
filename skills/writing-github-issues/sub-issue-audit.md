---
name: sub-issue-audit
description: Use after creating multiple related sub-issues to audit for gaps, missing prerequisites, and dependency issues, then walk through fixes one at a time
---

# Sub-Issue Audit

## Overview

**After all sub-issues are created, audit the full set for gaps between them.** Present a summary, then walk through each fix one at a time — the user decides what gets changed.

## When to Use

Triggered by SKILL.md Core Workflow step 10 after all sub-issues in a batch have been created.

## Phase 1: Gather and Analyze

Fetch every issue created in this session via `gh issue view`. For each issue, extract:
- **Promises:** What its acceptance criteria commit to delivering
- **Assumptions:** What it needs to exist (from other issues or the codebase)
- **Blocking relationships:** What was set via `gh-add-blocked-by`

Then scan for these gap categories, in priority order (severity = implementation risk, not administrative completeness):

| Category | What to look for | Severity |
|----------|-----------------|----------|
| **Missing prerequisites** | Issue B's ACs assume something that no prior issue's ACs guarantee — developer builds on wrong foundation | High |
| **Conflicting criteria** | Two issues define the same thing differently (e.g., different permission wording) — at least one implementation will be wrong | High |
| **Vague criteria** | ACs not specific enough for a developer to implement without guessing — likely rework | Medium |
| **Coverage gaps** | Requirements from the parent issue that no sub-issue addresses — work may be missed but existing work is correct | Medium |
| **Missing blocking relationships** | Logical dependency exists but no `gh-add-blocked-by` was set — sequencing issue only, code itself is unaffected | Low |

**Filter threshold:** Skip findings that don't affect whether a developer could successfully implement the issue. "CoachImmersivePage is referenced without context" — skip. "Session numbering is a core parent requirement that no issue captures" — include.

## Phase 2: Present Summary

**Before proposing any changes, show the user the full picture.**

Present a concise summary grouped by severity:

```
## Audit Summary: 4 issues, 8 findings

### High (2)
1. Session numbering: parent requires "Session 1, Session 2" per day — no issue addresses this (Issues 1, 2, 4)
2. API pagination: frontend needs 50/page but API has no pagination AC (Issues 2, 4)

### Medium (4)
3. Missing blocking: Issue 3 → Issue 2 (frontend needs API)
4. Missing blocking: Issues 4,5,6 → Issue 3 (UI needs routes)
5. Bulk update: API supports bulk create but edit flow needs bulk update (Issue 2)
6. Permission wording: three issues define permissions differently (Issues 1, 2, 5)

### Low (2)
7. Sparkline data source: unclear if server-side aggregate or client-side N+1 (Issue 6)
8. Empty state: underspecified for class home page block (Issue 6)

Walk through fixes? (Starting with High severity)
```

**Wait for user to confirm before proceeding to Phase 3.**

## Phase 3: Walk Through Updates

**One finding at a time. Never batch. The user controls every change.**

For each finding, present:

1. **The gap** — what's missing and why it matters
2. **The proposed fix** — exact text to add or change, in the specific issue
3. **The options** — Accept / Reject / Rephrase

### For body edits (adding/changing ACs):

```
**Finding 1 of 8 (High): Session numbering missing**

The parent issue requires "1-Jan-2026 Session 1" / "Session 2" labeling.
No sub-issue captures the model field, API logic, or display.

Proposed fix for Issue #42 (Backend models):
Add to Acceptance Criteria:
  - [ ] AttendanceSession includes a session_number field that auto-increments
        per day per class

Accept / Reject / Rephrase?
```

If **Accept**: apply with `gh issue edit <number> --body "$(updated body)"`. Read the current body first with `gh issue view`, insert the new AC, then edit.

If **Rephrase**: ask for the user's wording, then apply.

If **Reject**: move to next finding.

**When a single finding affects multiple issues**, present each issue's change separately. The finding number stays the same — use sub-labels:
```
Finding 1 affects 3 issues. Starting with Issue #42:
[propose fix for #42]
Accept / Reject / Rephrase?

Finding 1, Issue #43:
[propose fix for #43]
Accept / Reject / Rephrase?
```

Count findings by the gap they represent, not by the number of edits. "Session numbering missing" is 1 finding even if it requires edits to 4 issues.

### For blocking relationships:

```
**Finding 3 of 8 (Medium): Missing blocking relationship**

Issue #44 (Frontend data layer) logically depends on Issue #43 (API endpoints)
but no blocking relationship is set.

Proposed: `gh-add-blocked-by 44 43`

Accept / Reject?
```

If **Accept**: run `gh-add-blocked-by <blocked> <blocker>`.

### Order of operations

1. Process **High** findings first, then **Medium**, then **Low**
2. Within a severity level, process coverage gaps before missing prerequisites before blocking relationships
3. After all findings in a severity level, ask: "Continue to [next level] findings, or stop here?"

This gives the user a natural exit point — they may want to fix only the high-severity items.

## Red Flags — STOP

- Presenting all findings at once without the summary-first step
- Batching multiple edits into one "here are all the changes"
- Applying edits without user approval
- Including nitpicky findings that don't affect implementability
- Not reading the current issue body before editing (would overwrite recent changes)
- Proposing text-based "Blockers" or "Dependencies" sections instead of `gh-add-blocked-by`

**All of these mean: STOP. Go back to the three-phase process.**
