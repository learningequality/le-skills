---
name: writing-github-issues
description: Use when creating a GitHub issue, filing a bug, opening a feature request, making a tracking issue, creating sub-issues, writing a PRD, turning meeting notes into a feature issue, or creating requirements from raw materials. Discovers repo issue templates, fetches labels, builds the issue section by section with acceptance criteria, and sets up parent/child and blocking relationships.
allowed-tools: Bash(gh-list-issue-templates), Bash(gh-get-issue-template:*), Bash(gh-label-list)
---

# Writing GitHub Issues

## Overview

**GitHub issues need clear acceptance criteria WITHOUT prescriptive implementation.** Build issues iteratively, section by section, using repository conventions.

## PRD Mode: Feature Issues from Raw Materials

**Raw materials provided?** If user provides meeting notes, feedback docs, specs, or other unstructured materials for a feature issue, see `references/prd-mode.md` for the extraction, interview, and transition workflow. Enter PRD mode **before** the normal workflow.

## Template Discovery Is Already Done — Do Not Redo It

**The injected template list in Step 1 of Core Workflow IS the authoritative, final answer for this repo.** The `gh-list-issue-templates` command runs at skill-load time and queries GitHub's `issueTemplates` API directly, which covers form templates (`.github/ISSUE_TEMPLATE/*.yml`), markdown templates (`.github/ISSUE_TEMPLATE/*.md`), and single-file templates (`.github/ISSUE_TEMPLATE.md`). Whatever the injected output shows — including `No issue templates found.` — is the final answer. It is not stale, not a subset, not a cache of a snapshot: it was fetched seconds ago at load time.

### Forbidden template-discovery commands

Do NOT run any of these unprompted, under any conditions. Only run them if the user explicitly instructs you to ignore the injected list and check directly:

- `gh api repos/<owner>/<repo>/contents/.github/ISSUE_TEMPLATE`
- `gh api repos/<owner>/<repo>/contents/.github`
- `gh api repos/<owner>/<repo>/contents/ISSUE_TEMPLATE.md`
- `ls .github/ISSUE_TEMPLATE/`, `ls .github/`
- `find . -path '*ISSUE_TEMPLATE*'`, `find .github -type f`
- `cat .github/ISSUE_TEMPLATE/*`, `Read` on any `.github/ISSUE_TEMPLATE/*` path
- `gh repo view --json issueTemplates` (the injected script already runs this)
- Re-running `gh-list-issue-templates` "to refresh" — it already ran at load time; the output will be identical
- Any retry or variant of the above

**Why the prohibition is absolute:** GitHub organizations can define issue templates in a separate `.github` repository at the org level, and those templates are inherited by every repo in the org. They do NOT live in the current repo's file tree. `gh api repos/<owner>/<current-repo>/contents/.github/ISSUE_TEMPLATE` and `ls .github/ISSUE_TEMPLATE/` will miss them entirely — the templates literally aren't there. The `issueTemplates` GraphQL field (which the injected script uses) resolves all of this correctly: per-repo templates AND org-inherited templates, in every supported path. It is the source of truth GitHub uses for its own UI. Any file-tree-based discovery will give you a wrong answer on org-template repos and waste turns chasing 404s.

### What to do when the injection looks wrong

| Situation | What it means | What to do |
|-----------|---------------|------------|
| Injected list is empty (`No issue templates found.`) | The repo has no GitHub-registered templates | Offer "None (custom headers)" and proceed — do NOT browse `.github/` |
| Injected list is missing a template the user names | The user's memory is stale, the template was renamed, or it isn't a registered template | Show the user the injected list verbatim; ask them to pick from it OR provide custom headers. Do NOT browse the filesystem to "find" their template |
| `gh-get-issue-template "Name"` returns "Template not found" | The name does not match the injected list exactly | Re-read the injected list for exact casing/spelling (e.g., `Bug report` vs `Bug Report`) and retry with the exact string. If still not found, tell the user |
| User insists the template exists and names it | Call `gh-get-issue-template "<exact name>"` with their string once | Trust that call's result; if it fails, tell the user the injected list does not contain it |

**If the user explicitly says "run `gh api` / `ls .github/` to check yourself," only then run it.** Unprompted file-tree browsing is forbidden.

