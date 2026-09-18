# Precision pass — improved R3, did not move R2

Added a fifth check, `Every reference resolves`: a surface names its screen or route, a
version names its build or commit, a design link names its node, a symptom carries its text.
Plus two clauses — a bullet carrying no actionable fact does not ship, and an unverified
claim is attributed rather than asserted.

Graded with `grader-prompt-single.md`, green3 and the human anchors in one batch, 7 scenarios
each. Item 3 from the previous round was reverted first (see `results-single.md`).

## Scores

| arm | R1 read to end | R2 person-written | R3 can start | R4 worth my time |
|---|---|---|---|---|
| green3 | 5.00 | 3.71 | **3.29** | 4.00 |
| human (same batch) | 4.86 | 4.43 | 2.86 | 4.00 |

Absolute scores drift between batches, so the comparable measure is the gap to the human arm
graded alongside:

| | green2 batch | green3 batch |
|---|---|---|
| R1 | +0.57 | +0.14 |
| R2 | −0.43 | **−0.72** |
| R3 | +0.15 | **+0.43** |
| R4 | +0.15 | 0.00 |

**R3 improved and R2 did not.** The hypothesis that R2 was an imprecision problem is not
supported: precision bought actionability instead. R4 held at parity with the human arm.

Every one of these deltas is within single-rep noise on a 1–5 scale with n=7. The safe read
is directional: R3 up, R2 flat, R4 at parity.

## What now drives R2

21 `WORSE` items against green3. Four are the disclosure section (declined). The rest have
changed character — the imprecision class is largely gone, and what replaced it is language,
not content:

- **Noun piles.** "The behaviour a signed-in imported user should get … is decided and
  recorded on this issue" — graded as "a 30-word noun pile that hides the fact the product
  decision is unmade".
- **Two names for one thing.** "empty cart" and "working pool of resources" in the same body
  — "I have to guess they match".
- **Register slips.** "Reproduce on Kolibri 0.18.1 with the build from #12228" — "tense slip
  leaves it unclear whether this is a report or an instruction to me".
- **Filled-in but irrelevant fields.** "Chrome and Firefox" on a data bug — "irrelevant to an
  assignment-data bug and reads as a filled-in field". The empty-heading check does not cover
  a heading that is populated and pointless.
- **Restatement, still.** "The class no longer lists a deleted user after that user is
  deleted" restates the criterion above it. The human arm draws the same complaint, so this
  is a shared ceiling rather than a rule that failed.

Two clauses added this round backfired mildly and are cited as defects:

- **Attribution without a link is a dead end.** "The maintainer's notes say the nested routes
  already cover the preview route" — "second-hand claim I now have to verify myself". And
  "Reported by pcenov … on the Bulk User Management side panels" — "names the report but gives
  me no link to it". Attribute *and* link, or do not attribute.
- **Parking undecided items still lands badly.** "pcenov also asked for two changes the
  maintainer has not ruled on" — "parks two undecided items in my lap without saying whether
  I should wait or ship". Naming the decision is not enough; it needs an owner and a
  disposition.

## Consequence

The remaining R2 gap is a language problem — noun density, term consistency, mood — which is
what the voice pass was going to try. It now has measured targets rather than guesses, and
two of them (noun chains, one word per meaning) are Simplified Technical English rules that
the corpus-level analysis had dismissed as non-problems in aggregate. They show up here as
specific, quoted defects.

## Limits

One rep per body, one grader model, 7 scenarios, one arm plus the anchors. No regression run
against `red` in this batch, so green3 is compared to green2 only through each one's gap to
its own human arm.
