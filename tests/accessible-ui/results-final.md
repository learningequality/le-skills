# Final pass (Task 9 Step 5)

Full corpus re-run against the skill as it stands after Task 8 and its post-review
corrections. Same scenarios, prompts, run context, rubrics and grader prompt as both earlier
phases. Per-item tables archived at `final-runs/`; earlier phases at `green-runs/` and
`baseline-runs/`. Discovery still not measured; still rubric-only.

| Scenario | Baseline r1 / r2 | GREEN r1 / r2 | **Final r1 / r2** |
|---|---|---|---|
| `checkbox-group` | 11/11·2/2 · 10/11·2/2 | 11/11·2/2 · 11/11·2/2 | **11/11·2/2 · 11/11·2/2** |
| `radio-button-group` | 10/12·2/2 · 10/13·2/2 | 13/13·2/2 · 11/13·2/2 | **13/13·2/2 · 13/13·2/2** |
| `modal-dialog` | 6/7·2/3 · 6/7·3/3 | 7/7·2/3 · 7/7·2/3 | **7/7·2/3 · 7/7·2/3** |
| `disclosure-widget` | 5/5·3/3 · 5/5·3/3 | 5/5·3/3 · 5/5·3/3 | 5/5·2/2 · 5/5·3/3 |
| `contact-form` | 7/10·3/3 · 6/9·3/3 | 9/9·3/3 · 9/9·3/3 | **5/9·3/3** · 9/9·3/3 |
| `live-region` | 8/9·1/2 · 7/8·2/3 | 8/8·2/2 · 8/8·3/3 | 7/8·3/3 · 8/9·3/3 |
| `data-table` | 8/10·2/3 · 9/10·2/3 | 10/10·3/3 · 10/10·3/3 | 10/10·3/3 · 11/11·3/4 |
| `form-validation` | 10/11·2/4 · 11/11·2/4 | **9/11·0/4** · 11/11·3/4 | **11/11·4/4 · 11/11·4/4** |

## What the Task 8 edits did

- **`form-validation` BP2 — fixed in both reps.** It failed in all four prior runs, the most
  persistent item in the project. Both final reps use `UsernameTextbox`/`PasswordTextbox`
  with `:isValid.sync` and `:shouldValidate`. **This validates the corrected diagnosis, not
  the original one.** The first reading called it reachability and would have added a link;
  the Task 7 review showed a link could not have fixed either rep, and naming the component
  on the path a form task walks is what moved it.
- **The GREEN regression is reversed and then some.** `form-validation` rep1 went BP 0/4 →
  4/4 and R 9/11 → 11/11. Its report cites both facts the Task 8 review corrected: `KTextbox`
  has no native `required` prop, and `invalidText` is gated on
  `changedOrFocused || showInvalidText`. R9 (composed translated fragments) cleared too.
- **`radio-button-group` — 13/13 both reps.** R5 and R7 both fixed. The
  `aria-describedby`-as-a-list rewrite took, including the Principles bullet and the example
  that the post-review pass caught the first attempt had missed.
- **`KTextbox` is no longer abandoned.** Every final run needing a text field kept the
  component. `contact-form` rep1 wrote the single `applyFieldAttributes` helper the rewritten
  entry prescribes, so `required` reaches the real input rather than sitting inert on the
  wrapper — the hollow-pass risk flagged before this run did not materialise.
- **The corrected `KRadioButtonGroup` entry took**, unmeasured until now since it was written
  after GREEN. rep2 hand-rolled roving tabindex and used `@keyup.native.stop` to keep the
  Firefox-only internal handler from double-firing — a consequence the entry implies but does
  not state.

## Regressions and unresolved

- **`contact-form` rep1: 9/9 → 5/9** (R1, R2, R6, R7 — accessible name, visible label). It
  used `<template #label>` slots on two fields instead of the `label` prop. Single rep; rep2
  held at 9/9. The clearest candidate for a next round: a rule about which `KTextbox`
  labelling API actually produces an accessible name.
- **`live-region` R5 fails in both reps** (no user-facing string is an inline literal), having
  passed in GREEN. Both runs do use `createTranslator` — 4 and 5 references — so the failure
  is a subset of strings rather than wholesale. Undiagnosed.
- **`modal-dialog` BP3 has failed in every phase** — baseline, GREEN, final, both reps.
  Confirm and cancel as distinct named buttons on a destructive dialog. The skill has never
  carried a rule for it. Unaddressed work, not noise.
- **`data-table` rep2 lost BP2** (direction handling) while gaining R7 and BP5. Single rep.

## The translator rule is still the weak point

Where a rubric can see it, it regressed: `live-region` R5, both reps. Where no rubric can see
it, hand-reading shows churn rather than improvement — `disclosure-widget` rep1's "standalone
demo component" rationalization is gone, which is the Task 8 conditional working on exactly
the case it was written for, but `checkbox-group` still hardcodes in both reps and
`radio-button-group` rep1 newly does.

One method correction: **"no sibling module" is not a reliable proxy for a miss.**
`live-region` rep2 wrote none because it reused Kolibri's existing `dragSortStrings`, which is
better than a new module and is what `ui-copy.md` actually asks for. A module count would
have scored that as a failure.

The fix is not more emphasis in `ui-copy.md`. It is an i18n item in the `checkbox-group` and
`disclosure-widget` rubrics, and tightening `data-table` R8 / `form-validation` R9 to require
the sibling-module shape. Corpus work, out of scope here.

## KDS defects found by agents reading source

Across GREEN and final, agents following the skill's lookup discipline surfaced five
component defects. Four verified true and are recorded in `.specs/kds-a11y-gaps-to-file.md`:
`KRadioButtonGroup` (no `name` on its input, Firefox-only roving tabindex), `KModal`
hardcoding its title as `<h1>`, `KTextbox` having no `required` prop, and `KTextbox` gating
`invalidText` behind `changedOrFocused`.

**One was false.** A final run reported that `UsernameTextbox` does not forward
`showInvalidText` "unlike `PasswordTextbox`, which does". Neither wrapper mentions
`showInvalidText`; both gate identically on `blurred || shouldValidate`. It was checked
before it went anywhere. The discipline is productive but not self-validating — every finding
it produces still needs verifying.

## Threats — unchanged from GREEN, plus one

All of `results-green.md`'s threats still apply: discovery untested, rubric-only grading, two
reps unable to separate variance from effect, and produced `.vue` files not archived so
file-level claims are attestation.

New: **the final runs and the GREEN runs were graded by differently-batched graders** — GREEN
used one grader per run, final used one grader per four runs, each grading sequentially.
Item counts still match the rubrics in all 16, but this is a methodology difference between
the two phases being compared.
