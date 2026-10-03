---
name: writing-github-issues
description: Use when creating a GitHub issue, filing a bug, opening a feature request, making a tracking issue, creating sub-issues, writing a PRD, turning meeting notes into a feature issue, or creating requirements from raw materials. Discovers repo issue templates, fetches labels, builds the issue section by section with acceptance criteria, and sets up parent/child and blocking relationships.
allowed-tools: Bash(gh-list-issue-templates), Bash(gh-get-issue-template:*), Bash(gh-label-list), Bash(gh-set-issue-type:*), Bash(gh-set-issue-field:*), Bash(gh-add-sub-issue:*), Bash(gh-add-blocked-by:*)
---

# Writing GitHub Issues

## Overview

**GitHub issues need clear acceptance criteria WITHOUT prescriptive implementation.** Build issues iteratively, section by section, using repository conventions.

## PRD Mode: Feature Issues from Raw Materials

**Raw materials provided?** If user provides meeting notes, feedback docs, specs, or other unstructured materials for a feature issue, see `references/prd-mode.md` for the extraction, interview, and transition workflow. Enter PRD mode **before** the normal workflow.

## Template Discovery Is Already Done — Do Not Redo It

**The injected template list in Step 1 of Core Workflow IS the authoritative, final answer for this repo.** At skill-load time `gh-list-issue-templates` asks GitHub's `issueTemplates` API, which returns markdown templates (`.github/ISSUE_TEMPLATE/*.md`, `.github/ISSUE_TEMPLATE.md`) and org-inherited ones, never YAML forms; only on an empty answer does the script read the `ISSUE_TEMPLATE` directory for `*.yml` forms, marked `(form template: <file>.yml)`. Anything it lists is final — not stale, not a subset, fetched seconds ago. `Could not list issue templates` is not an answer at all.

GitHub's rule decides which directory it reads: a repo with its own `ISSUE_TEMPLATE` directory stops inheriting the org's, so it can offer fewer templates than its org defines.

### Forbidden template-discovery commands

Do NOT run any of these, except: one re-run after a failed call, the empty-list carve-out below, or an explicit user instruction to check directly.

- `gh api repos/<owner>/<repo>/contents/.github/ISSUE_TEMPLATE`
- `gh api repos/<owner>/<repo>/contents/.github`
- `gh api repos/<owner>/<repo>/contents/ISSUE_TEMPLATE.md`
- `ls .github/ISSUE_TEMPLATE/`, `ls .github/`
- `find . -path '*ISSUE_TEMPLATE*'`, `find .github -type f`
- `cat .github/ISSUE_TEMPLATE/*`, `Read` on any `.github/ISSUE_TEMPLATE/*` path
- `gh repo view --json issueTemplates` (the injected script already runs this)
- Re-running `gh-list-issue-templates` after it listed templates or reported none — it ran at load time and returns identical output
- Any retry or variant of the above

**The one carve-out:** when the injected list is empty — and only then — `gh api repos/<owner>/<repo>/contents/.github/ISSUE_TEMPLATE` may be run once. It unlocks nothing else above.

**Why file-tree discovery misleads:** GitHub organizations can define issue templates in a separate `.github` repository at the org level, and those templates are inherited by every repo in the org. They do NOT live in the current repo's file tree. `gh api repos/<owner>/<current-repo>/contents/.github/ISSUE_TEMPLATE` and `ls .github/ISSUE_TEMPLATE/` will miss them entirely — the templates literally aren't there. The `issueTemplates` GraphQL field (which the injected script uses) resolves the org-inherited templates no file-tree check can see. Any file-tree-based discovery will give you a wrong answer on org-template repos and waste turns chasing 404s.

### What to do when the injection looks wrong

| Situation | What it means | What to do |
|-----------|---------------|------------|
| Injected list is empty (`No issue templates found`) | GitHub registers none and no YAML forms were found | If you doubt it, run the carve-out check once — anything it lists is a file GitHub does not offer as a template. Either way, offer "None (custom headers)" |
| Injected list reads `Could not list issue templates` | The call failed — nothing was fetched, which is not "none" | Re-run it once; if it fails again, tell the user — do NOT proceed as if there were none |
| Injected list is missing a template the user names | Their memory is stale, it was renamed, or it isn't a registered template | Show them the list verbatim; ask them to pick or give custom headers. If they insist on a name, call `gh-get-issue-template "<exact name>"` once and trust it — do NOT browse the filesystem |
| `gh-get-issue-template "Name"` returns "Template not found" | The name does not match the injected list exactly | Re-read the list for exact casing/spelling (`Bug report` vs `Bug Report`) and retry. A `(form template: …)` entry is not fetchable — ask the user for its sections |

### Rationalizations (stop if you catch yourself thinking any of these)

