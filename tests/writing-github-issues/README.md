# Writing-github-issues replays

## 2026-12 validating-an-issue.md

coding-agent's draft triage prompt, without (control) and with `validating-an-issue.md`, on 10 kolibri bot drafts (#15708, #15938, #15954, #15995, #16039, #16059, #16065, #16100, #16141, #16158). Each run started from a detached checkout at the filing commit, with a `gh` wrapper hiding later issues and PRs. Reps 2–4 per arm were graded blind against a per-case key of what the filed issue lacked.

| | MEETS | PARTIAL | MISSES |
|---|---|---|---|
| Control | 0/30 | 0 | 30 |
| With checks | 22/30 | 1 | 7 |

- 3/3 with the checks, 0/3 without: #15708, #15938, #15995, #16100, #16141, #16158.
- #16059: two meet; one is partial on a release-branch claim.
- #16039: two meet; one deleted the draft because the fixture lacked `release-v0.20.x`, where the stopping controls live.
- Both arms miss #16065 (no QTI spec digest: the Context check never fires on it) and #15954 (an unworked issue changing the same field goes unnamed).
- Cost per run: control 65–80k tokens, about 1 minute; with checks 105–160k tokens, 4–14 minutes.
- #15938: the triage prompt's "block only on worked issues" overrode the Context check in 6 of 6 runs. With a hard-dependency rule added, 3 of 3 runs set `blocked_by: learningequality/kolibri-library#33`.
- Leaks: three runs saw later state (a title search, a `--jq` PR listing, a fresh clone of a live branch); each says it ignored it.

## 2026-12 scope guard

A survey of Kolibri's contribution pool found about half of 56 recent issues scoped to one site of a wider flaw. Replayed four of the findings headless as `claude -p --model opus` in Kolibri at the commit each was found on, with issues filed after it hidden. Each drafted one issue to `ISSUE.md`. 5 reps per cell; a blind opus reader judged whether each draft reached the scope the issue should have had.

| Finding (what the right scope was) | No skill | Previous skill | Shipped |
|---|---|---|---|
| kolibri#16039 popover outside-click (other components share the listener) | 0 | 0 | 5 |
| kolibri#16050 side-panel focus wrap (bug is in the design system's `KFocusTrap`) | 0 | 0 | 5 |
| kolibri#16094 Learn loaders (same flaw as kolibri#15987) | 0 | 1 | 2 |
| kolibri#16100 duplicate group assignment (kolibri#15870 covers the code) | 0 | 0 | 0 |

- kolibri#16094: shipped drafts call kolibri#15987 the same flaw but keep their own scope.
- kolibri#16100: every shipped run searched open issues by the error's words; kolibri#15870's title shares none, so none found it.
- A variant that told the drafter to search issues by the code involved and to treat an open issue for the same flaw as covering scored 9 of 20 against the shipped wording's 12, and found kolibri#15870 in none.
- Shipped drafts cost $0.50 against $0.38, and the design-system drafts ran about 20% longer.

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
