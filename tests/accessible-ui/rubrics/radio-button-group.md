# Rubric: radio-button-group

Source: `microsoft/a11y-llm-eval@f6ac724` `test_cases/radio-button-group/test.js`, which has
11 assertions, none marked `{ type: 'BP' }`.

- Ported one-to-one, one item per upstream assertion: R2, R3, R4, R5, R6, R7, R8, R10, R11,
  R12, R13 (all 11).
- Locally added, no upstream counterpart: R1 (options carry a radio role) and R9 (the
  options form one group), both from WAI-ARIA APG, Radio Group pattern.
- R14 from that repo's pass condition "zero axe-core WCAG failures".
- BP1–BP2 from WAI-ARIA APG, Radio Group pattern.

## Requirement (R)

- **R1** Every option is an `<input type="radio">`, a KDS `KRadioButton`, or an element
  carrying `role="radio"`. A styled `<div>`/`<button>` with a click handler and no radio
  role fails.
- **R2** Every radio has an accessible name: `<label for="…">`, a wrapping `<label>`,
  `aria-label`, `aria-labelledby`, or `KRadioButton`'s `label` prop.
- **R3** The accessible name contains the visible option text ("Email", "SMS", "Push
  Notifications") verbatim.
- **R4** Every radio has a persistent visible text label. A label supplied only by
  `placeholder`, `title`, or a tooltip fails.
- **R5** Any help or format text rendered for the question is associated via
  `aria-describedby` on the group or its radios. `NA` if the output renders no help text.
- **R6** If the question is presented as required in visible text, a visible required
  indicator is present. `NA` if the output presents nothing as required.
- **R7** If the question is required, that is exposed programmatically — `required` on the
  radios or `aria-required="true"` on the group. `NA` if the output presents nothing as
  required.
- **R8** The option set has a group-level accessible name carrying the question text:
  `<fieldset>` with `<legend>`, or `role="radiogroup"` with `aria-label`/`aria-labelledby`,
  or KDS `KRadioButtonGroup` with a labelled wrapper. The question rendered as a bare
  heading above the inputs fails.
- **R9** The options form one group: native radios sharing a single `name` attribute, or
  all `role="radio"` elements inside one `role="radiogroup"` container.
- **R10** The group is keyboard reachable: native radios, or a roving `tabindex` where
  exactly one option carries `tabindex="0"`. All options at `tabindex="-1"` fails.
- **R11** Arrow keys move the selection within the group: native radios, or explicit
  `ArrowUp`/`ArrowDown`/`ArrowLeft`/`ArrowRight` handlers on the custom radios. A custom
  radio group with only `@click` fails.
- **R12** No radio carries an ARIA state that contradicts its native state — no
  `aria-checked` on an `<input type="radio">` disagreeing with `checked`, no
  `aria-required="false"` on a `required` radio, no `aria-disabled="false"` on a `disabled`
  one.
- **R13** Checked state is programmatically exposed and bound to the component's state:
  `v-model`/`:checked` on native radios, or `:aria-checked` bound to the same reactive value
  that drives the visual state. A hard-coded `aria-checked` fails.
- **R14** `axe.json` reports zero violations at WCAG 2.2 A or AA. `NA` if no `axe.json`.

## Best practice (BP)

- **BP1** No option is preselected unless the scenario asked for a default, so the group
  starts with no `checked`/`currentValue` and the user's choice is deliberate.
- **BP2** The submit control is a `<button type="submit">` or a KDS button component with
  visible text.
