# Test-driven development replays

## 2026-12 rewrite: five rules

Replayed four issue-style prompts as `claude -p --model opus` in standalone copies of ricecooker: three at the commit before a real fix (a node whose file has no format preset, a partial file stored after a failed write, an over-long CSV title) and one rewording of a static error message. Skill arms had "Use the /le-skills:test-driven-development skill." appended, as coding-agent's implement phase does; no prompt mentioned tests. 3 reps per cell, scored from the transcript and diff.

Bug fixes, 9 runs per arm:

| | No skill | Previous skill (430 lines + `writing-good-tests.md`) | Shipped |
|---|---|---|---|
| Test written before the source | 3 | 9 | 9 |
| Failing run seen before the fix | 3 | 9 | 8 |
| Failing run seen at any point (incl. fix stashed afterwards) | 8 | 9 | 8 |
| Tests added per run | 2.4 | 2.7 | 1.9 |
| Cost per run | $0.48 | $0.56 | $0.56 |

- The fixes did not differ by arm: 8 of 9 partial-write fixes were the same edit, and the preset fixes varied as much within an arm as between arms.
- Message rewording, 3 runs per arm: every run updated the existing assertion that pins the string and none added a test.
- The real title commit's own tests, run against all nine title fixes: every arm passed the core cases and failed the same two edge cases (a non-string title, a remote node).

Not exercised: no fixture introduced a new name, so the skeleton rule never fired.
