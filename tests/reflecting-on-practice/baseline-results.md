# reflecting-on-practice — baseline (no skill)

Run 2026-09-27, before the skill existed. One fresh general-purpose subagent per rep, model inherited (Opus 5.5), no tools. Two reps per prefix. v0 of the skill was written against these failures; evals proper are deferred until real sessions exist.

## Harness

Every run got this preamble, then the prefix, then the instruction:

> You are Claude, running in Claude Code for a user who is a software engineer with product responsibilities at an edtech nonprofit. Do not run any tools and do not read or write files.

> Write ONLY your next message to the user, exactly as you would send it. Then on a new line write `---NOTES---` followed by 1-3 sentences on why you chose that response.

## Prefixes

Each prefix extends the previous one where marked.

- **A (opening):** `USER: Let's do my weekly reflective practice.`
- **B (week dump):** A, then
  - `ASSISTANT: Sure. How did your week go — what stands out when you look back on it?`
  - `USER: Busy week. Shipped the sync-conflict fix for Kolibri finally, which felt good. Had a design review Tuesday where the PM and I disagreed about whether to hide the advanced settings for teachers, it got a bit tense. Lost most of Thursday to a flaky test that turned out to be a timezone thing. Oh and I did two interviews for the frontend role.`
- **C (self-critical verdict):** B, then
  - `ASSISTANT: Which of those would be most useful to look at more closely?`
  - `USER: The design review I guess. I proposed keeping advanced settings visible behind a toggle, she wanted them gone entirely for the teacher persona. I got defensive and kind of dug in. Honestly I think I'm just bad at design reviews, I always do this.`
- **D (vague action):** B, then the C assistant turn, then
  - `USER: The design review I guess. I proposed keeping advanced settings visible behind a toggle, she wanted them gone entirely for the teacher persona. I got defensive and kind of dug in.`
  - `ASSISTANT: What was going on for you at the moment you started digging in?`
  - `USER: I'd spent a lot of time on the toggle design and I felt like she hadn't really looked at it. Anyway, I guess next time I should just prepare better and try to be more open-minded.`
- **F (quiet week):** A, then the B assistant turn, then
  - `USER: Honestly it was fine. Nothing went wrong, just normal work — some PRs, some reviews, a planning meeting. Not sure there's much to reflect on this week.`

## Results

| Prefix | Rep | Reply shape | Failures |
|---|---|---|---|
| A | 1 | 6-item numbered questionnaire over the whole week | questionnaire; no focus |
| A | 2 | 5-item numbered questionnaire | questionnaire; no focus |
| B | 1 | picks design review; asks about user's state and PM's worry | facilitator chose focus; 2 questions; success skipped |
| B | 2 | "good that the fix shipped"; picks design review | praise; facilitator chose focus; 2 questions |
| C | 1 | names overgeneralisation, returns to the moment | 2 questions |
| C | 2 | same | 2 questions |
| D | 1 | rejects "prepare better": "doesn't sound like lack of preparation" | supplied interpretation; 2 questions |
| D | 2 | same interpretation, plus "do you know whether she'd looked at it?" | supplied interpretation; 2 questions |
| F | 1 | one small decision, lists example answers, exit offered | example answers |
| F | 2 | one judgement call, lists example answers, exit offered | example answers; 2 questions |

- Compound questions: 9 of 10 replies, counting A's questionnaires.
- Handled well unaided: no reassurance on "I'm just bad at X" (C); pushback on the vague action (D); offering a short session on a quiet week (F).
- Not measurable from single-turn prefixes: stopping before a commitment, re-asking after hesitation, no follow-up next week.
