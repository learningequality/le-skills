# KDS component index — intent → `K*`

Lookup table, not prose: read one row and stop. Verified against the KDS **5.7.0** package installed in Kolibri; entries marked **5.8.0+** are absent there and present in Studio. Rules for using any of these → `kds.md`. Every component listed is registered globally by `KThemePlugin`, so no import is needed.

Each entry names the accessibility behavior the component already provides — and, where it matters, what it does not, so the gap is filled rather than assumed.

## Actions and links

- `KButton` — any action; renders a real `<button>` (an `<a>` only for `appearance="basic-link"`), so activation, focus, and disabled state are native. Name comes from `text` or the default slot.
- `KIconButton` — icon-only action; wraps `KButton` and takes `ariaLabel` (falling back to `tooltip`) for the name. The prop is optional and unenforced, so an unlabelled icon button ships silently — always pass it.
- `KButtonGroup` — visual/spacing grouping of related buttons; no ARIA grouping, so it is not a substitute for `<fieldset>` or a named region.
- `KRouterLink` — in-app navigation; renders `<router-link>` → a real `<a href>`, keyboard-activatable and open-in-new-tab-able.
- `KExternalLink` — off-app navigation; renders `<a>`. The new-tab icon appears only with `openInNewTab`, and it is `role="presentation"` — "opens in a new tab" is never announced, so say it in the link text when it matters.

## Forms and inputs

- `KTextbox` — single or multi-line text entry; renders a native `<input>`/`<textarea>` wrapped in `<label>`, and handles focus, `autofocus`, and disabled state. Three gaps, all verified in 5.7.0:
  - **It has no `required` prop at all** — the string does not appear in the component. `inheritAttrs` is on and the root is a `<div>`, so a `required` you pass lands inert on that wrapper, not on the field.
  - **It does not set `aria-invalid` or associate `invalidText`**, and a passed `aria-describedby` lands on the same wrapper.
  - **`invalidText` renders only once the field has been touched** — `showInvalidMessage = invalid && (changedOrFocused || showInvalidText)`. Submitting a form with untouched invalid fields shows nothing unless you also pass `showInvalidText`.

  **Keep the component and set the attributes on its input** in `mounted()`/`updated()`, via `this.$refs.<yourRef>.$refs.textbox.$refs.input` (`.$refs.textarea` when `textArea`). That path walks two levels of KDS internals and breaks on any KDS refactor — put it in one helper and re-check it on every KDS bump. Hand-rolling `<input>`s instead gives up the label wiring, `autofocus`, and disabled handling the component already does. Account and credentials fields: use the `kolibri-common` wrappers instead (`components/forms.md`).
- `KCheckbox` — a checkbox; native `<input type="checkbox">` with `<label for>`, `aria-checked` including the indeterminate state, and `labelDir` for bidi labels.
- `KRadioButton` — one radio; native `<input type="radio">` with `<label for>`, plus `description` and `labelDir`.
- `KRadioButtonGroup` — wraps radios in `role="radiogroup"`. **Supplies no group name** — pass `aria-labelledby` (or `aria-label`) pointing at the visible group label. Two defects to work around, both verified in 5.7.0: `KRadioButton` sets no `name` on its `<input type="radio">`, so the radios are not a native radio group and get no native arrow-key navigation; and the roving-`tabindex` workaround installs **only on Firefox** (`mounted()` returns early elsewhere), where `tabIndex` defaults to `0`. Net effect off Firefox: every radio is a separate Tab stop and arrows do nothing. Expect to handle arrow keys yourself until this is fixed upstream.
- `KSelect` — single/multi choice from a list; keyboard-operable (Enter/Space open, Up/Down highlight, Escape close, type-ahead) with a floating label and `$coreOutline`. Options are a plain `<ul>` — **no `role="listbox"`/`option`, no `aria-expanded`**; for full listbox semantics use `KListbox`.
- `KSwitch` — a binary on/off setting; native `<input type="checkbox">` with `aria-labelledby`.
- `KDateRange` — start/end date entry; labelled inputs, `aria-label`led month-navigation buttons, and a polite live region on the input for validation feedback.
- `KListbox` / `KListboxOption` — **candidate**; multi-select listbox with `role="listbox"`, `role="option"`, `aria-selected`, `aria-activedescendant`, and `aria-multiselectable="true"` (hardcoded — single-select is not a supported mode). `KListboxGroup` is **5.8.0+**.

## Layout and structure

