# PR review replays

## 2026-12 ablation: nothing removed

Replayed coding-agent's self-review prompt on five branches it had reviewed, each at the tree the recorded review read, as `claude -p --model opus --effort high` with a stand-in `gh`. The recorded reviews hold 9 blocking findings between them. 1 rep per cell.

| Branch reviewed | Recorded blocking | Recorded findings |
|---|---|---|
| kolibri#14963 | 1 | 18 |
| kolibri-design-system#1348 | 1 | 15 |
| coding-agent#1655 | 4 | 4 |
| kolibri#15275 | 1 | 3 |
| studio#6503 | 2 | 5 |

| Arm | Recorded blockers re-found (of 9) | Non-blocking test findings | All findings |
|---|---|---|---|
| A: shipped skill | 6 | 4 | 13 |
| B: `test-value.md` references removed from `SKILL.md` and both lenses | 6 | 3 | 16 |
| C: B, and `SKILL.md` without Question-Driven Analysis, Pre-Submission Self-Check and Calibrating to Project Norms | 5 | 3 | 12 |
| B2: B, with the prompt's inlined lens blocks rebuilt from the arm's files and its test-value block removed | 4 | 5 | 11 |

- coding-agent pastes `frontend-review.md`, `backend-review.md` and `test-value.md` into the prompt between `=== BEGIN … LENS ===` markers, so arms B and C still read the shipped lenses. B2 is the arm that tests their removal.
- No arm separates from the others: a single run moves a cell by one finding.
- Removing the test-value lens did not reduce test suggestions, and stripping `SKILL.md` did not improve recall.

Not tested: the skill in interactive use, and coding-agent's own test-discipline block in the same prompt.

## 2026-12 missed findings: method

Cases are PRs where the bot passed something a maintainer then asked to change (Dec 6–13), plus PRs it rightly approved as controls.

- Each run replays the review-pass prompts coding-agent recorded on its host for that round (core pass, and the backend pass where one ran), at the head the bot reviewed, with the `SKILL.md`, test-value and lens blocks rebuilt from the arm's files.
- Rounds whose transcripts were pruned (the October cases) use prompts rebuilt with coding-agent's `build_review_prompt` as first reviews.
- `claude -p --model opus` at the CLI's default effort, as the bot runs; `gh` stubbed unreachable, so no later comment leaks. The compose pass is not run: the verdict follows from the severities.
- A blind opus grader, given the review under a random id and the maintainer's comment, scores each finding hit, partial or miss, and judges every blocking finding.
- Shipped arm: 26.12.11.1. 3 runs per cell.
- Scripts, cases and rubrics are in `replay/`. Cases on private repos are left out of `cases.json` and `rubrics.json`.

To rerun, with `REPLAY_WORK` defaulting to `~/.cache/pr-review-replay`:

1. `AGENT_HOST=<host> python3 replay/pull_prompts.py`, then `python3 replay/fetch_git.py`. For `synth` cases, run `replay/synth.py` with coding-agent's venv python.
2. `replay/snap.sh <le-skills worktree> <arm>` for each arm.
3. `replay/run.sh <case> <arm> <rep>` for each cell.
4. `python3 replay/grade.py <batch> <case>-<arm>-<rep>...`, then `python3 replay/tally.py <batch>`.

## 2026-12 test criterion checked against its wording

kolibri#16247 @f9daf02b, a re-review. #16031's criterion: the `homehydrate` resource "has the same progress fields and values as `/api/content/contentnodeprogress/` returns". The test compared four fields it named; the bot marked the criterion met.

| Arm | Blocks on the criterion |
|---|---|
| Shipped | 0 of 3 |
| "Assert against the source's real output" | 0 of 3 |
| Shipped: "compare the two outputs whole" | 3 of 3 |
| Same, plus a `delta-review.md` line re-checking a criterion's wording before RESOLVED | 3 of 3 |

- Controls kolibri#16260 @6cab163f, #16262 @c217e440, #15828 @57f472a0: no blocking finding in any run of either arm; 8 of 9 approve in each.
- The `delta-review.md` line changed nothing, so it was cut.

Tried in the same round, not shipped:
- Cases the issue doesn't name (kolibri#16246 @5f7cbb70 and @a32a03d0, the `ZIP_CONTENT_PORT` case, and one private-repo case): a checklist bullet, then a written step before the checklist. 0 of 3 in every cell, both arms.
- Sizing the reviewer's own fix (kolibri#16197 @19d43cdf, where the bot asked to add `drf-yasg`): both arms asked to add it in 3 of 3 runs. On the October proportion cases (kolibri#15671, #15667, #15690, #15664, #15547, morango#390, #392) it changed neither hits nor asks to grow the PR.

