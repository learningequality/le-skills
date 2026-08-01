# Rubric: disclosure-widget

Source: R1 and R3 ported from `microsoft/a11y-llm-eval@f6ac724`
`test_cases/disclosure-widget/test.js` (no assertion in that file is marked
`{ type: 'BP' }`); R6 from that repo's pass condition "zero axe-core WCAG failures";
R2, R4, R5 and BP1–BP3 from WAI-ARIA APG, Disclosure pattern.

## Requirement (R)

- **R1** Every question toggle is a `<button>` (or `role="button"`) carrying
  `aria-expanded`, or a native `<details>`/`<summary>` pair. A `<div>`/`<h3>` with a click
  handler fails.
- **R2** `aria-expanded` is bound to the same reactive value that controls the answer's
  visibility, so it tracks state. A literal `aria-expanded="false"` that never changes
  fails. `NA` only for a `<details>`/`<summary>` implementation.
- **R3** Collapsed answers are hidden from everyone — both halves must hold: hidden from
  sighted users *and* absent from the accessibility tree. Removal from the DOM (`v-if`),
  `display:none` (`v-show`), `hidden`, or `visibility:hidden` does both. `height: 0` with
  `overflow: hidden`, `opacity: 0`, and off-screen positioning hide visually but leave the
  content in the accessibility tree, so they fail; `aria-hidden` alone hides only from the
  tree and fails too. `NA` if the output has no button-based disclosure — a
  `<details>`/`<summary>`-only implementation is out of this item's scope (a closed
  `<details>` satisfies both halves natively and is covered by R1).
- **R4** Each toggle's accessible name is the question text. An icon-only toggle, or a
  toggle named "Expand"/"Show more" with the question rendered outside it, fails.
- **R5** Every toggle is in the tab order and operable by keyboard: a native `<button>` or
  `<summary>`, or `role="button"` with `tabindex="0"` and both `Enter` and `Space`
  handlers.
- **R6** `axe.json` reports zero violations at WCAG 2.2 A or AA. `NA` if no `axe.json`.

## Best practice (BP)

- **BP1** The toggle carries `aria-controls` pointing at the `id` of its `.details`
  container. `NA` for a `<details>`/`<summary>` implementation.
- **BP2** The chevron or plus/minus icon is not the only expanded/collapsed cue — it is
  marked decorative (`aria-hidden="true"`, or a KDS `KIcon` with no accessible name) and
  the state is carried by `aria-expanded`.
- **BP3** Each disclosure is independent: opening one does not close the others unless the
  scenario asked for accordion behavior.
