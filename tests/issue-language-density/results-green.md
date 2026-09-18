# GREEN result — three checks added to the skill

The RED run (`results-pairwise.md`) produced a four-item specification. Item 1, cutting the
AI-usage section, was declined by the maintainer: it sits at the end of the body, so it does
not gate the reader, and the fallback if length ever bites is a `<details>` block holding a
one-sentence version. Items 2–4 became `## What Ships In The Body` in
`skills/writing-github-issues/SKILL.md`.

GREEN ran on the four scenarios RED lost, one rep, same source material, same anchors, same
grader prompt. The skill under test was named by path, because the plugin name resolves to
the installed version.

## Deterministic check

| marker | RED | GREEN |
|---|---|---|
| `Not captured` / `No logs were captured` / `_TBD_` / `not specified` | 3/4 | **0/4** |
| evidence named without a link | 1/4 | **0/4** |
| `## AI usage` present | 4/4 | 4/4 |

The AI-usage row is unchanged by design.

## Scores, same four scenarios

| arm | R1 read to end | R2 person-written | R3 can start | R4 worth my time |
|---|---|---|---|---|
| RED skill | 3.75 | 2.12 | 3.62 | 2.00 |
| GREEN skill | **4.25** | **3.00** | **4.50** | **3.12** |
| RED human | 5.00 | 5.00 | 3.88 | 4.88 |
| GREEN human | 4.75 | 4.62 | 3.12 | 4.38 |

**The human arm's scores moved by up to 0.76 on text that did not change.** That is grader
noise between runs, and it bounds what can be claimed. R4 (+1.12), R3 (+0.88) and R2 (+0.88)
exceed it. R1 (+0.50) does not, and should be read as flat.

R3 is the one to notice: the skill's issues are now rated *more* startable than the human
originals (4.50 against 3.12), which is what carrying the evidence link and keeping the
acceptance criteria was supposed to buy.

## The preference result is not usable

| arm | preferred | grader chose the first text |
|---|---|---|
| RED | skill 0, human 8 | 4/8 |
| GREEN | skill 4, human 4 | **8/8** |

In GREEN the grader preferred whichever body it read first, in all eight gradings. **The 4–4
is position bias, not parity.** RED's 4/8 shows the same prompt and builder had no such bias
when the two bodies differed clearly.

Read this as: the content gap narrowed enough that this instrument can no longer separate the
two. It is not evidence that they are equal. Separating them now needs a grader that sees one
body at a time and scores it absolutely, or more reps and a second grader model.

## WORSE citations against the skill

| | total | the AI-usage section | other |
|---|---|---|---|
| RED | 24 | 8 | 16 |
| GREEN | 12 | 5 | **7** |

Excluding the declined item, the defects readers cite dropped from 16 to 7.

## Limits

One rep per scenario per order, one grader model, four scenarios — the four the skill lost,
so this measures the fix where it was aimed and says nothing about the three it already won.
Empty headings and dangling evidence are gone by deterministic count; the restatement check
is only supported by the score movement and the drop in citations.

The wording was not micro-tested against alternative forms, which `writing-skills` asks for.
Two of the three checks are conditionals on an observable predicate and one is a contract, so
none is the prohibition form that method warns about — but "this form beats that form" is
unmeasured here.
