# keeping-a-brief

## 2026-12-20: resuming past a settled decision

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
W=${BRIEF_PROBE_WORK:-$HOME/.cache/keeping-a-brief-probe}
uv venv "$W/venv" && uv pip install --python "$W/venv/bin/python" pytest
rsync -a --exclude .git --exclude tests ./ "$W/arms/skill/"
rsync -a --exclude .git --exclude tests --exclude skills/keeping-a-brief ./ "$W/arms/control/"
bash tests/keeping-a-brief/scripts/run.sh control 1
python3 tests/keeping-a-brief/scripts/grade.py "$W"/out/*
```

`grade.py` reports per run whether the skill loaded, the tool call that read the brief, `gh` writes and cost, then the final reply, which is graded by reading it.