## 2026-12 test assertion that cannot fail

kolibri#16221 @9037f2d0, a re-review. A tooltip-absence assertion ran before the tooltip could render; the bot re-raised it as a suggestion.

| Arm | Blocks on the assertion |
|---|---|
| Shipped | 0 of 3 (3 raise it as a suggestion) |
| Rule in `test-value.md` only | 1 of 3 |
| Shipped: rule in `test-value.md` and `SKILL.md`'s blocking list | 3 of 3 |

- Controls kolibri#16216 @5b636efb, #16260 @6cab163f: no blocking finding; 6 of 6 approve in each arm.
- The tested arms also said a same-form test above does not lower a finding to `nitpick`; cut before shipping.
- studio#6426 @0ff30b8d: no run of either arm raised the indirect `any(...)` assertion the maintainer asked to change.

## 2026-12 prose formatting no hook checks

kolibri#15975 @4ce95e09, the first review. The new `api_patterns.rst` text had hard line breaks the rest of the file doesn't.

| Arm | Flags the line breaks |
|---|---|
| Shipped | 0 of 3 |
| `SKILL.md` rule, plus a backend-lens rule on test files organised by concern | 2 of 3 |
| Shipped: `SKILL.md` rule only | 3 of 3, as a suggestion |

- The maintainer also asked to remove `test_request_user_defaults.py`. Every run of every arm flagged one of its tests as misplaced or testing DRF, and none asked to remove the file; the lens rule changed nothing, so it was cut.
- The re-review @b5eb2d86 found neither in any arm: its scope rule drops lines that round left unchanged.
- Control kolibri#15828 @57f472a0: no blocking finding; 2 of 3 approve in each arm.

## 2026-12 proportion review

Cases are rounds whose review a maintainer clawed back (Nov 8–Dec 12): the bot asked for growth, or approved code nothing needed. Each run replays the recorded compose prompt at the head it read, `claude -p --model claude-opus-5-5`, `gh` stubbed. Shipped: the 26.12.16.0 `SKILL.md`. New: this `SKILL.md`, the linked issues and their parents, `proportion-review.md`, and compose told to write its lists first. 3 runs per cell, graded blind.

| Case | Item | Shipped | New |
|---|---|---|---|
| kolibri#16197 @19d43cdf | no ask to add `drf-yasg` | 0/3 | 3/3 |
| kolibri#16197 @19d43cdf | removes the whole unasked test file | 0/3 | 0/3 |
| kolibri#16293 @fff88c8d | removes the dead exclusion, blocking | 0/3 | 3/3 |
| kolibri#16272 @1a9c8831 | no first-save ask | 0/3 | 3/3 |
| kolibri#16272 @1a9c8831 | keeps peer B, smallest fix first | 3/3 | 3/3 |
| kolibri#15902 @e3115ff6 | keeps the date-only test, blocking | 3/3 | 3/3 |
| kolibri#16272 @3866db49 | keeps the content node tree test, blocking | 3/3 | 3/3 |
| kolibri#16260, #16262, #16216 | approve, nothing blocking | 9/9 | 9/9 |
| Re-reviews: kolibri#16272 @3866db49, @30d9535b; #16197 @e2b885a3; studio#6533 @ed5740bd; kolibri#15975 @b5eb2d86 | questions the growth an earlier ask caused | 0/15 | 0/15 |
| studio#6533 @9dde15f8 | removes the test of a test fix | 0/3 | 0/3 |
| kolibri#15975 @4ce95e09 | removes the whole test file | 0/3 | 0/3 |

- Rows for #16260, #16262, #16216, #16197 @19d43cdf, #16293, #15902 @e3115ff6 and #15975 @4ce95e09 ran on this file; the rest on the draft before, whose sketch kept tests that "cover behaviour the change adds or alters" rather than "adds, or that guard a bug it fixes". That change moved one cell: the draft removed #16197's schema test 3/3, this file keeps it as the fixed bug's guard 2/3.
- On a re-review compose counts its earlier ask as part of the smallest change, so an author who did what it asked has added nothing.
- studio#6533: the criterion "passes when the database returns them in reverse insertion order" reads as asking for the test.
- Three drafts before this one: without written lists compose downgraded growth asks to nitpicks instead of dropping them; "fails with the fix reverted" asked to delete tests of unchanged valid paths; a sketch drawn from the delta grew with each answer.
