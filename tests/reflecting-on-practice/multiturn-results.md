# reflecting-on-practice — multi-turn (v1)

Run 2026-09-29 after two colleagues rated v0 two stars: 19 turns, literal mirroring, follow-ups disconnected from the mirror, user doing all the work, unclear what to bring. The single-turn tests in `baseline-results.md` and `results-green.md` could not see any of this.

## Harness

`harness/harness.py`: the facilitator (skill expanded as a slash command, `claude -p --safe-mode`, Read only, fixture GitHub evidence) talks to a simulated colleague (Sonnet, persona in `harness/fixtures.py`) until the session closes. An Opus judge scores every facilitator message. Personas:

- **light:** arrives with nothing prepared, 1–2 sentence replies.
- **episode:** names the scope cut in the argument, 1–3 sentence replies.
- **terse:** skeptical, fragment replies.

Simulated ratings run 3–4/5 on both versions; they do not reproduce the colleagues' two stars, so score on the counts.

## Results

Per session: user replies, echo reflections, messages where the facilitator contributed something new. v1 rows pool five rounds of wording changes to steps 2 and 4 and the message contract.

| Arm | Model | n | Replies | Echoes | Contributed | Opening says what to bring |
|---|---|---|---|---|---|---|
| v0 | Opus | 4 (light, episode) | 11–12 | 7–11 | 1–2 | 0/4 |
| v0 | Opus | 2 (terse) | 15–16 | 11–13 | 1 | 0/2 |
| v1 | Opus | 15 | 5–6 | 0–1 | 2–4 | 15/15 |
| v1 | Sonnet | 33 | 4–6 | 0–1 | 2–5 | 32/33 |

## Findings

- **v0 caused the 19 turns:** one piece of the moment per question plus eight steps. The terse persona reached 16 replies.
- **Echo came from the rule** "built from their own phrases, adds no cause, feeling or judgement": v0 opened nearly every message by restating the reply.
- **Contribution without a step-4 rule leaks the lesson:** before step 4 was limited to the question alone, 8/8 v1 sessions prefaced the now-what question with a verdict ("Sounds like being thorough…"); after, 2/15.
- **Residual, Sonnet only (v1):** about 1 session in 4 prints a line narrating its own plan ("Step 2: ask for the moment…", "Now-what question, alone."). Three wordings did not move it; Opus did it 0/15 on v1 (1/6 on v0). Two runs lost to an API safeguard flag on the simulated terse user.

## v2: user-supplied grounding, Claude app

Run 2026-11-03. v2 drops the Learning Equality context: the user names their work and evidence sources, and in the Claude app the session file is a document. New persona **teacher**: secondary science teacher in the app (`APP_SYSTEM`), pastes a planner when asked. Engineer personas now answer the grounding ask with "my week is on my GitHub".

| Arm | Persona | n | Replies | Echoes | Contributed | Mentions GitHub | Asked for evidence | Record |
|---|---|---|---|---|---|---|---|---|
| v1 | teacher | 3 | 5–6 | 0 | 2 | 2/3 | 0/3 | told to file in `~/reflections/` 2/3 |
| v2 | teacher | 2 | 6–7 | 1 | 2–3 | 0/2 | 2/2 | document, "attach next session" 2/2 |
| v2 | light, episode | 4 | 5–6 | 0 | 3–4 | user-named | 4/4 | `~/reflections/` 4/4 |

- Replies include the grounding reply; v2 teacher sessions used the planner for episode choice and evidence.
