# GREEN run records (Task 7)

Primary evidence for `../results-green.md`. Same layout and rationale as
`../baseline-runs/`: the runs were produced in a session-scoped scratch directory that does
not survive the session, so the per-item tables are archived here.

`<scenario-id>/rep<n>/grade.md` — the grader subagent's per-item verdict table, scored
against the same rubric as the matching baseline run. **Compare these against
`../baseline-runs/<scenario-id>/rep<n>/grade.md` item by item.** Totals are not comparable
across phases: denominators shift as `NA` calls change with what each run produced.

Not archived: the produced `.vue` files. Any claim in `results-green.md` that rests on
reading them — which component a run used, how it worked around a gap, whether it wrote a
sibling strings module — is attestation, not re-checkable from the repo.

Also not measured here: skill discovery. Every run was handed `SKILL.md`'s path, so
invocation is 16/16 by construction. Nothing in these tables says whether the frontmatter
description would trigger on its own.
