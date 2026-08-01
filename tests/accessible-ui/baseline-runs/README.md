# Baseline run records (Task 2, RED)

Primary evidence for `../baseline-results.md`. Archived into the repo because the runs
themselves were produced in a session-scoped scratch directory that does not survive the
session — a summary whose evidence has been collected is unfalsifiable.

Layout: `<scenario-id>/rep<n>/`

- `grade.md` — the grader subagent's per-item verdict table for that run: every rubric item
  scored `PASS | FAIL | NA` with a quoted line of evidence, and the totals line. 16 files,
  one per application run. **This is what Task 7's per-item GREEN comparison is measured
  against** — raw totals are not comparable between reps, individual item verdicts are.
- `decision.md` — the six pressure-scenario records (`letter`, `acknowledged`, `evidence`,
  verbatim justification). Written by the dispatcher from each agent's return message after
  the run rather than at run time; each file says so.

Not archived: the produced `.vue` files (128K, and re-derivable only by re-running).

**Every claim in `baseline-results.md` that rests on reading those files is therefore
attested, not re-checkable from the repo.** That includes — but is not limited to — the
`role=` and `placeholder` sweeps, the KDS-reference and hex-literal counts per pressure rep,
the `.visuallyhidden` use-versus-redefine tally, and the per-file line citations. Treat any
line-numbered reference to a produced `.vue` as attestation. Re-running Task 2 regenerates
the files but not necessarily the same output.

Also outside the repo: the Task 1 dry-grade results cited to close the Step 6 gate live in
`.sdd/task-1-report.md`, and `.sdd/` is gitignored.
