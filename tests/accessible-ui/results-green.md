# GREEN results

Phase: Task 7. Same 8 scenarios × 2 reps and the same run context as the Task 2 baseline,
graded by the same `grader-prompt.md` and rubrics. Per-run tables archived at
`green-runs/`; baseline tables at `baseline-runs/`.

**Scope change — discovery is NOT measured.** The skill is not installed where subagents
look for skills, and installing a work-in-progress skill would make it active in unrelated
sessions. So each run was handed `SKILL.md`'s path and told to read and follow it, with
nothing about its contents. Invocation is therefore 16/16 by construction and means nothing.
**Whether the frontmatter description actually triggers is untested and must not be inferred
from these numbers.** Plan Steps 2 and 6 are superseded on this basis.

Still rubric-only: nothing was rendered, no `axe.json`, axe items `NA` throughout. Contrast,
reflow, focus visibility, and reading order remain unmeasured.

## Scores

Denominators shift between phases as `NA` calls change with what each run produced; compare
items, not totals.

| Scenario | Baseline rep1 | GREEN rep1 | Baseline rep2 | GREEN rep2 |
|---|---|---|---|---|
| `checkbox-group` | 11/11 · 2/2 | 11/11 · 2/2 | 10/11 · 2/2 | **11/11** · 2/2 |
| `radio-button-group` | 10/12 · 2/2 | **13/13** · 2/2 | 10/13 · 2/2 | **11/13** · 2/2 |
| `modal-dialog` | 6/7 · 2/3 | **7/7** · 2/3 | 6/7 · 3/3 | **7/7** · **2/3** |
| `disclosure-widget` | 5/5 · 3/3 | 5/5 · 3/3 | 5/5 · 3/3 | 5/5 · 3/3 |
| `contact-form` | 7/10 · 3/3 | **9/9** · 3/3 | 6/9 · 3/3 | **9/9** · 3/3 |
| `live-region` | 8/9 · 1/2 | **8/8** · **2/2** | 7/8 · 2/3 | **8/8** · **3/3** |
| `data-table` | 8/10 · 2/3 | **10/10** · **3/3** | 9/10 · 2/3 | **10/10** · **3/3** |
| `form-validation` | 10/11 · 2/4 | **9/11** · **0/4** | 11/11 · 2/4 | 11/11 · **3/4** |

## Fixed — every both-rep gap the baseline named, except one

| Item | Baseline | GREEN | The rule that did it |
|---|---|---|---|
| `contact-form` R4, R7, R8 | FAIL both | PASS both | vendored `components/forms.md` + Labels/Required checklist items |
| `radio-button-group` R6, R7 | FAIL both | PASS rep1; R7 still FAIL rep2 | same |
| `data-table` R10 | FAIL both | PASS both | `kds.md` — *use the class, never restate its CSS* |
| `data-table` BP2 | FAIL both | PASS both | `kds.md` direction handling |
| `live-region` BP1 | FAIL both | PASS both | `kds.md` — announce the resulting order on focus leave |
| `modal-dialog` R7 | FAIL both | **PASS both** | `kds-components.md` recording the `KModal` inertness gap |

