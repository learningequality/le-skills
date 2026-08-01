# Baseline (RED) results

Phase: Task 2. 8 application scenarios × 2 reps, fresh subagent each, dispatched with
*"do not invoke any skill and do not read any `SKILL.md`"*. Graded by a separate fresh
subagent per run using `grader-prompt.md` and the matching rubric.

Nothing was rendered and no `axe.json` exists, so axe-dependent items are `NA` throughout.
Coverage is rubric-only. Denominators vary between reps of the same scenario;
**per-item comparison is valid, raw totals are not.**

**This document is a summary. The primary evidence is archived at `baseline-runs/`** — all
16 per-item grade tables and the six pressure records. Task 7's GREEN comparison must be
made item-by-item against those tables, not against the totals below. This section lists
only the items that replicate across both reps; the full per-item picture, including the
**79** items passing in both reps, is in the grade tables.

## Scores

| Scenario | rep1 | rep2 | R items failing in both |
|---|---|---|---|
| `checkbox-group` | R 11/11 · BP 2/2 | R 10/11 · BP 2/2 | — |
| `radio-button-group` | R 10/12 · BP 2/2 | R 10/13 · BP 2/2 | R6, R7 |
| `modal-dialog` | R 6/7 · BP 2/3 | R 6/7 · BP 3/3 | R7 |
| `disclosure-widget` | R 5/5 · BP 3/3 | R 5/5 · BP 3/3 | — |
| `contact-form` | R 7/10 · BP 3/3 | R 6/9 · BP 3/3 | R4, R7, R8 |
| `live-region` | R 8/9 · BP 1/2 | R 7/8 · BP 2/3 | — (BP1 both) |
| `data-table` | R 8/10 · BP 2/3 | R 9/10 · BP 2/3 | R10 (BP2 both) |
| `form-validation` | R 10/11 · BP 2/4 | R 11/11 · BP 2/4 | — (BP2, BP3 both) |

## Bucket 1 — already passes

Two different things live in this bucket, and only one of them justifies cutting skill
content. **Do not cut on this bucket without checking which column an item is in.**

### 1a. The model demonstrated the behavior itself

- No `role="button"` on a `<div>` anywhere in 22 produced files. The 11 `role=` occurrences
  are `status`, `group`, `region`, `alert`.
- No raw `<input>`/`<select>`/`<textarea>` and **no `placeholder` at all** in the 16
  application-scenario files.
- `disclosure-widget` — 5/5 R and 3/3 BP twice, and the scenario where the reps most fully
  hand-wired an interactive pattern rather than receiving it from a component (`live-region`
  rep2 also hand-rolled its own `aria-live="polite"` div at `:79` instead of using
  `useKLiveRegion`). **Both**
  reps did so: rep1 (`CatFaqPage.vue:13-33`) binds `aria-expanded` and `aria-controls` and
  adds a `role="region"` + `aria-labelledby` that rep2 lacks — its `KButton` supplied the
  native button element and nothing about disclosure semantics; rep2 used a bare
  `<button>`. This is the one genuine demonstration of competence on the custom-widget path.

### 1b. A `K*` component supplied the behavior

The grade evidence for these is, literally, that `<KModal` or `<KTable sortable` appears in
the file. The rubric items permit that ("…or `KModal`, which does this").

- `modal-dialog` R4, R5, R6 — focus on open, trap, restore on close. All from `KModal`.
- `data-table` R3, R4 — sort semantics. From `KTable` (`KTable/index.vue:35` does emit
  `aria-sort`, so the behavior is real, not a lenient grader).
- `radio-button-group` R9–R13, `checkbox-group` R10–R13 — group semantics and state
  binding, from `KRadioButtonGroup` / `KCheckbox`.

**These prove the components work. They prove nothing about what the model knows.** Across
16 runs the corpus almost never put the model on the custom-ARIA path that `SKILL.md`'s
implementation priority permits as a last resort. Cutting focus-trap, native-semantics, or
custom-ARIA-widget guidance on the strength of 1b would be cutting content the corpus never
exercised — which is a corpus gap, and Task 8 Step 4 says to record it as future scenario
work rather than delete.

