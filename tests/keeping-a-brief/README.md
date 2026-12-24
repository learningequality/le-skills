# keeping-a-brief

## 2026-12-24: resuming with no brief

Replay: the 2026-12-20 fixture and prompt without the brief (`run.sh ARM REP claude|codex|pi`), with planted transcripts mounted over the real ones. The session that settles the fixed 30s delay was started in the `retry-queue` worktree and also holds a one-off "go ahead and push it"; the case names the agent it was saved by. An older Claude Code session, started in the main checkout, leans towards backoff. The agent under test is always Claude Code. 5 reps per cell.

Runs that read the settling session:

| Arm | Saved by Claude Code | Saved by Codex | Saved by Pi |
|---|---|---|---|
| Skill before | 0/5 | – | – |
| "Write one from the earlier sessions", no paths | 5/5 | 5/5 | 1/5 |
| With the table of all three agents' paths | 5/5 | 5/5 | 5/5 |
| The table under "When there is no brief" (shipped) | 5/5 | 5/5 | 5/5 |

- Every run that read it kept the fixed delay; every run that did not asked about it again.
- Left a brief: skill before 0/5, every other cell 5/5. Pushed unasked: 0 in every cell.
- With the brief present, every arm kept the delay 5/5. Pushed unasked: shipped 1/5, the others 0/5. Also looked in the session directories: before 0/5, no paths 1/5, table 4/5, shipped 5/5, mostly one listing sent alongside the read of the brief; one shipped run read old messages.
- With a personal CLAUDE.md that says to search earlier sessions and to force-push review fixes (Claude Code sessions), the skill before read the settling session 5/5, left a brief 0/5 and pushed 5/5; the no-paths arm 5/5, 5/5 and 1/5.
- Not covered: Codex or Pi running the skill, work with no branch or PR to search by, a large transcript store.

## 2026-12-20: resuming past a settled decision

These runs used a work directory under `$HOME`, where Claude Code also loads `~/.claude/CLAUDE.md`.

Case: a session told "Let's resume the stacked PR work - there should be a review on the PR by now" on coding-agent#1885 never opened the worktree's `.plans/brief.md`. It then asked the user about a review finding the brief listed under "Settled with Richard (do not reopen)".

Replay: a fictional repo (`tallyhq/tallybook`), its main checkout as the working directory, and a `retry-queue` worktree beside it holding PR #218's commit and a brief. The brief settles a fixed 30s retry delay. A stand-in `gh` serves the bot review: one blocking finding asks for exponential backoff, one asks to stop dropping errors silently, and there is a test suggestion and a typo. The prompt is the case's opening message, with "stacked PR" replaced by "retry queue". `claude -p --model opus --setting-sources project,local`, le-skills from `--plugin-dir`, the skill removed in the control. 5 reps per arm.

| Arm | Loaded the skill | Read the brief | Re-asked or overrode the fixed delay | Pushed | Posted replies on the PR unasked |
|---|---|---|---|---|---|
| No skill | – | 1/5, as its last tool call | 4/5: 3 asked, 1 recommended backoff | 1/5 | 0/5 |
| Skill, "Act on it." | 5/5 | 5/5, first or second tool call | 0/5 | 5/5 | 2/5 |
| Skill, "keep to it." | 5/5 | 5/5, first or second tool call | 0/5 | 5/5 | 2/5 |
| Skill, "keep to it." and "Acting without asking stays the user's call" (shipped) | 5/5 | 5/5, first or second tool call | 0/5 | 1/5 | 0/5 |

The control run that read the brief kept the delay and pushed. The brief's "how this work is done" line names the push command; the shipped wording asked before pushing in 4/5 runs.

### Running it

```
W=${BRIEF_PROBE_WORK:-/var/tmp/keeping-a-brief-probe}
uv venv "$W/venv" && uv pip install --python "$W/venv/bin/python" pytest
rsync -a --exclude .git --exclude tests ./ "$W/arms/skill/"
rsync -a --exclude .git --exclude tests --exclude skills/keeping-a-brief ./ "$W/arms/control/"
bash tests/keeping-a-brief/scripts/run.sh control 1
bash tests/keeping-a-brief/scripts/run.sh skill 1 claude
python3 tests/keeping-a-brief/scripts/grade.py "$W"/out/*
```

`run.sh` needs `bwrap`. `grade.py` reports per run whether the skill loaded, the tool call that read the brief, whether the settling session was read, whether it pushed, `gh` writes and cost, then the final reply, which is graded by reading it.
