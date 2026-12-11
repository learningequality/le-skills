# Vendored skills

One upstream: **a11y-llm-eval** (`building-accessible-ui`), with its provenance,
licence and divergences below.

## Formerly: superpowers

Nothing is vendored from the superpowers plugin (Jesse Vincent, MIT) any more;
the last sync was 7.0.0. Do not sync from it again.

- `brainstorming`, `writing-plans`, `test-driven-development` and
  `writing-skills` began as ports and were rewritten as original le-skills work
  in 2026-12. Their replays are under `tests/<skill>/`.
- `executing-plans`, `systematic-debugging` and `subagent-driven-development`
  were ported and then dropped. `tests/executing-plans/` has the replays behind
  the first; the second had 3 invocations in five weeks across two machines.
- `writing-plans/plan-verifier-prompt.md` was never upstream's.

## Upstream: a11y-llm-eval

- Project: a11y-llm-eval
- Commit vendored from: `f6ac724b119d6f65e28177a16e0b5dde1f0654f8` (2026-05-07)
- Author: Microsoft Corporation
- License: MIT
- Vendored path: `config/skills/building-accessible-ui`

Vendored skill: `building-accessible-ui`.

`SPDX-License-Identifier: MIT` — Copyright (c) Microsoft Corporation.
Full text: <https://github.com/microsoft/a11y-llm-eval/blob/main/LICENSE>

### Divergences from upstream

Re-sync procedure: copy the upstream tree fresh, then re-apply everything listed
here. Compare with `diff -rbB` — plain `diff -r` reports the whitespace
normalization below as spurious output.

- **Whitespace normalized by pre-commit.** `SKILL.md` only: trailing space
  stripped from line 87, blank line removed at EOF. Cosmetic; the repo lints the
  vendored tree rather than exempting it.

- **Frontmatter description rewritten** to le-skills house style — third person,
  "Use when…", triggering conditions only. Upstream's "MUST BE USED for any UI
  work" directive and its summary of what the skill encodes are dropped; a
  description that summarizes the skill makes agents act on the description
  instead of reading the body.

- **Three KDS sub-bullets added to `SKILL.md`**, and only three — each one is
  paid on every call (`AUTHORING.md` §"Token minimization"). Implementation
  priority 1 → `K*` component, resolved via `references/kds.md`; Contrast →
  `$themeTokens`, never a raw hex; Reflow → `useKResponsiveWindow`, not CSS
  media queries.

- **Testing checklist item repointed at the browser gate.** Both upstream
  sub-bullets are gone: the `@axe-core/*` unit-test binding mandate (Kolibri and
  KDS have no axe/jest-axe integration) and the native-platform audit line
  (Android `AccessibilityChecks`, iOS `XCUIAccessibilityAudit`, .NET
  `AccessibilityInsights`) — leaving it would have `SKILL.md` prescribe a
  platform audit while `testing.md` prescribes the browser one. The item's own
  text also changed: upstream's project-opt-out clause and its "open
  `references/testing.md` before writing any test code" trigger are dropped (the
  gate is mandatory and applies to the artifact, not to test authoring), and
  "Reading the markup is not the audit." is added.

- **`references/testing.md` rewritten** as a gate over
  `drive-browser.py a11y --session <id> --level AA` from
  `driving-a-browser`. Upstream's opt-out signals, strategy
  precedence, and runtime probe ladder (Playwright/Node/JSDOM install and
  `axe.run()` scripting) do not carry over — this repo has one browser tool and
  the gate is mandatory. Adds a keyboard-only pass and an explicit list of what
  does not satisfy the gate, static code reading first among them.

- **`references/kds.md` added** — not present upstream, which is design-system
  agnostic. Carries the KDS mechanism for each checklist item (theme accessors,
  `$coreOutline`, `.visuallyhidden` from `lib/styles/common.scss`, the responsive
  and live-region composables, per-repo package resolution) and qualifies
  `SKILL.md`'s "not CSS media queries" so `prefers-reduced-motion` /
  `forced-colors` are not read as forbidden. Content is scoped to KDS: Kolibri-repo
  conventions that are not KDS symbols (`createTranslator`, `kolibri-common`
  wrapper props) are deliberately excluded and belong in `references/vue-idioms.md`.

- **`references/kds-components.md` added** — intent → `K*` lookup table, reached
  from `kds.md` rather than `SKILL.md` (the one-item-per-reference budget in
  `AUTHORING.md` is spent). Records what each component already provides *and*
  what it does not, verified against KDS 5.7.0; entries absent there are marked
  `5.8.0+`. Exempt from the ~80-line reference budget as a lookup table, noted in
  its own intro. Re-verify the roster and the version markers on any KDS bump.

- **`references/ui-copy.md` added**, with the one `SKILL.md` checklist item that
  reaches it ("Copy quality", next to Labels and help text). Upstream's
  constitution names the cognitive persona but no checklist item enforces it.
  Carries house writing style from
  [KDS writing](https://design-system.learningequality.org/writing) and the
  Kolibri i18n contract (`createTranslator` in a sibling strings module,
  `$`-suffixed accessors, mandatory `context`, ICU interpolation) — which is
  Kolibri's `kolibri/utils/i18n`, not KDS, so it could not live in `kds.md`.

- **`references/vue-idioms.md` added** — Kolibri SFC conventions (Vue 2.7 +
  `setup()`, KDS import paths, RTLCSS-safe styling, the `kolibri-common`
  form-instruction convention, a pointer to the wrapper rule in
  `components/forms.md`). Reached from `kds.md`, not `SKILL.md`: it carries repo
  convention rather than accessibility rules, and the reference budget in
  `AUTHORING.md` is one checklist item per reference.

- **DELETED: `references/specs-documentation.md`, `.template.md`, `.example.md`**
  (289 lines). Do not restore on the next vendor sync. The spec-writing workflow
  is owned by `writing-github-issues`; the template and example also model an
  `@axe-core/playwright` suite, which contradicts `references/testing.md`'s
  browser-audit gate after the testing rewrite above. `SKILL.md`'s
  "Specs/Documentation" checklist item — the only reference to the trio — is
  removed with them; the load-bearing part (record gaps, no "fully accessible"
  claims) is already in constitution §1 and `testing.md` §Reporting.

- **`components/forms.md` — Kolibri wrapper section added** before Web
  implementation: which `kolibri-common/components/userAccounts` wrapper a
  username / password / full-name field gets, and the four props the parent
  binds (`:value.sync`, `:isValid.sync`, `:shouldValidate`, `ref` → `focus()`).
  Measured cause of a both-rep corpus failure: stated only in `vue-idioms.md`,
  the rule read as being about components the runs were not using.

- **`components/radio-button-group.md` — `aria-describedby` restated as a list.**
  The `<fieldset>` takes the id of every text element rendered about the
  question, in reading order; validation appends the error id rather than
  replacing the help ids. A GREEN run wired only the error id.

## Original work (not vendored)

- `using-worktrees` — original le-skills skill wrapping the
  [worktrunk](https://github.com/max-sixty/worktrunk) CLI (Maximilian Roos, MIT OR Apache-2.0).

## Outside `skills/`: pair-review

- `scripts/local-review-static/style.css` — derived from
  [pair-review](https://github.com/in-the-loop-labs/pair-review) `public/css`,
  current at upstream `cd216da8` (2026-04-08).
- Copyright 2026 Tim Perkins; Apache-2.0, full text in
  `scripts/local-review-static/LICENSE-pair-review`. Upstream has no NOTICE file.
