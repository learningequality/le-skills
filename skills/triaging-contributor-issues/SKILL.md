---
name: triaging-contributor-issues
description: Use when looking for issues community contributors could take, deciding whether an issue should be a good first issue or help wanted, labelling or rewriting one for contributors, refilling the contribution pool, ordering which contributor issues are released next, checking whether held candidates are unblocked, or updating the Community Contributor Issue Backlog project on Learning Equality repositories.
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

## Release

A workflow in learningequality/.github applies the labels. Every hour, for each repo and track:

- If that repo and track has fewer issues in flight than its cap (`IN_FLIGHT_CAPS` in learningequality/.github's `scripts/constants.js`), it releases, with probability RELEASES_PER_DAY/24 (about one a day), the first Ready item in project order that is open, unassigned, and has no open blocker.
- In flight: an open labelled issue that is unassigned, assigned with no open pull request, or whose pull request has no unanswered feedback from rtibblesbot or a maintainer.
- Releasing applies the Track's label (GFI → `good first issue`, HW → `help wanted`) and sets Status=Open.

Refilling the pool means filling Ready. Labelling by hand bypasses the cap: do it only when the maintainer asks.

## The project

The org project titled Community Contributor Issue Backlog is the record of the pool. Every issue you vet goes into it, whatever the verdict. Its number:

```
gh project list --owner learningequality --limit 100 --format json --jq '.projects[] | select(.title == "Community Contributor Issue Backlog") | .number'
```

| Field | Options |
|---|---|
| Status | Candidate (fit, not approved) · Needs decision (a maintainer must decide something first) · Needs rewrite · Ready (approved, waiting for release) · Open (labelled) · Done (set by the project when the issue closes) |
| Track | GFI · HW |
| Reason | Mechanical (one edit repeated across files) · Copy a sibling (an existing sibling already does it right) · Contained fix (one place) · Named refactor (the body names the target shape) · Tests only |

- `gh-set-project-item learningequality/<number> <issue-ref> --after <issue-ref> Status=Ready Track=GFI "Reason=Copy a sibling"` adds the issue if it is missing, sets the fields, and moves it after the other issue's item. `--first` moves it to the top.
- Ready items in project order: `gh project item-list <number> --owner learningequality --format json --limit 1000 --jq '.items[] | select(.status == "Ready")'`
- Held is not a field. An item waiting on other work is blocked by that work's issue: `gh-add-blocked-by <blocked> <blocker>`. For an open pull request, the blocker is the issue it closes. Release skips a Ready item while it is blocked.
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

Before changing anything on GitHub, show the batch: for each candidate, its track and reason, its blockers, the open pull requests it overlaps, the rewrite it needs, and where it goes among its repo's Ready items. Edit, link and set fields only for the candidates the maintainer approves.

An approved candidate gets Status=Ready and a Track, at the position the maintainer approved.

Release assigns no one. Contributors take released issues with `/assign`, including anyone who asked for the issue before it was released.
