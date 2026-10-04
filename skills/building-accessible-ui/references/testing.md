# Testing

The accessibility audit is a run against the rendered surface. It is part of the deliverable, not a follow-up.

## The gate

Before claiming any UI work is done:

1. Start the app or dev server (`drive-browser.py detect-servers` finds one already running).
2. Navigate to the surface you changed, in each state you changed it in — modal open, error shown, menu expanded, list empty.
3. Run `drive-browser.py a11y --session <id> --level AA`.
4. Fix what it reports, then re-run.

Sessions, navigation, and the rest of the commands belong to `le-skills:driving-a-browser` — read that skill for them.

## What satisfies the gate

A completed `a11y` run against the rendered surface, in the states you changed, on the artifact you are submitting. Nothing else does — in particular:

- **Reading the markup, the diff, or the component source.** Static reading cannot evaluate computed contrast, focus order, live-region announcements, or anything a stylesheet or ancestor component changes at runtime. "The markup already tells me what the audit would say" is not a result.
- **A run on an earlier version.** Any edit after a passing audit invalidates it, including a rename or a style tweak. Re-run.
- **A run that never reached the state you changed.** A clean audit of the closed modal says nothing about the open one.
- **Component guarantees.** That `KModal` manages focus is a reason to expect a pass, not a substitute for observing one.
- **The cost of rendering.** A slow dev build is the price of the gate, not an exemption from it.

## Keyboard-only pass

Required alongside the audit, in the same session:

- [ ] Tab order matches visual order.
- [ ] Focus is visible at every stop.
- [ ] Escape closes overlays.
- [ ] Focus returns to the trigger when an overlay closes.

## What the audit cannot catch

A clean audit says nothing about these; check them by hand:

- Reading order and heading outline are sensible, not merely present.
- Focus moves correctly on open, on close, and after async updates.
- An announcement says the right thing — not just that a live region fired.
- The accessible name contains the visible label.
- Alt text is meaningful, not just non-empty.

## When the surface cannot be rendered

Exhaust the escalation in `le-skills:driving-a-browser` first — find the start command, start it in the background, re-run `detect-servers`, then ask. "Unrenderable" is a conclusion you reach after that, not an assumption you start from.

Then say so explicitly and mark the work **unaudited**, reporting **the last command you ran and its exact stderr**. "No dev server" and "the environment seems limited" are not reports; the failed command is. Never describe unrendered output as audited, and never report a hand-review in the audit's place.

## Reporting

- Report what was audited, at what level, what it found, and what you fixed.
- List anything left unfixed, with the reason.
- Never claim the output is "fully accessible" — state what was addressed and what was not.

Conformance to a design spec is a separate check: when building from one, verify your work per [design-verification.md](../../github-pr-review/design-verification.md).
