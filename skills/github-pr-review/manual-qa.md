# Manual QA for UI Changes

Manual QA uses `drive-browser.py` (from the `driving-a-browser` skill) to interactively test UI changes in the browser. See that skill for all browser commands — this document covers only the QA-specific workflow.

## When to Run

Run manual QA when the PR contains UI-related file changes (extensions: `.html`, `.jsx`, `.tsx`, `.vue`, `.svelte`, `.css`, `.scss`, `.less`; or paths containing `frontend/`, `client/`, `components/`, `ui/`, `pages/`, `views/`, `layouts/`, `styles/`).

**Do not skip manual QA just because blocking code findings exist.** UI testing often reveals issues invisible in code review (layout bugs, missing states, a11y violations). Run it regardless.

## Step 1: Plan Test Scenarios

Before opening a browser, build a test plan from PR context:

1. **PR description** — stated changes and expected behavior
2. **Linked issue acceptance criteria** — specific behaviors to verify
3. **Design mockups from linked issues** — if Phase 1 extracted design images, these are your visual acceptance criteria. For each mockup, plan a scenario that navigates to the same view and captures a screenshot for comparison.
4. **Diff analysis** — trace changed components to their routes, identify affected pages and user interactions

Write a numbered list of scenarios, each with: navigation path, expected behavior, what to verify.

> Example:
> 1. `/settings` → click "Theme" toggle → dark mode applies, no console errors
> 2. `/profile/edit` → submit empty form → validation messages appear, are accessible
> 3. `/dashboard` → compare against design mockup from issue #456 — verify card layout matches spec

## Step 2: Execute Test Scenarios

Use the `driving-a-browser` skill's session workflow: start session → auth (if needed) → navigate using snapshots → screenshot key states → a11y audit → stop.

For each scenario:
- **Use the snapshot** from each interaction command to navigate and verify page structure
- **Screenshot before and after** key interactions — read each screenshot to visually verify appearance
- **Compare against design mockups** — if Phase 1 extracted design images from linked issues, compare each captured screenshot against the corresponding mockup. Look for: missing elements, wrong layout, incorrect spacing, color mismatches, missing states. Any discrepancy between mockup and rendered UI is a finding.
- **Record video** when the scenario involves animations, transitions, or multi-step interactions — use the `driving-a-browser` skill's `video` command
- **Check console output** in screenshot JSON for errors/warnings
- **Run `a11y` audit** after reaching each significant UI state

**Visual judgment is the point of manual QA.** Don't just confirm "the page loads." Critically evaluate what you see: Does this look right? Does it match what the PR claims to implement? Does it match the design mockup? Are elements aligned? Is text readable? Are interactive states (hover, focus, active, disabled) handled? If something looks off, that's a finding — even if you can't pinpoint the exact CSS property responsible.

## Step 3: Attribute Findings

Every console error, a11y violation, and visual mismatch must be classified:

| Classification | Criteria |
|---|---|
| **Attributable to PR** | Error references changed code, violation is on a new/modified DOM element, visual mismatch is in a component changed by the PR, or issue only appears on affected pages |
| **Pre-existing** | Same error/violation/visual issue appears on unrelated pages or on unchanged elements |
| **Indeterminate** | Cannot determine — note for author |

To test for pre-existing issues: navigate to an unmodified page and check if the same error/violation appears there.

### Visual Mismatch Findings

When a screenshot does not match the design mockup from the linked issue, this is a finding. Compare:
- **Layout** — element positioning, spacing, grid structure
- **Content** — missing or extra elements, wrong text, placeholder text left in
- **Styling** — colors, fonts, borders, shadows, rounded corners
- **States** — does the mockup show states (empty, loading, error, populated) that the implementation doesn't handle?
- **Responsiveness** — if the mockup implies responsive behavior, check at multiple viewport widths

A visual mismatch against a design mockup is a **blocking** finding (failure to meet visual acceptance criteria) unless the discrepancy is clearly intentional and noted in the PR description.

## Step 4: Report Findings

Integrate QA findings into the review as inline comments using the same severity labels:

- **blocking**: Console errors attributable to PR, critical/serious a11y violations, behavioral failures vs acceptance criteria
- **suggestion**: Moderate a11y issues, inability to test (no dev server, no credentials)

Finding templates:

```
**blocking:** Console error during manual QA: `<error message>`.
Reproduced by: <navigation steps>. Screenshot: <path>.
```

```
**blocking:** Accessibility violation (<rule-id>, <impact>): <description>.
Element: `<selector>`. WCAG: <tags>. Page: <URL>.
```

```
**blocking:** Manual QA: <unexpected behavior>.
Steps: <steps>. Expected: <expected>. Actual: <actual>. Evidence: <path>.
```

```
**blocking:** Visual mismatch vs design mockup (issue #<number>): <description of discrepancy>.
Expected (from mockup): <what the mockup shows>. Actual: <what was rendered>.
| Design mockup | Actual |
|---------------|--------|
| ![Mockup](mockup_url) | ![Actual](screenshot_url) |
```

### Evidence Requirements

**Always post QA screenshots as a PR comment** — even when no issues are found. This is the audit trail that proves manual QA was actually executed, not just claimed. Use the same table format as Phase 3 screenshots.

If design mockups were available, post a side-by-side comparison (mockup vs actual) regardless of whether there are discrepancies. This lets the PR author and other reviewers verify the visual match themselves.

```
gh pr comment <pr-number> --body '## Manual QA Evidence

| Design Mockup | Actual (captured) |
|---------------|-------------------|
| ![Mockup](mockup_url) | ![Actual](screenshot_url) |

Manual QA: N scenarios tested. [Issues found / no issues found.]

*Captured during code review using driving-a-browser.*'
```

Upload evidence with `upload-to-imgur`.

## Limitations

| Situation | Action |
|---|---|
| No dev server available | Skip, note as **suggestion** requesting screenshots |
| Auth required, no credentials found | Test only public pages, note limitation |
| App requires specific seed data | Note limitation in review |
| Non-web app, no automation tooling | Skip, note as **suggestion** |
| Test scenarios unclear from PR | Navigate to affected pages, verify no crashes, run a11y |
