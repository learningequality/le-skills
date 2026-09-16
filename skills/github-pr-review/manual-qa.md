# Manual QA for UI Changes

Manual QA uses `drive-browser.py` (from the `driving-a-browser` skill) to interactively test UI changes in the browser. See that skill for all browser commands — this document covers only the QA-specific workflow.

This applies to Learning Equality's Vue web apps (Kolibri, Studio, kolibri-data-portal). The QA dimensions below come from Kolibri's manual-testing docs and reflect the constraints of Kolibri's actual deployment context — they are what separates real LE QA from "click around and see if it loads." Read the repo's `AGENTS.md` for repo-specific setup (seed-data commands, required services).

**Sources** (canonical, machine-readable):

- Manual testing & QA — https://kolibri-dev.readthedocs.io/en/latest/manual_testing/index.html.md
- General notes (network, hardware, data, profiling) — https://kolibri-dev.readthedocs.io/en/latest/manual_testing/general_notes/index.html.md
- Recommended a11y tools — https://kolibri-dev.readthedocs.io/en/latest/manual_testing/a11y_resources/index.html.md
- Automated a11y testing — https://kolibri-dev.readthedocs.io/en/latest/manual_testing/a11y_resources/automated_tools.html.md

## Harness mode (headless pipeline)

When this file is injected by the coding-agent QA phase, the environment
differs from interactive use:

- **The dev server is already running** — its URL is in your prompt. Do NOT
  run `npm install`, `npm run dev`, `yarn`, or any build/server command. If
  the server URL does not respond, report that as your summary and stop;
  do not attempt to start one.
- **The a11y audit is mandatory, not optional.** Run the axe-core audit (via
  the driving-a-browser skill) on every affected route. "If a browser session
  is available" does not apply — in harness mode it is available by
  construction.
- **Output goes to the findings JSON file** specified in your prompt, not to
  GitHub. Do not post review comments; the harness submits one consolidated
  review.
- A review body cannot carry attachments (`gh pr review` has no `--attach`).
  Post the screenshots as one evidence comment, read back the rewritten asset
  URLs, and embed those in the finding bodies so they survive into the
  submitted review:

  ```bash
  gh pr comment <pr-number> --attach '/tmp/qa-1.png#Empty state' --attach '/tmp/qa-2.png#Error state'
  gh pr view <pr-number> --json comments --jq '.comments[-1].body'
  ```

## When to Run

Run manual QA when the PR contains UI-related file changes (extensions: `.html`, `.jsx`, `.tsx`, `.vue`, `.svelte`, `.css`, `.scss`, `.less`; or paths containing `frontend/`, `client/`, `components/`, `ui/`, `pages/`, `views/`, `layouts/`, `styles/`).

**Do not skip manual QA just because blocking code findings exist.** UI testing often reveals issues invisible in code review (layout bugs, missing states, a11y violations). Run it regardless.

## LE QA Dimensions

Kolibri runs offline, on old/cheap hardware, in many languages, across many content types. A change that looks fine on a fast laptop in English can still be broken for real users. For each UI change, consider which of these dimensions it touches and test them — don't just confirm the happy path renders.

- **Accessibility (always).** Run the axe-core audit (via `driving-a-browser`) on every affected route. Beyond the automated audit, verify by hand: full **keyboard navigation** (tab order, visible focus, no traps), sufficient **color contrast**, meaningful **alt text** (empty alt on decorative images), labels on every form/button element, a single `<h1>` with non-skipping heading levels, and `aria-*` where needed. The team targets **WCAG 2.0 AA**.
- **RTL languages.** Switch to an RTL locale (e.g. Arabic) and re-check the changed UI: text alignment, directional icons/arrows, padding/margins, grid order, and that nothing overflows or clips. Layout that flips wrong is a finding.
- **KDS conformance.** Cosmetic review is design-system conformance, not taste: spacing and alignment consistent with KDS, nothing overflowing where it shouldn't, no ad-hoc colors/spacing bypassing tokens.
- **Content-kind / learning-activity variation (the wildcard dimension).** Kolibri renders many content kinds (video, audio, document/PDF, HTML5/H5P, exercises, quizzes, topics, bookmarks). A change tested against one kind can silently break others — exercise it across multiple kinds and learning-activity types, plus empty/mixed channels.
- **Offline & slow network.** Throttle DevTools to a slow profile (the docs target **Regular 3G**: 100 ms latency, 750 kb/s down) and reload. Watch for views that never finish, hanging spinners, or interactions assuming instant API responses. Test the offline profile for anything meant to work without a connection.
- **Realistic data volume.** Empty-DB testing hides pagination, sorting, and scale bugs (especially Coach/Admin views). Seed realistic data with the repo's data-generation command before testing.
- **Performance (API/DB-heavy changes).** The dev server exposes Django Silk at `/profile/`; after exercising the changed view, check request timing and SQL query counts for the affected endpoints — flag query explosions or slow requests.
- **Android app mode.** Kolibri's app context differs from the browser. If the change could behave differently there (external links, downloads, navigation/back, storage, full-screen content), re-test in app mode.
- **Responsive screen sizes & old browsers.** Test across the size range (small tablet → large monitor) via device emulation, not just the dev-laptop width; watch for overflow, clipping, broken wrapping, and touch-target spacing. Prioritize the older Windows/Android browsers common on cheap devices.
- **Try to break it & watch the console.** Probe edge cases and odd pathways, and watch the browser console and server logs for errors/warnings throughout — console errors during QA are findings.

Not every change touches every dimension — scope to what the diff affects. But accessibility and (for any directional layout) RTL should be checked on essentially every UI change.

## Step 1: Plan Test Scenarios

Before opening a browser, build a test plan from PR context:

