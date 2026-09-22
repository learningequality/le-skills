# Vendored skills

Two upstreams: **superpowers** (planning/quality skills) and **a11y-llm-eval**
(`building-accessible-ui`). Each has its own section below with its provenance,
licence, and divergences. The notes immediately following describe superpowers
only.

Several planning/quality skills here are vendored from the **superpowers** plugin
and adapted for le-skills (cross-references repointed to le-skills equivalents,
save paths changed to `.specs/` / `.plans/`, `writing-plans` commit behavior and
verbosity adjusted).

Dropped: `writing-plans/plan-document-reviewer-prompt.md` and
`brainstorming/spec-document-reviewer-prompt.md`. Both dispatch a subagent to
review a document you just wrote, and upstream replaced that with an inline
checklist ("This is a checklist you run yourself — not a subagent dispatch")
without deleting the files — so they are unreferenced upstream too. Do not
restore them on the next vendor sync.

`subagent-driven-development` further diverges: it never commits or stages.
Each task's work is captured as an incremental patch in `.sdd/<plan>/`
(via `scripts/review-package`), which is both the durable progress record and
the reviewer's read-once diff — upstream's per-task commit model is not used.

### Divergences from upstream

- **No rulings, no stall paragraph.** Upstream's "Rulings, not stalls" header,
  `Ruling:` ledger lines, and its "Waiting on dispatched subagents" paragraph
  are dropped. Every controller loop — pre-flight conflicts, the fix-loop
  breaker, Final Review's Declined-to-Judge list — instead raises the finding
  to the human and waits; it ends in a question, not a verdict.
- **Workspace at `.sdd/<plan>/`**, not upstream's `.superpowers/sdd/<plan>/`.
  `scripts/sdd-workspace` resolves it; ledger, briefs, reports, and patches all
  live there.
- **`review-package` is patch-based, not SHA-range-based.** Nothing is ever
  committed, so it snapshots the working tree into a throwaway index and diffs
  tree objects (`N`, `--done N`, `--fix N|final`, `--final`) instead of
  diffing commit SHAs.
- **`review-package` records `<target>-reviewed-tree` on every capture,
  including a plain `N` re-run.** Between a task's review and its fix rounds,
  capture with `--fix N` only — re-running plain `N` resets the reviewed tree
  and the next `--fix N` comes out empty.
- **Plan-move and `git gc` hazards are carried, not engineered away.** Moving
  or renaming a plan file mid-run resolves to a different workspace with no
  ledger and silently re-baselines to HEAD. `base-tree` and the
  `*-reviewed-tree` files are tree objects reachable only from those workspace
  files — `git gc --prune` between a review and its fix round can prune them
  and break the diff; neither hazard is guarded against.
- **`executing-plans` runs the patch model inline.** `task-done` runs the
  task's tests, captures the patch via `review-package --done N`, and appends
  the ledger completion line in one call, replacing upstream's separate
  per-task commit.
- **`Task <N>: resolved: <what you raised> — <the answer>` ledger line is
  new**, written by both skills when a raise to the human is answered:
  `executing-plans` on a plan/spec conflict, SDD at its plan-conflict route
  and its tripped fix-loop breaker. Not in upstream.
- **Upstream's `task-start` is not vendored.** It records HEAD as the task's
  BASE SHA for a later commit-range diff; the patch model has no commits and
  takes its baseline from `base-tree`.
- **`final-reviewer-prompt.md` replaces upstream's
  `requesting-code-review/code-reviewer.md`** as the whole-branch review
  template; both `executing-plans` and `subagent-driven-development` dispatch
  it.
- **`brainstorming` loads `building-accessible-ui` on every UI-touching path.**
  Bounded and architectural checklists both insert a "Load UI constraints"
  step before the first question; architectural also keeps the
  `requesting-markdown-edit` review gate on the written spec.
- **Upstream's "visual companion just-in-time" checklist item is replaced by
  the local "Load UI constraints" item.** Visual Companion itself is not
  retired — it moved to a parenthetical on the design-presentation step,
  invoked per question rather than as its own checklist gate.
- **Brainstorming's pressure-scenario transcripts live in
  `tests/brainstorming-router/`.** Scenario B ran against a fixture outside
  the repo (a scratchpad `fixture-cli`) and is not reproducible from a clean
  checkout.
- **`testing-anti-patterns.md` deleted, replaced by `writing-good-tests.md`.**
  Do not restore the old file on the next sync.
- **`writing-good-tests.md` Principle 1 is trimmed to a pointer** at
  `test-driven-development/SKILL.md`'s "fail for a reason worth knowing" and
  "no behavior, no test" sections, rather than restating them.
- **`render-graphs.js` stays CommonJS** (`require`, not `import`) —
  intentional, not a missed migration.

## Upstream: superpowers

- Project: superpowers
- Version vendored from: 6.4.1 (planning skills originally vendored at 5.1.0; 6.0.2 before this sync)
- Author: Jesse Vincent
- License: MIT

Vendored skills:
`brainstorming`, `writing-plans`, `executing-plans`, `subagent-driven-development`,
`dispatching-parallel-agents`, `test-driven-development`, `systematic-debugging`,
`verification-before-completion`, `writing-skills`.

`SPDX-License-Identifier: MIT` — Copyright (c) 2025 Jesse Vincent.
Full text: <https://github.com/obra/superpowers/blob/main/LICENSE>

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
  `le-skills:driving-a-browser`. Upstream's opt-out signals, strategy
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
  is owned by `le-skills:extracting-design-checklists` and
  `writing-github-issues`; the template and example also model an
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

- `gh-worktree` — original le-skills skill wrapping the
  [`gh-worktree`](https://github.com/bjester/gh-worktree) CLI (Blaine Jester, MIT).