### Rationalizations (stop if you catch yourself thinking any of these)

| Excuse | Reality |
|--------|---------|
| "The injected list may be stale — let me refresh it" | It's not stale. It ran at skill-load time, seconds ago. Re-running returns identical output. |
| "The injected list seems incomplete" | The `issueTemplates` API is GitHub's source of truth. If a template is missing, it isn't registered as an issue template. |
| "I'll just verify with `gh api` to make sure" | Verifying an authoritative API with a less-reliable one is noise, not verification. |
| "`gh-get-issue-template` failed, so I need to find the templates" | The name was wrong. Re-read the injected list; don't browse the file tree. |
| "The user is confident, so I should double-check" | If the injected list contradicts the user, tell the user. Don't run discovery behind their back. |
| "`ls .github/ISSUE_TEMPLATE/` is fast and harmless" | Speed isn't the concern — trust is. The injected list is what you present. |
| "I'll just `cat` the template file directly" | `gh-get-issue-template` handles the canonical location. Reading files directly bypasses the API. |
| "The repo uses a non-standard template path" | If GitHub doesn't recognize it, it's not a functional issue template. Use "None (custom headers)". |
| "Let me check `.github/ISSUE_TEMPLATE/` in this repo to find it" | Org-level templates live in a SEPARATE `.github` repo at the org level, not in this repo's file tree. Browsing this repo's filesystem will miss them and return a misleading "not present" result. Only `gh-list-issue-templates` (which uses the `issueTemplates` API) resolves both repo-level and org-level templates. |
| "I need the template frontmatter to know the `type` field for `gh-set-issue-type`" | `gh-get-issue-template` already returns the full frontmatter (`type`, `labels`, `assignees`, `about`, `title`) — it's right there in the output. Re-read your own prior tool output instead of fetching the file. |
| "I'll just read the raw template file to get the frontmatter" | See above — frontmatter is in the `gh-get-issue-template` output. If it's not, the API doesn't expose it for this template and reading the file won't help. |

## Core Workflow

**MANDATORY: Follow this sequence for EVERY issue:**

0. **Multi-issue? Activate tracking** - If creating multiple related issues (sub-issues or a sequence), use `prerequisite-tracking` for inline cross-checks throughout all issue creation
1. **Ask which template** - The complete list of repo issue templates has already been fetched from GitHub and injected directly below. This IS the definitive result of template discovery for the target repository. Do NOT second-guess it by checking the filesystem, running `ls`, `gh api`, or any other command. Do NOT describe it as "built-in", "default", or "fallback" — it is the repo's actual template list. Just read it and present it to the user:
!`gh-list-issue-templates`
   Never filter or subset them. If there are more than 3 templates (since AskUserQuestion max is 4 options and one must be "None"), list them in text first, then use AskUserQuestion with the most likely options based on context, ALWAYS including "None (custom headers)" as the final option. **NEVER decide which templates to show based on your judgment of what "fits".**
   If user chooses "None (custom headers)": Ask what sections they want, then build iteratively using those custom sections.
2. **Fetch template content** - `gh-get-issue-template "Template Name"` returns a YAML frontmatter block (`name`, `about`, `title`, `type`, `labels`, `assignees` when set) followed by the body. Parse `## Heading` patterns from the body; keep the frontmatter for step 6.
3. **Build iteratively** - Go header by header, ASK FIRST then draft (see Interrogative Section Building). Use the available labels below when suggesting labels.
4. **ALWAYS add Acceptance Criteria** - Even if not in template, always ask for acceptance criteria
5. **Final approval** —
    1. Strip all `> Cut:` tags from each section.
    2. **Cross-section cut pass.** Per-section drafts can each be tight and still repeat each other in aggregate. Read the assembled body end-to-end and scan for: the same point made in two sections (e.g., the problem statement in both Description and Background), context restated across sections, AC items that re-describe the problem rather than name an outcome, the same constraint mentioned in Background and Acceptance Criteria. Cut the duplicates.
    3. Present the composed body, then append a one-line cross-section cut tag:

       > Cross-section cut: [what was deduplicated, brief]

       If nothing was deduplicated, name what you scanned for: `> Cross-section cut: nothing — scanned for repeated problem statement, restated context, AC restating the problem, duplicate constraints; none applied.` Don't claim "nothing" without naming what you checked. **If you can't write the tag, you didn't do the cross-section pass — go back and do it.** Strip this tag before `gh issue create`.
    4. Ask the user how to proceed via `AskUserQuestion`:
        - **Confirm and create issue** — proceed to step 6.
        - **Edit body in browser** — invoke `le-skills:requesting-markdown-edit` (pipes the composed body to `local-edit.py`). On exit 0, use the returned content as the new body and address any sidecar comments before re-presenting. On exit 2, tell the user the edit was cancelled and re-present this prompt with the original body.
        - **Describe changes** — user describes what to change; revise and re-present.

   Do not create the issue until the user picks "Confirm and create issue".
