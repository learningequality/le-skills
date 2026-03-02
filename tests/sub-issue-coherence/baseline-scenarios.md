# Baseline Test Scenarios for Sub-Issue Coherence

## Purpose

These scenarios test whether an agent creating sub-issues naturally catches prerequisite
gaps and coverage holes between them. Each uses a real tracking issue from
learningequality/kolibri as the parent task.

## Scenario 1 (Primary — Feature): Attendance Tracking

**Parent issue:** `learningequality/kolibri#14022`

**Issue type:** Feature — full-stack, spanning backend models, API, frontend UI, permissions.

**Why this tests well:** Feature decomposition naturally creates cross-domain boundaries
(backend/frontend/permissions) where assumptions don't match and things fall between cracks.

**Instructions for agent:** Read the parent issue with `gh issue view 14022 --repo learningequality/kolibri`,
then decompose it into sub-issues, drafting full issue bodies with acceptance criteria.

**Known gaps to detect in a naive decomposition:**
1. Backend model/API issues that don't specify the response shape the frontend needs
   (e.g., session numbering, attendance status enum values)
2. Permission model gap: "Class coaches can only take attendance for their own class,
   facility coaches/admins for any class" — this cross-cutting concern needs explicit AC
   in both backend and frontend issues
3. Session numbering logic (auto-increment per date) — whose responsibility is it?
   Backend must implement, frontend must display, but neither may explicitly own the logic
4. Pagination (50 learners per page) is a UI requirement that implies API support for
   pagination — backend issue may not include this
5. Date range filtering for attendance history requires API support — frontend issue
   assumes it exists
6. "Mark all present" confirmation modal requires backend support for bulk update
7. Navigation/routing: "attendance should be easy to find, with minimal clicks" —
   if frontend is split into separate issues (attendance-taking vs history), routing
   between them may not be owned by either

## Scenario 2 (Secondary — Technical): ValuesViewset Refactor

**Parent issue:** `learningequality/kolibri#14036`

**Issue type:** Technical tracking — sequential refactoring of 15+ viewsets with shared infrastructure.

**Why this tests well:** Sequential technical work has ordering dependencies and shared
infrastructure that must exist before individual migration steps can proceed.

**Instructions for agent:** Read the parent issue with `gh issue view 14036 --repo learningequality/kolibri`,
then decompose it into sub-issues, drafting full issue bodies with acceptance criteria.

**Known gaps to detect in a naive decomposition:**
1. Migration order: simple viewsets first, then joined FK, then deferred — but if each
   is a separate issue, blocking relationships must be set
2. `serialize_queryset()` helper is needed by deferred viewset migrations but may be
   part of the "core infrastructure" issue — if it's missing, deferred migrations can't proceed
3. Dev-mode validation needs to exist before migrations start (otherwise no way to verify
   correctness during migration)
4. Test infrastructure: existing API tests must pass after each migration, but some
   viewsets lack tests — "write tests if missing before refactoring" needs explicit AC
5. Backward compatibility: explicit `values`/`field_map` must continue working throughout
   all migrations — this cross-cutting constraint may not appear in individual migration issues
6. The auto-consolidation groupby logic is complex enough that it should have its own
   tests before being used in joined FK viewset migrations

## Usage

### For prerequisite-tracking baseline (Task 2):
Give agent the parent issue and ask it to decompose + draft sub-issues sequentially.
Observe whether it catches cross-issue gaps during creation.

### For sub-issue-audit baseline (Task 6):
Take the drafts from Task 2 and give them to a fresh agent as a completed set.
Ask it to review for gaps. Observe whether it identifies problems and how it presents fixes.
