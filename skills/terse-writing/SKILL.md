---
name: terse-writing
description: "Use when composing any artifact a human will read and re-read — PR body, issue, commit message, release notes, code review comment, plan, design doc, docstring, code comments — before presenting the draft. Symptoms you need it: padding to look thorough, restating the diff, prose where bullets fit, hedging."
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

## Before you present: two whole-document sweeps

The cut pass above works line by line. Two failures are properties of the whole draft — invisible line by line, so sweep for them explicitly. Skip this and the reader (and the gate) hits them one instance at a time.

- **Every bullet — and every sentence — holds one idea.** Read each alone: if it joins two ideas with a semicolon, an "and", or a comma-splice, or crams a "X, Y, and Z" list onto one line, split it. Run-on prose sentences hide these as readily as bullets. Fix all of them this pass, not the first you notice.
- **No section restates another.** Read each section against the others: a fact or motivation stated once stays once. Where two carry the same point, cut it from the weaker.

## The reader acts only on what changes

You will misjudge "is this terse?" — a draft can feel tight to you and still be padded. So don't judge terseness; test each line for membership in the cut set. A line stays only if the reader must act on it. Two leaks dominate — cut both on sight:

- **"X is unchanged / stays the same / we reuse Y as-is."** If it isn't changing, it isn't in the artifact — not even as a "reuse Y unchanged" note. Describe only what changes.
  - ❌ "Add retry logic to the upload path. The existing auth check is unchanged."
  - ✅ "Add retry logic to the upload path."
- **"Out of scope / deferred / follow-up: W."** A scope note appears only in a section the reader explicitly asked for — never sprinkled into a content section. If they didn't ask for it, the deferred item doesn't appear at all.

Also out, by the same test: a blocker or dependency ("blocked by", "depends on" — these live in the tracker, not prose); restating the diff, the linked issue, or an earlier section; hedging.

Your own process ("I traced…", "I ran it 200×…") has exactly one home: the artifact's disclosure section (e.g. "## AI usage"), where the reader weighs how the work was done. Everywhere else, process lines are cut. The disclosure section itself always ships at its shape — one sentence naming the tool and its role, one sentence naming each verification method — no matter how hard the rest of the artifact is trimmed. Tightening it means reshaping to those two sentences; counts, timings, and play-by-play narration inside it are still padding, but the two sentences are never cut, merged away, or left as a heading with nothing under it.

## Code comments

**Default: no comment.** Comments have the most re-readers and the least tolerance for padding, and unlike every other artifact they rot silently — the code moves, the comment stays, and the reader now has two sources that disagree.

A comment is justified **only** to explain *why*: a non-obvious constraint, a trap, an ordering requirement, a reason the obvious approach fails, a link to the issue that forced the shape. Nothing else clears the bar.

**Wanting to explain *what* the code does is a defect report against the code.** The fix is in the code — rename the variable, extract the block into a named function, split the expression — not a comment papering over it. Every "what" comment is an admission the reader couldn't follow the line, shipped instead of the fix.

- ❌ `# increment the counter` — says what; delete it
- ❌ `# loop through the users and filter inactive ones` — says what; the fix is `active_users = [u for u in users if u.active]`
- ✅ `# patch-id emits newest-first; callers need oldest-first`
- ✅ `# gh's /events endpoint overwrites body with an empty string — post body and event together`

Also out:

- **Change narration** — "now also handles X", "updated to use Y", "previously we did Z", "added for the retry work". The diff and history carry it; the comment outlives both.
- **Decorative structure** — banner comments, `# --- helpers ---` dividers, a header restating the function's own name.
- **Commented-out code.** Version control holds it.
- **Narrative that restates the signature.** Structured annotation is fine and often expected — `:param`/`Args:`/`@param`/`@returns` entries describing each parameter and the return value, in the project's convention. What's out is prose doing the same job: "This function takes a user id and a timeout and returns the parsed record." Put the constraints callers can't infer — units, ownership, what a `None` return means, which exceptions escape — in those fields.

**Every claim holds against the code.** Before a comment, docstring or doc ships, check each signature against its definition, each list that reads as complete against the source, each diagram against the prose beside it. A stated consequence names the operation and what breaks: "removing a format orphans its index entries", never "any change breaks it".

**Match the surrounding density.** A file with no comments is stating its convention — adding the first one needs the same justification as any other.

## Red flags — you are padding

| Thought | Reality |
|---------|---------|
| "More detail shows thoroughness" | Verbosity signals inability to prioritize. Concision shows mastery. |
| "The reader needs this context" | Link to it; don't restate it. |
| "I did the cut pass mentally" | If you can't show the tightened version, you didn't do it. |
| "A header/section per point reads cleaner" | Decorative structure where two sentences suffice is padding. |
| "Noting what's unchanged / out-of-scope adds clarity" | The reader acts only on what changes. Unchanged code and deferred items give them nothing to do — cut them. |

## Scope

Every skill-produced artifact. The skill for each artifact (github-pull-requests, writing-github-issues, composing-commit-history, writing-release-notes, github-pr-review, responding-to-pr-reviews, writing-plans) adds artifact-specific limits — length tables, section rules — ON TOP of these. These are the floor.
</content>
</invoke>
