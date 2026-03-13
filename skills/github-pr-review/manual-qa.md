# Manual QA for UI Changes

Manual QA uses `drive-browser.py` (from the `driving-a-browser` skill) to interactively test UI changes in the browser. See that skill for all browser commands — this document covers only the QA-specific workflow.

## When to Run

Run manual QA when the PR contains UI-related file changes (extensions: `.html`, `.jsx`, `.tsx`, `.vue`, `.svelte`, `.css`, `.scss`, `.less`; or paths containing `frontend/`, `client/`, `components/`, `ui/`, `pages/`, `views/`, `layouts/`, `styles/`).

**Do not skip manual QA just because blocking code findings exist.** UI testing often reveals issues invisible in code review (layout bugs, missing states, a11y violations). Run it regardless.

## Step 1: Plan Test Scenarios

Before opening a browser, build a test plan from PR context:

1. **PR description** — stated changes and expected behavior
2. **Linked issue acceptance criteria** — specific behaviors to verify
3. **Diff analysis** — trace changed components to their routes, identify affected pages and user interactions

Write a numbered list of scenarios, each with: navigation path, expected behavior, what to verify.

> Example:
> 1. `/settings` → click "Theme" toggle → dark mode applies, no console errors
> 2. `/profile/edit` → submit empty form → validation messages appear, are accessible

## Step 2: Execute Test Scenarios

Use the `driving-a-browser` skill's session workflow: start session → auth (if needed) → navigate using snapshots → screenshot key states → a11y audit → stop.

For each scenario:
- **Use the snapshot** from each interaction command to navigate and verify page structure
- **Screenshot before and after** key interactions — read each screenshot to visually verify appearance
- **Check console output** in screenshot JSON for errors/warnings
- **Run `a11y` audit** after reaching each significant UI state

## Step 3: Attribute Findings

Every console error and a11y violation must be classified:

| Classification | Criteria |
|---|---|
| **Attributable to PR** | Error references changed code, or violation is on a new/modified DOM element, or only appears on affected pages |
| **Pre-existing** | Same error/violation appears on unrelated pages or on unchanged elements |
| **Indeterminate** | Cannot determine — note for author |

To test for pre-existing issues: navigate to an unmodified page and check if the same error/violation appears there.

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

Upload evidence with `upload-to-imgur` and post as a PR comment if issues found. If all scenarios pass, note briefly in the review summary: "Manual QA: N scenarios tested, no issues found."

## Limitations

| Situation | Action |
|---|---|
| No dev server available | Skip, note as **suggestion** requesting screenshots |
| Auth required, no credentials found | Test only public pages, note limitation |
| App requires specific seed data | Note limitation in review |
| Non-web app, no automation tooling | Skip, note as **suggestion** |
| Test scenarios unclear from PR | Navigate to affected pages, verify no crashes, run a11y |
