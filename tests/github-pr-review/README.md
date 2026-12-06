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
