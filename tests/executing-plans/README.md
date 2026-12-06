# Executing-plans replays

## 2026-12: dropped

Three ricecooker issues (#880 detached remote runs, #819 over-long tags, #855 XML encodings), each at the commit before its fix. One plan per issue, written with `writing-plans` and shared by both arms. Each arm then ran "Implement the plan at .plans/index.md" as `claude -p --model opus`; the skill arm added "Use the /le-skills:executing-plans skill." and the other arm's plugin had the skill removed. 3 reps per cell. A separate session reviewed each result with `github-pr-review` and ran the tests the change touched.

Means per run, 9 runs per arm:

| | Without the skill | With the skill |
|---|---|---|
| Critical findings | 0 | 0 |
| Important findings | 0.11 | 0.11 |
| Minor findings | 2.9 | 3.0 |
| Acceptance criteria met, of those checked | 4.6 of 5.0 | 4.7 of 5.0 |
| Criteria found not met | 0 | 0 |
| Diff lines | 231 | 217 |
| Tests added | 7.8 | 8.1 |
| Dispatched a final reviewer | 0/9 | 9/9 |
| Ticked the plan's checkboxes | 1/9 | 9/9 |
| Worked in a separate worktree | 0/9 | 9/9 |
| Committed anything | 0/9 | 0/9 |
| Cost | $0.86 | $1.85 |
| Minutes | 3.9 | 12.8 |

- The skill was invoked in seven pieces of the maintainer's work between 2026-11-05 and 2026-12-04, always by the model.
- Ticking checkboxes moved into `writing-plans`, since without the skill only one run ticked them.
- The first review pass read an empty diff for every skill run, because the skill had done the work in a sibling worktree. The figures above are from the second pass, run in those worktrees.

Not tested: plans longer than three tasks, runs long enough to compact, and stacked multi-PR work, which is what the skill was mostly used for.
