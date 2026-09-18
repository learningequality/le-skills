# RED results — the control does not exhibit the failure

**Verdict: stop. Do not author the sentence-length rule.**

`writing-skills` requires a no-guidance control and requires stopping if the control does
not fail. It does not fail. The shipped `writing-github-issues` + `terse-writing` stack
already writes shorter sentences than the Learning Equality humans it is being compared to.

## The run

2 scenarios × 2 reps, fresh subagent each, dispatched with the run context from
`scenarios.md` and the RED arm line. `copied-quiz-assignment` (bug report) and
`table-renderer-refactor` (technical refactor). Scored by `metrics.py`.

**This is a smoke test, not stage 1.** Stage 1 is 3 scenarios × 5 reps. Four files is
enough to answer the go/no-go question because the gap is large and consistent in every
file, and not enough to characterise the distribution.

| | RED rep1 | RED rep2 | human anchors | `issue_bot` (production) |
|---|---|---|---|---|
| sentences over 25 words | 3.7% | 0.0% | 7.1% | 12.3% |
| p90 sentence length | 16 | 14.5 | 21 | 24.5 |
| words per sentence | 9.2 | 9.4 | 10.7 | 12.3 |
| passive voice | 25.9% | 25.5% | 22.3% | 22.5% |
| prose words | 248 | 197 | 155 | 452 |
| headings | 7 | 5.5 | 4 | 7 |

Density under the current skill is at or better than the human baseline on every sentence
metric. There is no headroom for a rule that shortens sentences.

## Why the production corpus looked different

`issue_bot` is 12 real `rtibblesbot` issues, written in an autonomous workflow. The
controlled run with today's skill does not reproduce their density. Whatever produced 12.3%
over-25 sentences in production was not this skill as it now ships — a different version,
a different invocation path, or no invocation. **That is worth finding out, and it is a
different investigation from this one.**

## What the control *does* show

Volume, not density. RED runs 197–248 prose words against a 155-word human median, with 5.5
to 7 headings against 4. Same direction as every other measurement in this work, and the
axis the current gate does not cover for issues.

## The Simple English production evidence, completed

Both of the colleague's skill-written issues are now measured. `#15235` is a bug report, the
same genre as the author's own pre-LLM bug reports, which removes the genre confound that
weakened the design-spec comparison.

Within-author, against his own unassisted 2023–24 issues:

| | pre (n=37) | 2026 no skill (n=11) | `#15235` skill, bug (n=1) | vectors skill, spec (n=11) |
|---|---|---|---|---|
| sentences over 25 words | 9.5% | 8.3% | **1.6%** | **4.2%** |
| passive voice | 18.6% | 22.5% | **3.3%** | **10.3%** |
| clauses per sentence | 1.9 | 1.8 | **1.5** | **1.5** |
| Gunning Fog | 9.8 | 10.4 | **6.7** | 9.5 |
| long noun chunks /100w | 2.0 | 1.5 | 2.1 | **3.7** |
| prose words | 144 | 242 | **1276** | **726** |
| words per heading | 34 | 52 | **128** | 68 |

Three things follow, and the third is the one that matters.

1. **The density effect is real and large, in both genres.** The no-skill 2026 arm is flat
   against pre, so this is the skill and not the era.
2. **The noun-phrase regression is genre-specific.** +86% on the spec series, +8% on the
   bug report. It is not an inherent property of the rules.
3. **The volume inflation is not genre-specific.** 726 words on one genre, 1276 on the
   other — 8.9× his own pre-LLM median, and the longest issue in the corpus. Every density
   gain arrived attached to a volume blowout.

## Consequence for the eval

Gates 1–3 cannot be exercised: there is no failing baseline to improve on. The eval
artifacts stay — the scorer, scenarios, anchors and grader are the reusable part, and the
gates are the right gates for the question that is actually open.

That question is volume and section count, where RED does deviate from the human baseline
and where Simple English makes things worse rather than better. Re-pointing this harness at
it needs no new scenarios: same runs, same anchors, gate 2 promoted from a guard to the
objective, and a wording micro-test for whatever addresses it.
