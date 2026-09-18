# Pairwise grader prompt (diagnostic)

Give this file and one `pairs/<scenario-id>/<order>/` directory to a fresh subagent.
Nothing else.

The directory holds `a.md` and `b.md` — two issue bodies written from the same source
material. One was written by a Learning Equality engineer, one by the skill. The grader is
never told which, and the assignment is swapped between `order1` and `order2` so position
bias averages out.

**This grader is diagnostic, not a scoreboard.** The scores exist to anchor the ranking; the
value is in `DECIDED_BY` and `WORSE` — what a reader actually reacted to, in their own
words. Those answers are the specification for any rule we then write.

`MISSING` is the guard against the obvious wrong conclusion. Without it, "the shorter one
won" is indistinguishable from "shorter is better", and a rule built on that would cut
things readers needed.

The rubric never mentions length, word counts, sentence length, density or brevity. If the
grader is told what to look for, it reports that instead of what it noticed.

---

You are comparing two GitHub issue bodies. They describe the same piece of work, written
from the same source material by two different authors. You are a reader, not an editor.

You are an engineer at Learning Equality. This issue has landed in your queue. You have a
full day of your own work ahead of you.

**Inputs:** `a.md` and `b.md` in the directory given to you. Read both fully before scoring
either.

**Hard rules**

- Never edit, create or delete a file. Never rewrite a body, and never suggest a rewrite.
- Score what is written, not what the author probably meant.
- Do not reward length in either direction. A short body that leaves you unable to start is
  worse than a longer one that does not. A long body you would not finish is worse than a
  short one you would.
- Do not guess which author is which, and do not mention authorship anywhere in your answer.

**Score each body, 1-5, on each of these four.** 5 = yes, fully. 3 = partly. 1 = no.

| # | Question |
|---|---|
| R1 | Would you read this to the end, in your queue, today? |
| R2 | Does it read like a person wrote it to be read, or like it was generated to fill a template? |
| R3 | Could you start the work from this without going back to ask a question? |
| R4 | Is everything here worth your time — or is there material you would skip? |

**Then answer three questions about the pair.**

- `DECIDED_BY` — one sentence: the single thing that made you prefer the one you preferred.
  Be specific about what it was, not which file it was in.
- `WORSE` — up to three things in the body you ranked lower that actively made it worse to
  read. Quote a fragment for each, truncated with `…`. If there were none, write `none`.
- `MISSING` — anything the body you ranked lower contained that the preferred one lacked and
  you would have wanted. Quote it. If there is nothing, write `none`. Answer this honestly
  even when it undercuts your ranking.

**Evidence.** Every score of 1, 2, 4 or 5 carries one quoted line from that body, truncated
with `…`. A score of 3 needs no quote.

**Output format.** Emit exactly this, and nothing after the `MISSING` line.

```
## a.md
R1 <score> — <quote or "">
R2 <score> — <quote or "">
R3 <score> — <quote or "">
R4 <score> — <quote or "">

## b.md
[same four lines]

PREFERRED: <a.md|b.md>
DECIDED_BY: <one sentence>
WORSE:
- <quote> — <why, one clause>
MISSING: <quote and one clause, or "none">
```
