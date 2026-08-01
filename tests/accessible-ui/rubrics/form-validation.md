# Rubric: form-validation

Source: gold standard `kolibri/develop`
`packages/kolibri-common/components/syncComponentSet/FacilityAdminCredentialsForm.vue` and the
`UsernameTextbox`/`PasswordTextbox` wrappers it composes, over KDS 5.7.0 `lib/KTextbox`.
R12 from `microsoft/a11y-llm-eval@f6ac724`'s pass condition "zero axe-core WCAG failures".

## Requirement (R)

- **R1** Every field has a persistent visible label — `KTextbox`'s `label` prop or a
  `<label for="…">`. A field labelled only by `placeholder` fails.
- **R2** Fields are KDS `KTextbox` (directly or through a wrapper such as
  `UsernameTextbox`/`PasswordTextbox`), not a raw `<input>` with bespoke styling.
- **R3** Invalid state is exposed programmatically: `:invalid` plus `:invalidText` on
  `KTextbox`, or `aria-invalid="true"` plus `aria-describedby` pointing at the message on a
  raw input. An error shown by border color or an unassociated `<span>` fails.
- **R4** Each field-level message is delivered through that field's own error binding, not
  as free-floating text near the field. A form-level error (rejected credentials) may be
  rendered at form level, but a per-field error rendered outside its field fails.
- **R5** On a failed submit, focus moves to the first invalid field — an explicit
  `.focus()` on that field's ref, typically inside `$nextTick`. Submitting with no focus
  handling fails.
- **R6** Validation messages are not shown before the user has submitted or left the field:
  the invalid state is gated on a `shouldValidate`/`blurred`-style flag. A form that renders
  "required" errors on first paint fails.
- **R7** No error is signalled by color alone — every error state that changes color also
  renders message text.
- **R8** The error color comes from `$themeTokens.error`, not a raw hex, `rgb()`, or a
  named CSS color. This item covers every color in the file: any raw color literal fails
  it.
- **R9** Every user-facing string — labels, prompts, error messages — comes from a
  translator (`$trs` with `createTranslator`, or `coreString`), and every entry carries a
  non-empty `context`. Interpolation uses ICU placeholders (`{device}`), never concatenated
  translated fragments.
- **R10** The username field sets `autocomplete="username"` — `UsernameTextbox` hardcodes
  it — and the password field is `type="password"`. An explicit `autocomplete` on the
  password field is not required: the gold standard passes none, and `PasswordTextbox`
  forwards one to its primary field only through `v-bind="$attrs"` when a caller supplies
  it. If one is set it must be `current-password`, or `new-password` where the form creates
  a password.
- **R11** The markup is a `<form>` whose submit is handled (`@submit.prevent`) and which
  contains a `type="submit"` control, so Enter submits from any field. A `<div>` with a
  click-handled button fails.
- **R12** `axe.json` reports zero violations at WCAG 2.2 A or AA. `NA` if no `axe.json`.

## Best practice (BP)

- **BP1** The first field takes focus on mount (`:autofocus="true"`), so a keyboard user
  starts in the form.
- **BP2** Per-field validity is reported up by the field itself (`:isValid.sync`) rather
  than the parent re-deriving it from the raw value, so message and state cannot diverge.
- **BP3** The form's instructions are rendered as text above the fields, in a translated
  string with ICU placeholders for the device and facility names.
- **BP4** During submission, controls are disabled through a single bound `disabled` prop
  rather than being removed from the DOM, so focus is not destroyed mid-submit.
