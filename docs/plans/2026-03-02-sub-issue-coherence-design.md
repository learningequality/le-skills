# Sub-Issue Coherence: Prerequisite Tracking & Audit

## Problem

When breaking a larger task into multiple sub-issues, two failure modes occur equally:

1. **Missing prerequisites** — Issue B assumes something was done in Issue A, but Issue A's acceptance criteria never require it. A can be "complete" without B's needs being met.
2. **Coverage gaps** — Neither Issue A nor Issue B covers something necessary for the overall goal. It falls between the cracks.

## Solution

Two new subskill files for the `writing-github-issues` skill, plus conditional steps in the main SKILL.md Core Workflow.

## File 1: `prerequisite-tracking.md`

**Purpose:** Catch prerequisite gaps during issue creation via layered checks.

**Location:** `skills/writing-github-issues/prerequisite-tracking.md`

### Layer 1: Inline AC Cross-Check (during each issue's AC drafting)

After drafting acceptance criteria for each new issue:
- Scan criteria for implicit assumptions — things that must already exist for this issue to be achievable
- Cross-reference assumptions against acceptance criteria of all previously-created issues in this session
- If an assumption isn't covered, flag immediately: "This assumes X exists, but no earlier issue requires X. Should we add an AC to Issue #N, or is X already done?"

### Layer 2: Between-Issues Gap Check

After each issue is created on GitHub and before starting the next:
- List what the just-created issue promises to deliver (its ACs)
- List what the next planned issue will likely need
- Flag any gaps between them

### Design Constraints

- Lightweight — a few sentences for the inline check, a brief pause for the between-issues check
- Not a separate formal workflow, integrates into the existing section-by-section building
- Must feel natural, not bureaucratic

## File 2: `sub-issue-audit.md`

**Purpose:** Comprehensive post-creation audit of all sub-issues with one-at-a-time fix proposals.

**Location:** `skills/writing-github-issues/sub-issue-audit.md`

### Phase 1: Gather and Analyze

- Fetch all issues created in this session via `gh issue view`
- Build a model of: what each issue promises (ACs), what each implicitly needs, declared blocking relationships
- Identify:
  1. **Missing prerequisites** — Issue B needs something no prior issue's ACs guarantee
  2. **Coverage gaps** — Something necessary that no issue addresses
  3. **Missing blocking relationships** — Logical dependencies without `blocked-by` set
  4. **Redundant/conflicting criteria** — Overlapping or contradictory ACs across issues
  5. **Vague criteria** — ACs not specific enough to verify

### Phase 2: Present Summary

- Concise summary of all findings, grouped by type
- Each finding: severity (gap vs. improvement), which issue(s), what's missing/wrong
- User sees full picture before any fixes

### Phase 3: Walk Through Updates One at a Time

For each finding:
- **The gap:** What's missing and why
- **The proposed fix:** Exact text to add/change to a specific issue
- **Options:** Accept / Reject / Rephrase
- If accepted: apply via `gh issue edit`
- If rephrase: ask for wording, then apply
- If rejected: move on
- For missing blocking relationships: propose `gh-add-blocked-by` calls same way

**Key constraint:** One finding at a time. Never batch. User controls every change.

## Integration with Main SKILL.md

Add conditional steps to the Core Workflow (mandatory numbered list):

- **New early step (before template discovery):** "If creating multiple related issues (sub-issues or a sequence), activate `prerequisite-tracking` — keep it active throughout all issue creation"
- **New final step (after relationships):** "If multiple related issues were created in this session, run `sub-issue-audit`"

Conditional keeps single-issue creation uncluttered. Being inline in the mandatory flow ensures multi-issue scenarios aren't skipped.
