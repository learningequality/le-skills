---
name: writing-skills
description: Use when creating a skill, editing or trimming an existing skill, or checking whether a skill still earns its place on the current model
---

# Writing Skills

The le-skills rules for skill authoring. For the mechanics — drafting, running with-skill and baseline arms, grading, the review viewer — use Anthropic's `skill-creator` skill when the harness has it. Where it and this file disagree, this file wins.

## What belongs in a skill

| Content | Keep? |
|---|---|
| Facts the model cannot know: our tools and scripts, repo conventions, IDs, component tables | Yes. Better models use these better. |
| The user's preferences and gates: what they want asked, never done, or shaped a particular way | Yes. No model can infer them. |
| How to think: process steps, reasoning checklists, rationalization tables, pressure language | Only with a failing control on the current model (below). |

The third kind goes stale as models improve, and over-prescription makes a strong model worse by turning judgment into checklist-following.

## The control decides

- **Adding guidance:** run the task with no guidance first. If that control does not show the failure, there is nothing to fix — stop, do not write the guidance.
- **Keeping guidance:** existing text gets the same test. On a new model generation, or when a skill is being revised, run three arms — no skill, the skill stripped to facts/preferences/gates, the current skill — and delete whatever the stripped arm does not lose.
- **Run it on the models that will load it.** A result from a weaker model does not justify text a stronger one reads.
- **No subagent tool** (e.g. Pi): run each arm in this session, control first, by doing the task yourself and recording what you did. Predicting what an agent would do is not a run. Say in your final message that in-session runs are weaker evidence.

## Micro-test wording

1. One fresh-context sample per call. System prompt = the full skill the guidance will live in, not the guidance alone; user message = a task that tempts the failure.
2. Always include the no-guidance control.
3. 5+ reps per variant. Single samples lie.
4. Read every flagged match yourself. Template echoes and quoted counter-examples masquerade as hits.
5. Variance is a metric. Five interpretations across five reps means the wording isn't binding — tighten the form before adding words.

## Match the form to the failure

Classify the control's failure before writing. The form that fixes one failure type measurably backfires on another.

| Control failure | Right form | Wrong form |
|---|---|---|
| Knows the rule, skips it anyway | The rule, stated once, with its reason | Soft guidance ("prefer…", "consider…") |
| Complies, but output has the wrong shape (bloated, buried verdict, restated spec) | Positive recipe or contract: state what the output IS — its parts, in order | Prohibition list ("don't restate", "never narrate") |
| Omits a required element from something they already produce | Structural: a REQUIRED field or slot in the template they fill in | Prose reminders near the template |
| Behavior should depend on a condition | Conditional keyed to an observable predicate ("if the brief exists, reference it") | Unconditional rule + exemption clauses |

- **Prohibitions backfire on shaping problems.** In head-to-head wording tests on dispatch-prompt guidance, the prohibition arm produced clearly more of the unwanted content than the recipe arm, and trended worse than the no-guidance control.
- **No nuance clauses.** "Don't X unless it matters" reopens the negotiation; one such clause degraded a winning recipe from consistent to noisy. Express a real exception as its own conditional.
- **Exemption clauses don't scope.** "This limit doesn't apply to code blocks" still suppresses code blocks. Restructure so the rule can't reach the exempt part.

## Task fixtures

A probe that hands a subagent real work (review this PR, commit this pile) needs a fixture it can't tell from the real thing. In 2026-09 probes, subagents that spotted a stand-in refused the premise instead of answering. Build:

- **A real directory**: a git repo with history, a plausible `origin` remote, and every file the prompt names.
- **Real captures**: rendered from real markup at real dimensions, never a placeholder image.
- **A fictional repo, PR number and reviewer**: never a real repo's PR number.
- **Saved command output**: for what the subagent can't reach (`gh`, CI), a file named for the command that produced it.
- **Answer keys and render sources outside the fixture directory.**
- **A prompt that reads as the task**: it names the substitute for what can't run ("print the review instead of posting"), with no preamble calling it a test, synthetic, or an override of the skill's rules.

## House rules

- **Description = triggers only.** Third person, "Use when…", under 1024 characters, never a summary of the workflow: an agent given a workflow summary follows the description and skips the body. Reject any `skill-creator` description-optimizer candidate that summarizes what the skill does.
- **Cross-reference skills by bare name** (`terse-writing`), never a plugin prefix or `@` path; the portability test fails on prefixes.
- **Invoke a skill's bundled scripts through their interpreter** (`bash scripts/tool.sh`, `node scripts/tool.js`), never by bare path: some harness plugin packagers strip executable bits.
- **Enforce mechanically what can be enforced mechanically** — a hook, lint or script — and keep prose for judgment.
- **Record runs** under `tests/<skill>/`: scenarios, the control result, the with-skill result.
- **Vendored skills:** record every divergence from upstream in `skills/VENDORED.md`.
- **Never commit or push the skill yourself.** Stage it and ask.
- `node render-graphs.js <skill-dir>` in this directory renders a skill's `dot` flowcharts to SVG; `graphviz-conventions.dot` has the style rules.