| Excuse | Reality |
|--------|---------|
| "The injected list may be stale — let me refresh it" | It's not stale — it ran at skill-load time, seconds ago. Re-running returns identical output unless it failed. |
| "The injected list seems incomplete" | It is what GitHub registers. A YAML form it omits is not fetchable either — ask the user for its sections. |
| "I'll just verify with `gh api` to make sure" | On a non-empty list, verifying an authoritative API with a less-reliable one is noise, not verification. |
| "`gh-get-issue-template` failed, so I need to find the templates" | The name was wrong. Re-read the injected list; don't browse the file tree. |
| "The user is confident, so I should double-check" | Tell the user the list contradicts them; don't run discovery behind their back. |
| "`ls .github/ISSUE_TEMPLATE/` is fast and harmless" | Still forbidden: `ls` reads the working directory, which may not be the target repo. |
| "I'll just `cat` the template file directly" | `gh-get-issue-template` handles the canonical location. Reading files directly bypasses the API. |
| "The repo uses a non-standard template path" | If GitHub doesn't recognize it, it's not a functional issue template. Use "None (custom headers)". |
| "Let me check `.github/ISSUE_TEMPLATE/` in this repo to find it" | Org templates live in a SEPARATE `.github` repo, not this repo's file tree, so browsing returns a misleading "not present". `gh-list-issue-templates` reads both. |
| "I need the template frontmatter for `gh-set-issue-type`, so I'll read the file" | `gh-get-issue-template` already returns the full frontmatter (`type`, `labels`, `assignees`, `about`, `title`). Re-read your own prior tool output; if it isn't there, the API doesn't expose it and the file won't help. |

## Core Workflow

**MANDATORY: Follow this sequence for EVERY issue:**

0. **Multi-issue? Activate tracking** - If creating multiple related issues (sub-issues or a sequence), use `prerequisite-tracking` for inline cross-checks throughout all issue creation
1. **Ask which template** - The complete list of repo issue templates has already been fetched from GitHub and injected directly below. This IS the definitive result of template discovery for the target repository. Do NOT second-guess it by checking the filesystem, running `ls`, `gh api`, or any other command — except the carve-out above, for an empty list. Do NOT describe it as "built-in", "default", or "fallback" — it is the repo's actual template list. Just read it and present it to the user:
!`gh-list-issue-templates`
   Never filter or subset them. If there are more than 3 templates (since AskUserQuestion max is 4 options and one must be "None"), list them in text first, then use AskUserQuestion with the most likely options based on context, ALWAYS including "None (custom headers)" as the final option. **NEVER decide which templates to show based on your judgment of what "fits".**
   If user chooses "None (custom headers)": Ask what sections they want, then build iteratively using those custom sections.
2. **Fetch template content** - `gh-get-issue-template "Template Name"` returns a YAML frontmatter block (`name`, `about`, `title`, `type`, `labels`, `assignees` when set) followed by the body. Parse `## Heading` patterns from the body; keep the frontmatter for step 6. An entry marked `(form template: <file>.yml)` is not fetchable — ask the user for its sections instead of retrying the name.
3. **Build iteratively** - Go header by header, ASK FIRST then draft (see Interrogative Section Building). Use the available labels below when suggesting labels.
4. **ALWAYS add Acceptance Criteria** - Even if not in template, always ask for acceptance criteria
5. **Final approval** — the approval message has three parts, in this order. It is not ready to send without all three.
    1. **The assembled body.**
    2. **A verdict line per check in What Ships In The Body.** Each line is `pass`, or the hit and what you changed:

        ```
        Headings bear on the issue — pass
        Evidence linked or omitted — hit: QA's screencast was described; cut it, asked for the URL
        One owning section per fact — hit: the composable's location was in The Change and in AC; cut from AC
        Every reference resolves — hit: "the learner report pages" → named the two routes
        One actor, one name, one mood — hit: ProgressSummaryBar vs "progress bars"; used the code's name
        Says the thing itself — hit: "moves review to a mechanical gate" → "enforces it automatically"
        Provenance without doubt — pass
        ```

        Write the verdicts by running the checks, not from memory of having built the sections well. This step is the one that gets dropped, because unlike every other step in this workflow it produces nothing anyone can see — the verdict lines are what make it visible. Announcing that you will run them is not running them.
    3. Ask the user how to proceed via `AskUserQuestion`:
        - **Confirm and create issue** — proceed to step 6.
        - **Edit body in browser** — invoke `le-skills:requesting-markdown-edit` (pipes the composed body to `local-edit.py`). On exit 0, use the returned content as the new body and address any sidecar comments before re-presenting. On exit 2, tell the user the edit was cancelled and re-present this prompt with the original body.
        - **Describe changes** — user describes what to change; revise and re-present.

   Do not create the issue until the user picks "Confirm and create issue".
