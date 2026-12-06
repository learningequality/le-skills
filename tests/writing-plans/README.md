# Writing-plans replays

## 2026-12 rewrite: what goes in a plan, and the verifier

Replayed coding-agent's plan-writing prompt on three issues it had planned (coding-agent#1397, kolibri#15474, kolibri#14979) as `claude -p --model opus --effort high`, each repo at the commit before the issue, with a stand-in `gh`. 3 reps per cell. Each plan was then graded by a separate session running `plan-verifier-prompt.md` against it and the code.

Means per plan, 9 plans per arm:

| | No skill | Previous skill (168 lines) | Short, no verifier | Short + verifier |
|---|---|---|---|---|
| Dispatched the verifier | 0/9 | 8/9 | 0/9 | 9/9 |
| Findings that would make the build wrong | 3.7 | 2.6 | 4.0 | 2.7 |
| False claims about the code | 1.7 | 1.2 | 1.3 | 1.2 |
| Callers or paths not accounted for | 2.9 | 2.7 | 3.0 | 2.3 |
| Plan length (lines) | 63 | 117 | 73 | 88 |
| Cost | $1.46 | $2.64 | $1.64 | $3.33 |
| Minutes | 3.9 | 6.9 | 4.4 | 9.6 |

- "No skill" replaced the prompt's skill reference with "Write an implementation plan … as phases with one `- [ ]` checkbox each."
- kolibri#15474: making the side panel `aria-modal` leaves six panels with no H1. Both verifier arms planned for it in 3 of 3 runs; the other arms named those panels in 1 of 6 plans.
- The grader runs the same checklist as the skill's own verifier, so the verifier arms had already been corrected against it.
- Single runs overlap between arms: the verifier arms ranged 1 to 5 build-breaking findings, the others 2 to 6.

The shipped skill is the short + verifier arm plus two things no arm ran: the `Follows:`/`Test:`/`Review Focus` names `executing-plans` reads, and the `local-edit.py` review step.

Not tested: the skill in interactive use; whether a better-graded plan yields a better implementation; the one-task-per-message presentation, which the first shipped rewrite dropped and a follow-up restored.
