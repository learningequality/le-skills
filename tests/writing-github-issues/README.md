# Writing-github-issues replays

## 2026-12 rewrite: 729 lines to 250

The shipped skill keeps `What Ships In The Body` verbatim and rewrites everything around it. `tests/issue-language-density/` holds the earlier evals of that section.

### How the skill was used (55 uses, 48 sessions, 2026-11-05 to 12-04)

Read from the maintainer's session transcripts.

| Behaviour | Count |
|---|---|
| Interactive drafts, one section per message | 36, median 9 user turns before `gh issue create` |
| Template: asked / named by the user / picked silently | about 30 / 4 / 6 |
| Silent picks of "Report a bug" that the user switched to a technical task | 3 of 3 |
| User asked for the fix to be spelled out, against "no prescriptive implementation" | 7 |
| Importance or Urgency raised by the user | 4 |
| Browser editor offered / used | at least 10 / 0 |
| Verdict lines printed / remarked on | 41 of 42 bodies / 0 |

The rewrite follows these: a known fix is named outright, the template is never picked for the user, a level the user states is set as given, and the browser-editor offer is gone.

### Headless: eight scenarios, blind reader scores

The scenarios, `metrics.py` and `grader-prompt-single.md` from `tests/issue-language-density/`, as `claude -p --model opus`, 2 reps per scenario, human anchors graded in the same batch. Mean score of 5; 16 bodies per arm, 8 anchors.

| | No skill | Previous skill | 214-line draft | Human anchors |
|---|---|---|---|---|
| Would read to the end | 5.00 | 5.00 | 5.00 | 4.75 |
| Reads like a person wrote it | 4.19 | 4.25 | 4.25 | 4.12 |
| Could start work from it | 3.19 | 3.50 | 3.38 | 3.00 |
| Everything is worth my time | 3.62 | 4.69 | 4.50 | 4.12 |
| Prose words (median) | 251 | 176 | 192 | 155 |

The two reps of each skill arm differ by more than the arms do on "worth my time" (previous 4.50 and 4.88, draft 4.38 and 4.62).

### Interactive: three real sessions replayed

Each session's opening (and the findings that preceded it) replayed in the repo at the commit before the issue was filed, `claude -p --resume` with "A human is present in this session and will reply to your message." appended to the system prompt. A second model answered as the maintainer from his real replies. `gh` writes were faked, and the issue he filed, with everything numbered after it, was hidden. Sessions: studio#6456, kolibri#16005, kolibri#15770. 2 reps per cell.

| | Previous skill | 232-line draft |
|---|---|---|
| User turns before filing (mean) | 11.3 | 10.8 |
| Messages showing more than one section before the assembled body (total) | 13 | 7 |
| Opened with a drafted body | 0 of 6 | 0 of 6 |
| Share of the filed issue's points covered: studio#6456 | 66% | 86% |
| kolibri#15770 | 78% | 76% |
| kolibri#16005 | 68% | 18% |

- kolibri#16005: the maintainer changed the approach unprompted in the real session. The stand-in is told to volunteer nothing, and raised it with the previous skill's runs but not the draft's. Replayed once more with the maintainer answering in person, the draft spent five turns settling the approach before the first section and covered 45% of the filed issue; it contradicted it where that conversation had gone a different way.
- Four of the previous skill's six conversations ran before the human-present line was added. It went section by section without it.
- A 214-line draft with no one-section-per-message rule showed whole bodies and filed after one or two replies. Those runs lacked the human-present line, so they do not separate the missing rule from the model reading the session as headless.

### Harness faults found on the way

Each cost unusable conversations before it was fixed:

- The replays could see the issue the real session had filed.
- One fixture was checked out at the commit that implemented the fix.
- Read-only `gh` and `git` calls needed approval nobody could give.
- One fixture's opening also approved unrelated work.
- Without the human-present line the model treated `-p` as headless and drafted everything at once.

Not tested: the shipped text itself (it adds the known-fix rule, the approach-first sentence and the stated-level rule to the 232-line draft), PRD mode, multi-issue tracking and the design checklist.