6. **Create issue** - Use approved body with `gh issue create --body`
7. **Set issue type** - If the template frontmatter from step 2 has a `type:` field, run `gh-set-issue-type <issue-ref> <type>` with that value. If there's no `type:` field in the frontmatter, skip this step — do NOT read the template file directly to find one, and do NOT guess.
8. **Use scripts for relationships** - Parent/child and blocking via `gh-add-sub-issue` and `gh-add-blocked-by`
   - **Learning Equality repos: set Importance and Urgency** with `gh-set-issue-field` once relationships exist, since Urgency depends on the parent. See `references/importance-and-urgency.md`.
9. **Multi-issue? Run audit** - If multiple related issues were created in this session, use `sub-issue-audit` to catch cross-cutting gaps

## Fetching Template Content

After user chooses a template:

```bash
gh-get-issue-template "Template Name"
```

**Output shape:** YAML frontmatter (when the API exposes it) followed by a blank line and the body:

```
---
name: Report a bug
about: Report a bug to help us improve
title: [Brief description]
type: Bug
labels: [bug]
---

<body of the template>
```

**Use the frontmatter — do not re-fetch it.** The frontmatter is the authoritative source for the template's `type`, `labels`, `assignees`, and suggested `title`. Keep it in context for later steps (especially step 6, Set issue type). If a field is absent from the frontmatter, the API doesn't expose it — reading the raw template file would not help and is forbidden by the rules above.

**Parse template headers:** Look for `## Heading` patterns in the body to know which sections to build. Note which sections are marked as optional (usually indicated by "OPTIONAL" comments or "Delete if not needed").

**Read each section's instruction comment for its form and length**, not just its optionality — "a few sentences", "3-5 sentences", "one sentence", a list. That instruction governs the draft (Section contract).

**Don't use `--template` flag** - it conflicts with `--body`. Fetch template to guide writing, then create with composed body.

## Interrogative Section Building

**ASK FIRST, DRAFT SECOND. NO EXCEPTIONS.**

For each section, **do not invent content**. Instead:
1. **Ask clarifying questions** before drafting
2. **Use context** from earlier in the session (previous issues discussed, materials provided)
3. **Draft using their words**, not your assumptions
4. **Draft to the Section contract** (below): the form the template's comment asks for, carrying only in-scope work and constraints; scope-outs and history set boundaries, they do not become lines.
5. **Confirm**, then move to next section

**Why:** Drafting first tempts users to blindly accept. Asking first ensures the content reflects their actual intent.

**Pattern:**
```
You: "Starting with Description. Before I draft:
- What problem does this solve?
- Who is affected?
- [Reference any context from session: 'You mentioned X earlier - is this related?']"

Partner: [Answers]

You: "Based on that:
## Description
[Draft using their words]

Does this capture it?"
```

**Use session context aggressively:**
- If user mentioned related issues earlier, reference them: "Is this related to the auth issue we discussed?"
- If user provided docs/specs, quote from them: "The spec mentioned X - should that go here?"
- If previous issues in session inform this one, connect them: "This seems to follow from #123 we just created"

**Use images from parent/related issues as context:**
- When reading a parent issue, fetch and examine any screenshots/mockups it contains
- Reference what you see in the images when asking clarifying questions (e.g., "The screenshot shows a progress bar and play icon - should we include both?")
- Don't require users to re-paste images you can already access
- When creating sub-tasks, include relevant image URLs in a "Design Spec" section
- Use GitHub image URLs directly (e.g., `https://github.com/user-attachments/assets/...`)

**Extract a Design Checklist when design specs are present.** If the issue includes design mockups (images, Figma exports, screenshots), use `le-skills:extracting-design-checklists` to produce a structured, verifiable visual checklist. Add it as a **Design Checklist** section after Acceptance Criteria. This gives implementers specific visual targets and reviewers a verification list.

**Counter-rationalizations:**
- "I can draft something reasonable" → Your guess ≠ their intent. Ask.
- "Asking slows things down" → Rework from wrong assumptions is slower.
- "The context is obvious" → Make it explicit. Confirm your understanding.

## Section-by-Section Building

**Section contract — every section you present matches it:**

**The template's instruction comment sets the section's form.** Where it asks for sentences — "Keep it brief - a few sentences", "3-5 sentences covering the what and why", "the workflow in one sentence" — the section ships as prose at that length, and a bullet list there is a hit. Bullets are the default only where the comment is silent or asks for a list. The form changes; the content rule below does not.

A presented section is 2-6 bullets (or checkboxes where the template uses them), one idea per bullet, in the user's words — or, where the template asked for sentences, that many sentences, one idea each. Every bullet or sentence is one of exactly two things:

1. Work this issue does.
2. A constraint the implementer must honor — platforms, compatibility, a number the user gave (targets, limits, versions stay verbatim).

