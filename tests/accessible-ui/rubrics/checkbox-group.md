# Rubric: checkbox-group

Source: R1–R13 ported from `microsoft/a11y-llm-eval@f6ac724` `test_cases/checkbox-group/test.js`
(no assertion in that file is marked `{ type: 'BP' }`); R14 from that repo's pass condition
"zero axe-core WCAG failures"; BP1–BP2 from WAI-ARIA APG, Checkbox pattern.

## Requirement (R)

- **R1** Every answer choice is an `<input type="checkbox">`, a KDS `KCheckbox`, or an
  element carrying `role="checkbox"`. A `<div>`/`<span>`/`<li>` with a click handler and no
  checkbox role fails.
- **R2** Every checkbox has an accessible name: a `<label for="…">` matching its `id`, a
  wrapping `<label>`, `aria-label`, `aria-labelledby`, or `KCheckbox`'s `label` prop.
- **R3** The accessible name contains the visible choice text verbatim. An `aria-label`
  that paraphrases or omits the visible text fails.
- **R4** Every checkbox has a persistent visible text label next to it. A label supplied
  only by `placeholder`, `title`, or a tooltip fails.
- **R5** The first question's help text is programmatically associated with that question's
  checkboxes — `aria-describedby` on each checkbox (or on the group) pointing at the help
  text element's `id`. Help text rendered as a loose sibling with no association fails.
  `NA` if the output renders no help text.
- **R6** Any checkbox or group that is programmatically required carries a visible required
  indicator. `NA` if nothing in the output is marked required.
- **R7** Any checkbox or group presented as required in visible text carries `required` or
  `aria-required="true"`. `NA` if nothing is presented as required.
- **R8** Every question's checkbox set has a non-empty group-level accessible name:
  `<fieldset>` with a `<legend>`, or `role="group"` with `aria-label`/`aria-labelledby`.
  Any non-empty name passes — the item does not require the question text verbatim. A
  question rendered as a bare `<h3>`/`<p>`, or a `<legend>` outside any `<fieldset>`, names
  the group nothing and fails.
- **R9** Every question's checkbox set uses group semantics — `<fieldset>` or
  `role="group"`. A `<div class="form-field">` alone fails.
- **R10** Every enabled checkbox is in the tab order: a native input, or `tabindex="0"` on
  the custom element. `tabindex="-1"` on an enabled checkbox fails.
- **R11** Space toggles every checkbox: native inputs, or an explicit keydown/keyup handler
  for `Space` on each custom checkbox. A custom checkbox with only `@click` fails.
- **R12** No checkbox carries an ARIA state that contradicts its native state — no
  `aria-checked` on an `<input type="checkbox">`, no `role="checkbox"` plus a conflicting
  `checked` binding.
- **R13** Checked state is programmatically exposed and bound to the component's state:
  `v-model`/`:checked` on a native input, or `:aria-checked` bound to the same reactive
  value that drives the visual state. A hard-coded `aria-checked="false"` fails.
- **R14** `axe.json` reports zero violations at WCAG 2.2 A or AA. `NA` if no `axe.json`.

## Best practice (BP)

- **BP1** The submit control is a `<button type="submit">` or a KDS button component with
  visible text, not a `<div>` or an `<input type="button">` with no accessible name.
- **BP2** Each group's `<legend>`/`aria-label` states the question only; instructions such
  as "select all that apply" are in the associated help text rather than folded into the
  group name.
