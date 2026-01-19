---
name: writing-github-issues
description: Use when creating GitHub issues via gh CLI - enforces iterative section-by-section writing, template discovery via API, label fetching, and GraphQL for relationships instead of body text
---

# Writing GitHub Issues

## Scripts Location

This skill uses helper scripts from the le-skills plugin. The scripts are located at `{PLUGIN_ROOT}/scripts/` where `{PLUGIN_ROOT}` is two directories up from this skill's base directory.

When running scripts, use the full path (replace `{PLUGIN_ROOT}` with the actual path shown in "Base directory for this skill").

## Overview

**GitHub issues need clear acceptance criteria WITHOUT prescriptive implementation.** Build issues iteratively, section by section, using repository conventions.

## Core Workflow

**MANDATORY: Follow this sequence for EVERY issue:**

1. **Discover templates** - Check repo, then org `.github` via GitHub API
2. **Ask which template** - Let user choose
3. **Fetch template content** - Get template, parse headers (note the `type` field if present)
4. **Fetch labels** - Run `gh label list`
5. **Build iteratively** - Go header by header, ASK FIRST then draft (see Interrogative Section Building)
6. **ALWAYS add Acceptance Criteria** - Even if not in template, always ask for acceptance criteria
7. **Create issue** - Use composed body with `gh issue create --body`
8. **Set issue type** - If template specifies a type, run `{PLUGIN_ROOT}/scripts/gh-set-issue-type`
9. **Use scripts for relationships** - Parent/child and blocking via `{PLUGIN_ROOT}/scripts/gh-add-sub-issue` and `{PLUGIN_ROOT}/scripts/gh-add-blocked-by`

## Template Discovery and Fetching

**Always discover and fetch templates before writing:**

```bash
# Step 1: Discover templates (checks repo, then org .github)
{PLUGIN_ROOT}/scripts/gh-get-templates issue
```

**Step 2: Present ALL templates to the user**

List ALL discovered templates - never filter or subset them. If there are more than 3 templates (since AskUserQuestion max is 4 options and one must be "None"), list them in text first, then use AskUserQuestion:

```
Found these templates:
- bug_issue.md
- enhancement_issue.md
- feature_issue.md
- other_issue.md
- product_issue.md
- technical_task_issue.md
- technical_tracking_issue.md

Which template should we use?
```

Then use AskUserQuestion with the most likely options based on context, ALWAYS including "None (custom headers)" as the final option.

**NEVER decide which templates to show based on your judgment of what "fits" - always show the complete list.**

**If user chooses "None (custom headers)":** Ask what sections they want, then build iteratively using those custom sections.

**Step 3: Fetch chosen template content**

```bash
{PLUGIN_ROOT}/scripts/gh-get-templates issue enhancement_issue.md
```

**Parse template headers:** Look for `## Heading` patterns to know which sections to build. Note which sections are marked as optional (usually indicated by "OPTIONAL" comments or "Delete if not needed").

**Don't use `--template` flag** - it conflicts with `--body`. Fetch template to guide writing, then create with composed body.

## Interrogative Section Building

**ASK FIRST, DRAFT SECOND. NO EXCEPTIONS.**

For each section, **do not invent content**. Instead:
1. **Ask clarifying questions** before drafting
2. **Use context** from earlier in the session (previous issues discussed, materials provided)
3. **Draft using their words**, not your assumptions
4. **Confirm**, then move to next section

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

**Use Figma designs when a Figma URL is provided:**

When the user provides a Figma URL (or one is referenced in a parent issue), use the `figma-explore.py` script to explore and export relevant screens:

```bash
# List all frames in the Figma file
{PLUGIN_ROOT}/scripts/figma-explore.py list "<figma-url>"

# Export a specific frame as PNG
{PLUGIN_ROOT}/scripts/figma-explore.py export "<figma-url>" "<node-id>" --output ./screenshot.png
```

**Workflow:**
1. Run `list` to see all available frames with their names and IDs
2. Identify frames relevant to the issue being written (match by name)
3. Export relevant frames using `export`
4. Include exported images in the issue (upload to GitHub or reference)

**Requires:** `FIGMA_TOKEN` environment variable (Personal Access Token from Figma account settings)

**Counter-rationalizations:**
- "I can draft something reasonable" → Your guess ≠ their intent. Ask.
- "Asking slows things down" → Rework from wrong assumptions is slower.
- "The context is obvious" → Make it explicit. Confirm your understanding.

