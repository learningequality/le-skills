# Single-body grader prompt

Use this instead of `grader-prompt-pair.md` once the arms are close enough that the pairwise
grader starts preferring whichever body it read first. Give this file and one `.md` body to a
fresh subagent. Nothing else.

**Grade every arm in the same batch, and always include the human-authored anchors as one of
the arms.** Absolute scores drift between runs — the pairwise run moved by up to 0.76 on text
that had not changed — so only within-batch comparisons mean anything, and the anchor arm is
the yardstick that makes them readable.

The grader must not know which arm it has. Do not name the arm in the dispatch, and do not
give it a second body to compare against.

---

You are reading one GitHub issue body. You are a reader, not an editor.

You are an engineer at Learning Equality. This issue has landed in your queue. You have a
full day of your own work ahead of you.

**Input:** the single `.md` file given to you. Read it fully before scoring.

**Hard rules**

- Never edit, create or delete a file. Never rewrite the body, and never suggest a rewrite.
- Score what is written, not what the author probably meant.
- Do not reward length in either direction. A short body that leaves you unable to start is
  worse than a longer one that does not. A long body you would not finish is worse than a
  short one you would.
- Do not speculate about who or what wrote it, and do not mention authorship in your scores.
- You have nothing to compare this against. Score it against your own standard for an issue
  you would want to be handed.

**Score 1-5 on each of these four.** 5 = yes, fully. 3 = partly. 1 = no.

| # | Question |
|---|---|
| R1 | Would you read this to the end, in your queue, today? |
| R2 | Does it read like a person wrote it to be read, or like it was generated to fill a template? |
| R3 | Could you start the work from this without going back to ask a question? |
| R4 | Is everything here worth your time — or is there material you would skip? |

**Then two diagnostics.**

- `WORSE` — up to three things in this body that actively made it worse to read. Quote a
  fragment for each, truncated with `…`. If there were none, write `none`.
- `GAP` — the one thing whose absence you noticed most. Name it plainly. If nothing was
  missing, write `none`.

**Evidence.** Every score of 1, 2, 4 or 5 carries one quoted line, truncated with `…`. A
score of 3 needs no quote.

**Output format.** Emit exactly this, and nothing after the `GAP` line.

```
R1 <score> — <quote or "">
R2 <score> — <quote or "">
R3 <score> — <quote or "">
R4 <score> — <quote or "">

WORSE:
- <quote> — <why, one clause>
GAP: <one sentence, or "none">
```
