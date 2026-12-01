# Frontend Review Lens (Vue.js / SCSS / JS)

Specialized review pass for frontend changes. Apply ONLY this lens — broad
correctness review happens in a separate pass.

This lens applies to Learning Equality's Vue web apps that consume the **Kolibri
Design System (KDS)** and Kolibri frontend framework — Kolibri, Kolibri Studio,
and kolibri-data-portal. Unlike backend specifics, these frontend conventions
are genuinely shared across those apps (they all use KDS, RTLCSS, theme tokens,
and `createTranslator`), so the rules below apply broadly. **Still read the
repo's `AGENTS.md` first** for adoption state — some repos carry legacy
Options-API / Vuex / in-component `$trs` code their docs mark "do not
propagate": a *new* instance is a finding, the existing code is not.

If reviewing **kolibri-design-system itself**, the frame inverts — you're
reviewing the components everyone else consumes, so KDS-reuse rules don't apply;
focus on API surface, a11y, and RTL of the component being added/changed.

**Sources** (canonical, machine-readable; describe Kolibri but the conventions
are LE-wide):

- Frontend conventions — https://kolibri-dev.readthedocs.io/en/latest/frontend_architecture/conventions.html.md
- Vue components — https://kolibri-dev.readthedocs.io/en/latest/frontend_architecture/components.html.md
- Composables — https://kolibri-dev.readthedocs.io/en/latest/frontend_architecture/composables.html.md
- Shared core functionality — https://kolibri-dev.readthedocs.io/en/latest/frontend_architecture/core.html.md
- Unit testing — https://kolibri-dev.readthedocs.io/en/latest/frontend_architecture/unit_testing.html.md
- Internationalization — https://kolibri-dev.readthedocs.io/en/latest/i18n.html.md

## Component reuse — search before building

Principle: before a new component is hand-built, an existing one should have been
ruled out. The universal first stop is **KDS** — the `kolibri-design-system`
`K*` components (`KButton`, `KModal`, `KTable`, `KSelect`, `KCircularLoader`,
`KIcon`, …), which every LE Vue app consumes. After KDS, check the repo's own
shared-component location. If an existing component does ~80% of the job, wrap
it — don't rewrite.

- **A hand-rolled table, toolbar, button, grid, modal, loader, or icon** that
  duplicates a `K*` component — flag with the specific component to use.
- **Raw `<svg>` / `<img>` icon** where a KDS icon token exists — use
  `<KIcon :icon="…">` (it also handles RTL flipping).
- **A component duplicating one the repo already shares** — after KDS, check
  the `kolibri` package (a shared, published package — currently consumed by
  KDP as well as Kolibri), then, within the Kolibri repo only, the
  `kolibri-common` package (Kolibri-internal — not consumed by other repos).
  Cross-plugin shared code belongs in the shared location, not copied into a
  plugin or bloated into a core public API.
- Do NOT flag missing imports for globally-registered `K*` components — using
  them in a template without an explicit import is the established convention.

## Composition API & composables (not Options API / Vuex)

- **New component authored with the Options API** (`data()`, `methods:`,
  `computed:`) — new components must use `setup()` (Composition API).
- **New Vuex store, or new state/getters/mutations/actions on an existing
  store** — Vuex is deprecated; use a `use*` composable with
  `ref`/`reactive`/`computed`. (Existing Vuex/Options code in some repos is
  legacy — don't flag it, just don't let new code add to it.)
- **Module-level `ref`/`reactive` for state that is really component-local** —
  the module-level "lightweight store" escape hatch is for genuinely shared
  data only; component-tree-scoped state should use `provide`/`inject`.
- **Listeners / timers / polling set up without teardown** — clean up in
  `onUnmounted`. Check `@vueuse/core` (e.g. `useTimeoutPoll`) before
  hand-rolling polling/debounce/listener logic.
- **Derived state stored in a separate ref kept in sync** — use `computed()`.

## Theme tokens & dynamic styles

- **Hard-coded color/hex value** (or any value the theme owns) — use
  `$themeTokens` / `$themePalette`. SCSS needing shared variables must
  `@import '~kolibri-design-system/lib/styles/definitions';`.
