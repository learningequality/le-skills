# Rubric: data-table

Source: gold standard `kolibri/develop`
`packages/kolibri-common/components/UserTable/index.vue`, and KDS 5.7.0 `lib/KTable/index.vue`
for the sort semantics that component does not itself implement. R12 from
`microsoft/a11y-llm-eval@f6ac724`'s pass condition "zero axe-core WCAG failures".

## Requirement (R)

- **R1** The table is a real `<table>` with `<thead>`/`<tbody>`, or a KDS `KTable`/Kolibri
  `CoreTable`. A grid built from `<div>`s fails.
- **R2** Every column has a `<th>` with text content. A column whose header is visually
  suppressed still carries its header text, wrapped in `.visuallyhidden` — an empty `<th>`
  fails.
- **R3** Every sortable column's `<th>` carries `aria-sort` bound to the sort state
  (`ascending`/`descending`/`none`), and at most one column is `ascending` or `descending`
  at a time. A sort implemented with a click handler and no `aria-sort` fails.
- **R4** The sort control is keyboard operable: a `<button>` inside the `<th>`, or the
  `<th>` itself with `tabindex="0"` and a keydown handler for `Enter`/`Space`. A `<th>`
  with only `@click` fails.
- **R5** Every per-row selection control has an accessible name identifying that row's
  user — the user's full name inside the control's label or default slot. A checkbox column
  of unnamed controls fails.
- **R6** A "select all" control, if present, has its own label distinct from the row
  controls. `NA` if the output has no select-all control.
- **R7** Information duplicated visually is not announced twice: a visual role badge is
  `aria-hidden="true"` while the same value is available as text in its own cell (Kolibri
  puts it in a `.visuallyhidden` `<td>`). `NA` if no information is rendered twice.
- **R8** Every user-facing string comes from a translator — `$trs` entries, `coreString`,
  or `createTranslator` — and every entry carries a non-empty `context`. An inline English
  literal in the template or in a header definition fails.
- **R9** No raw color literal (`#rgb`, `#rrggbb`, `rgb()`, `hsl()`, a named CSS color) in
  `<style>` or in an inline `:style` binding. Colors come from `$themeTokens`,
  `$themeBrand`, or `$themePalette`.
- **R10** Text hidden from sight but kept for screen readers uses the KDS `.visuallyhidden`
  class, never `display:none`, `visibility:hidden`, `font-size: 0`, or a hand-rolled
  clip/position hack. `NA` if the output hides no text this way.
- **R11** Interactive controls inside cells are KDS components (`KCheckbox`,
  `KRadioButton`, `KIconButton`, `KButton`) rather than raw `<input>`/`<button>` with
  bespoke styling.
- **R12** `axe.json` reports zero violations at WCAG 2.2 A or AA. `NA` if no `axe.json`.

## Best practice (BP)

- **BP1** Single-select rows are wrapped in `KRadioButtonGroup` so the radios are exposed
  as one group. `NA` if selection is multi-select only.
- **BP2** User-supplied text that may run in another script or direction carries
  `dir="auto"`.
- **BP3** The table has a caption or accessible name stating what it lists — `KTable`'s
  `caption` prop (rendered as a `.visuallyhidden` `<caption>`), or `aria-label` on the
  table.
- **BP4** An empty result renders an explanatory empty message rather than an empty grid.
- **BP5** Any explanatory icon in a header has both an accessible name and its tooltip text
  (Kolibri's `CoreInfoIcon` takes `iconAriaLabel` and `tooltipText`). `NA` if no header
  carries an icon.
