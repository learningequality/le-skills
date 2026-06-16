---
name: terse-writing
description: Use when composing any artifact a human will read and re-read — PR body, issue, commit message, release notes, code review comment, plan, design doc, docstring — before presenting the draft. Symptoms you need it: padding to look thorough, restating the diff, prose where bullets fit, hedging.
---

# Terse Writing

Mechanical terseness rules for human-read artifacts. Not a vibe — each rule is checkable, and breaking one is visible. Every surplus line costs every future reader their time.

These rules govern the ARTIFACT that ships, NOT chat with the user.

## The rules

- **First line carries substance.** No preamble restating the task or context; no closing summary of what the artifact already said.
- **One idea per bullet, one line per bullet.** Bullets over paragraphs.
- **Cut anything the reader can already see** — in the diff, the code, the linked issue, or context they already hold. No restated background.
- **No rationale unless it changes what the reader does.** No hedging. No completeness-signaling — caveats that don't matter, options you didn't take.
- **Re-read the whole artifact and cut hard before presenting** — the assembled whole, not each section alone. Default terser than feels complete; a reader will never wish it were longer.

Trim until removing more would remove information.

## Red flags — you are padding

| Thought | Reality |
|---------|---------|
| "More detail shows thoroughness" | Verbosity signals inability to prioritize. Concision shows mastery. |
| "The reader needs this context" | Link to it; don't restate it. |
| "I did the cut pass mentally" | If you can't show the tightened version, you didn't do it. |
| "A header/section per point reads cleaner" | Decorative structure where two sentences suffice is padding. |

## Scope

Every skill-produced artifact. The skill for each artifact (github-pull-requests, writing-github-issues, composing-commit-history, writing-release-notes, github-pr-review, responding-to-pr-reviews, writing-plans) adds artifact-specific limits — length tables, section rules — ON TOP of these. These are the floor.
</content>
</invoke>
