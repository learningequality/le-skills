# Issue language density eval

**Question:** does adding a sentence-level rule to `writing-github-issues` make its issues
read like a person wrote them, without making them longer?

Not "does it comply with the rule". Compliance is cheap and was already measured.

> **Status: six checks shipped in `What Ships In The Body`, measured across four rounds.**
>
> The sentence-length rule this eval was built for was never authored — RED did not fail
> (`results-red.md`). Re-pointed at the real question, the eval produced a specification
> (`results-pairwise.md`) and then four rounds against it: `results-green.md`,
> `results-single.md`, `results-precision.md`, `results-voice.md`.
>
> Final gap to the human anchors: R1 +0.14, R2 −0.29, R3 +0.58, R4 −0.14. Two rules were
> written, measured, and reverted along the way — both recorded where they were tried.

## Why this eval exists

Measured on `learningequality/kolibri` (prose words, code and templates stripped; parsed
with spaCy `en_core_web_sm`, same scorer as `metrics.py`; populations in the appendix):

| | issue_2025 human | issue_bot | bjester_vectors |
|---|---|---|---|
| sentences over 25 words | 7.7% | 12.3% | **4.2%** |
| passive voice | 12.5% | 22.5% | **10.3%** |
| prose words (p50) | 133 | 452 | **726** |
| headings (p50) | 4 | 7 | **11** |
| long noun chunks /100w | 1.4 | 2.2 | **3.7** |

The middle column is the failure. The right column is eleven production issues written with
a third-party Simplified Technical English skill: it halved long sentences against its own
author's unassisted baseline, and paid for it with 5.5× the corpus median length, the most
sections in the corpus, and an 86% rise in long noun chunks against the same baseline.

So density and volume are independent axes, and a rule that buys one with the other is not
worth shipping. Both are gated here, and the noun-chunk regression is gated too.

## Arms

One line differs between arms. Everything else — scenario text, run context, model, effort
— is identical.

| Arm | Skill loaded |
|---|---|
| RED (control) | `writing-github-issues` + `terse-writing`, exactly as they ship |
| GREEN | the same, plus the change under test |

RED is the shipped skill, not a bare model. The question is always whether to *change* the
skill, so the control is the skill without the change. A bare-model arm would measure
something nobody is proposing.

`writing-skills` requires a wording micro-test — 5 reps per candidate form against a
no-guidance control — before full scenarios, and requires stopping when the control does not
exhibit the failure. The RED run is that stop condition: run it first, and do not author
anything if it comes back clean.

## Gates

`metrics.py --gate` checks the first three. The fourth is the reader judgement, and it is the
one that decides.

| # | Gate | Threshold |
|---|---|---|
| 1 | Density falls | `over25_pct`, `p90_sent`, `passive_pct` all below RED |
| 2 | Volume holds | `prose_words`, `headings`, `words_per_heading` within +10% of RED |
| 3 | No noun-phrase regression | `long_chunk_per_100w` within +10% of RED |
| 4 | Readers rate it at or above the human anchors | see below |

Gate 3 exists because the production evidence shows exactly that substitution: sentences
shortened by compressing clauses into noun phrases. Gate 2 exists because of the 726-word
column above.

**Gate 4 uses single-body absolute grading, not a comparison.** One body per grader, arm
hidden behind a hashed filename, scored 1-5 on four reader questions. The pairwise form in
`grader-prompt-pair.md` is kept for a first look at a large gap, but it stops working once
the arms are close — see `results-green.md`, where the grader preferred whichever body it
read first in 8 of 8.

Absolute scores drift between batches, so **grade every arm in one batch and always include
the human anchors as an arm.** The comparable number is each arm's gap to the anchors graded
alongside it.

## Running it

```bash
./anchors.py                                 # once — fetches the 8 human anchors
./anchors.py --check

# per arm, per rep: dispatch a fresh subagent per scenario with the run context
# from scenarios.md, the scenario's raw material, and the arm line below.
# Run dirs live in the session scratch directory, never in this repo.

./metrics.py <run-dir>                       # score one arm
./metrics.py --gate <red-dir> <green-dir>    # gates 1-3
./build_pool.py <out> <arm>=<run-dir> ...    # anonymised bodies for gate 4
```

Arm lines, appended to the run context and nothing else:

- RED: *Use the `le-skills:writing-github-issues` skill.*
- GREEN: *Read `<worktree>/skills/writing-github-issues/SKILL.md` in full and follow it as
  your skill for this task* — the plugin resolves to the installed version, so the edit under
  test has to be named by path.

For gate 4, `build_pool.py <out> green=<run-dir> human=anchors` writes
`<out>/bodies/<8-hex>.md` plus a `KEY.json` outside `bodies/`. Give one body path and
`grader-prompt-single.md` to a fresh subagent. Ids are a hash of arm plus scenario, so a
re-run lines its grade files up with the previous one.

## What this eval cannot answer

- **Comprehension.** No metric here, and no grader question, establishes that an external
  contributor understands the text faster. R3 asks whether a Learning Equality engineer
  could start work from it, which is narrower.
- **The genre where the failure was worst.** No multi-part design spec scenario. See the
  gap note in `scenarios.md`.
- **Adoption.** The failure that prompted this was an engineer bypassing the skill
  entirely. A better-written issue is the argument for using it, not proof anyone will.

## Appendix — where the calibration numbers come from

`gh` queries against `learningequality/kolibri`, bodies scored by `metrics.py`'s scorer.
`rtibbles` is excluded from every human arm: the maintainer drives these skills, so recent
bodies are not independent.

| Population | Query | n |
|---|---|---|
| `issue_human_pre` | issues created `2023-01-01..2024-06-30` | 78 |
| `issue_2025` | issues created `2025-01-01..2025-12-31`, fetched per quarter | 262 |
| `issue_2026` | issues created `2026-01-01..2026-09-17` | 62 |
| `issue_bot` | issues by `rtibblesbot` | 12 |
| `bjester_vectors` | `#15268`, `#15287`–`#15296` | 11 |

Two era findings set the thresholds and are worth knowing before re-tuning them.

**2025 is the right human baseline, not 2023–24.** Issue length grew before heavy LLM use —
prose p50 87 → 119 (2025 H1) → 143 (2025 H2) → 245 (2026) — because the team's practice
improved. But the *shape* of the growth differs: pre → 2025 is more sections at constant
density (3 → 4 headings, 34 → 38 words each), while 2025 → 2026 is the sections getting
fatter (38 → 53). Thoroughness and padding are separable, and only the second is the target.

**This corrects `.specs/2026-07-31-vale-terse-gate-design.md` on one point.** That doc
parked the issue surface because "human issues reach 1407 prose words". Those were 2026
issues, which are LLM co-authored. Against 2025, issue bodies run p50 133 and p90 284.
