# Importance and Urgency

Learning Equality issues carry two org-level single-select issue fields. Set both or neither. Set them with `gh-set-issue-field <issue-ref> <field> <option>`, e.g. `gh-set-issue-field kolibri#123 Importance High`.

## Importance: value to users and the mission

| Level | Defect | Improvement |
|---|---|---|
| Critical | Data loss, security hole, or core workflow broken with no workaround | Committed deliverable (roadmap, partner, grant), or unblocks core use |
| High | Core workflow broken for some users, degraded, or with a painful workaround | Substantially improves a core workflow, or a key piece of a roadmap initiative |
| Medium | Secondary workflow, or a reasonable workaround exists | Meaningful gain to a secondary workflow, or a modest gain to a core one |
| Low | Cosmetic, edge case | Polish, nice-to-have |

A core workflow is one the product exists to support, e.g. a learner using resources or a coach assigning work in Kolibri, or publishing a channel in Studio.

## Urgency: when it needs doing

Take the first row that matches:

| Level | Rule |
|---|---|
| Urgent | In a milestone the user has named as near completion |
| High | Sub-issue of an active parent: the parent is open and another of its sub-issues is closed or has a linked PR |
| Low | Opened more than 2 years ago, and no comment in the last 12 months |
| Medium | Everything else |

Milestone due dates are not maintained, so ask the user which milestones are near completion rather than reading `due_on`.

Judge staleness by the last comment, not `updatedAt`: setting a field or label updates `updatedAt`.

## When creating an issue

Ask the user for Importance, offering the level the table suggests; between two levels, offer the higher. Derive Urgency from the rules above once the issue's parent is set.

What the user says overrides both tables. A level they state at any point, including in their approval ("P0", "urgent and critical"), is set as given, without asking again.