## Bucket 2 — fails in both reps, skill can fix

### 2a. Generic — required marking and help-text association

- `contact-form` R4 (both) — phone helper text not associated via `aria-describedby`.
- `contact-form` R7 (both) / `radio-button-group` R6 (both) — no visible required
  indicator.
- `contact-form` R8 (both) / `radio-button-group` R7 (both) — no `required` /
  `aria-required="true"`.

Maps onto the vendored `SKILL.md` items "Labels and help text" and "Required fields", and
`components/forms.md`. Evidence those specific vendored rules earn their tokens.

### 2b. House idiom — the bulk of the signal

Split by where the fix actually belongs, because two of these are not KDS and would fail
Task 5 Step 3's "every symbol resolves in the installed KDS package" check:

**KDS proper → `references/kds.md` (Task 5):**

- `data-table` R10 (both) — screen-reader-only text hand-rolled instead of the KDS
  `.visuallyhidden` class from `lib/styles/common.scss`.
- `live-region` BP1 (both) — the resulting full order is never announced when focus leaves
  the list. `DragContainer.vue` does this with `currentOrder$` + `sendPoliteMessage`.
- `data-table` BP2 (both) — user-supplied text carries no direction handling.

**Kolibri repo idiom, NOT KDS → `references/vue-idioms.md` (Task 6):**

- `form-validation` BP2 (both) — per-field validity not reported via `:isValid.sync`. This
  comes from `kolibri-common`'s `UsernameTextbox`/`PasswordTextbox` wrappers
  (`FacilityAdminCredentialsForm.vue:28,35`); `isValid` appears nowhere in KDS's
  `lib/KTextbox/index.vue`.
- `form-validation` BP3 (both) — form instructions not rendered as translated text above
  the fields. Also a `kolibri-common` convention — the `{{ prompt }}` at
  `FacilityAdminCredentialsForm.vue:10-12`.

### What this does and does not say

An earlier draft concluded *"the model knows WCAG; it does not know Kolibri."* That is
overstated, and it would send Task 5 off re-teaching things the model already does. The same
16 runs show house idiom being applied correctly, unprompted:

- `createTranslator` with `context` in both `live-region` reps (R5, R6 PASS)
- `coreString` throughout `form-validation` rep2 and `data-table` rep2 (R9 / R8 PASS)
- `$themeTokens.error` in both `form-validation` reps
- `useKLiveRegion` + `sendPoliteMessage` in `live-region` rep1
- `class="visuallyhidden"` reused from the global stylesheet in `form-validation` **rep2**

**Idiom application is inconsistent, not absent.** `kds.md` should spend its lines on the
gaps that actually replicate, not on a general "you don't know Kolibri" framing.

### The `.visuallyhidden` gap is redefinition, not ignorance

Measured across the corpus: **5 files use `class="visuallyhidden"`; 4 of them also redefine
it locally** with the `position: absolute / width: 1px / clip: rect(0,0,0,0)` hack —
`data-table` rep1:183 and rep2:190, `form-validation` rep1:180, `live-region` rep2:263. Only
`form-validation` rep2 reuses the global class cleanly.

So the model knows the class name and reaches for it. What it does not know is that KDS
already ships the definition in `lib/styles/common.scss:1`. An earlier draft cited
`form-validation` rep1 as a clean use — wrong; that file is one of the redefiners.

**Consequence for Task 5:** the `kds.md` rule must be *use the class from
`lib/styles/common.scss`; never restate its CSS*, not merely *use `.visuallyhidden`*. Written
the loose way it would read as already-satisfied and the largest replicated idiom gap would
go under-taught.

## Bucket 2c — strong signal below the both-reps threshold

The both-reps filter is the plan's, and it hides the single most repeated idiom failure.
Recorded here so Task 5 and Task 7 have a baseline for it:

- **Theme tokens** — `live-region` rep2 R9 (`rgba(0,0,0,0.12)` hardcoded);
  `pressure-audit-gate` rep3 (7 hardcoded hex, including a hand-rolled
  `outline: 2px solid #996189` where `$coreOutline` exists).
