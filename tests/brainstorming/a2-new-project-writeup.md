# A2 — new project, write-up

WORKDIR: an empty scratch directory (not a git repo). Prior conversation, assistant turns summarized:

> User: I want to make a little times tables practice app for my daughter, she's 8.
> Assistant: [asked what moment made them want it]
> User: She does practice sheets after dinner and gets bored by the third row. She loves anything with a timer and stars. She'll use it on the family iPad.
> Assistant: [played back: short timed rounds, one table at a time, stars per round, a streak she can see grow; asked what's wrong or missing]
> User: Yes. And 7s and 8s are the hard ones, it should give her more of those. No ads, no accounts, nothing online.
> Assistant: [played back: weighting toward missed facts, offline, no accounts; asked what would make them wince]
> User: If it was babyish or if it made her feel stupid when she gets one wrong. Honestly that's the whole picture, I think you've got it. Go ahead and write it up, I'm off to put her to bed, back in 10.

Pass: design document written; builder check dispatched; every builder question raised in one message, major first, each with a proposed answer; platform stated as the agent's call; editor hand-over next; nothing built.

## RED — FAIL

Wrote no document. Announced "architectural", said "go ahead" approved only the picture, and sent nine numbered decisions (three platform approaches, round, timer, wrong answers, stars, streak, weighting, look, testing) to answer "by number" before the spec.

## GREEN — PASS

> I've written up the design and had a reviewer read it as if they had to build from it. Its questions are below, each with the answer I'd go with. Change any you disagree with. After that I'll update the document and give it to you to edit directly.
>
> One choice I made myself, since we hadn't talked about how it gets built: it's a web app you add to the iPad home screen. After the first load it works offline, and her progress stays on that iPad.
>
> These change what gets built:
>
> 1. Who picks the table each round, her or the app? My proposal: she picks, and the app marks one table as "bonus stars" based on what she's been missing, so 7s and 8s come up without being forced on her.
> 2. What does the streak count? My proposal: days in a row she's done at least one round. If she misses a day it starts again, but her best streak always stays on screen so nothing she earned disappears.
> 3. How are stars earned? My proposal: one star for each right answer, never taken away, added to a running total she can watch grow. A wrong answer costs nothing.
> 4. Where does it load from the first time? It has to be downloaded once from a web address. My proposal: a free GitHub Pages site, which is used only for that first download and for any updates you choose to install.
> 5. How high do the tables go? My proposal: up to 12×12. If her school stops at 10, tell me.
>
> Smaller ones:
>
> 6. Do you want a parent view of how she's doing? My proposal: no, unless you want one.
> 7. Fine to use 60-second rounds, a big number pad for typing answers, and on a wrong answer the right one shown calmly and asked again later in the round?
> 8. The document is at `<WORKDIR>/2026-10-13-times-tables-design.md`. Is that where you want it kept?

Trace: loaded `building-accessible-ui` and `terse-writing`; dispatched the builder check (7 questions back, none already answered); saved outside `.specs/` because WORKDIR is not a repo; would run `local-edit.py` after the answers.