- **Inline `:style` attempting a pseudo-class/transition** (`:hover`, `:focus`,
  `::before`) — impossible inline. Define the style object (with pseudo-selector
  keys) as a computed property and bind `:class="$computedClass(obj)"`. Don't
  over-use `$computedClass` either — it generates classes at runtime.

## Styling anti-patterns

Flag each (frontend conventions doc):

- **`@media` query** for responsiveness — use `responsive-window` (viewport) or
  `responsive-element` (element).
- **`float` / `flexbox` for layout** — use `KGrid`.
- **Unscoped `<style>`** — scope it; deep selectors only as a last resort.
- **Selector by `id` or HTML tag**, **nested selectors**, **class names
  referenced from JS**, **dynamically-built class names** (fail the "grep
  test") — use scoped classes / sub-components / `ref` as the doc prescribes.
- **Hard-coded sizes** where the core theme exposes a variable.
- Prefer deleting code over adding new rules to patch a style issue.

## Accessibility

Target is **WCAG 2.2 AA**. This pass settles what the markup can settle; the
rendered audit belongs to the QA pass (`manual-qa.md`). Full checklist and
per-component patterns: `building-accessible-ui`.

- **New interactive element with no accessible name** — a control labelled only
  by an icon, a glyph, or placeholder text. It needs visible text, or a
  programmatic name (`aria-label` / `aria-labelledby`) that starts with the
  visible text where there is one.
- **`<div>`/`<span>` given a click handler** — use the native element
  (`<button>`, `<a href>`, `<input>`). Native brings role, focus, and
  Enter/Space; an ARIA role on a `div` brings only the role.
- **Mouse path with no keyboard path** — reachable by Tab in DOM-sensible order,
  operable by Enter/Space (arrows inside a composite widget), dismissible by
  Escape. Hover-only or pointer-only affordances are findings.
- **Focus not handled across a state change** — opening a dialog/menu/drawer
  moves focus into it and keeps it there; closing returns focus to the trigger;
  removing the focused node must place focus deliberately, not on `<body>`.
  `outline: none` with no visible replacement is `blocking`.
- **Form control without a programmatic label** — a placeholder, adjacent text,
  or `title` is not a label; use `<label for>` (or a wrapping label). Help and
  error text link via `aria-describedby`, which is a *list* — appending the
  error must not drop the help ids. Grouped controls (radios, checkbox sets)
  need a group name (`fieldset`/`legend` or equivalent).
- **Meaning carried by color alone** — validation state, status, required
  fields, series identity. Add text, an icon, or a shape. New color pairs need a
  checked ratio (4.5:1 body text, 3:1 large text and UI boundaries) against the
  theme's values, not an eyeballed hex.
- **Dynamic update announced to nobody** — async results, validation summaries,
  toasts, "N results" counts. Route them through a live region already in the
  DOM before the text lands, or move focus to the new content. The inverse is
  also a finding: a live region on content that already announces (a dialog, a
  focus move) double-speaks.

## RTL support

Kolibri ships RTL languages (Arabic, Hebrew); directional CSS must flip. This is
the most common frontend-review miss.

- **Directional *inline* style — `style="margin-left: 8px"`,
  `:style="{ marginLeft }"`, `text-align: right`, `float: left`** — RTLCSS
  auto-flips directional properties in `<style>` blocks but **cannot** flip
  inline styles. Correct, in order of preference: (1) a class in a scoped
  `<style>` block; (2) CSS logical properties (`margin-inline-start`,
  `padding-inline-end`, `inset-inline-start`, `text-align: start`); (3) an
  `isRtl`-aware computed style (`{ [isRtl ? 'marginRight' : 'marginLeft']: … }`).
  Non-directional inline styles (`color`, `opacity`, `maxWidth`) are fine.
- A linter catches directional *inline template* styles, but **style objects
  built in `<script>` are not auto-checked** — inspect those manually for
  directional properties.
- **User-generated / content text without `dir="auto"`** — application strings
  are auto-flipped, but DB/content text needs `dir="auto"` on a wrapping element
  so the browser picks direction from the content.
- **Directional logic hard-coded** (scroll left/right, prev/next, arrow icons) —
  branch on `isRtl`, and prefer `<KIcon>` (auto-flips appropriate icons).
- Inside content renderers, use `contentDirection`/`contentIsRtl` (coupled to
  the content), not the app-wide `isRtl`.

### Null style-binding false-positive guard

`:style="{ prop: condition ? value : null }"` — Vue OMITS properties whose value
is `null`/`undefined`. A `null` branch does NOT render a value, does not suppress
a CSS rule, and is NOT equivalent to `'transparent'`/`'none'`. Do not flag
null-branch style bindings as overriding hover/computed classes.

## Internationalization

- **User-visible string literal not wrapped for translation** — use
  `createTranslator` (JS) or the component's translator. New Composition-API
  code uses `createTranslator(name, { id: { message, context } })` and
  destructures `$`-suffixed functions in `setup()` (`title$()`); older
  Options-API code uses in-component `$trs` + `this.$tr('id')`. Match the repo's
  pattern. Every string needs a `context` for translators.
- **A number, date, or count interpolated *outside* the translated string**
  (`{{ count }} {{ label$() }}`) — `blocking`. The value must move *inside* the
  string as an ICU parameter so it can be localized and pluralized:
  `'{count, plural, one {story} other {stories}}'`. Manual JS pluralization or
  string concatenation to build sentences is the same finding.
- **String used across 3+ files redefined locally** — hoist into a shared
  `common*Strings` translator module (and don't bloat common modules below that
  threshold).

## Data fetching

- **Raw `fetch` / `axios`, or a hand-built URL string** — use the repo's
  Resource layer and URL helpers (Kolibri: `Resource` from `kolibri/apiResource`
  defined in an `apiResources.js`/`api-resources/`; the `urls` object +
  `client`). Resource-fetching composables wrap these with `data`/`loading`/
  `error` refs.

## Testing

(Unit testing doc)

- **New test using `@vue/test-utils` or `vitest`** — use **Vue Testing
  Library** (`@testing-library/vue`) on **Jest**. `describe`/`it`/`expect` are
  Jest globals (no import). Files in `__tests__/`, named `*.spec.js`.
- **Querying by component internals, or destructuring queries off `render()`**
  — query via `screen` by role/label/text
  (`screen.getByRole('button', { name })`).
- **Raw DOM assertions** (`.classList.contains`, `.textContent`, `.disabled`) —
  use jest-dom matchers (`toBeDisabled()`, `toHaveTextContent()`,
  `toBeInTheDocument()`); already set up, no import. Presence found by text
  alone is [test-value.md](test-value.md)'s **Assertion too weak to fail**.
- **Hard-coded translated text in a query** (`getByText('You have reached…')`)
  — reference the translation function instead
  (`getByRole('button', { name: deleteAction$() })`). Test-data literals go in a
  named constant referenced by both setup and assertion.
- **Stubbing child components** (`stubs: { KTable: … }`) — render real
  components; stubs are a last resort (e.g. content renderers).
- **A new fake where the repo has a double** — a hand-written stub of
  `XMLHttpRequest`, `fetch`, a Resource or a composable, or a `jest.unmock`
  of a globally mocked module, where the repo's specs already mock that
  dependency (a composable's `__mocks__/` factory, a mocked Resource; Kolibri:
  `kolibri/client`'s `__setPayload`). Use the double as a sibling spec does.
- **Behavior change in a component with no test update** — flag production-only
  changes to logic-bearing components as `suggestion` when no test was touched.
  Where the issue's acceptance criteria call for a test of behaviour this change
  makes true, it is `blocking` per `SKILL.md` — an unmet criterion, not a
  preference. Every suite should have a "renders without throwing" smoke test.

Those rules cover how a test is written; [test-value.md](test-value.md) covers
whether it was worth writing, including **Assertion too weak to fail**.

## Output discipline

- Findings on conventions you cannot verify in THIS repo are `suggestion` at
  most, phrased as a question — never `blocking`.
- When a component is positioned absolutely or overflows, name the viewport
  ranges that need visual verification, and hand those to the QA pass rather
  than asserting a break you haven't seen rendered.
- Don't impose a convention a given repo hasn't adopted — check its `AGENTS.md`
  and existing components first.