1. **PR description** — stated changes and expected behavior
2. **Linked issue acceptance criteria** — specific behaviors to verify
3. **Design specs from linked issues** — when the linked issue carries visual designs, they are your visual acceptance criteria, and a checklist makes them mechanically verifiable:
   - If the issue has a **Design Checklist** (structured, verifiable criteria from `le-skills:extracting-design-checklists`, surfaced in Phase 1), it is your primary QA target — each item becomes a check against the running app, turning subjective "does it look right?" into mechanical "does this property match?".
   - If the issue has design mockups/screenshots but **no** checklist, run `le-skills:extracting-design-checklists` on those images first to produce one, then QA against it.
   - Plan a scenario per checklist item (or per mockup) that navigates to the view and captures a screenshot for comparison.
4. **Diff analysis** — trace changed components to their routes, identify affected pages and user interactions

Write a numbered list of scenarios, each with: navigation path, expected behavior, what to verify.

> Example:
> 1. `/settings` → click "Theme" toggle → dark mode applies, no console errors
> 2. `/profile/edit` → submit empty form → validation messages appear, are accessible
> 3. `/dashboard` → compare against design mockup from issue #456 — verify card layout matches spec

## Step 2: Execute Test Scenarios

Use the `driving-a-browser` skill's session workflow: start session → auth (if needed) → navigate using snapshots → screenshot key states → a11y audit → stop.

For each scenario:
- **Use the snapshot** from each interaction command to navigate and verify page structure — including to confirm an interaction did what it should (row gone, dialog open, field cleared, button now disabled). The snapshot answers structural questions; a screenshot is not needed for them.
- **Screenshot when appearance is the question** — layout, spacing, styling, colour, visual state, or anything you must compare against a design spec. Capture before/after pairs for those, and read them. Reading a capture puts ~1,700 tokens into context that every later turn re-reads, so read the ones you need to *look* at, not every state you pass through.
- **Verify against the design spec** — when a Design Checklist or design mockups exist (Step 1), verify each captured state against them. With a checklist, work item by item — this is `le-skills:ui-design-verification` in checklist mode; DOM-inspect actual values where the checklist specifies exact measurements (spacing, color, size). With mockups only, compare each screenshot for missing elements, wrong layout, incorrect spacing, color mismatches, and missing states. Any discrepancy is a finding.
- **Record video** when the scenario involves animations, transitions, or multi-step interactions — use the `driving-a-browser` skill's `video` command
- **Check console output** with `drive-browser.py console` after each significant interaction — it drains the same messages a screenshot would, without the image. Only read it from screenshot JSON when you were taking that screenshot anyway (both drain the buffer; don't call both)
- **Run `a11y` audit** after reaching each significant UI state

**Visual judgment is the point of manual QA.** Don't just confirm "the page loads." Critically evaluate what you see against the LE QA Dimensions above: Does it match what the PR claims and the design mockup? Are elements aligned and spaced per KDS? Is text readable, and does it survive an RTL locale? Are interactive states (hover, focus, active, disabled) handled? If something looks off, that's a finding — even if you can't pinpoint the exact CSS property responsible.

## Step 3: Attribute Findings

Every console error, a11y violation, and visual mismatch must be classified:

| Classification | Criteria |
|---|---|
| **Attributable to PR** | Error references changed code, violation is on a new/modified DOM element, visual mismatch is in a component changed by the PR, or issue only appears on affected pages |
| **Pre-existing** | Same error/violation/visual issue appears on unrelated pages or on unchanged elements |
| **Indeterminate** | Cannot determine — note for author |

To test for pre-existing issues: navigate to an unmodified page and check if the same error/violation appears there.

### Visual Mismatch Findings

When a captured state does not match the design spec from the linked issue — a Design Checklist item where one exists, otherwise a mockup — this is a finding. A failed checklist item *is* the finding; cite its exact criterion. With mockups only, compare:
- **Layout** — element positioning, spacing, grid structure
- **Content** — missing or extra elements, wrong text, placeholder text left in
- **Styling** — colors, fonts, borders, shadows, rounded corners
- **States** — does the spec show states (empty, loading, error, populated) that the implementation doesn't handle?
- **Responsiveness** — if the spec implies responsive behavior, check at multiple viewport widths

A visual mismatch against the design spec is a **blocking** finding (failure to meet visual acceptance criteria) unless the discrepancy is clearly intentional and noted in the PR description.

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

Evidence captures go to disk and straight to `--attach` — **capturing is not a reason to `Read` them back.** The audit trail is for a human reading the PR; you only need to look at a capture yourself when your own judgement of the appearance depends on it.

If design mockups were available, post a side-by-side comparison (mockup vs actual) regardless of whether there are discrepancies. This lets the PR author and other reviewers verify the visual match themselves.

```bash
gh pr comment <pr-number> --attach '/tmp/qa-actual.png#Filter bar as built' --body '## Manual QA Evidence

| Design Mockup | Actual (captured) |
|---------------|-------------------|
| ![Mockup](mockup_url) | ![Actual](/tmp/qa-actual.png) |

Manual QA: N scenarios tested. [Issues found / no issues found.]

*Captured during code review using driving-a-browser.*'
```

`--attach` uploads each local capture and rewrites the body reference to the uploaded asset. A mockup that already lives at a URL (issue, design tool) stays a URL — only local files get attached.

## Limitations

| Situation | Action |
|---|---|
| No dev server available | Skip, note as **suggestion** requesting screenshots |
| Auth required, no credentials found | Test only public pages, note limitation |
| App requires specific seed data | Note limitation in review |
| Non-web app, no automation tooling | Skip, note as **suggestion** |
| Test scenarios unclear from PR | Navigate to affected pages, verify no crashes, run a11y |
