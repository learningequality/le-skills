# Pairwise result — what readers actually react to

8 scenarios × 2 orders = 16 blind gradings. Each grader saw two unlabelled bodies written
from the same source material: one by `writing-github-issues` as it ships, one by the
Learning Equality engineer who filed the real issue. `grader-prompt-pair.md` is the rubric.
No GREEN arm — this run exists to find the specification, not to score a change.

**Preferred: human 10, skill 6. All 8 scenarios agreed across both orders, so there is no
measurable position bias.**

| scenario | genre | preferred |
|---|---|---|
| class-deletion-orphan | bug | human (both orders) |
| lod-signout-error | bug | human (both orders) |
| copied-quiz-assignment | bug | human (both orders) |
| undo-button-order | small UX change | human (both orders) |
| bulk-user-creation | feature | human (both orders) |
| quiz-mode-switching | workflow design | **skill** (both orders) |
| resource-preview | feature | **skill** (both orders) |
| table-renderer-refactor | technical refactor | **skill** (both orders) |

## The deficit is readability, not actionability

| | R1 read to end | R2 person-written | R3 can start | R4 worth my time |
|---|---|---|---|---|
| skill | 4.00 | **2.56** | 3.62 | **2.69** |
| human | 4.38 | **4.69** | 3.69 | **3.94** |

R3 is a dead tie: a reader can start work from the skill's issue as readily as from a
human's. R1 is near parity. The whole gap is R2 — reads as generated to fill a template —
and R4 — carries material the reader would skip.

Nothing here is length or sentence complexity. Those were already at or better than human
(`results-red.md`). The skill loses on four specific, countable defects.

## The four causes, by citation count

30 `WORSE` items were logged against the skill. They cluster completely.

**1. The AI-usage provenance paragraph — 8 citations, present in all 8 scenarios.**

> "provenance disclaimer I have to read past before I can start"
> "a paragraph about how the issue was written, not about the bug"
> "a whole paragraph enumerating what the issue does not say, which tells me nothing I can act on"

This is the single most consistently punished element in the corpus. Note the conflict:
`terse-writing` currently protects this section — *"the disclosure section itself always
ships at its shape … never cut, merged away, or left as a heading with nothing under it."*
Readers disagree, on every scenario, in both orders.

**2. Empty sections kept for form — 7 citations.**

> "## Errors and logs — Not captured." → "a heading whose only content is the absence of content, so I read it for nothing"
> "**Target branch:** not specified by the reporter…" → "opens the issue with an absence, before I know what the bug is"

This one also cost the *human* bodies twice (`## Possible tradeoffs` with nothing under it,
an empty before/after table). It is a defect of the artifact, not of the author.

**3. Section-to-section restatement — 9 citations.**

> "Desired behavior and Acceptance Criteria are the same sentences twice"
> "the two sections say the same eight things twice, so half the body is a re-read"
> "told me the same swap three times under three different headings"

`terse-writing` already forbids this — *"No section restates another"* — and the rule is not
landing even with the full skill loaded.

**4. Evidence named but not linked — decided 4 of the 16 gradings outright.**

> "The tester recorded a video of the error." → "points at the single most useful piece of evidence without linking it, which is worse than not mentioning it"
> "`UserCreatePage.vue` in the facility plugin…" → "names a file with no path or permalink, so I have to go find it"

Every `DECIDED_BY` in the three bug scenarios turned on this. The human bodies pasted the
attachment URL and the build link; the skill described them. The writer agents dropped the
video deliberately — one reported it as a fidelity decision, *"a reference to it would
dangle"* — and that choice lost the comparison eight times out of eight in those scenarios.

## What the skill wins on, and must not lose

`MISSING` names acceptance criteria 6 times when the human won:

> "- [ ] Holds for the coach, admin, and super admin roles." … "the preferred body never says super admins are in scope"
> "a stated definition of done and a test expectation that the preferred body leaves me to infer"

And the three skill wins were all decided by the same thing — the human body was vague where
the skill was checkable: *"well managed" is the whole instruction*, *"proper mobile
responsiveness and a11y" — not checkable*, *"so that they navigate to " — the central
instruction has no object*.

So a definition of done is the skill's real contribution. Any fix that trades it away makes
the artifact worse.

## Specification

Four changes, all derived from reader evidence, none about length or sentence structure.

1. **Cut the AI-usage paragraph to a single line, or off the issue surface entirely.** It is
   punished in every scenario and defended by no reader. This contradicts a current
   `terse-writing` rule, so that rule needs revisiting against this evidence.
2. **Omit a template section that has nothing to put in it.** Never emit a heading whose
   content is "Not captured", "No logs were captured", or "_TBD_". State the absence once,
   in the section where it matters, or not at all.
3. **Carry evidence through as links, not descriptions.** A video, log, screenshot or build
   named in the source goes in as its URL. Where the source has no URL, ask for it — do not
   write that it exists. File references get a permalink, not a bare filename.
4. **Enforce the existing no-restatement rule across sections.** Current behaviour, desired
   behaviour and acceptance criteria must not be the same facts three times.

Keep acceptance criteria. That is what readers wanted from the skill.

## Limits

One grading model, one rep per scenario per order. Perfect order agreement makes the
direction safe; the mean scores are not precise to a tenth. Human bodies came from
`issue_2025`, so they are the current-practice baseline, not an ideal.
