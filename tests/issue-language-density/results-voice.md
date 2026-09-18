# Voice pass — R2 at its best, and a ceiling at 4

Added a sixth check, `One actor, one name, one mood`: a sentence's subject is the thing that
acts (not an abstract noun phrase of four words or more), each thing has one name taken from
the source or the code, and a section does not mix reporting with instructing. Also widened
the heading check — a heading ships when it has content *and* that content bears on this
issue, which covers a populated-but-irrelevant field.

Graded with `grader-prompt-single.md`, green4 and the human anchors in one batch, 7 scenarios
each.

## Scores

| arm | R1 read to end | R2 person-written | R3 can start | R4 worth my time |
|---|---|---|---|---|
| green4 | 5.00 | **4.00** | 3.29 | 4.00 |
| human (same batch) | 4.86 | 4.29 | 2.71 | 4.14 |

Gap to the human arm graded alongside, across all three rounds:

| | green2 | green3 | green4 |
|---|---|---|---|
| R1 | +0.57 | +0.14 | +0.14 |
| R2 | −0.43 | −0.72 | **−0.29** |
| R3 | +0.15 | +0.43 | **+0.58** |
| R4 | +0.15 | 0.00 | −0.14 |

**R2 is at its best of the three rounds.** R3 continued up. R4 sits at parity within noise.

## The wording binds, and that is also the ceiling

green4's R2 is **4 on every one of the seven scenarios** — zero variance. `writing-skills`
treats convergence as the signal that guidance is binding rather than being negotiated, and
this is that signal.

It is also a ceiling. The human arm scores 5 on five scenarios and 2 on one (its
`table-renderer-refactor` original is genuinely poor), so its higher mean comes from reaching
5, which green4 never does. Same shape on R4: green4 is 4 everywhere, the human ranges 2–5.

So the remaining R2 gap is not a defect these checks can close by tightening. Getting a 5
appears to need something the graders read as a person making a judgement — and the same
graders punish that when it is unearned ("second-hand claim I now have to verify",
"provenance metadata I skip"). Pushing further here risks trading a reliable 4 for a
variable 3-to-5.

## What still draws citations

19 items against green4. Four are the disclosure section (declined). The rest are no longer
voice:

- **Deferred specifics.** "the UI states that the selection will be cleared" — no wording or
  placement. "The preview shows the same resource information as the 0.17 preview" — defers
  the spec to a running copy. "Caption ids are generated from random strings" — mechanism
  with no stated constraint.
- **Unenumerated sets.** "In every side panel undo modal" — which panels? "reuse the existing
  state and selection management" — points at code the reader must find.
- **A link that resolves to the wrong granularity.** `node-id=0-1` is the whole Figma file;
  the source gave no better anchor, so the skill cannot fix this one.
- **One restatement survives.** An AC restating its observed-behaviour bullet verbatim.
- **One new nit from the heading rule.** "## Context — Kolibri 0.18." — a heading for one
  version string. Bearing on the issue, but not worth a section.

These are all "the source did not say, and the body could not invent" — the same irreducible
class noted in `results-precision.md`, plus enumeration work a writer could do only with
repo access.

## Harness break found and fixed

One green4 writer, following the evidence and attribution rules, searched GitHub, found the
real issue's attachment URL and the reporter's PR comment, and embedded both. Those are the
same artifacts the human anchor carries, so that body had evidence the other arms could not
have. It is quarantined at `runs/green4/contaminated-class-deletion-orphan.md` and the
scenario was re-run under an explicit no-lookup instruction, now part of the run context in
`scenarios.md`.

Repo and template inspection is *not* treated as contamination — a real implementer has the
codebase, and several writers across every arm read it. Only the anchor issue's own content
disqualifies a body.

## Limits

One rep per body, one grader model, 7 scenarios, one arm plus the anchors per batch. Gaps of
0.14–0.29 are inside single-rep noise; the R2 ordering across rounds (−0.43, −0.72, −0.29) is
not reliable at this sample size, and the zero-variance R2 result is the stronger evidence
that the sixth check landed.