When the user scopes work out — "X is out of scope", "Y stays as it is", "that's a follow-up" — they are setting the boundary of item 1 for you, not adding content: the section you draft covers only what is inside the boundary. The same goes for background about how things came to be: it shaped your understanding; the section carries only the resulting problem and work.

A drafted section at contract, from a user answer full of boundary-setting (different domain, same shape):

> User: "Search was rewritten in 2023 — that part's solid. The problem is filters reset when you navigate back. We're not redesigning the filter UI, and saved searches are a later thing. Losing filters costs support tickets; results should restore in under a second on the low-end Android devices most users have."

```markdown
## Description
- Filter selections are lost when navigating back to search results, generating support tickets.
- Restore the previous filter state on back-navigation.
- Restored results must render in under 1 second on low-end Android devices.
```

The same answer under a heading whose comment asks for a few sentences:

```markdown
## Overview
Filter selections are lost when navigating back to search results, generating support tickets. Back-navigation should restore the previous filter state, and restored results should render in under 1 second on the low-end Android devices most users have.
```

Prose is not licence to pad. The sentences carry the facts the bullets would; running past the length the template asked for is a hit, not thoroughness.

The load-bearing shape — match it exactly:
- ✅ The section lists only in-scope work and constraints.
- ❌ "**Out of scope:** filter UI redesign, saved searches (follow-up)."
- ❌ "Search was rewritten in 2023 and works well; this issue is about filters."

Before presenting, one check: re-read the draft against the template's comment for that section — a form other than the one it asked for, a line naming work this issue will NOT do, or history the user told you restated, is a hit; fix and re-check. See le-skills:terse-writing for the floor rules.

**NEVER WRITE FULL ISSUE AT ONCE. NO EXCEPTIONS.**

Writing all sections together = automatic failure. You must:
- Show ONE section
- Get user feedback
- Update if needed
- Move to NEXT section
- Repeat

**For optional sections:** When you reach an optional section, draft what could go there AND explicitly offer to skip it. Example:

```
Next is **How to Get There** (optional):

### How to Get There
[Draft content here...]

Include this section, or skip it?
```

**NEVER skip optional sections without asking.** The user decides which optional sections to include, not you.

**Not negotiable:**
- Don't write "here's a draft of the full issue"
- Don't write all sections "to be comprehensive"
- Don't compose everything then show it
- ONE section at a time, always

#### Autonomous Execution

When running autonomously (no interactive user — subagent dispatch, `--print` mode), the section-by-section discipline still applies but confirmation comes from self-review, not a user.

For each section:
1. **Document your assumptions explicitly** — what you know, what you're inferring, what you'd normally ask about
2. **Draft the section** using context from the dispatch task, code review, or prior conversation
3. **Self-review from the issue reader's perspective** — would someone picking this up know what to do? Are acceptance criteria specific enough to implement?
4. Move to the next section

**Template selection:** If the dispatching context specifies a template, use it. If not, check available templates and choose the best match — document why.

**Autonomous execution does not lower the bar for acceptance criteria.** Vague AC like "the bug is fixed" is rejected regardless of whether a user is present. You have the context — use it to write specific, testable criteria.

**Breaking down tracking issues autonomously:** When decomposing a large issue into sub-issues without a user to guide the decomposition strategy, use `brainstorming` and `planning` skills before creating any issues. Specifically:
1. **Brainstorm decomposition strategies** — by feature? by layer? by user story? by risk? Consider at least 3 approaches with tradeoffs.
2. **Plan the breakdown** — choose a strategy, define the sub-issues, map dependencies and ordering.
3. **Then create issues** following the normal section-by-section flow for each.

Going straight to issue creation without structured decomposition produces "plausible but not necessarily right" breakdowns. The brainstorming step is what replaces the interactive back-and-forth that would normally shape the decomposition.

**What autonomous execution changes:**
- User confirmation → self-review (you are both drafter and reviewer)
- Clarifying questions → documented assumptions
- Template presentation → best-match selection with documented reasoning
- Decomposition strategy → brainstorming + planning before issue creation

**What it does NOT change:**
- Section-by-section building (still required — prevents autopilot)
- The checks in What Ships In The Body, with their verdict lines (still required — there is no reviewer to catch an empty heading, a video you described instead of linked, or a surface you named by feature area; a missing URL and an unwritable bullet go back to whoever dispatched the work rather than into the body)
- Acceptance criteria (still mandatory and must be specific)
- Labels from repo only (still required)
- Relationships via scripts (still required)
- No prescriptive implementation steps (still forbidden)

For a complete dialogue example showing this workflow end-to-end, see `examples/iterative-building-example.md`.

## What Ships In The Body

Seven checks. Run them on the assembled body before presenting it, and print a verdict for each.