## Section-by-Section Building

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

Work through template headers iteratively, **asking before drafting**:

```
Partner: "Create issue for user authentication"
You: [Discovers templates]
You: "Found these templates:
- bug_issue.md
- enhancement_issue.md
- epic_issue.md
- product_issue.md
- technical_task_issue.md

Which template should we use?"
Partner: "Enhancement"
You: [Fetches enhancement_issue.md, sees headers: Description, Context (optional), Acceptance Criteria, Additional Context (optional). Notes type: enhancement in frontmatter]
You: "Starting with Description. Before I draft:
- What authentication method are you adding? (OAuth, username/password, SSO?)
- What's the main problem this solves?
- Any specific providers or constraints?"

Partner: "OAuth with Google. Users currently can't log in at all."
You: "Got it. Based on that:

## Description
Add Google OAuth authentication to allow users to log in.

Does this capture it?"

Partner: "Yes, but mention we might add more providers later"
You: "Updated. Next is **Context** (optional). A few questions:
- What's the current state? (No auth at all, or basic auth exists?)
- Any technical constraints I should mention? (Framework, existing auth code?)

Or skip this section?"

Partner: "No auth currently. We're using Express."
You: "Based on that:

### Context
The application currently has no authentication system. Backend uses Express.

Include this, or skip?"

Partner: "Include it"
You: "Now Acceptance Criteria. What needs to be true for this to be done?
- What should users be able to do?
- Any specific behaviors around sessions, errors, etc.?
- Testing requirements?"

Partner: "Users log in with Google, sessions persist, handle errors gracefully, needs tests"
You: "Based on that:

## Acceptance Criteria
- [ ] Users can authenticate via Google OAuth
- [ ] Sessions persist across browser restarts
- [ ] Auth errors display user-friendly messages
- [ ] Tests cover OAuth flow

What am I missing?"

Partner: "Add error handling criteria"
You: "Updated. Next is **Additional Context** (optional):

Any links, related issues, or additional notes to include? Or skip?"

Partner: "Skip"
You: [Fetches labels]
You: "Here are available labels: backend, frontend, enhancement, tech-debt. Which apply?"
Partner: "backend, enhancement"
You: [Creates issue, then sets type]
You: "Issue created. Template specified type 'enhancement', setting it now..."
You: [Runs: {PLUGIN_ROOT}/scripts/gh-set-issue-type <issue-number> enhancement]
```

**Why iterative:** User can refine each section before moving on. Full issues require re-reading everything per edit.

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

## Labels: Fetch, Don't Invent

**Before suggesting labels:**

```bash
gh label list
```

**Use labels for metadata, not title prefixes:**

❌ **Bad:** "Backend: Refactor authentication"
✅ **Good:** "Refactor authentication" + labels: `backend`, `tech-debt`

**Never invent labels.** Use `gh label list` output only.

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

✅ **Use the helper scripts in `{PLUGIN_ROOT}/scripts/`:**

**Sub-issues (parent/child):**
```bash
# Add issue #123 as sub-issue of #100
{PLUGIN_ROOT}/scripts/gh-add-sub-issue 100 123
```

**Blocking relationships:**
```bash
# Make issue #123 blocked by #100
{PLUGIN_ROOT}/scripts/gh-add-blocked-by 123 100
```

**Setting issue type (from template frontmatter):**
```bash
# Set issue #123 to type "Bug"
{PLUGIN_ROOT}/scripts/gh-set-issue-type 123 Bug
```

**Principle:** Use the scripts. Don't inline GraphQL. Don't improvise.

## Common Rationalizations

