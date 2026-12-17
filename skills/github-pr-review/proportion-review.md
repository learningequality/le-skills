# Proportion Review

Run once, over the whole diff and every finding the review raised, before
choosing the verdict. Authors make every change a review asks for, whatever
its severity, so each finding is held to the smallest change the linked
issues need. Read the linked issues, and each one's parent, before the diff.

Write the three lists below down before you choose a verdict; a part or
finding you have not listed has not been judged.

## 1. The smallest change

From the issues alone, before the diff, the review passes or the PR body:
the files, a rough line count, and the tests an acceptance criterion asks for,
that cover behaviour the change adds, or that guard a bug it fixes. It is the
whole PR's sketch, on a re-review too: what the author has added since never
enlarges it.

## 2. The diff

One line per part of the diff the sketch lacks (a helper, a second code
path, a guard or exclusion, a test, a dependency, a docstring): the criterion
or caller that needs it, or "remove". Each "remove" is a **blocking** finding
naming what to delete and the smaller shape.

- Not needed: a test of test code, of a library's own behaviour, or of code
  only a development dependency reaches; a repeat of an existing test.
- Not needed: code that never takes effect, such as a branch no input
  reaches or a check another check already covers.
- A change to a file outside the issues' scope is graded by Scope
  Verification's table in [SKILL.md](SKILL.md), not here.

## 3. The findings

One line per finding the passes raised: what its fix adds, then keep, drop or
the smallest fix.

- Keep a fix inside the sketch: a correction to a part the sketch has.
- Drop a fix that grows the change past the sketch (a new code path, a
  dependency, tests of paths the change does not alter, handling for an input
  no caller sends, rework of code the diff does not touch) unless an
  acceptance criterion needs it. A dropped finding is not posted at any
  severity, nor offered as an option.
- When a criterion needs it, keep the finding and lead with the smallest fix
  that meets the criterion.
- Drop a finding that hardens or extends a part list 2 removes.

## On a re-review

For each earlier ask the author answered, write its smallest fix from the ask
alone, before reading the answer, then compare what they changed with it.
Files, behaviour and tests the smallest fix does not touch go on list 2 like
any other part, whether this round's scope covers them or an earlier one's.
An earlier ask the sketch shows was never needed is withdrawn, and the review
says so.