6. **Create issue** - Use approved body with `gh issue create --body`
7. **Set issue type** - If the template frontmatter from step 2 has a `type:` field, run `gh-set-issue-type <issue-ref> <type>` with that value. If there's no `type:` field in the frontmatter, skip this step — do NOT read the template file directly to find one, and do NOT guess.
8. **Use scripts for relationships** - Parent/child and blocking via `gh-add-sub-issue` and `gh-add-blocked-by`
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

**Don't use `--template` flag** - it conflicts with `--body`. Fetch template to guide writing, then create with composed body.

## Interrogative Section Building

**ASK FIRST, DRAFT SECOND. NO EXCEPTIONS.**

For each section, **do not invent content**. Instead:
1. **Ask clarifying questions** before drafting
2. **Use context** from earlier in the session (previous issues discussed, materials provided)
3. **Draft using their words**, not your assumptions
4. **Cut pass with visible tag.** Before presenting, do a deletion pass: identify sentences that hedge, pad to look thorough, restate context the user already provided, or describe your reasoning rather than the user's intent. Cut them.
5. **Present the section**, then append a one-line cut tag on the next line:

   > Cut: [brief description of what was removed]

   If the first draft was already minimal, name the categories you scanned: `> Cut: nothing — scanned for hedging, padding, restated context, methodology talk; none applied.` Don't fabricate cuts to fill the tag, but don't claim "nothing" without naming what you checked — that's the same silent skip in disguise. **If you can't write the tag, you didn't do the cut pass — go back and do it.** The tag is for the user during composition only; do NOT include it in the final issue body.
6. **Confirm**, then move to next section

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
- "I did the cut pass mentally — I'll skip the tag" → If you can't write the tag, you didn't do the pass. The tag is the proof. Write it.
- "The cut tag is clutter" → One line per section. Past sessions slid from draft to present and skipped the deletion pass entirely; the tag is the forcing function.

## Section-by-Section Building

**REQUIRED:** Apply le-skills:terse-writing to every section — terse bullets, no restated context, cut hard before presenting.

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
- Acceptance criteria (still mandatory and must be specific)
- Labels from repo only (still required)
- Relationships via scripts (still required)
- No prescriptive implementation steps (still forbidden)

For a complete dialogue example showing this workflow end-to-end, see `examples/iterative-building-example.md`.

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
- **Writing prose paragraphs instead of terse bullets** in feature issues
- **Using hedging language** ("might", "could", "potentially") in feature issues
- **Presenting a section without the cut tag** (silent skipping of the deletion pass)
- **Presenting the composed body without the cross-section cut tag** (silent skipping of the dedup pass)
- **Drafting content before asking clarifying questions**
- **Inventing section content without user input**
- **Ignoring context from earlier in the session**
- Writing full issue with all sections at once
- Missing Acceptance Criteria section (ALWAYS required)
- **Running commands to discover/list templates** (`ls .github/ISSUE_TEMPLATE/`, `gh api`, filesystem checks) — the template list is already injected into this skill; treat it as the definitive result, not a fallback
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
- `gh-add-sub-issue <parent-issue> <child-issue>` - Add parent/child relationship
- `gh-add-blocked-by <blocked-issue> <blocker-issue>` - Add blocking relationship
- `le-skills:extracting-design-checklists` - Convert design spec images into verifiable visual checklists