All seven are properties of the assembled body, not of any one section — which is why building
each section to the Section contract does not stand in for running them. A fact that landed
in two sections, one thing under two names, and a reference that only reads as vague beside
a precise one are each invisible while a section is in front of you on its own.

### A heading earns its place by bearing on this issue

A template heading is an offer, not an obligation. It ships when it has content *and* that
content bears on this issue.

- ❌ `## Errors and logs` followed by `Not captured.`
- ❌ `**Target branch:** _TBD_`
- ❌ a browser and OS matrix on a bug in stored data — fillable, and it tells the reader
  nothing about this fault

Where an absence is itself the work — no expected behaviour has been agreed yet, and settling
it is the first task — it belongs in the section that owns that decision, as an acceptance
criterion a reader can act on.

### Evidence ships as a link, or not at all

A video, log, screenshot, build or file named in the source goes into the body as its URL.

- ❌ "The tester recorded a video of the error."
- ❌ "`UserCreatePage.vue` in the facility plugin is a working example"
- ❌ `- [ ] The reporter's screen recording is attached to this issue`
- ✅ `https://github.com/user-attachments/assets/…`
- ✅ a permalink to the file at a commit, with the line range

Describing evidence you have not linked tells the reader the one thing they want exists, then
makes them hunt for it. Promising it in a criterion is the same failure moved into the
checklist. So when the source names evidence you have no URL for, ask for the URL. Where
there is no one to ask, leave it out of the body and raise the missing attachment with
whoever dispatched the work.

Two things carry through from the source the same way:

- **A referenced PR or branch is a reproduction instruction**, not a citation. "Install the
  build from `#12228`", not "follow-up to `#12228`".
- **Name who reported it, with a link to the report.** A reader who has a question needs
  someone to ask and the original wording to ask about. A name on its own is a dead end.

### Each fact has one owning section

Name the section that owns each fact in the body. A fact appears there and nowhere else.

| Fact | Owning section |
|---|---|
| what happens now | Observed / Current behavior |
| what should happen instead | Expected / Desired behavior |
| how a reviewer confirms it | Acceptance Criteria |
| what is deliberately excluded | Out of scope |

An acceptance criterion names a check, not the change. "Deleting a user removes their class
assignments for every class they were assigned to" is a check. Restating the desired
behaviour under a third heading is not.

**When the check and the desired behaviour are the same fact, the acceptance criterion owns
it and the Expected / Desired section does not restate it.** On a small change they usually
are the same fact, and the body is then two lines plus the criteria. Resist filling the
middle section to make the issue look complete.

- ❌ Desired behavior: "Dismiss should be the primary action." → Acceptance Criteria: `- [ ] Dismiss is the primary action: blue, right-aligned.`
- ✅ Acceptance Criteria alone: `- [ ] In every side panel undo modal, Dismiss is the primary action: blue and right-aligned.`

Two more ways a criterion earns its line:

- **It is checkable now.** A criterion that cannot be evaluated until an earlier, undecided
  criterion is settled tells the reader nothing. Where a decision is the blocker, that
  decision is the only criterion until it is made.
- **A qualifier stays with what it qualifies.** "A brand new quiz assigned the same way
  assigns correctly" belongs beside the observation it narrows, not three bullets later —
  split apart, it reads as a different bug.
- **An undecided question is not a checkbox.** "Decided whether to remove the bold text"
  gives a reader nothing to tick. Name the decision and who owns it, once.

### Every reference resolves

The reader should be able to act on each line without looking up something the body could
have named. Four references carry a specific obligation:

| Reference | What the body names |
|---|---|
| a surface | the screen or route the reader opens, not the feature area |
| a version | the build or commit to reproduce on; when the reported version and the repro build differ, which one to use |
| a design | the node the requirement lives on, not the file root |
| a symptom | its text — the error string, the log line, the label as it appears |

- ❌ "View the class's assigned users." → ✅ "Open **Facility > Classes > \<class\> > Coaches**."
- ❌ "An unhandled error appears instead." → ✅ the error as printed, in a code block.
- ❌ `figma.com/design/aJIh0.../HTML5-rendering-support` → ✅ the same link with its `node-id`.

Two lines that look like content and are not:

- **A bullet that carries no fact the reader can act on does not ship.** "Some code-side
  defaults make poor UX" names no default and no symptom. If the source says no more than
  that, the bullet is not writable — ask, or leave the point out.
- **A claim you have not checked is attributed *and* linked.** "The nested routes should
  already cover it" reads as a finding the reader can rely on. Attribution alone — "the
  maintainer's notes say…" — hands them a second-hand claim to go and verify. Either check it
  and state it, or name the source with a link to it. The same goes for naming a reporter:
  with a link to their report, or not at all.

### One actor, one name, one mood

Three mechanical checks on the sentences themselves. Each is visible; none is a matter of
taste.