- `KGrid` / `KGridItem` — layout that reflows itself across 4/8/12 columns by window size, so the reflow branch needs no code; `KGridItem alignment="auto"` emits `dir="auto"` for user-generated text.
- `KFixedGrid` / `KFixedGridItem` — fixed-column layout; same `alignment="auto"` bidi behavior, and resolves alignment against the grid's computed direction rather than assuming LTR.
- `KPageContainer` — the standard page surface (background, padding, elevation). Presentational only — it emits no landmark, so `<main>` and the heading outline are still yours (`structure.md`).
- `KCard` — one item in a collection; renders `<li>`, requires `headingLevel` (2–6) so the outline stays correct, and exposes the title once as `.visuallyhidden` text referenced by `aria-labelledby` so the link is named without double announcement. Enter activates.
- `KCardGrid` — the `<ul>` that `KCard` must live inside, plus responsive layouts and skeleton loading state.
- `KListWithOverflow` — a horizontal list that measures which items fit and hands the rest to a `#more` slot, so overflow becomes a menu you render rather than clipped content.
- `KTransition` — named fade/slide transitions. **No `prefers-reduced-motion` handling anywhere in KDS** — add the media query yourself (`components/page-layout.md`).

## Overlays and focus

- `KModal` — confirm/cancel dialogs; `role="dialog"` + `aria-labelledby`, wraps itself in `KFocusTrap`, focuses the modal on open, and restores focus to the previously focused element on close. Emits `cancel` on Escape — it does **not** close itself, so a dialog without a `@cancel` listener is non-dismissible by design. It does **not** make background content inert ([kolibri-design-system#1312](https://github.com/learningequality/kolibri-design-system/issues/1312)).
- `KFocusTrap` — trap focus inside a custom overlay; sentinel elements wrap focus at both ends. Focus placement on open and restoration on close are still yours.
- `KOverlay` — teleports content to the app's overlay root, escaping `overflow` and stacking contexts. No focus or ARIA behavior of its own.
- `KDropdownMenu` — a menu of actions hung off a trigger; sets `aria-haspopup="menu"` and keeps `aria-expanded` in sync on the trigger element. Options render `role="menu-item"`, which is **not** a valid ARIA role (`menuitem` is) — do not use it for site navigation (`navigation.md`).
- `KTooltip` — supplementary hover text on a `ref`'d element. **Hover-triggered only, with no `aria-describedby` wiring** — never the sole carrier of information; use `KIconButton`'s `ariaLabel` for names.

## Feedback and status

- `KCircularLoader` / `KLinearLoader` — indeterminate or `progress`-valued loading; `role="progressbar"` with `aria-valuenow`/`min`/`max`. Announce completion separately (`status-messages.md`).
- `KEmptyPlaceholder` — renders an em dash for a missing value, so an empty cell is not silently blank.
- `KOptionalText` — text when present, `KEmptyPlaceholder` when not.
- `KSnackbar` + `useKSnackbar` — **5.8.0+**; transient bottom-of-screen messages with an optional action.

## Data display

- `KTable` — tabular data; `role="grid"` with `columnheader`/`gridcell`, `aria-colindex`, `<caption>` via the `caption` prop, `aria-sort` on sortable headers, and arrow-key grid navigation. Pass `caption` — the table is otherwise unnamed.
- `KTextTruncator` — clamp text to `maxLines`; the full string stays in the DOM, so it is not hidden from AT.

## Icons and media

- `KIcon` — an icon from the KDS token set; the precompiled SVGs ship `role="presentation" focusable="false"`, i.e. **decorative by default**. A meaningful icon needs its own text alternative — `KLabeledIcon`, `.visuallyhidden` text, or a labelled parent control.
- `KLabeledIcon` — icon plus adjacent text, RTL-aware spacing and `dir="auto"` on the label. The default pairing when the icon carries meaning.
- `KImg` — images; `altText` is required unless `isDecorative` is set (which emits `alt=""`), and the component errors when neither is given. Also handles aspect ratio and a placeholder slot.
- `KLogo` — product logos; `role="img"` with `aria-label` from `altText`.

## Navigation and tabs

- `KBreadcrumbs` — trail of ancestor links; renders `<nav>` + `<ol>` and collapses overflow into a dropdown at narrow widths. Pass `ariaLabel` when more than one `<nav>` is on the page.
- `KTabs` — tabs plus panel in one component; delegates to the two below.
- `KTabsList` — `role="tablist"` with `role="tab"`, `aria-selected`, `aria-controls`, roving `tabindex`, and Arrow/Home/End keys. Name it with `ariaLabel` or `ariaLabelledby`.
- `KTabsPanel` — `role="tabpanel"` with `aria-labelledby` back to its tab, and `tabindex="0"` when the panel holds no focusable content.
- `KToolbar` — the app-bar surface (title, nav icon, actions). Presentational `<div>`s — **no `role="toolbar"` and no `<header>`/`banner` landmark**; supply the landmark around it.

## Composables

- `useKLiveRegion` — `sendPoliteMessage` / `sendAssertiveMessage` into the single pair of regions `KThemePlugin` mounts at app start.
- `useKResponsiveWindow` — `windowBreakpoint`, `windowWidth`/`Height`, `windowIsSmall`/`Medium`/`Large`, `windowIsPortrait`/`Landscape`, `windowIsShort`, `windowGutter`.
- `useKResponsiveElement` — `elementWidth`, `elementHeight` for the component's own `$el`; use when the container, not the window, decides the layout.
- `useKShow` — hold a transient element (loader, message) visible for a minimum time so it is not flashed past a screen reader or a slow reader.