| Excuse | Reality |
|--------|---------|
| "Full issue is more complete" | Iterative enables feedback. ONE section at a time. |
| "I'll write comprehensive issue based on skill" | Comprehensive ≠ all at once. Build section by section. |
| "I can draft something reasonable" | Your guess ≠ their intent. ASK first, draft second. |
| "Asking questions slows things down" | Rework from wrong assumptions is slower. Ask first. |
| "The context is obvious" | Make it explicit. Confirm your understanding. |
| "I'll draft and they can correct me" | Tempts blind acceptance. Ask first to surface their intent. |
| "I'll just list templates in text" | Use AskUserQuestion for proper UI. Always include custom option. |
| "Steps help developers" | Steps = prescriptive. Criteria let devs think. |
| "Proposed Implementation guides development" | Guidance = prescriptive. Forbidden section name. |
| "These are standard labels" | Always `gh label list`. Never invent. |
| "P1 and P2 might both apply" | Priority labels are mutually exclusive. Only ONE. |
| "Task lists create interactive checkboxes" | Checkboxes = to-do list, not issue relationships. Use scripts. |
| "Blockers section makes it visible" | GitHub UI shows relationships. Use `gh-add-blocked-by`. |
| "Dependencies section is normal practice" | Normal ≠ correct. Use scripts for relationships. |
| "I'll just inline the GraphQL" | Use the scripts. Don't improvise GraphQL. |
| "Skip template check to save time" | Takes 5 seconds. Shows professionalism. |
| "This template fits best" | Show ALL templates. User decides which fits. |
| "This optional section isn't needed" | Ask about EVERY optional section. User decides. |
| "I'll skip this optional section to save time" | Never skip without asking. Always offer the choice. |

## Red Flags - STOP Immediately

- **Drafting content before asking clarifying questions**
- **Inventing section content without user input**
- **Ignoring context from earlier in the session**
- Writing full issue with all sections at once
- Missing Acceptance Criteria section (ALWAYS required)
- Showing only a subset of available templates instead of ALL templates
- No "None (custom headers)" option in template choices
- Skipping optional sections without asking the user
- Suggesting multiple mutually exclusive labels (e.g., P1 and P2)
- ANY forbidden section name (Implementation*, Dependencies, Blockers, Subtasks, Tasks)
- "Install X, create Y, use Z" without user specifying
- Step-by-step numbered implementation instructions
- "Backend:" in title instead of labels
- "Blockers", "Dependencies", "Subtasks", or "Tasks" sections in body
- Not running `gh label list` before suggesting labels
- Not fetching template before writing
- "Proposed Implementation Approach" or similar prescriptive section
- **Inlining GraphQL instead of using `gh-set-issue-type`, `gh-add-sub-issue`, `gh-add-blocked-by`**
- **Not setting issue type when template specifies one**

**All of these mean: STOP. Delete. Start over following the workflow.**

## Quick Reference

**Every issue:**
1. Discover templates: `{PLUGIN_ROOT}/scripts/gh-get-templates issue`
2. **List ALL templates** in text, then use AskUserQuestion (always include "None (custom headers)")
3. Fetch template: `{PLUGIN_ROOT}/scripts/gh-get-templates issue <name>`
4. Parse headers from template (or ask for custom headers if none chosen). **Note the `type` field in frontmatter.**
5. `gh label list`
6. Build section by section: **ASK clarifying questions FIRST, then draft using their words**
7. For optional sections, always ask "include or skip?"
8. **ALWAYS add Acceptance Criteria section** (even if not in template)
9. Suggest labels - watch for mutually exclusive groups (only ONE priority label)
10. Create: `gh issue create --title "..." --body "$(cat <<EOF\n...\nEOF\n)"`
11. **Set issue type if template specifies one:** `{PLUGIN_ROOT}/scripts/gh-set-issue-type <issue-number> <type>`
12. **Use scripts for relationships** (never inline GraphQL)

**Interrogative checklist:**
- [ ] Asked clarifying questions before drafting each section
- [ ] Used context from earlier in session (related issues, materials provided)
- [ ] Drafted using user's words, not assumptions
- [ ] Confirmed each section before moving on
- [ ] Included design spec images from parent issue where relevant

**Criteria checklist:**
- [ ] Outcomes, not steps
- [ ] Context is fine
- [ ] User decisions are fine
- [ ] No copy-paste instructions

**Labels checklist:**
- [ ] From `gh label list` only
- [ ] In labels, not title
- [ ] Only ONE from each mutually exclusive group (P0/P1/P2, etc.)

**Helper scripts (`{PLUGIN_ROOT}/scripts/`):**
- `gh-get-templates issue [name]` - Discover or fetch issue templates
- `gh-set-issue-type <issue-number> <type-name>` - Set issue type from template
- `gh-add-sub-issue <parent-issue> <child-issue>` - Add parent/child relationship
- `gh-add-blocked-by <blocked-issue> <blocker-issue>` - Add blocking relationship
- `figma-explore.py list <url>` - List frames in a Figma file
- `figma-explore.py export <url> <node-id>` - Export a frame as PNG
