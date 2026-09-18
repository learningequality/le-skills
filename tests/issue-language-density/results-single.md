# Single-body result — items 1–5

The pairwise grader saturated once the arms got close (`results-green.md`), so this run uses
`grader-prompt-single.md`: one body per grader, no comparison, arm hidden behind a hashed
filename. All three arms graded in one batch with the human anchors as the yardstick.

7 scenarios × 3 arms = 21 gradings. Bodies built by `build_pool.py`.

## Scores

| arm | R1 read to end | R2 person-written | R3 can start | R4 worth my time |
|---|---|---|---|---|
| red (shipped skill) | 4.71 | 3.43 | 2.86 | 3.14 |
| green2 (items 1–5) | **5.00** | **3.86** | 2.86 | **3.86** |
| human | 4.43 | 4.29 | 2.71 | 3.71 |

**R4 is done: 3.14 → 3.86, above the human 3.71.** R1 reaches 5.00, also above human.

**R2 closed half the gap** — 3.43 → 3.86 against a human 4.29, so 0.86 → 0.43. Still the one
real deficit.

R3 is flat across all three arms and much lower than the pairwise run reported (2.86 against
4.50). That is a calibration difference between two instruments, not a regression: an
absolute grader with no comparison judges "could I start?" harder. Do not compare R3 across
the two runs.

## Per scenario, R2 / R4

| scenario | red | green2 | human |
|---|---|---|---|
| class-deletion-orphan | 3 / 3 | 4 / 4 | 5 / 5 |
| copied-quiz-assignment | 4 / 4 | 4 / 4 | 5 / 5 |
| lod-signout-error | 4 / 4 | 4 / 4 | 5 / 4 |
| quiz-mode-switching | 4 / 4 | **3** / 4 | 5 / 4 |
| resource-preview | 3 / 3 | 4 / 4 | 4 / 3 |
| table-renderer-refactor | 2 / 2 | 4 / 4 | 2 / 2 |
| undo-button-order | 4 / 2 | 4 / 3 | 4 / 3 |

The three scenarios the skill already won are the regression check. `resource-preview` and
`table-renderer-refactor` improved; `quiz-mode-switching` lost a point on R2. One regression
against two gains, on one rep each.

## Item 3 backfired — revert it

"Unlinked evidence becomes an acceptance criterion" was wrong. Graders cited it twice:

> "@pcenov's screen recording of the behavior is attached to this issue." — an acceptance
> criterion about issue housekeeping, and it tells me the evidence I want is not actually here

And it is the named `GAP` in two of the three bug scenarios — "the screen recording it
promises". Advertising the absence is worse than silence, which is the same failure the
original rule was written to stop, moved into the criteria list.

Replace with: ask for the URL; where you cannot ask, omit it from the body and raise the
missing attachment with whoever dispatched the work. Do not spend a criterion on it.

## What is left against R2

Excluding the disclosure section (6 of 21 citations, declined by the maintainer), the
remainder is **imprecision carried through from the source**, not voice:

- **Unnamed surfaces and versions.** "View the class's assigned users" — which screen?
  "Kolibri 0.18" with no build or commit. A Figma link to the file root rather than the node
  the width rule lives on. A repro build (`#12228`) that disagrees with the reported version
  (0.18.1).
- **Hedges the reader has to go check.** "The nested routes in `lessonRoutes.js` should
  already cover the preview."
- **Symptoms without their text.** "an unhandled error appears instead" — no error string,
  no stack, no browser.
- **Vagueness faithfully copied.** "The managed experience is not polished, and some
  code-side defaults make poor UX" — the source said no more, and the skill correctly
  refused to invent. Some of the R2 gap is irreducible for that reason.
- **Open questions dressed as criteria.** "Decided whether to remove 'Undo this?'…" — item 1
  said a blocking decision becomes the only criterion; agents instead made undecided items
  into checkboxes.
- **One surviving restatement.** "Switching from default to manual with an empty cart already
  works" appears again as the first criterion, so item 1 is not fully landing on the feature
  genre.

The human bodies draw the same class of complaint — "a matrix with no indication which
combination actually reproduced it", "undefined jargon I cannot act on" — so precision is a
shared ceiling, not a skill-specific defect.

## Limits

One rep per body, one grader model, 7 scenarios. R4 (+0.72) and R2 (+0.43) are single-rep
differences on a 1–5 scale; the direction is consistent across 6 of 7 scenarios for both, but
the magnitudes are not precise. Absolute scores are only comparable within this batch.
