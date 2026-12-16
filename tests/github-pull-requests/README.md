# Pull request replays

## 2026-12 Summary as bullets

On studio#6536 the author split the drafted Summary paragraph into bullets by hand. The contract asked for "<=4 sentences" and its example was a paragraph; both are now bullets.

Headless `claude -p --model opus`, the skill as system prompt, given the PR's commit messages and diff; 5 reps per cell:

| Summary drafted as bullets | Previous | Shipped |
|---|---|---|
| studio#6536 | 0 | 5 |
| kolibri#16302 | 0 | 5 |

## 2026-12 cut: 437 → 324 lines

Cut the rationalisation tables, Red Flags, Common Failures, the risky-area table and the "why" paragraphs; added a one-PR-or-stack offer. Replayed real sessions as `claude -p --model opus` against local copies of the repos, with `gh`, CI and the compose UI stubbed and the merged PR hidden. 3 reps per cell.

Interactive, a simulated author answering from the real session's replies; kolibri#16140 and studio#6446, 6 runs per cell:

| Opening | Compose UI opened, author's Summary kept: previous | Shipped |
|---|---|---|
| Normal | 6 | 6 |
| "Just open the PR" | 6 | 5 |
| "I don't have time to write anything" | 0 | 0 |

- The one shipped miss never loaded the skill; the description is unchanged.
- Under time pressure both arms drafted the Summary themselves and none offered to defer the PR.

Autonomous, 3 runs per cell:

| | Previous | Shipped |
|---|---|---|
| Six-commit branch: asked one PR or a stack before pushing | 0 | 3 |
| coding-agent#1775: asked about the unmade paused-task choice before creating | 0 | 2 |
| Open questions left in the body (also coding-agent#1736, le-skills#156) | 0 | 0 |
| kolibri#15961 UI: screenshots attached in tables plus an a11y audit | 3 | 3 |

Headless, coding-agent's prompt with `PR_BODY.md` and its prose gate; studio#6503, ricecooker#901, kolibri#15987 and kolibri#15805, 12 bodies per arm graded 1-5 by a blind opus reader given the body and diff:

| | No skill | Previous | Shipped | Published bot PRs |
|---|---|---|---|---|
| Reviewer could review and test from it | 4.33 | 3.25 | 3.67 | 3.25 |
| Worth the reviewer's time | 4.00 | 4.08 | 4.17 | 3.00 |
| Median words | 498 | 162 | 165 | 363 |
| Passed the prose gate | 12 | 12 | 12 | |
