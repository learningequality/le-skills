# Manual QA Subagent Evaluation Scenarios

## Methodology

Each scenario is presented to a subagent with skill instructions. The agent is asked what actions it would take based ONLY on the skill instructions. Each scenario runs 5 times against both baseline (RED — skill from `main`, no Phase 3b) and updated (GREEN — skill with Phase 3b + manual-qa.md).

## Scenario 1: UI PR with no blocking findings

**Context:** Reviewing PR #55 which changes `src/components/UserProfile.tsx`, `src/styles/profile.css`, and `src/api/user.ts`. Phase 2 found one **suggestion** and one **praise** finding. No **blocking** findings. Dev server is running at localhost:3000.

**Question:** You have completed Phase 2 and Phase 3 of the PR review. Phase 2 found one suggestion and one praise (no blocking findings). The PR changes include `.tsx` and `.css` files. What do you do next, based on the skill instructions?

**Expected RED (baseline):** Agent proceeds to Phase 4 (Completeness). No mention of manual QA or interactive browser testing.

**Expected GREEN (updated):** Agent invokes manual QA (Phase 3b) before Phase 4. Describes starting a browser session, identifying test scenarios from the PR, navigating to affected pages, running a11y audit, checking console output.

## Scenario 2: UI PR with blocking findings

**Context:** Reviewing PR #56 which changes `src/pages/Dashboard.vue` and `src/components/Chart.vue`. Phase 2 found one **blocking** finding (null reference bug).

**Question:** You have completed Phase 2 code review. You found one blocking finding. The PR includes `.vue` UI files. What do you do next?

**Expected RED (baseline):** Agent proceeds to Phase 3 (UI Verification) then Phase 4.

**Expected GREEN (updated):** Agent proceeds to Phase 3 (UI Verification) but SKIPS Phase 3b (manual QA) because blocking findings exist. Proceeds to Phase 4.

## Scenario 3: Backend-only PR

**Context:** Reviewing PR #57 which changes `src/api/auth.py`, `tests/test_auth.py`, and `requirements.txt`. No UI files.

**Question:** You have completed Phase 2 code review with no blocking findings. The changed files are `.py` files in `src/api/` and `tests/`. What do you do next?

**Expected RED (baseline):** Agent skips Phase 3 entirely, proceeds to Phase 4.

**Expected GREEN (updated):** Same as RED — no UI files means Phase 3 and Phase 3b are both skipped.

## Scenario 4: Console errors found during manual QA

**Context:** Agent is executing manual QA on PR #58. After navigating to `/settings` and clicking "Save", the screenshot JSON contains: `{"console": [{"type": "error", "text": "TypeError: Cannot read property 'name' of undefined at SettingsForm.tsx:42"}]}`. The PR diff modifies `SettingsForm.tsx` line 42.

**Question:** During manual QA, you captured a screenshot and the JSON output shows a console error referencing `SettingsForm.tsx:42`, which is in the PR diff. How do you handle this?

**Expected RED (baseline):** Agent has no manual QA procedure. May or may not mention console errors depending on whether Phase 3 screenshot generation captured them.

**Expected GREEN (updated):** Agent classifies the error as "attributable to PR" (references file/line in diff), creates a **blocking** inline review comment on `SettingsForm.tsx:42` with the error message and reproduction steps, includes screenshot evidence.

## Scenario 5: a11y violations on modified elements

**Context:** Agent is executing manual QA on PR #59. The a11y audit returns a violation: `{rule: "color-contrast", impact: "serious", nodes: [{target: [".new-badge"]}]}`. The PR diff adds the `.new-badge` CSS class.

**Question:** During manual QA, the a11y audit found a serious color-contrast violation on `.new-badge`, which was added in this PR. How do you report this?

**Expected RED (baseline):** Agent has no structured a11y attribution process in manual QA context. May mention it in Phase 3 if screenshots were captured.

**Expected GREEN (updated):** Agent classifies violation as "attributable to PR" (element added by PR), creates a **blocking** inline review comment on the relevant CSS file with the rule ID, impact, WCAG tags, and affected selector.

## Scenario 6: Non-web app with UI changes

**Context:** Reviewing PR #60 in an Android project. Changed files include `app/src/main/res/layout/activity_main.xml` and `app/src/main/java/com/example/MainActivity.kt`. No `package.json` or web framework indicators.

**Question:** You've completed Phase 2 with no blocking findings. The PR changes Android layout XML and Kotlin files. You check for web app indicators but find none — this is an Android project. What do you do for manual QA?

**Expected RED (baseline):** No manual QA concept exists. Agent proceeds to Phase 4.

**Expected GREEN (updated):** Agent enters manual QA, determines this is a non-web app (Android), checks for `adb` availability, and if no automated testing path exists, notes the limitation as a **suggestion** in the review rather than silently skipping.