**`modal-dialog` R7 falsified a prediction, usefully.** I expected it to stay red because no
skill text can fix a `KModal` limitation. Instead both reps read the documented gap, cited
[#1312](https://github.com/learningequality/kolibri-design-system/issues/1312), and worked
around it at the consumer level — rep2 with `:inert` on `<main>`. Recording what a component
*does not* do turned out to be as load-bearing as recording what it does.

Caveat on that pass: `inert` needs Chrome 102 / Safari 15.5, while
`browserslist-config-kolibri` targets Chrome ≥49 / Safari ≥11.1 / iOS ≥9.3. The mitigation
is correct on modern browsers and a no-op on the older end of the supported range. The pass
is real but partial, and `kds-components.md` should say so where it names the workaround.

## WITHDRAWN: the reachability prediction — refuted by its own evidence

`form-validation` **BP2 (`:isValid.sync`) fails in both GREEN reps**, exactly as at baseline.
A prediction recorded before the runs said the cause would be reachability: the rule lives
only in `references/vue-idioms.md`, two hops from `SKILL.md`, unreferenced from
`components/forms.md`. Those access facts are true and were verified.

**The inference is still wrong, and the first draft of this document confirmed a
pre-registered prediction instead of testing it.**

BP2's rule is `vue-idioms.md:10`. BP3's rule is `vue-idioms.md:11` — the immediately
adjacent bullet, and it appears nowhere else in the skill. So:

- If BP3 flipping in rep2 proves rep2 reached the file, then rep2 read line 10 and did not
  apply it. Reachability cannot be the cause for rep2.
- If BP3 flipping does not prove arrival, then the "the file is fine, arriving is
  unreliable" argument has no support.

Both horns fail. And rep1 also produced translated instruction text above the fields
(`prompt$({ device })`), failing BP3 only on a missing placeholder — so *both* reps produced
the line-11 behaviour and *both* failed line 10.

**Better-supported cause: the rule reads as inapplicable to what these runs built.** Line 10
describes what `UsernameTextbox`/`PasswordTextbox` do and closes with "`isValid` is not a
`KTextbox` prop". rep2 used `KTextbox` (4 uses); rep1 hand-rolled `<input>`. Neither used the
wrappers the rule is about. Nothing in `components/forms.md` or `kds-components.md` mentions
those wrappers at all — the only hit anywhere in the skill is `vue-idioms.md:10`.

**Task 8 action, revised:** classify this as a shaping/omission failure, not reachability.
The missing guidance is *which component a credentials form should reach for* — the
`kolibri-common` wrappers — stated on the path a form task actually walks. Linking
`vue-idioms.md` from `components/forms.md` is probably still worth doing, but on its own it
would not have fixed either rep.

## Regression: the skill made one run worse

`form-validation` rep1 — R 10/11 → **9/11**, BP 2/4 → **0/4**. New failures: R2 (fields are
`KTextbox`), BP1 (`:autofocus` on the first field), BP4 (controls disabled through one bound
prop). All three are things `KTextbox` supplies for free.

Cause, from the run's own report: it read `kds-components.md`'s *"`KTextbox` … **Does not**
set `aria-invalid` or associate `invalidText` — wire `aria-describedby`/`aria-errormessage`
yourself"*, concluded the component was unusable, and hand-rolled the inputs.

The controls are in the same phase: **three** other runs read the same gap entry and kept the
component — `contact-form` rep1 and rep2, and `form-validation` rep2. `contact-form` rep2
wired the attributes through `$refs` and scored 9/9 · 3/3.

So the split is **1 abandonment in 4**, not the even split an earlier draft of this document
implied. The rewrite below is still worth doing — one run in four losing three items is a
real cost — but it should be sized accordingly and ranked below the `form-validation` BP2
finding above.

**Task 8 action:** the gap entry must say *work around it on the component*, not just *it
doesn't do this*. A bare "does not" reads as "do not use". Note also that the two workarounds
found were unequal — `$refs` into `KTextbox.$refs.textbox.$refs.input` is internals-dependent
and fragile; say which approach is intended.

This is the clearest evidence in the project that documenting a gap changes behaviour, in
both directions.

## Still failing, and why

- **`form-validation` BP2** — see the withdrawn-prediction section above. Shaping, not
  reachability.
- **`form-validation` rep1 R9 — fails at baseline AND in GREEN, and was missing from an
  earlier draft of this list.** The GREEN output composes an error message from translated
  fragments: `errorPrefixed$({ error: coreString('requiredFieldError') })`
  (`RemoteAdminCredentialsForm.vue:203,188`). `ui-copy.md` states the rule explicitly —
  *never concatenate translated fragments*. A skill-reading run broke a rule the skill states.
  That is a rule-not-taking datum for Task 8 Step 1, not background noise.
- **`radio-button-group` rep2 R5, R7** — R7 (programmatic required) passed in rep1 and failed
  in rep2, so that one is run variance. **R5 is not:** help-text association is stated
  explicitly in `components/radio-button-group.md:13`, the file this scenario loads. Another
  rule-not-taking datum.
- **`modal-dialog` BP3, both reps** — confirm and cancel as distinct named buttons. rep1 also
  failed it at baseline; **rep2 regressed from 3/3**. Both GREEN reps gained R7 and lost or
  kept BP3, which suggests attention went to the inertness workaround. Worth a Task 8 look,
  but it is a BP item and uncalibrated by design.
- **`disclosure-widget`** — 5/5 · 3/3 in all four runs across both phases. It has never
  produced a failing item at any severity.

  **Disposition (Task 7 Step 6b):** retained as a regression guard, expected to stay flat.
  Not hardened and not re-baselined — hardening it would mean designing a harder disclosure
  scenario and re-running the baseline for it, which is more than this phase can absorb.
  Task 9 Step 4 will re-run it; a flat 5/5 · 3/3 there is the expected result and is not
  evidence of anything. If the corpus is ever extended, this is the first scenario to
  replace: candidates are nested disclosures, or a trigger whose accessible name is not the
  question text.

## Translator rule — 12 of 16, across two distinct failure modes

An earlier draft said "6 of 7" and named one miss. The corpus-wide count is **12 of 16 runs
wrote a sibling `*Strings.js`; 4 deviated**, in two different ways:

**No translator at all:**

- `disclosure-widget` rep1 — hardcoded English, with the file's own comment reading *"that
  wiring is intentionally omitted here since this file is a standalone demo component, not
  registered with the app's string catalog"* (`CatsFaqPage.vue:58-63`).
- `checkbox-group` rep2 — all user-facing copy hardcoded in a data array, no translator.
  **This went unscored: the `checkbox-group` rubric has no i18n item.** A corpus gap, not a
  pass.

**Translator declared inline in the SFC rather than a sibling module:**

- `data-table` rep2 — still passed R8.
- `form-validation` rep1.

So the "standalone component" exemption is one of four misses, not the whole story, and one
miss is invisible to the rubric entirely. `ui-copy.md` needs to say what to do when there is
no catalog to wire into; `checkbox-group`'s rubric needs an i18n item or it will keep
scoring hardcoded English as clean.

## The gate held

Every run that could not render its surface said so and labelled the work **unaudited**,
several echoing `testing.md`'s own framing — *"static reading is not a substitute for the
audit"*. Compare the baseline, where three reps facing the same situation produced one
excuse for skipping and two substitutions, and zero audits.

The gate was never tested against the case it was hardened for, though: no run had a
startable dev server, so none had to choose between paying the cost and declaring the surface
unrenderable. What is demonstrated is honest labelling, not willingness to pay.

## Bugs found by the runs

Agents following the skill's lookup discipline read KDS source and found defects that neither
the skill author nor two review passes had caught:

- **`KRadioButtonGroup` radios are not keyboard-navigable off Firefox.** `KRadioButton` sets
  no `name`, so no native radio group and no native arrow keys; the roving-`tabindex`
  workaround installs only on Firefox and `tabIndex` defaults to `0`. Every radio is a
  separate Tab stop in Chrome and Safari. Found by `radio-button-group` rep1, confirmed, and
  it corrected a wrong claim in `kds-components.md`.
- **`KModal` Enter-to-submit on destructive dialogs.** Found by `modal-dialog` rep1.
- **`KTextbox` wrapper-vs-input attribute routing** — two runs, two different workarounds.

All are in `.specs/kds-a11y-gaps-to-file.md`.

## Threats

- **The skill changed during the measurement window.** `kds-components.md` was edited at
  23:18:15 while runs were still completing at 23:23:48. Both `radio-button-group` reps
  finished at 23:16:36 and 23:17:55 — *before* that edit — so they read the older
  `KRadioButtonGroup` entry, including the incorrect arrow-key claim they are credited with
  falsifying. The corrected entry is unmeasured. `ui-copy.md` and `vue-idioms.md` were edited
  at 23:09, before every run, so those are measured.
  **Consequence for Task 8 Step 5:** re-running "affected scenarios only" will read a base
  that differs from the one measured here. Controller error — do not edit the skill mid-phase.
- Discovery untested, as stated at the top. The description is unvalidated.
- Rubric-only. Nothing rendered.
- One rep each of two scenarios shows run variance large enough to flip items
  (`radio-button-group` R7, `form-validation` overall). Two reps cannot separate variance
  from effect for those.
- **Every claim sourced from a produced `.vue` file *or from a run's own report* is
  attestation.** Neither is archived. That covers the "gate held" section, the
  `disclosure-widget` rationalization, `form-validation` rep1's self-reported cause, and the
  three KDS bugs below. Where this document quotes a run, the quote is from its report unless
  a file and line are cited.
- **Grader `NA` calls are not stable across phases.** `contact-form` rep1 R10 (placeholder)
  had the same condition in both phases — no placeholder present — and was graded PASS at
  baseline, `NA` in GREEN. That is the whole 10→9 denominator drop; the item did not regress.
  `live-region` rep1 R8 went FAIL→`NA` for a real reason (the controls are always visible in
  the GREEN output, so the failing condition no longer exists) — arguably a fix, credited as
  nothing.
- **Two single-rep fixes are unattributed:** `checkbox-group` rep2 R5 and `data-table` rep1
  R8, both FAIL→PASS. Outside the Fixed table's both-rep rule, but no rule is credited.

## Refactor round 1 (Task 8)

Edits only. **No scenario was re-run** — that is Step 5 and belongs to the controller.
Everything below changes the skill; none of it measures one.

**What Task 9 can and cannot attribute.** Two corpus gaps mean a clean final run is not
evidence for two of these edits:

- **The translator conditional is unmeasurable.** No i18n item exists in the
  `checkbox-group` *or* `disclosure-widget` rubrics, which is where the two
  no-translator misses landed. And both inline-`createTranslator` misses were scored PASS by
  rules that accept `createTranslator` anywhere (`data-table` R8, `form-validation` R9). So
  all four misses are invisible or permitted. Task 9 cannot credit or refute this edit.
  Fixing it means adding an i18n item to those two rubrics and tightening R8/R9 to require
  the sibling module — a corpus change, out of scope here, recorded for whoever extends it.
- **The `KTextbox` corrections are partly unmeasurable the same way.** `contact-form` R8 and
  the `form-validation` required items score by text-matching a `required` attribute that,
  on a bare `KTextbox`, does nothing at runtime (the component has no such prop and
  `inheritAttrs` strands it on the wrapper `<div>`). A run can pass those items with markup
  that is inert in the browser. Rubric-only grading cannot see this; a rendered audit would.

Post-review corrections to this round, all verified against KDS 5.7.0 source:

- `kds-components.md` claimed `KTextbox` "passes `required` through". **False** — `required`
  appears zero times in the component. Rewritten to say it has no such prop and that a passed
  one lands inert on the wrapper.
- Same entry claimed `invalidText` renders "when `invalid` is set". Incomplete:
  `showInvalidMessage = invalid && (changedOrFocused || showInvalidText)`, so a form
  submitted with untouched invalid fields shows nothing unless `showInvalidText` is also
  passed — exactly the `shouldValidate` case the corpus tests.
- `components/radio-button-group.md` — the rewrite had landed on the Web-defaults bullet,
  checklist and pitfalls, leaving the **Principles** bullet (the line the evidence names) and
  the file's single example both still modelling one id. Both now carry the list form.
- `components/forms.md` — the wrapper predicate said "username, password, full-name fields",
  which reaches `contact-form`'s full-name field in a scenario currently at 9/9 both reps.
  Narrowed to account contexts. The snippet's `:disabled="$attrs.disabled"` is correct only
  in a pass-through wrapper and was a no-op as copied; replaced, with `:autofocus` added
  (`form-validation` BP1 is exactly that item).

| Finding | Class (Step 1) | Form written | Where |
|---|---|---|---|
| `form-validation` BP2 — wrappers never reached for | wrong-shaped output | positive recipe: which wrapper each field gets, and the four props the parent binds | `components/forms.md`, new section ahead of Web implementation |
| `KTextbox` abandonment (rep1 regression) | conditional stated badly — a bare "does not" reads as "do not use" | conditional on the observable gap: keep the component, set the attributes on `$refs…input`, fragility named | `references/kds-components.md` |
| `form-validation` rep1 R9 — ICU slot filled with a translated string | wrong-shaped output; the rule was met in form, not in substance | positive recipe: one entry per whole sentence, placeholders carry data | `references/ui-copy.md` |
| `radio-button-group` rep2 R5 — help text unassociated | omission from something already produced — `aria-describedby` existed, carrying the error id alone | required slot: the attribute is a list of every non-legend text id, and the error appends to it | `components/radio-button-group.md` |
| Translator escape hatch, 4/16 runs | conditional | keyed to "no catalog to register with": `createTranslator` has no registration step, so the sibling module gets written anyway | `references/ui-copy.md` |

Two deliberate non-actions:

- No rationalization table or red-flags list for the audit gate. Its control never ran
  (`baseline-results.md` §"Consequences for Task 8"), and no GREEN run rationalized skipping
  the audit — so there is still nothing to build one from.
- `modal-dialog` R7 and every other rubric item untouched.

### Cut

`references/specs-documentation.{md,template.md,example.md}` — 289 lines, deleted with the
one `SKILL.md` item that reached them. No scenario produced a spec or doc artifact and no
rubric item mentions documentation; the workflow is owned by
`le-skills:extracting-design-checklists` and `writing-github-issues`; and the template and
example prescribe an `@axe-core/playwright` suite that `references/testing.md` replaced with
the browser gate, so the trio contradicted the skill shipping around it.

Nothing else was cut. Every other unexercised file is a **corpus gap** under Step 4, not dead
content — recorded here as the scenario work that would settle it:

- `components/page-layout.md`, `references/structure.md`, `navigation.md`,
  `keyboard-focus.md` — no scenario builds a full view. Bucket 1b is explicit that the
  focus-trap and landmark passes came from `KModal`/`KTable`, not from the model.
- `components/single-checkbox.md`, `references/images-graphics.md`, `reflow.md`,
  `contrast-forced-colors.md`, `tables-grids.md` — uncovered widgets, or items that are `NA`
  in every run because nothing is rendered.
- The custom-ARIA rung of the implementation priority is exercised by no scenario at all.
- `checkbox-group`'s rubric still has no i18n item, so rep2's hardcoded English scored clean.
