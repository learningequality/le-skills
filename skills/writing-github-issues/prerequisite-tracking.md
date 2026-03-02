---
name: prerequisite-tracking
description: Use when creating multiple related issues (sub-issues or a sequence) to catch prerequisite gaps and missing dependencies between issues during creation
---

# Prerequisite Tracking

## Overview

**Track what each issue promises and what each issue assumes.** When an assumption isn't backed by a promise, you've found a gap. Fix it before moving on.

## When to Use

Activated by SKILL.md Core Workflow step 0 when creating multiple related issues. Stays active throughout all issue creation in the session.

## The Contract Model

Every issue makes **promises** (its acceptance criteria — what it delivers) and has **assumptions** (things that must already exist for it to be achievable).

Maintain a running mental ledger:

| Issue | Promises (ACs) | Assumptions |
|-------|----------------|-------------|
| #1 Backend models | Models exist, fields defined, permissions set | None (foundation) |
| #2 API endpoints | CRUD endpoints, filtering, bulk create | Models exist (→ #1 ✅) |
| #3 Frontend pages | Route definitions, data layer, stubs | API endpoints exist (→ #2 ✅), **pagination support (→ #2 ❌ not in ACs)** |

When an assumption maps to a promise: ✅ covered.
When an assumption has no matching promise: ❌ **gap — fix now.**

## Layer 1: Inline AC Cross-Check

**When:** During AC drafting for each issue, after you've drafted the acceptance criteria but before presenting them to the user.

**Process — walk EVERY AC, not just the obvious ones:**

For **each** acceptance criterion in the new issue:
1. **What must already exist** for this criterion to be achievable?
2. **Is that thing guaranteed** by a prior issue's acceptance criteria — not just mentioned, but an explicit AC with checkboxable specificity?
3. If not: **propose a specific fix** (not "this might be a gap" — a concrete AC to add).

If a gap is found, present three options to the user:
- **Add an AC to the earlier issue** — "Issue #N needs: `[ ] API supports pagination with configurable page size`"
- **Add context to the current issue** — if the prerequisite already exists in the codebase
- **Create a new issue** — if the gap is large enough to be its own work item

**CRITICAL: Don't skim.** The natural tendency is to check the first few ACs carefully, then rush through the rest. The most important gaps hide in the mundane-looking criteria.

**Specific cross-checks to apply to EVERY AC:**

| This AC says... | Ask yourself... |
|-----------------|-----------------|
| "paginated at N per page" | Does the API issue have a pagination AC? Not just "supports filtering" — explicit pagination. |
| "filtered by X" or "date range" | Does the API issue specify the exact filter params (query param names, date format)? |
| "bulk create/update" | Does the API support BOTH bulk create AND bulk update? Or just one? |
| "uses same UI as [other page]" | Is the shared component extracted as reusable in an earlier issue's ACs? Or will it be duplicated? |
| "displays [aggregated data]" | Does the API return aggregates, or will the frontend need N+1 queries? |
| "navigates to [route]" | Is that route defined in an earlier issue's ACs? |
| "confirmation modal" / "navigation guard" | If another issue also has this behavior, is it a shared component? |
| "permission: only X can do Y" | Is the permission check explicitly an AC in the API/backend issue? Not just "permissions enforced" — the specific rule. |
| "responsive: tablet vs mobile" | Is the responsive behavior specific enough to implement, or just a design reference? |

**Example (from real baseline failure):**

Drafting ACs for "Attendance-taking page":
```
- [ ] The table is paginated at 50 learners per page
```

Cross-check: Does the API issue promise pagination support?
API issue ACs: "Sessions can be filtered by collection and date range" — **no pagination mentioned.**

Flag: "This assumes the API supports paginated responses, but the API issue's ACs don't mention pagination. Should I add `[ ] API supports pagination with configurable page size` to the API issue?"

Another AC:
```
- [ ] If the user navigates away without submitting, a KModal prompts "Are you sure?"
```

Cross-check: Does any other issue have the same navigation guard?
Issue 5 (edit page) also needs "If the user navigates away without saving, a KModal prompts..."

Flag: "Both issues 4 and 5 need the same unsaved-changes navigation guard. Should Issue 4's ACs include `[ ] Navigation guard is implemented as a reusable mixin/composable` so Issue 5 can reuse it?"

## Layer 2: Between-Issues Gap Check

**When:** After each issue is created on GitHub, before starting the next one.

**Process:**

1. **Update the ledger** — add the just-created issue's promises and review what the next issue will likely assume
2. **Scan for shared abstractions** — compare the just-created issue's ACs against ALL prior issues' ACs. If two or more issues describe the same behavior (same UI pattern, same modal type, same data flow, same permission check), propose extracting a shared component in the earlier issue's ACs
3. **Propose blocking relationships** — does the just-created issue depend on any prior issue? Propose `gh-add-blocked-by` commands to run (not text, not "depends on" — the actual script call)
4. **Check the overall goal** — re-read the parent issue. Is there anything in the parent's scope that no created issue addresses yet? Flag it before creating more issues that assume it exists

**Present findings as concrete actions:**
```
Before we start the next issue:
1. Blocking: `gh-add-blocked-by <issue-3> <issue-2>` (frontend needs API)
2. Shared component: Issues 4 and 5 both need an unsaved-changes navigation guard.
   Should I add to Issue 4: "[ ] Navigation guard implemented as reusable composable"?
3. API gap: Issue 4 needs paginated learner list. Issue 2 doesn't mention pagination.
   Should I add to Issue 2: "[ ] API supports pagination with configurable page size"?
```

## Common Gaps to Watch For

These are the specific patterns that fall between cracks most often:

1. **API contract gaps** — frontend issue assumes response shape, pagination, or filtering that the API issue doesn't specify
2. **Shared component gaps** — two issues need the same UI or logic but neither owns extracting it
3. **Bulk operation gaps** — create flow has bulk support but edit flow doesn't (or vice versa)
4. **Aggregation gaps** — summary/dashboard views need aggregated data that detail endpoints don't provide
5. **Blocking relationship gaps** — logical dependencies exist but `gh-add-blocked-by` was never proposed
6. **Permission model gaps** — permissions described in prose but no issue's ACs explicitly require implementing the permission check

## Red Flags — STOP and Cross-Check

- You're drafting ACs that reference capabilities not in any prior issue
- Two issues describe the same UI behavior independently
- You're noting "depends on Issue #N" but not proposing `gh-add-blocked-by`
- A frontend issue says "filtered by X" but the API issue doesn't mention X as a filter
- You wrote "this may come from an existing API" without verifying
- You're moving to the next issue without checking the ledger

**All of these mean: STOP. Check the ledger. Propose a fix before continuing.**