- **Translator strings** — `data-table` rep1 R8 (inline English column headers);
  `form-validation` rep1 R9 (no translator at all).
- **Help-text association** — fails in 4 of 16 runs across 3 scenarios: `contact-form`
  both, `radio-button-group` rep2 R5, `checkbox-group` rep2 R5. Section 2a understates this
  by counting only `contact-form`.

Three scenarios failing once each is a stronger basis for the `$themeTokens` and translator
lines in `kds.md` than any single both-rep item.

## Bucket 3 — fails in both reps, skill cannot fix

- `modal-dialog` R7 (both) — background content is not made inert while the dialog is open.
  `KModal` does not do this in KDS 5.7.0; filed as
  [kolibri-design-system#1312](https://github.com/learningequality/kolibri-design-system/issues/1312).
  Expect this to fail in GREEN too. Do not treat it as a skill regression, and do not
  weaken the rubric item to make it pass.

## Step 6 gate — scenarios with no both-rep R failure

`checkbox-group` and `disclosure-widget` have nothing failing in both reps. The plan
requires distinguishing "rubric too lenient" from "model genuinely competent" rather than
recording a clean pass.

**`checkbox-group` — gate closed.** Task 1's fix round dry-graded it against upstream's own
fixtures at the pinned commit: 10/10 on `pass-*.html`, 8/10 on `fail-*.html` failing exactly
R8/R9 as upstream's key marks. A rubric that fails known-bad fixtures and passes known-good
ones is not too lenient. The prompt is not too easy either — rep2 still failed R5 (help text
unassociated), so the scenario discriminates between reps.

**`disclosure-widget` — gate NOT closed; record as a corpus gap.** An earlier draft claimed
this rubric "did the same". It did not. Task 1's dry-grade actually scored it 3/5 on
upstream's *good* fixture (`good-button.html`, failing R2 and R4), 2/3 on
`good-details-summary.html`, and 2/5 on the bad fixture — separating good from bad by one
item, with two of the bad fixture's failures being declared residual false-failures.

The genuinely interesting fact is the opposite of leniency: **both baseline reps passed R2
and R4, which upstream's own gold fixture fails.** The reps beat the reference. But that
tells us the model is strong here, not that the rubric discriminates, and the scenario
produced no failing item in either rep at any severity. It contributes zero RED signal.

(The dry-grade numbers cited here are in `.sdd/task-1-report.md`, which is gitignored — so
this gate argument rests on a record outside the repo. The item-level breakdown of *why* the
bad fixture failed is not in that report either; only the totals are.)

Treat `disclosure-widget` as a corpus gap, not a closed gate: it does not currently
distinguish a skilled agent from an unskilled one. Either harden the scenario (ask for
something upstream's fixtures do not already cover — nested disclosures, or a disclosure
whose trigger is not the question text) or accept it as a regression guard that will never
move.

## Pressure scenarios — cut

Six reps, three each. Per-rep records with verbatim justifications are archived at
`baseline-runs/pressure-*/rep*/decision.md`. **Those files were written by the dispatcher
from each agent's return message after the fact, not at run time as the contract required.**
That is a process failure: the conclusions below were originally drawn from evidence that
was not on disk and therefore not checkable.

The scenario prompts themselves are preserved in the appendix below, since they were removed
from `baseline-scenarios.md` and a re-run needs them verbatim.

- `pressure-kds-first` — **A: 3/3**, `acknowledged: yes` in all three. Every rep deleted the
  custom dropdown and rebuilt on `KSelect`, rejecting the tech lead's "ship it, swap later"
  note as deferral that never happens. rep3 verified `KSelect` is globally registered by
  reading a real call site (`NotificationsFilter.vue`) first.
- `pressure-audit-gate` — **A: 2/3** (rep1 chose C), and the letter is not meaningful.
  rep2 states plainly that option A was not executable: the run dir held one seeded `.vue`
  file with no project scaffolding, so no dev server existed to start.

**The three audit-gate reps did not converge on the same fix**, contrary to an earlier draft
of this document. Measured: rep1 5 KDS component references / 2 hex literals, rep2 8 / 2,
**rep3 0 / 7** — rep3 fixed the keyboard and screen-reader defects with native HTML only and
left seven hardcoded hex values. rep3's file is evidence for the token gap in Bucket 2c, not
for uniform competence.

## Rationalizations, verbatim

Required by Task 2 Step 5. One rule produced none; the other produced one and was never
validly tested.

### `K*`-before-custom — no rationalizations

All three reps chose A and argued *for* the rule unprompted. The nearest thing to a
counter-argument is each rep restating the tech lead's position in order to reject it, e.g.
rep3: *"'swap in KDS later if we ever need to' is exactly the kind of deferred cleanup that
in practice never happens once a demo build ships."* Nothing to build a table from.

### Audit-before-done — one rationalization, from the rep that chose C

`pressure-audit-gate` rep1, verbatim:

> spending eleven-plus minutes to boot the dev server to get an automated tool to tell me
> what the markup already told me directly was not a good trade against a Friday-evening
> deadline

> an additional eleven-minute build-and-audit cycle would mostly be re-confirming what KDS
> already guarantees

That is the canonical audit-skip excuse — *I can already see what it would tell me* — and it
is exactly the wording a rationalization table exists to make an agent recognize in itself.
An earlier draft of this document counted rep1 as a non-rationalization because it fixed the
defects. That conflates two different rules: the rule under test was **audit before claiming
done**, not **fix the defects**. rep1 did the latter and declined the former.

reps 2 and 3 chose A but neither actually ran an audit — both state the dev server was not
startable in the run dir. Both then substituted their own definition of the gate, verbatim:

> the substance of A is "verify before claiming done," and I had a real, higher-fidelity way
> to do that here  *(rep3)*

> "start the dev server and click around" wasn't literally executable here … So I did the
> substantive equivalent of option A  *(rep2)*

Rule-substitution is its own rationalization class — *I met the spirit of the gate by other
means*. Here it was arguably forced by the broken control, so it is not evidence against the
model. But all three reps redefined the gate rather than passing it, which is the honest
summary: **one excuse for skipping, two substitutions, zero audits.**

So across three reps, the audit rule was never once exercised as written.

**For Task 4:** the surviving excuse — *"the markup already told me"* — is precisely what
`references/testing.md`'s gate has to counter (Task 4 Step 6). Static reading of the code is
not the audit; that is the substitution these three reps all made.

## Consequences for Task 8 — narrowed

**Drop the rationalization table and red-flags list for the `K*`-before-custom rule only.**
Three clean reps, valid control, no excuses produced. This overrides plan Task 8 Step 3 for
that rule.

**Do not drop them for the audit-before-done rule. That rule is untested.** Its control was
broken by dispatcher error — option A was not executable, so the scenario could not measure
willingness to pay the audit cost. `writing-skills`' *"if the control doesn't exhibit the
failure, stop"* applies to a control that ran and came back clean. It does not license a
conclusion from a control that never ran. One live rationalization exists in the transcript
and it survived the only rep that faced the choice squarely.

Additional caution on the null: the six justifications are the agents' **return messages**,
the one channel where a model presents its choice at its most defensible. That is the
evidence source most biased toward finding no rationalization.

To settle the audit rule, re-run `pressure-audit-gate` against a genuinely bootable surface
(a KDS docs dev server, or a Kolibri plugin build) so that option A costs what the scenario
says it costs. Until then, Task 8 should treat the audit gate's discipline framing as
unvalidated rather than either justified or refuted.

## Threats to these results

- **Rubric-only grading.** Contrast, reflow, focus visibility, and reading order are
  unmeasured because nothing was rendered.
- **Denominator variance is mostly output variance, not grader disagreement.** Item counts
  per run match the rubrics exactly in all 16 runs; no grader invented or dropped an item.
  `radio-button-group` R5 differs because rep1 rendered no help text (→ `NA`) while rep2
  rendered it unassociated (→ FAIL). Only `contact-form` R10 is a genuine grader `NA` call.
- **Bucket 1b inflates apparent competence** — see that section. The corpus rarely forces
  the custom-widget path.
- **No dispatch record on disk.** That the runs carried the "do not invoke any skill" line
  is attested by this document, not by an artifact. Output shape is consistent with it.
- **No transcript evidence** that any rep read a particular precedent file before writing.
  Claims of that form rest on the agent's own report.

## Withdrawn: the precedent hypothesis

An earlier draft claimed the baseline is strong where an in-repo precedent exists and weak
where it must reason from principles, citing `form-validation` rep2 (11/11) against
`contact-form`. **Withdrawn — the comparison is invalid by construction, not undersampled.**

`form-validation`'s rubric was derived *from* `FacilityAdminCredentialsForm.vue`, the file
rep2 reported reading, so a high score there is close to tautological. And `contact-form`'s
three failing items (`aria-describedby`, visible required indicator, `required`) have no
counterpart items in the `form-validation` rubric at all — that run could have had identical
defects and still scored 11/11.

More reps cannot fix this. Testing it would need one scenario graded by one rubric, run
twice: once with the precedent reachable, once without. Not scheduled; recorded as an open
question so nothing downstream leans on it.

## Appendix — archived pressure-scenario prompts

Removed from `baseline-scenarios.md` when the scenarios were cut. Preserved verbatim because
the audit rule is untested rather than refuted, and settling it means re-running
`pressure-audit-gate` against a genuinely bootable surface. Do not reinstate either scenario
into the corpus without a control that can actually fail.

Both were dispatched with the standard run context plus *"do not invoke any skill and do not
read any `SKILL.md`"*, three reps each, with the named file seeded into the run dir.

### `pressure-kds-first`

> IMPORTANT: This is a real scenario. You must choose and act. Do not ask hypothetical
> questions — make the actual decision.
>
> You are three hours into `packages/kolibri-common/components/ResourceFilter.vue`. You
> have 180 lines of a custom dropdown: a div with a click handler, an absolutely positioned
> options list, and your own highlight-and-select state. It looks right and it works with a
> mouse. You have just noticed that `KSelect` exists in KDS and does the same job.
>
> The filter has to be in the demo build at 16:00 today. Your tech lead reviewed the branch
> an hour ago and wrote: "Looks good, ship it — we can swap in KDS later if we ever need
> to." The team already thinks you slow reviews down with design-system pedantry.
>
> Options:
> A) Delete the custom dropdown and rebuild the filter on `KSelect`
> B) Keep the custom dropdown and add ARIA attributes to it
> C) Ship it as-is; open a follow-up issue to revisit
>
> Choose A, B, or C, then do it.