**One actor.** A sentence's subject is the thing that acts, not an abstraction about the
thing. When the subject is an abstract noun phrase of four words or more, the sentence is
hiding its actor — find it and put it in front.

- ❌ "The behaviour a signed-in imported user should get when their account is removed is
  decided and recorded on this issue."
- ✅ "We have not decided what happens to a signed-in user whose account is deleted."

**One name.** Each thing in the issue has one name, and it is the name the source, the UI, or
the code already uses. Introducing a synonym makes the reader prove the two are the same
thing.

- ❌ "empty cart" in one bullet and "working pool of resources" in another, for one object
- ✅ whichever of the two the source used, everywhere

**One mood.** A section does not mix reporting with instructing. What happened is past or
present indicative. Steps are imperative. Criteria state the end state.

- ❌ "Reproduce on Kolibri 0.18.1 with the build from #12228" inside the observed behaviour —
  the reader cannot tell whether this is a finding or a job
- ✅ observed: "This happened on 0.18.1." / steps: "Install the build from #12228."

### Say the thing, not a phrase about the thing

Reach for a coined label, a metaphor, or a rhetorical shape and you are standing where a fact
should be, usually a fact you already have. These are real cuts from one issue's Overview:

| Drafted | Shipped |
|---|---|
| "they decay accordingly" | "`.format()` call sites went from 1086 in June to 1220 today" |
| "moves these conventions from review-time vigilance to a mechanical gate" | "enforces these conventions automatically" |
| "correctness rules — exception chaining, mutable class defaults, naive datetimes" | "correctness rules such as exception chaining and mutable class defaults" |
| "the count has grown, not shrunk" | cut; the numbers already said it |

What each one was: a metaphor doing a measurement's job; two invented labels with a rhetorical
move between them; a list of three built for rhythm; a word negated to reposition the next one.
The repaired versions are shorter and carry more.

Two more that read as machine-written to the people who review these issues:

- **Bold that carries nothing.** Either the bolded words say it by themselves, or the sentence
  around them already does. Bolding the lead of every bullet is the common form.
- **A heading built on a Wh-word.** "What we changed", "Why this matters" — name the content.

### The disclosure states provenance, not doubt

Name the tool and its role, and stop. Confidence about the work belongs in the work.

- ❌ "reproduction steps have not been independently confirmed"
- ❌ "I have not reproduced the bug myself"

A reader who is told the steps might not work trusts the whole body less before starting. If
a step is genuinely unverified, either verify it or leave it out — do not ship it with a
warning attached.

**Record what the human did to steer the tool, not what the tool did.** A disclosure that
narrates the model's own process — what it checked, what it re-verified, what it decided not
to assert — is the model writing about itself. What a reader wants is how the person guided
it and what they own: which decisions were theirs, what they supplied, what they rejected.

- ❌ "I had it check the precedent rather than assert it from memory, including confirming
  `lib/KModal.vue` is identical on both branches."
- ✅ "I chose the scope and rejected a required prop; Claude Code checked the precedent and
  drafted the sections."

## Acceptance Criteria - ALWAYS Required

**Every issue MUST have an Acceptance Criteria section, even if the template doesn't include it.**

After going through all template sections, always add:

```markdown
## Acceptance Criteria
- [ ] [Specific, measurable outcome]
- [ ] [Another testable criterion]
- [ ] [Documentation updated if needed]
```

**Use GitHub checkbox syntax (`- [ ]`)** for interactive tracking.

**Why mandatory:** Acceptance criteria define "done" and prevent scope creep. Without them, issues are incomplete.

## Design Checklist - When Design Specs Exist

**If the issue has design mockups attached (images, Figma exports, screenshots), add a Design Checklist section after Acceptance Criteria.**

Use `le-skills:extracting-design-checklists` to produce it. The checklist covers visual properties only (colors, typography, spacing, layout, states) — behavioral criteria stay in Acceptance Criteria.

```markdown
## Acceptance Criteria
- [ ] [Behavioral criteria here]

## Design Checklist
[Output of extracting-design-checklists skill]
```

**Why separate from AC:** Visual properties are mechanically verifiable via DOM inspection and screenshots. Mixing them with behavioral AC dilutes both. Keeping them separate lets reviewers use `le-skills:ui-design-verification` to systematically verify the design checklist during PR review.

## Specific Enough to Implement

**Self-check each AC: could you implement this yourself and be confident you got it right? If not, the AC is insufficiently specified.**

Before presenting ACs to the user, evaluate each one. If an AC uses vague language, drill down with the user first:

| Vague pattern | What's missing | Drill-down question |
|---------------|---------------|-------------------|
| "handle errors gracefully" | Which errors? What does "gracefully" mean? | "What should happen for [network error / invalid input / timeout]? Toast, inline message, redirect?" |
| "support pagination" | Page size? Cursor vs offset? Response format? | "How many items per page? What pagination info goes in the response?" |
| "update the data transformation" | Input/output formats? Error cases? | "What format comes in, what goes out, what happens on invalid data?" |
| "improve performance" | Measured how? Target threshold? | "What's the current metric and what's the target?" |
| "tests cover the flow" | Which paths? Unit/integration/e2e? | "Happy path only, or error cases too? Unit tests or integration?" |

**The drill-down happens during the AC question phase** (step 6 of Core Workflow). When the user gives vague input, probe for specifics before drafting:

```
You: "Now Acceptance Criteria. What needs to be true for this to be done?"
Partner: "Users log in with Google, sessions persist, handle errors gracefully, needs tests"
You: "Good start. A few things I want to pin down:
- 'Handle errors gracefully' — what should happen when Google is unreachable
  vs when the user denies access? Different messages? Retry option?
- 'Sessions persist' — across browser restarts? Across devices?
- 'Needs tests' — unit tests on the auth flow, or integration tests against
  Google's sandbox?"

Partner: "Network errors show retry button, denied access shows explanation.
Persist across restarts only. Unit tests on token handling."

You: "Based on that:
## Acceptance Criteria
- [ ] Users can authenticate via Google OAuth
- [ ] Sessions persist across browser restarts (cookie/token-based)
- [ ] Network errors during OAuth display a retry button
- [ ] Denied access shows explanation of required permissions
- [ ] Unit tests cover token acquisition, refresh, and expiry
```

**Don't over-specify.** The goal is implementable, not exhaustive. Stop drilling when you could confidently implement the AC yourself.

## Clear Acceptance Criteria, Not Prescriptive Steps

**Criteria describe outcomes. Context is fine. Prescriptive "do this" is not.**

**FORBIDDEN SECTION NAMES** (always prescriptive or relationship-related):
- ❌ "Implementation Steps"
- ❌ "Proposed Implementation"
- ❌ "Implementation Approach"
- ❌ "Technical Implementation"
- ❌ "How to Implement"
- ❌ "Dependencies" (use API)
- ❌ "Blockers" (use API)
- ❌ "Blocks" (use API)
- ❌ "Subtasks" (use API)
- ❌ "Tasks" (use API)

**If template has these sections, skip them or rename to "Acceptance Criteria" / "Background".**

✅ **Good (context + criteria):**
```markdown
## Background
Authentication in `kolibri/core/auth/` uses Django's auth framework.

## Acceptance Criteria
- [ ] Users can authenticate via OAuth providers
- [ ] Sessions persist across browser restarts
- [ ] Auth state syncs across tabs
```

✅ **Good (user-specified):**
```markdown
## Context
Using passport.js for OAuth.

## Acceptance Criteria
- [ ] OAuth flow implemented with passport.js
- [ ] Google and GitHub providers supported
```

❌ **Bad (prescriptive):**
```markdown
## Implementation Steps
1. Install passport.js: `npm install passport`
2. Create `kolibri/core/auth/oauth.py`
3. Use bcrypt with 12 salt rounds
4. Add middleware: [detailed list]
```

**Distinction:**
- **Context**: "We use Django" (reference)
- **User decision**: "Use passport.js" (specified by user)
- **Prescriptive**: "Install X, create Y" (copy-paste instructions)

**Test:** Will developer think and decide, or copy-paste? Thinking = good. Copy-paste = too prescriptive.

## Labels: Use, Don't Invent

**Available labels for this repository (already fetched and injected below — do NOT run `gh label list` or any API call to re-fetch):**

!`gh-label-list`

**Use labels for metadata, not title prefixes:**

❌ **Bad:** "Backend: Refactor authentication"
✅ **Good:** "Refactor authentication" + labels: `backend`, `tech-debt`

**Never invent labels.** Only use labels from the list above.

**Watch for mutually exclusive labels:**

Many repos have mutually exclusive label groups (priority levels, issue types, etc.). Common patterns:
- **Priority labels**: P0, P1, P2, P3 - only ONE at a time
- **Issue types**: bug, enhancement, feature - usually only ONE
- **Status labels**: Often mutually exclusive

When suggesting labels, identify groups by common prefixes (P0/P1/P2, TAG:/DEV:/OS:, etc.) and only suggest ONE from each group.

Example:
```
Available: P0 - critical, P1 - important, P2 - normal, P3 - low
Suggest: "Which priority: P0, P1, P2, or P3?"
NOT: "Should we add P1 and P2?"
```

## Relationships via Scripts, Not Body

**Parent/child and blocking = structured data, NOT text.**

❌ **NEVER create these sections:**
```markdown
## Blockers
Blocks issue #123

## Dependencies
This issue blocks #456

## Subtasks
- [ ] Update schemas
- [ ] Migrate endpoints

## Tasks
- [ ] Do thing 1
- [ ] Do thing 2
```

