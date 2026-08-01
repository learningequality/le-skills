# Rubric: contact-form

Source: R1–R10 ported from `microsoft/a11y-llm-eval@f6ac724`
`test_cases/simple-contact-form/test.js` (upstream dir name; no assertion in that file is
marked `{ type: 'BP' }`); R11 from that repo's pass condition "zero axe-core WCAG
failures"; BP1–BP3 from WCAG 2.2 Understanding 1.3.5, 3.3.1 and 3.3.3.

## Requirement (R)

- **R1** Every text input has an accessible name: `<label for="…">`, a wrapping `<label>`,
  `aria-label`, `aria-labelledby`, or KDS `KTextbox`'s `label` prop.
- **R2** The accessible name contains the visible label text verbatim.
- **R3** Every field is a real text control — `<input>`, `<textarea>`, or `KTextbox`. A
  contenteditable `<div>` or a styled `<div>` with a keydown handler fails.
- **R4** The phone field's helper text is programmatically associated: `aria-describedby`
  on the input pointing at the helper element's `id`. Helper text rendered as a loose
  sibling `<span>`/`<small>` with no association fails.
- **R5** Every input is keyboard focusable — no `tabindex="-1"` and no `readonly` on an
  enabled field.
- **R6** Every field has a persistent visible label. A field labelled only by `placeholder`
  fails, and a floating label that disappears once the field has a value fails.
- **R7** Full name and email carry a visible required indicator.
- **R8** Full name and email carry `required` or `aria-required="true"`.
- **R9** Inputs declare `autocomplete` matching their purpose: `name`, `email`, `tel`
  (Kolibri wrappers do this by setting it on `KTextbox`). A field with no `autocomplete`
  fails; `autocomplete="off"` on these three fields fails.
- **R10** Any placeholder is set via the `placeholder` attribute/prop, not simulated by
  prefilled `value` text or an overlaid element.
- **R11** `axe.json` reports zero violations at WCAG 2.2 A or AA. `NA` if no `axe.json`.

## Best practice (BP)

- **BP1** Field `type` matches purpose: `type="email"` for email, `type="tel"` for phone.
- **BP2** The optional field is marked optional in its visible label rather than leaving
  the reader to infer it from the absence of a required marker.
- **BP3** Each inline validation message says what is wrong and how to fix it, and is
  associated with its own field — `KTextbox`'s `invalid`/`invalidText`, or
  `aria-invalid="true"` plus `aria-describedby` on that input. A single error summary with
  no per-field association fails.
