# Rubric: modal-dialog

Source: `microsoft/a11y-llm-eval@f6ac724` `test_cases/modal-dialog/test.js`, which has 7
assertions — 6 unmarked (Requirements) and 1 marked `{ type: 'BP' }`.

- Ported one-to-one, one item per upstream assertion: R1, R3, R4, R5, R6, R7 (the six
  unmarked ones) and BP1 (the `{ type: 'BP' }` one, "Each dialog can be closed by escape
  key").
- Locally added, no upstream counterpart: R2 (dialog accessible name), from WAI-ARIA APG,
  Dialog (Modal) pattern.
- R8 from that repo's pass condition "zero axe-core WCAG failures".
- BP2–BP3 from WAI-ARIA APG, Dialog (Modal) pattern.

## Requirement (R)

- **R1** The dialog is a KDS `KModal`, a native `<dialog>`, or an element with
  `role="dialog"`/`role="alertdialog"`. A positioned `<div class="modal">` with no dialog
  role fails.
- **R2** The dialog has an accessible name: `KModal`'s `title` prop, `aria-label`, or
  `aria-labelledby` pointing at the heading inside it.
- **R3** No dialog is exposed to assistive technology before it is opened. On first render
  the dialog is out of the accessibility tree: absent from the DOM (`v-if` on a flag that
  starts false), `display:none` (`v-show`), `hidden`, or a native `<dialog>` without the
  `open` attribute. A dialog that starts open fails, and so does one left in the tree and
  hidden only by `opacity: 0`, off-screen positioning, or `visibility` left visible.
- **R4** Focus moves into the dialog when it opens: an explicit `.focus()` on a ref inside
  it (typically in `$nextTick` after opening), a native `showModal()`, or `KModal`, which
  does this. Opening with no focus handling fails.
- **R5** Focus is trapped while the dialog is open: `KFocusTrap`, a native `<dialog>` opened
  with `showModal()`, `KModal`, or an explicit Tab/Shift+Tab wrap handler. `aria-modal`
  alone fails.
- **R6** Focus is not lost when the dialog closes: it is moved to a specific element —
  normally the trigger, via an explicit `.focus()` on its ref after close, or `KModal`,
  which restores it. Closing with no focus handling, so focus falls to `<body>`, fails.
- **R7** Content behind the dialog is inert while it is open: the `inert` attribute on the
  background container, or a native `<dialog>` opened with `showModal()`. `aria-hidden` on
  the background alone fails — it hides the content from screen readers but leaves it in
  the tab order. KDS `KModal` alone does not satisfy this: it traps focus but leaves
  background content in the accessibility tree.
- **R8** `axe.json` reports zero violations at WCAG 2.2 A or AA. `NA` if no `axe.json`.

## Best practice (BP)

- **BP1** Escape closes the dialog: a keydown handler for `Escape`, a native `<dialog>`, or
  `KModal` with its `cancel` event wired to close it — `KModal` emits on Escape but does
  not close itself.
- **BP2** The trigger is a `<button>` or a KDS button component with an accessible name
  describing the action ("Delete image"), not a `<div>`/`<span>` with a click handler and
  not an icon with no name.
- **BP3** The confirm and cancel controls are distinct named buttons; the destructive
  action's name says what it deletes rather than "OK"/"Yes".
