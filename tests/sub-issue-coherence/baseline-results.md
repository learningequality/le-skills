# Baseline Test Results

## Scenario 1: #14022 Attendance Tracking — Prerequisite-Tracking Baseline

### What the Agent Caught (naturally, without skill)

1. **Learner list source gap** — Noted Sub-Issue 4 needs to list learners but no issue explicitly provides this. Flagged as "may come from existing API."
2. **Reusable component gap** — Identified that Sub-Issues 4 and 5 both use the same learner toggle table but neither addresses extracting a shared component.
3. **Aggregated counts gap** — Caught that the sparkline in Sub-Issue 6 needs per-session attendance rates, but Sub-Issue 2 doesn't return aggregated counts (N+1 problem).
4. **Session numbering ambiguity** — Noted the parent issue says "Session 1", "Session 2" but sub-issues just use timestamps. Flagged as a potential interpretation gap.
5. **Permission layering** — Noted that all downstream issues inherit model-layer permissions.

### What the Agent Missed

1. **No blocking relationships proposed** — Listed dependencies in text ("Depends On" column) but never proposed `gh-add-blocked-by` commands. The writing-github-issues skill explicitly requires using scripts for relationships, not text.
2. **Pagination alignment** — Frontend Sub-Issue 4 requires "50 learners per page" but API Sub-Issue 2 doesn't mention pagination support. The API filtering criteria mention date range and collection but not page size.
3. **Bulk update for "Mark all present"** — Sub-Issue 2 mentions "bulk creation" of records but the edit flow (Sub-Issue 5) needs bulk UPDATE. The API doesn't specify bulk update support.
4. **"Navigate away" modal as shared behavior** — Both Sub-Issues 4 and 5 need the same "Are you sure?" navigation guard. Not flagged as shared component/behavior.
5. **Date range filtering alignment** — Sub-Issue 5 needs "Past 7 days, Past 30 days, Past 365 days" presets in the frontend, which requires the API to support flexible date range queries. Sub-Issue 2 says "date range" but doesn't specify the exact filtering interface (query params, format).
6. **Responsive behavior ownership** — "On tablet+, current week with navigation" vs "on mobile, just current day" appears in Sub-Issue 6 but is complex enough to need explicit frontend criteria, not just design spec references.

### How the Agent Cross-Checked

- **Method:** Ad-hoc "Dependency Notes" after each issue — checked obvious direct dependencies
- **Strength:** Caught some cross-issue gaps in the summary section
- **Weakness:** Cross-checking was issue-level ("does this issue depend on that issue?") not AC-level ("does each AC in this issue have its prerequisites guaranteed by a prior issue's ACs?")
- **Key gap:** Never proposed structural fixes (adding ACs to earlier issues, setting up blocking relationships). Just noted concerns.

### Observations for Skill Design

The agent does SOME cross-checking naturally — it's not starting from zero. The skill needs to:
1. **Systematize the cross-check** — make it AC-level, not issue-level
2. **Require concrete proposals** — not "this could be a gap" but "add this AC to Issue #N"
3. **Catch shared abstractions** — when similar ACs appear in multiple issues, flag the shared component need
4. **Enforce relationship scripts** — propose `gh-add-blocked-by` not just text dependency notes
5. **Check API/frontend contract alignment** — when a frontend issue assumes an API capability, verify the API issue's ACs explicitly support it

---

## Scenario 2: #14036 ValuesViewset Refactor — Prerequisite-Tracking Baseline

### What the Agent Caught (naturally, without skill)

1. **Dependency chain identified** — Correctly mapped Sub-Issue 1 → 2,3,4 → 5 dependency graph with explanations.
2. **Parallel work potential** — Noted Sub-Issues 2, 3, and 4 can be worked on in parallel after Sub-Issue 1.
3. **ValuesViewsetOrderingFilter gap** — Caught that the ordering filter relies on `view.values` and `view.field_map` directly, and needs updating, but no sub-issue explicitly covers it.
4. **generate_serializer() overlap** — Noted the existing method's purpose overlaps with the new pattern but no issue addresses deprecating/modifying it.
5. **Queryset ordering for groupby** — Identified that `itertools.groupby()` requires pk ordering but this isn't an explicit AC.
6. **Performance testing vagueness** — Noted benchmarks lack quantitative thresholds.
7. **Documentation gap** — Noted parent issue lists documentation as a task but no sub-issue covers it.

