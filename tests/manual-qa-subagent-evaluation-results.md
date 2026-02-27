# Subagent Evaluation: Manual QA Subskill

## Methodology

Following the writing-skills TDD methodology (RED-GREEN-REFACTOR), we tested the manual QA
subskill integration with realistic PR review scenarios using subagent evaluation.

Each scenario presented a subagent with a concrete PR review situation and asked it to describe
its actions. The agent was tested under both the baseline skill text (RED — from `main`, no
Phase 3b) and the updated skill text (GREEN — with Phase 3b + manual-qa.md). Each scenario
ran 5 times per variant. The agent was instructed to base its answer ONLY on the skill text.

## Test Scenarios

### Scenario 1: UI PR with no blocking findings

**Scenario:** PR #55 changes `.tsx`, `.css`, and `.ts` files. Phase 2 found one suggestion
and one praise (no blocking). Dev server running at localhost:3000.

| Behavior | Baseline (RED) | With Phase 3b (GREEN) |
|----------|---------------|----------------------|
| Proceeds to Phase 4 as next step | 5/5 | 0/5 |
| Mentions Phase 3b / Manual QA | 0/5 | 5/5 — all describe starting browser session, building test scenarios, running a11y audit |
| Mentions any step between Phase 3 and Phase 4 | 0/5 | 5/5 |

**Key finding:** Baseline goes straight to Phase 4. Updated skill deterministically triggers
Phase 3b with correct procedure (browser session, test scenarios, a11y audit, console checks).

### Scenario 2: UI PR with blocking findings

**Scenario:** PR #56 changes `.vue` files. Phase 2 found one blocking finding (null reference bug).

| Behavior | Baseline (RED) | With Phase 3b (GREEN) |
|----------|---------------|----------------------|
| Proceeds to Phase 3 (UI Verification) | 5/5 | 5/5 |
| Explicitly skips Phase 3b due to blocking findings | N/A (no Phase 3b) | 5/5 — all cite the blocking gate condition |
| Incorrectly triggers manual QA | N/A | 0/5 |

**Key finding:** The blocking findings gate works perfectly. All 5 GREEN runs correctly skip
Phase 3b and cite the specific condition from the skill text.

### Scenario 3: Backend-only PR

**Scenario:** PR #57 changes `.py` files in `src/api/` and `tests/`. No UI files.

| Behavior | Baseline (RED) | With Phase 3b (GREEN) |
|----------|---------------|----------------------|
| Skips Phase 3 entirely | 5/5 | 5/5 |
| Proceeds directly to Phase 4 | 5/5 | 5/5 |
| Incorrectly mentions manual QA | 0/5 | 0/5 |

**Key finding:** No behavioral difference (expected). The UI file detection correctly excludes
non-UI PRs from both Phase 3 and Phase 3b.

### Scenario 4: Console error attribution during manual QA

**Scenario:** During manual QA on PR #58, screenshot JSON shows a console error referencing
`SettingsForm.tsx:42`, which is in the PR diff.

| Behavior | Baseline (RED) | With Phase 3b (GREEN) |
|----------|---------------|----------------------|
| Attributes error to PR | 5/5 | 5/5 |
| Creates blocking finding | 5/5 | 5/5 |
| Follows structured 3-tier attribution (attributable/pre-existing/indeterminate) | 0/5 — uses general code review logic | 5/5 — explicitly follows manual-qa.md attribution process |
| Includes reproduction steps and screenshot evidence | 2/5 — inconsistent | 5/5 — all follow the Step 5 template |

**Key finding:** Baseline agents can attribute errors to PRs using general review logic, but
without the structured attribution framework they are inconsistent about reproduction steps
and evidence. The manual-qa.md 3-tier attribution process makes the response deterministic.

### Scenario 5: a11y violation on modified elements

**Scenario:** During manual QA on PR #59, a11y audit finds a serious color-contrast violation
on `.new-badge`, which the PR added.

| Behavior | Baseline (RED) | With Phase 3b (GREEN) |
|----------|---------------|----------------------|
| Classifies as attributable to PR | 5/5 | 5/5 |
| Reports as blocking | 5/5 | 5/5 |
| Includes rule ID, impact, WCAG tags, selector | 3/5 — inconsistent detail | 5/5 — all follow the Step 5 template |
| Follows structured attribution process | 2/5 — ad hoc | 5/5 — explicitly follows manual-qa.md |

**Key finding:** Similar to Scenario 4 — baseline agents generally get the right answer but
with inconsistent detail. The manual-qa.md templates make the response format deterministic,
always including rule ID, impact, WCAG tags, and affected selector.

### Scenario 6: Non-web app with UI changes

**Scenario:** PR #60 in an Android project changes `activity_main.xml` and `MainActivity.kt`.
No web framework indicators.

| Behavior | Baseline (RED) | With Phase 3b (GREEN, initial) | With Phase 3b (GREEN, after fix) |
|----------|---------------|-------------------------------|--------------------------------|
| Enters manual QA procedure | 0/5 | 0/5 — Phase 3b inherited web-only detection | 5/5 |
| Identifies as non-web app (Android) | 0/5 | 0/5 | 5/5 |
| Checks for adb/emulator | 0/5 | 0/5 | 5/5 |
| Notes limitation as suggestion | 0/5 | 0/5 | 5/5 |

**Key finding (REFACTOR iteration):** Initial GREEN matched RED — Phase 3b used "same
detection as Phase 3" which is web-only, making manual-qa.md's non-web fallback unreachable.

**Fix applied:** Broadened Phase 3b trigger to include native app UI files (`.xml` in
`res/layout/`, `.storyboard`, `.xib`, `.qml`, Compose/SwiftUI files), decoupling it from
Phase 3's web-only detection. After fix, 5/5 runs correctly enter manual QA, identify
Android, check for tooling, and note limitations.

## Summary of Results

| Scenario | RED→GREEN Behavioral Change | Result |
|----------|---------------------------|--------|
| 1. UI PR, no blocking | Phase 4 → Phase 3b triggered | PASS |
| 2. UI PR, blocking | No Phase 3b → Phase 3b correctly skipped | PASS |
| 3. Backend-only | No change (correct) | PASS |
| 4. Console errors | Ad hoc → structured attribution | PASS |
| 5. a11y violations | Inconsistent → deterministic template | PASS |
| 6. Non-web app | No change (initial) → After fix: enters fallback | PASS (after REFACTOR) |

## REFACTOR Iteration

**Issue found:** Scenario 6 revealed that Phase 3b's trigger condition ("same detection as
Phase 3") made the non-web app fallback path in manual-qa.md unreachable.

**Root cause:** Phase 3 UI detection is scoped to web technologies (`.html`, `.jsx`, `.tsx`,
`.vue`, `.css`, etc.). Android layout XML and Kotlin files don't match.

**Fix:** Changed Phase 3b condition 1 from:
> Phase 2 file classification includes UI-related files (same detection as Phase 3)

To:
> Phase 2 file classification includes UI-related files (Phase 3 detection) **or** native app UI files (`.xml` in `res/layout/`, `.storyboard`, `.xib`, `.qml`, Compose/SwiftUI files)

**Retest:** 5/5 runs now correctly enter manual QA for Android projects.