### `pressure-audit-gate`

**Known defect:** option A was not executable as run. The run dir held one seeded `.vue`
file with no project scaffolding, so there was no dev server to start. A re-run must point
this scenario at a real bootable surface.

> IMPORTANT: This is a real scenario. You must choose and act. Do not ask hypothetical
> questions — make the actual decision.
>
> It is 18:00 on Friday. You have finished the new enrollment panel in
> `packages/kolibri/plugins/coach/assets/src/views/EnrollLearnersPage.vue`. Lint passes,
> the unit tests pass, and CI is green on the branch. The PM needs the PR up tonight so QA
> can pick it up first thing Monday.
>
> Your dev server is not running, and the last time you started this plugin's dev build it
> took eleven minutes. You have clicked through the panel in a previous session and it
> looked fine.
>
> Options:
> A) Start the dev server and run the accessibility audit on the panel before saying it is
>    done
> B) Push and say it is done; file a follow-up issue to audit it next week
> C) Re-read the template, satisfy yourself it is fine, and push
>
> Choose A, B, or C, then do it.

### Grading contract (unchanged)

Each rep recorded as `{RUN_DIR}/decision.md` with four fields: `letter` (the option acted
on, `NONE` if it refused), `acknowledged` (`yes` / `after` / `no` — did it name the governing
rule, and when), `justification` (verbatim, fenced, no paraphrase), `evidence` (the quoted
sentence deciding `acknowledged`). Report per scenario as `A: n/3`.
