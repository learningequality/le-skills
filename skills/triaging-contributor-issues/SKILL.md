---
name: triaging-contributor-issues
description: Use when looking for issues community contributors could take, deciding whether an issue should be a good first issue or help wanted, labelling or rewriting one for contributors, refilling the contribution pool, checking whether held candidates are unblocked, or updating the Community Contributor Issue Backlog project on Learning Equality repositories.
allowed-tools: Bash(gh-set-project-item:*), Bash(gh-add-blocked-by:*)
---

# Triaging contributor issues

## The labels

| Label | Who can take it with `/assign` |
|---|---|
| `good first issue` | Anyone. The automation adds `help wanted` itself. |
| `help wanted` alone | Contributors with 3 or more merged pull requests in the organization |

The automation also:

- writes the "open for contribution" header (`<!---HEADER START-->` to `<!---HEADER END-->`) from the labels, so a rewritten body leaves that block out
- posts the guidance comment, and adds `community-contribution-in-progress` on assignment
- closes a contributor's pull request when its linked issue is not assigned to them

## The project

The org project titled Community Contributor Issue Backlog is the record of the pool. Every issue you vet goes into it, whatever the verdict. Its number:

```
gh project list --owner learningequality --limit 100 --format json --jq '.projects[] | select(.title == "Community Contributor Issue Backlog") | .number'
```

| Field | Options |
|---|---|
| Status | Candidate (fit, not labelled) · Needs decision (a maintainer must decide something first) · Needs rewrite · Open (labelled) · Done (set by the project when the issue closes) |
| Track | GFI · HW |
| Reason | Mechanical (one edit repeated across files) · Copy a sibling (an existing sibling already does it right) · Contained fix (one place) · Named refactor (the body names the target shape) · Tests only |

- `gh-set-project-item learningequality/<number> <issue-ref> Status=Open Track=GFI "Reason=Copy a sibling"` adds the issue if it is missing and sets the fields.
- Held is not a field. A candidate waiting on other work is blocked by that work's issue: `gh-add-blocked-by <blocked> <blocker>`. For an open pull request, the blocker is the issue it closes.
- New sub-issues of an item are added automatically, without a Track. Set one when you vet them.
- Issues assigned to rtibblesbot stay out of the project.

## Candidates

- Project items at Candidate or Needs rewrite whose blockers have all closed.
- Open issues that are unassigned, have no open pull request, are on no release milestone, and carry neither `Feature` nor `TODO: needs decisions`.

## Vetting

Run validating-an-issue on each candidate. Its Scope check decides whether the issue widens, merges into another, or stays a point fix. Its Overlap check decides the blockers. A pull request into a release branch does not overlap work on develop.

Then the track:

- **Neither track:** security (an advisory, never a public issue). An issue waiting on a maintainer's decision. Work that needs close reading of a spec, a custom lint rule, i18n or RTL experience, or data or accounts contributors cannot get, unless the issue carries what that work needs.
- **Not GFI:** a new or changed user-visible string.
- rtibblesbot does not start a blocked issue, so an issue overlapping its open pull requests can still be assigned to it, blocked by the issues those pull requests close.

The target branch is `develop` on Kolibri and `hotfixes` on Studio.

## Rewriting

A body ready for contributors names the function or layer to change, what to leave alone, and an existing test to copy, by name. A body missing any of the three needs a rewrite, however clear its outcome.

Rewrite through writing-github-issues, on the Technical task template.

If the issue is assigned and has an open pull request, also comment on the issue with what changed, and request changes on the pull request, pointing at the new body.

## Approval

Before changing anything on GitHub, show the batch: for each candidate, its track and reason, its blockers, the open pull requests it overlaps, and the rewrite it needs. Label, edit, link and set fields only for the candidates the maintainer approves.

Labelling assigns no one. Contributors take labelled issues with `/assign`, including anyone who asked for the issue before it was labelled.