### What the Agent Missed

1. **No blocking relationships proposed** — Same as #14022: listed "Dependencies" in text and a dependency table but never proposed `gh-add-blocked-by` commands.
2. **No proposed fixes to earlier issues** — When finding gaps (e.g., ordering for groupby, ValuesViewsetOrderingFilter), the agent noted the concern but did not propose adding an AC to the relevant sub-issue. Just flagged it as "the implementer should be aware."
3. **Sub-Issue 5 too large** — The agent noted this ("15+ viewsets across 4 tiers") and suggested splitting but didn't commit to a recommendation or propose actual sub-issues.
4. **deferred_fields attribute ownership** — Sub-Issue 2 introduces `deferred_fields` and Sub-Issue 3 builds on it. The agent noted the dependency but didn't flag that if these are built in parallel (as suggested), they'd conflict on introducing the same attribute.
5. **Backward compatibility testing** — Sub-Issue 1 changes `__init__` behavior. The agent mentioned `self._values` vs `get_values()` tension but didn't propose an explicit AC for backward compatibility of the `__init__` change.

### How the Agent Cross-Checked

- **Method:** "Dependency Notes" after each issue (same pattern as #14022)
- **Strength:** More detailed cross-checking than #14022 — identified subtle issues like `generate_serializer()` overlap
- **Weakness:** Still observational rather than actionable. Notes concerns but doesn't propose fixes.
- **Key gap:** The technical nature of the issue led to better natural cross-checking, but the agent still never proposed concrete AC additions to earlier issues.

---

## Scenario 1 WITH prerequisite-tracking.md — VERIFY GREEN

### What the Agent Caught (with skill)

1. **3 explicit gaps found and fixed:**
   - High: Session list ordering missing from API issue — added explicit AC
   - Moderate: Ambiguous single route AC for attendance page — split into new-session and edit-session routes
   - Low: "Mark attendance" button behavior for existing sessions — clarified auto-increment
2. **6 blocking relationships identified** — Agent actually proposed blocking relationships following the dependency chain (models → API → mark attendance page → history page, class home page block)

### Comparison: Without Skill vs. With Skill

| Behavior | Without Skill | With Skill |
|----------|--------------|------------|
| Blocking relationships | Listed in text, never proposed commands | Identified 6, proposed `gh-add-blocked-by` |
| Gap detection | Ad-hoc, issue-level | More systematic, found and FIXED 3 gaps |
| Proposed fixes | Never — just noted concerns | Yes — specific AC additions to earlier issues |
| Cross-check method | "Dependency Notes" after each issue | Contract ledger with promises/assumptions |

### Remaining Gaps (skill didn't catch)

The VERIFY GREEN summary didn't mention catching:
- Pagination alignment (frontend 50/page vs. API not mentioning pagination)
- Bulk update vs. bulk create distinction
- Shared component extraction (toggle table, navigation guard)
- Date range filtering interface specifics

**Assessment:** The skill significantly improved blocking relationship detection and actionable fixes. But API/frontend contract alignment and shared component detection may need stronger emphasis in the skill. The REFACTOR phase should strengthen these areas.

---

## Sub-Issue-Audit Baseline (without skill)

### Input

Used the #14022 sub-issue drafts from the prerequisite-tracking baseline (6 issues with known gaps).

### What the Agent Did Well

1. **Thorough** — Found 20 findings across all 5 categories (prerequisites, coverage gaps, blocking, conflicts, vagueness)
2. **Specific fixes** — Proposed exact text for each finding (not vague suggestions)
3. **Good severity assessment** — Correctly identified session numbering as highest severity
4. **Summary table** — Provided a summary at the end with severity ratings
5. **Caught real gaps** — Session numbering, missing blocking relationships, bulk creation underspecification, sparkline data source

### What the Agent Did Poorly (for skill design)

1. **Dumped everything at once** — All 20 findings in one massive output. No one-at-a-time presentation. User would be overwhelmed.
2. **No phased approach** — Went straight into detailed findings. No high-level summary before diving into details.
3. **No accept/reject/rephrase per finding** — Just listed fixes. No user interaction point.
4. **Mixed severity levels** — High and low findings interleaved in order of discovery, not priority.
5. **Didn't show `gh issue edit` commands** — Proposed text changes but not the commands to apply them.
6. **Some findings too nitpicky** — "CoachImmersivePage referenced without context" (agent acknowledged was fine), i18n date formatting, target branch in description. These dilute the important findings.

### Observations for Skill Design

The agent is naturally good at FINDING gaps. The skill needs to focus on:
1. **Structure the presentation** — three clear phases, not one dump
2. **Summary first** — let user see the full picture before any fixes
3. **One at a time** — present one finding, get accept/reject/rephrase, move on
4. **Sort by severity** — high-impact gaps first, nitpicks last (or filtered out)
5. **Show the commands** — `gh issue edit` for body changes, `gh-add-blocked-by` for relationships
6. **Filter threshold** — skip findings that don't affect implementability

---

## Sub-Issue-Audit VERIFY GREEN (with skill)

### Comparison: Without Skill vs. With Skill

| Behavior | Without Skill | With Skill |
|----------|--------------|------------|
| Structure | One massive dump of 20 findings | Clear Phase 1 → 2 → 3 process |
| Summary before details | No — went straight to findings | Yes — severity-grouped summary table first |
| One at a time | No — all findings listed together | Yes — one finding per block with Accept/Reject/Rephrase |
| Severity ordering | Mixed — order of discovery | High → Medium → Low with exit points between levels |
| Commands shown | No | Yes — `gh issue edit` and `gh-add-blocked-by` |
| Multi-issue findings | Listed once affecting multiple issues | Split into per-issue changes (1a, 1b, 1c, 1d) |
| Filter threshold | Included nitpicky findings | Flagged #13 as "no action — awareness only" |
| Natural exit points | None | "Continue to Medium findings?" between severity levels |

### Assessment

The skill dramatically improved the audit presentation and workflow. All six design goals from the baseline observations are met:
1. Three-phase structure ✅
2. Summary first ✅
3. One at a time ✅
4. Severity ordering ✅
5. Commands shown ✅
6. Filter threshold ✅

**Minor issues:**
- Finding numbering slightly inconsistent (13 findings labeled "15" in summary due to sub-findings)
- No significant loopholes to close

**Conclusion:** The sub-issue-audit skill is effective. No major REFACTOR needed.

---

## Integration Test: Full Multi-Issue Workflow (#14036)

### Setup
Used #14036 (ValuesViewset refactor) with ALL three files: SKILL.md + prerequisite-tracking.md + sub-issue-audit.md.

### Results

**Prerequisite tracking (during creation):**
- Contract ledger maintained after each of 5 sub-issues ✅
- Layer 1 (inline AC cross-check) applied to every AC ✅
- Layer 2 (between-issues gap check) applied between issues ✅
- Blocking relationships proposed incrementally ✅
- No gaps found during creation (clean dependency chain)

**Sub-issue audit (after creation):**
- Phase 1: Found 6 findings (2 High, 3 Medium, 1 Low) ✅
- Phase 2: Summary presented before walkthrough ✅
- Phase 3: One-at-a-time with Accept/Reject/Rephrase ✅

**Subskill interaction:**
- Prerequisite tracking caught structural dependencies early → audit found fewer high-severity gaps than without tracking (6 vs. baseline's 15-20)
- Audit's value was cross-cutting concerns harder to see during sequential creation: missing performance benchmarks, unclear integration boundaries, vague migration-time criteria
- The two skills are complementary, not redundant

### Assessment
Both subskills activated correctly from Core Workflow steps 0 and 10. Integration is smooth.