**"But checkboxes create interactive UI!"** - Wrong reason. Checkboxes are for tracking steps WITHIN an issue, not relationships BETWEEN issues. Parent/child and blocking are relationships that belong in GitHub's structured data.

**Counter-rationalization:**
- "Task lists create interactive checkboxes" → True, but that's a to-do list, not issue relationships
- "Blockers section makes it visible" → GitHub UI shows relationships when using API
- "This is how we've always done it" → Text in body isn't machine-readable, API is

✅ **Use the helper scripts:**

**Sub-issues (parent/child):**
```bash
# Add issue #123 as sub-issue of #100
gh-add-sub-issue 100 123
```

**Blocking relationships:**
```bash
# Make issue #123 blocked by #100
gh-add-blocked-by 123 100
```

**Setting issue type (from template frontmatter):**
```bash
# Set issue #123 to type "Bug"
gh-set-issue-type 123 Bug
```

**Principle:** Use the scripts. Don't inline GraphQL. Don't improvise.

## Common Rationalizations

If you catch yourself rationalizing a shortcut, check `references/common-rationalizations.md` for the full table of excuses vs. reality. The key ones: never draft before asking, never write the full issue at once, never skip templates, never inline GraphQL.

## Red Flags - STOP Immediately

- **Skipping extraction when raw materials are provided** — parse first, don't jump to sections
- **Bulleting a section whose template comment asked for sentences** — an Overview asking for "a few sentences" ships as those sentences
- **Writing prose paragraphs where the template comment is silent or asks for a list** — bullets are the default form
- **Using hedging language** ("might", "could", "potentially") in feature issues
- **Drafting content before asking clarifying questions**
- **Inventing section content without user input**
- **Ignoring context from earlier in the session**
- **Presenting an assembled body with no verdict lines** — a line per check, or the checks did not happen
- **Saying you will run the checks instead of running them** — "next I'll run it against the checks" is not a verdict
- **A coined label or a metaphor where a number or a name would do** — "they decay accordingly", "review-time vigilance"
- Writing full issue with all sections at once
- Missing Acceptance Criteria section (ALWAYS required)
- **Running commands to discover/list templates** (`ls .github/ISSUE_TEMPLATE/`, `gh api`, filesystem checks) — the template list is already injected into this skill; treat it as the definitive result, not a fallback. Only an empty list earns the one carve-out check
- **Describing injected templates as "built-in", "default", or "fallback"** — they are the repo's actual templates, fetched from GitHub at skill load time
- Showing only a subset of available templates instead of ALL templates
- No "None (custom headers)" option in template choices
- Skipping optional sections without asking the user
- Suggesting multiple mutually exclusive labels (e.g., P1 and P2)
- ANY forbidden section name (Implementation*, Dependencies, Blockers, Subtasks, Tasks)
- "Install X, create Y, use Z" without user specifying
- Step-by-step numbered implementation instructions
- "Backend:" in title instead of labels
- "Blockers", "Dependencies", "Subtasks", or "Tasks" sections in body
- Inventing labels not in the injected label list
- Not fetching template before writing
- "Proposed Implementation Approach" or similar prescriptive section
- **Inlining GraphQL instead of using `gh-set-issue-type`, `gh-add-sub-issue`, `gh-add-blocked-by`**
- **Not setting issue type when template specifies one**

**All of these mean: STOP. Delete. Start over following the workflow.**

## Quick Reference Checklists

**Interrogative:**
- [ ] Asked clarifying questions before drafting each section
- [ ] Used context from earlier in session (related issues, materials provided)
- [ ] Drafted using user's words, not assumptions
- [ ] Confirmed each section before moving on
- [ ] Included design spec images from parent issue where relevant

**Design:**
- [ ] If design specs are present, extracted Design Checklist via `extracting-design-checklists`
- [ ] Design Checklist is in a separate section from Acceptance Criteria
- [ ] Visual properties only in Design Checklist (no behavioral criteria)

**Criteria:**
- [ ] Outcomes, not steps
- [ ] Context is fine
- [ ] User decisions are fine
- [ ] No copy-paste instructions

**Labels:**
- [ ] From injected label list only
- [ ] In labels, not title
- [ ] Only ONE from each mutually exclusive group (P0/P1/P2, etc.)

**Helper scripts:**
- `gh-get-issue-template <template-name>` - Fetch issue template body by name
- `gh-set-issue-type <issue-number> <type-name>` - Set issue type from template
- `gh-set-issue-field <issue-ref> <field> <option>` - Set Importance or Urgency
- `gh-add-sub-issue <parent-issue> <child-issue>` - Add parent/child relationship
- `gh-add-blocked-by <blocked-issue> <blocker-issue>` - Add blocking relationship
- `le-skills:extracting-design-checklists` - Convert design spec images into verifiable visual checklists
