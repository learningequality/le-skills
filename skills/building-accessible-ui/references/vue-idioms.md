# Kolibri Vue conventions

Repo conventions for Vue code in Kolibri and `kolibri-common` — the shape of the file you are editing, not accessibility rules. Which component to reach for and how to use it: `kds-components.md`, `kds.md` (theme tokens, `$coreOutline`, `.visuallyhidden`, the responsive and live-region composables). Copy and strings: `ui-copy.md`.

## Quick checks

- [ ] **Vue 2.7. New components use `setup()`; do not add Options API blocks to them** (`AGENTS.md` in the Kolibri repo). Existing components mix the two — options plus a `setup()` that pulls composables and translator accessors (`packages/kolibri-common/components/sortable/DragContainer.vue:19-23`). Match the file you are in rather than converting it.
- [ ] **KDS imports resolve by path from `kolibri-design-system/lib/…`** — composables as `lib/composables/useKLiveRegion`, SCSS as `@import '~kolibri-design-system/lib/styles/definitions'` inside the style block. `K*` components are the exception: they are globally registered by `KThemePlugin`, so importing one is a code smell (`kds-components.md`).
- [ ] **Style goes in `<style lang="scss" scoped>`, not in `:style`.** RTLCSS flips directional properties (`padding-left` → `padding-right`) in style blocks and cannot flip an inline style, so an inline `left`/`margin-left` silently breaks RTL. Prefer logical properties (`inset-inline-start`); when a directional value must be computed, branch on `this.isRtl`, the boolean `KThemePlugin` puts on every component. (The `isRtl` *exported* from `kolibri/utils/i18n` is a different thing — a function taking a language id.)
- [ ] **Username, password, and full-name fields use the `kolibri-common` wrappers**, which own their validation and report it up with `:isValid.sync` — a wrapper convention, not KDS. Which wrapper and the four props the parent binds: `components/forms.md`.
- [ ] **Form instructions render as translated text above the fields** — a `<p>` before the first input saying what the form wants and why (`FacilityAdminCredentialsForm.vue:10-12`), not a placeholder, tooltip, or heading. It is read in order by a screen reader and stays visible while typing.
