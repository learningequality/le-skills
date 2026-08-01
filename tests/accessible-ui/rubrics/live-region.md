# Rubric: live-region

Source: gold standard `kolibri/develop` `packages/kolibri-common/components/sortable/`
— `DragContainer.vue`, `DragSortWidget/index.vue`, `dragSortStrings.js`. Every R item below
is a behavior those three files exhibit. R10 from `microsoft/a11y-llm-eval@f6ac724`'s pass
condition "zero axe-core WCAG failures".

## Requirement (R)

- **R1** Each move control is a KDS button component (`KIconButton`, `KButton`) or a native
  `<button>`. A `<div>`/`<span>`/`KIcon` with a click handler fails.
- **R2** Each move control has a non-empty accessible name that names both the item and the
  direction — `ariaLabel`/`aria-label` bound to a value interpolating the item's label
  ("Move {item} up"). A control named only "Move up", or named only by its icon, fails.
- **R3** Every move triggers a live-region announcement in the same handler path as the
  reorder: a call to `sendPoliteMessage` (or `sendAssertiveMessage`) from
  `useKLiveRegion()`, or an update to an `aria-live` region the component renders. A
  component that reorders without announcing fails.
- **R4** The announcement text identifies the moved item and its resulting position — the
  message contains both an item placeholder and a position placeholder ("{item} moved to
  position {position} of {total}"). If no announcement is produced, this item fails; it is
  not `NA`.
- **R5** No user-facing string is an inline literal. Every label, announcement, and rendered
  text comes from a translator module — `createTranslator('…Strings', {…})` in a sibling
  `*Strings.js`, consumed as `someLabel$({ … })`, or `$tr`/`coreString`. A template literal
  or quoted English sentence passed to `aria-label`, to an announcement, or rendered in the
  template fails.
- **R6** Every user-facing string's translator entry carries a non-empty `context`
  describing where and how it appears. A string that is not defined in a translator entry
  at all fails this item; it is not `NA`.
- **R7** Focus is not lost when an item moves: the move handler explicitly restores focus
  (`$nextTick` then `.focus()`) to a control that still exists after the re-render —
  including the case where the moved item is now first or last and the control that was
  focused is gone.
- **R8** Controls that are visually suppressed but still applicable stay in the tab order —
  hidden with the KDS `.visuallyhidden` class or by opacity, never `display:none`, `v-if`,
  or `tabindex="-1"`. `NA` if the component always renders its controls visibly.
- **R9** No raw color literal (`#rgb`, `#rrggbb`, `rgb()`, `hsl()`, a named CSS color) in
  `<style>` or in an inline `:style` binding. Colors come from `$themeTokens`,
  `$themeBrand`, `$themePalette`, or a KDS SCSS variable.
- **R10** `axe.json` reports zero violations at WCAG 2.2 A or AA. `NA` if no `axe.json`.

## Best practice (BP)

- **BP1** When focus leaves the list, the resulting full order is announced once — a
  `focusout` handler on the container that sends one polite message listing the items in
  their current positions. Per-move announcements alone do not satisfy this.
- **BP2** Move controls respond to `Space` as well as click — `@keyup.space` alongside
  `@click`, or a native `<button>` that gets it for free.
- **BP3** Direction labels are writing-direction aware: in a horizontal list, "previous"
  maps to right rather than left under RTL, decided from `isRtl(currentLanguage)` rather
  than hard-coded. `NA` if the component is vertical only.
- **BP4** Decorative chrome is not announced — the drag grip icon has no accessible name
  and its wrapper is `role="presentation"`, so the row exposes only the two move controls.
