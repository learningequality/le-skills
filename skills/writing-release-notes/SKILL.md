---
name: writing-release-notes
description: Use when writing GitHub release notes, drafting a release changelog, preparing a feature or patch release announcement, or filling in the body of an existing draft release. Workflow assumes the release manager has already created a draft in the GitHub UI (via the "Generate release notes" button); the skill reads that draft body and edits it. Covers feature vs patch styles, thematic grouping for feature releases, canonical Added/Changed/Fixed sections, `<details>` collapsing of long PR lists, and applying the edited body back to the draft release.
---

# Writing Release Notes

## Overview

Produce a GitHub release body that matches the Learning Equality canonical style: a brief narrative overview, then categorized PR lists, then contributors, then a compare link.

**The entry point is an existing draft release.** The release manager creates the draft in the GitHub UI (using the "Generate release notes" button) — this confirms the tag, the target commit, and the previous-tag base. The skill reads the draft body and edits it. Do not create the draft yourself; if no draft exists, ask the user to create one in the UI first.

**The PR bullets, the `## New Contributors` section, and the `**Full Changelog**:` line in the draft body are used verbatim** — do not reformat the bullets, rewrite the contributor list, or reconstruct the compare URL. Your job is to:

1. Add a `### High level overview` paragraph at the top.
2. Re-distribute the existing PR bullets across `### Added` / `### Changed` / `### Fixed` / `### Breaking Changes` (the auto-generated categorization is unreliable; the bullet text itself is fine).
3. For feature releases, lift some bullets into thematic `#### New Feature:` subsections with `<details>` blocks.

Do not reconstruct any of this from `git log`, and do not invent PRs.

**The release notes belong to the team, not to you.** Trust the team's existing PR titles, labels, and categorization. Your job is to organize and narrate, not to re-judge what category each PR belongs in or rewrite each PR's title.

## Core Workflow

1. **Find the existing draft release** — `gh release list --repo <owner>/<repo> --limit 10 --json name,tagName,isDraft`. If no draft exists, stop and ask the user to create one via the GitHub UI's "Generate release notes" button.
2. **Read the draft body** — `gh release view <tag-or-name> --repo <owner>/<repo> --json body -q .body > /tmp/draft.md`. This is your source of truth for PR bullets, contributors, and the compare link.
3. **Decide release type** — feature or patch (see "Patch vs Feature" below).
4. **Ask the user for additional context** — design docs, planning notes, marketing copy, screenshots, related issues. PR titles rarely capture the "why".
5. **For feature releases**: propose thematic groupings of PRs by title prefix / label, get user confirmation before drafting narrative.
6. **Draft the High-level overview** paragraph(s) with the user, section-by-section.
7. **Categorize remaining PRs** into `Added` / `Changed` / `Fixed` / `Breaking Changes` / `Dependencies` using PR labels and title heuristics.
8. **Compose the body** using the canonical templates below; collapse long PR lists into `<details>` blocks.
9. **Present the complete body** with three options: Confirm and apply, Edit in browser, Describe changes.
10. **Apply to the draft release** via `gh release edit <tag> --notes-file <file> --repo <owner>/<repo> --draft`.

## Patch vs Feature

Ask the user if it's not stated. If you need to infer:

| Signal | Patch | Feature |
| --- | --- | --- |
| Version bump | Z in X.Y.Z | Y in X.Y.0 (or marketing-style date tag) |
| Commit count vs previous tag | ~10–80 | 150+ |
| New-feature PRs | 0–1 small | 1+ with multiple supporting PRs |
| Breaking changes | Almost never | Possible |

Don't insist on a binary — a "large patch" can borrow feature-release structure (narrative overview, thematic subsections) without re-classifying the version.

## Step 1: Find the Draft Release

```bash
gh release list --repo <owner>/<repo> --limit 10 \
  --json name,tagName,isDraft,createdAt
```

Look for the most recent entry with `"isDraft": true`. Confirm with the user which draft you're targeting before proceeding.

**If no draft exists** — stop and ask the user to create one via the GitHub UI:

> *Go to Releases → "Draft a new release" → choose the target tag → click "Generate release notes" → leave the body as-is and click "Save draft". Then come back and I'll edit it.*

Do not run `gh release create` yourself. The GitHub UI's "Generate release notes" button is the canonical entry point: it confirms the target commit and previous-tag base. Replicating that decision tree from the skill adds complexity with no benefit, and risks creating a duplicate of an existing draft.

## Step 2: Read the Draft Body

```bash
gh release view <draft-tag-or-name> --repo <owner>/<repo> --json body -q .body \
  > /tmp/draft.md
```

The draft body is GitHub's auto-generated content. It contains three things you reuse **verbatim**:

1. **PR bullets** — one per merged PR, already formatted as `* <PR title> by @<author> in <pr-url>`. Move these between sections; don't rewrite them.
2. **`## New Contributors`** — a list of first-time contributors in canonical format. Copy this section unchanged into your final body.
3. **`**Full Changelog**:`** — the compare link at the bottom. Copy this line unchanged.

It also contains category headings (`## What's Changed`, possibly `## Dependencies`) driven by `.github/release.yml`. Those categories are unreliable — **discard the headings** and treat what's underneath as one flat pool of bullets to re-distribute across `Added` / `Changed` / `Fixed` / `Breaking Changes` / `Dependencies`.

**Fallback when you need to reconstruct the body yourself** (rare — the user has lost the draft, or the body was hand-edited away from the auto-generated form):

```bash
gh api -X POST /repos/<owner>/<repo>/releases/generate-notes \
  -f tag_name=<new-tag> -f previous_tag_name=<prev-tag> --jq '.body'
```

This produces the same content the GitHub UI would have generated — use it as a replacement source of bullets.

## Step 3: Ask the User for Additional Context

PR titles tell you *what* changed; they rarely tell you *why* or what readers should care about. Before drafting any narrative, ask the user what other materials exist.

Ask (`AskUserQuestion` / `request_user_input` / `ask_user_question` / `ask_question`, else numbered options), then wait. A direct prose ask is enough if a question already covers it. Offer options like:

- **Design docs / specs / planning docs** — internal docs that name the feature, frame the problem, or list scoped-in/-out workflows. These are the best source for the High-level overview and theme names.
- **Marketing or comms copy** — if a blog post, social post, or newsletter blurb has been drafted, reuse its phrasing for the overview so the messaging stays consistent.
- **Screenshots, GIFs, or short demo videos** — embed where they belong (typically inside the relevant `#### New Feature:` subsection). Ask for URLs of already-uploaded assets; do not generate or screenshot UIs yourself.
- **Tracking / parent issues** — GitHub issue numbers that aggregate the theme's PRs. These can be linked from the narrative paragraph.
- **Known caveats or follow-ups** — features merged but disabled, beta flags, deferred work. The user must explicitly state these — never infer "this is beta" from the code.
- **Breaking changes** — ask explicitly: "Are there any breaking changes in this release I should flag?" The user knows; the PR titles often don't.
- **Audience cues** — anything the user wants emphasized for deployers vs developers vs end users.

Ask in one round, not piecemeal. Accept "nothing else" as a complete answer and proceed — the canonical style works fine on PR titles alone.

**Do not invent context.** If the user doesn't give you a design-doc framing, do not write one based on your reading of the PRs. The PR titles + a thin overview is the floor; user-provided context is the lift.

When the user provides a doc or URL, read it before drafting. If a doc is private/inaccessible, ask the user to paste the relevant excerpt.

## Step 4: Categorize PRs

Map each PR to one of: `Added`, `Changed`, `Fixed`, `Breaking Changes`, `Dependencies`, or **drop**. Use this priority order:

1. **Housekeeping / mechanics — drop from the body entirely:**
   - `Release vX.Y into develop` / `vX.Y.Z into develop` merge PRs
   - `Update from target repository commit` / branch-sync PRs
   - `Bump kolibri to X.Y.Z` / `upgrade version to X.Y.Z` / `update changelog for X.Y.Z` PRs
   - Crowdin bot translation-sync PRs (`Update translations from Crowdin for ...`)
   - These have no value for any audience; the team drops them in published notes.
2. **Explicit "BREAKING CHANGE" in the title** → `Breaking Changes`. Do not crawl every PR body looking for the marker — that's expensive and unreliable. Instead, ask the user in Step 3 ("are there any breaking changes in this release?") and trust their answer.
3. **`dependencies` label or `@dependabot` author** → `Dependencies`.
4. **Title starts with `Fix`, `Fixes`, `Resolve`, `Prevent`, or describes a bug** → `Fixed`.
5. **Title starts with `Add`, `Implement`, `Introduce`, `[Feature]`, or describes a new capability** → `Added`.
6. **Everything else** (refactor, upgrade, cleanup, performance, infra, docs) → `Changed`.

**Title verb beats body content.** When a PR's title is `Remove unnecessary X` but its body describes fixing a bug, treat it as the title says (`Changed`, because the team chose "Remove" not "Fix"). The team's title is the team's classification.

When a PR could fit two categories with similar signal strength (e.g. a security fix that touches platform code; a refactor that closes a bug), **flag it to the user** rather than guessing:

> "PR #13981 (Mask sensitive fields in error reports) — security-flavored but also a platform change. Put it in `Changed` or call out separately?"

When a PR is clearly one category but matches multiple, prefer the one the team has used for similar PRs in **the most recent published release on the same line**. Read that release's body to confirm conventions before classifying.

**Do not move PRs across categories** based on your judgment of user-impact. If the team put a re-architecture PR in `Added`, keep it in `Added`.

## Step 5: Theme Groupings (feature releases only)

For feature releases, the `Added` section is organized by **theme**, not as a flat list. Themes are surfaced from the PR list, not invented.

**Heading prefix discipline:**
- A theme that names a genuinely new user-facing capability → `#### New Feature: <Theme Name>`
- A theme that groups infrastructure / reliability / platform work the user-facing audience won't recognize as "a feature" → `#### <Plain theme name>` (no `New Feature:` prefix)
- A catch-all bucket for PRs that don't cluster → `#### Other additions` or `#### Additional features and improvements`

Mirror the prefix usage of the most-recent feature release on this repo. If the previous feature release used `**New Feature:**` bold instead of `####`, use bold.

Heuristics for finding themes (run all three, then merge):
- **Title prefixes** — `EQM:`, `BUM:`, `[Bulk User]`, `[HTML5 Article Renderer]`, etc. Each consistent prefix is a candidate theme.
- **Labels** — repo-specific feature labels (e.g. `APP: Coach`, `APP: Device`).
- **Reference issues** — PRs that close the same parent issue or milestone.

Present the proposed themes to the user as a list before drafting any narrative:

> Proposed themes for v0.19.0:
> 1. **Bulk User Management** (58 PRs) — from `BUM:` / `[Bulk User]` prefix
> 2. **Sync and database reliability** (3 PRs) — Morango upgrade, BEGIN IMMEDIATE, load testing
> 3. Other Added PRs (5) — no obvious theme; will list flat
>
> Should I proceed with these groupings? Rename / merge / split any?

Wait for confirmation. Then draft one paragraph per theme (see template below).

## Step 6: High-Level Overview

The first thing readers see. Tone is plain and informative, not promotional.

- **Patch**: 1–3 sentences naming the headline fix(es) and any deployer-relevant notes.
- **Feature**: 1–2 paragraphs naming the headline feature(s) and what they enable.

Do not write "drop-in upgrade", "no breaking changes", or other editorial reassurances unless the user explicitly says so — these are claims that need verification.

Draft once, present to the user, accept their edits before moving on.

## Step 7: Compose Body — Canonical Templates

### Patch release template

```markdown
## What's Changed

### High level overview
<one paragraph: headline fix(es), user-visible impact, deployer-relevant notes>

### Added
* <PR bullets — verbatim from draft>

### Changed
* <PR bullets — verbatim>

### Fixed
* <PR bullets — verbatim>

<## New Contributors section — verbatim from draft>

<**Full Changelog**: line — verbatim from draft>
```

Omit any empty section. For tiny patches (<~6 PRs), drop `### High level overview` and go straight from a single intro sentence into `### Added`. Omit `## New Contributors` only if the draft itself had none.

### Feature release template

```markdown
## What's Changed

### High level overview
<1–2 short paragraphs; one feature/area per paragraph>

### Added

#### New Feature: <Theme>
<1 paragraph in user terms + 3–6 bullet workflows>

<details>
  <summary>List of supporting PRs</summary>

  <PR bullets — verbatim>
</details>

#### <Next theme>
...

### Breaking Changes
<paragraph: what breaks, how to adapt — only if the user confirmed there are any>

### Changed

#### <Subsection name>
<paragraph: cluster description>

<details><summary>List of supporting PRs</summary>...</details>

### Fixed
<optional notable-items bullets — only when each has a real "why"; see "Surfacing Notable Items" below>

<details><summary>List of supporting PRs</summary>...</details>

### Dependencies
<optional notable-items bullets — same rule>

<details><summary>List of supporting PRs</summary>...</details>

<## New Contributors and **Full Changelog**: lines — verbatim from draft>
```

## When to use `<details>` blocks

| PR list length | Pattern |
| --- | --- |
| ≤ 8 PRs in section | Flat bullet list, no `<details>` |
| 9–20 PRs | `<details>` with `<summary>List of supporting PRs</summary>` |
| 20+ PRs or `Dependencies` section | Always `<details>` |

The `<summary>` text is canonical: `List of supporting PRs` (or `Supporting PRs for <theme>`). Don't invent variants like "Click to expand".

## Surfacing Notable Items in `Fixed` and `Dependencies`

Default for `### Fixed` and `### Dependencies` is a bare `<details>` block with no narrative — that matches the canonical Kolibri exemplars and is fine when there is nothing audience-relevant to call out.

**Add a narrative bullet list above the `<details>` block only when you can name a real "why" for each item you surface.** "Why" means audience-relevant impact:

- *Fixed* — a real user-visible bug class (admin filters broken, exercise completion miscalculated, sharing dialogs missing), not "fixed a typo".
- *Dependencies* — a major-version bump that affects the production runtime (Redis, Gunicorn, the database driver), a group bump that supports a feature shipped in this release (e.g. `tiptap` group for the new editor), or a security-relevant upgrade.

**Flimsy surfacing is worse than no surfacing.** A summary that says "Major version bumps: A, B, C, D, E" without explaining why each one matters wastes the reader's time and signals the author had nothing to say. If you can't articulate the "why" in one short clause, leave the section bare.

When you do add narrative, keep it to a short paragraph or 3–6 bullets. Each bullet should answer one of: *what broke and is now fixed*, *what changed in the runtime*, *what got upgraded in support of which feature*. Do not include PR numbers in the narrative — readers can find them in the `<details>` block.

## Voice and Brevity

**REQUIRED:** Apply terse-writing — the mechanical floor. The rules below are release-note-specific limits on top of it.

Release notes are read by people without your context. Three rules:

- **Speak in user actions, not implementation.** Drop framework / library names from the narrative (the PR title in `<details>` is where TipTap, Stripe, `all_objects` belong). Describe what the user can now *do*. Read the feature issue / PRD / planning doc — that's where user-facing framing lives.
- **Translate jargon.** "Special-permission checkboxes" is implementation-speak; "admin reviewers verify the license description" is what the user sees. Any reference to a UI affordance, controller, model, or flag the reader has no context for: rewrite.
- **Don't invent.** States, workflows, attestations, gates, integrations not present in the PR titles, QA notes, or user-provided context are inventions. If you wrote it without a citation, delete or verify.

Run the terse-writing cut pass on every drafted section before presenting it. Present the tightened version; don't announce you self-checked.

Target lengths (firm ceilings):

| Section | Length |
| --- | --- |
| `### High level overview` (patch) | 1–3 sentences |
| `### High level overview` (feature) | 1–2 short paragraphs, one feature/area per paragraph |
| `#### New Feature: <Theme>` narrative | 1 short paragraph + 3–6 bullet workflows |
| `#### <Plain theme>` narrative | 1 short paragraph |
| Notable-items surfacing in `Fixed` / `Dependencies` | 3–6 bullets |

A bigger release needs a *clearer* overview, not a longer one. Word count is not respect.

## Section-by-Section Building (User Confirmation Required)

The user must confirm each of these before you move on:

1. Tag range (target tag, previous tag)
2. Release type (patch / feature)
3. Additional context (design docs, marketing copy, screenshots, caveats — or "nothing else")
4. (Feature only) Proposed themes
5. High-level overview paragraph(s)
6. The complete composed body

**Do not compose the entire body in a single pass.** Even when you have full context, the user owns the framing — themes, emphasis, what gets a callout, what stays in the PR list. Composing without confirmation anchors the user to your framing.

If the user explicitly says "just draft the whole thing", they can override — but never assume that for them.

## Final Step: Confirm and Apply

After the user confirms the full body, ask (`AskUserQuestion` / `request_user_input` / `ask_user_question` / `ask_question`, else numbered options) with three options, then wait (same pattern as `github-pull-requests`):

- **Confirm and apply** — write the body to a temp file and run `gh release edit <draft-tag-or-name> --notes-file <file> --repo <owner>/<repo> --draft`. The draft stays a draft; the UI URL hash rotates whenever a draft is edited, so report the new URL from the command output.
- **Edit body in browser** — invoke `local-edit.py` from this repo's `scripts/` directory (see the `requesting-markdown-edit` skill). On exit 0, use returned stdout as the new body and address any sidecar comments before re-presenting. On exit 2, the edit was cancelled — re-present the multiple-choice prompt with the original body.
- **Describe changes** — user describes what to change in prose; revise and re-present.

Do not edit the release until the user picks "Confirm and apply".

## Common Mistakes

Voice / framing issues live in the Voice and Brevity section above. The table below covers structural mistakes.

| Mistake | Fix |
| --- | --- |
| Custom top-level heading (`## Kolibri 0.X.Y`) | Use `## What's Changed`. The tag name is already in the GitHub release header. |
| Invented section names ("Highlights", "Reliability/perf/security", "Internal/infrastructure", "Build & internal") | Use only `### Added` / `### Changed` / `### Fixed` / `### Breaking Changes` / `### Dependencies` at level 3. Subdivide within them with `####` if needed. |
| Re-categorizing PRs across canonical sections based on your judgment | Trust the team's PR titles and labels. If a re-architecture lives in `Added`, keep it in `Added`. |
| `**Full changelog**:` (lowercase c) | Canonical is `**Full Changelog**:` exactly. |
| Rewriting PR bullets, the `## New Contributors` list, or the `**Full Changelog**:` URL | All three are used verbatim from the draft body. Only move PR bullets between sections; don't edit the text. |
| Including release-mechanics PRs (`Release vX.Y into develop`, `Bump kolibri to X.Y.Z`, `update changelog`, Crowdin bot sync) | Drop these from the body entirely. No audience cares. |
| Crawling 200 PR bodies to detect `BREAKING CHANGE` markers | Scan titles only, and ask the user. The user knows. |
| Inventing a `### Breaking Changes` section without user confirmation or a PR-title marker | Only include it when one or the other is true. |
| Editorial reassurances ("drop-in upgrade, no migrations, no breaking changes") | Don't claim properties of the release unless the user explicitly says them. |
| Duplicate "All changes" section after a narrative section | One canonical location per PR — inside its theme's `<details>` block. |
| Skipping `<details>` for theme PR lists in feature releases, or flat-listing 50+ dependabot bumps | Each `#### New Feature:` subsection ends with `<details>`; `### Dependencies` is always wrapped. |
| Flimsy "notable upgrades" surfacing that just lists version numbers without a "why" | Name a real audience-relevant reason per item, or leave the section bare. |
| Creating the draft release yourself with `gh release create` | The skill edits an existing draft. Ask the user to create one via the GitHub UI's "Generate release notes" button. |

## Rationalization Red Flags

If you catch yourself thinking any of these, stop:

| Thought | Reality |
| --- | --- |
| "The team mis-categorized this PR" / "Deployers really need to know X" | Not your call. Keep it where the team filed it; the user owns the framing — ask before editorializing. |
| "I'll add a 'Highlights' section to make it scannable" | The canonical structure is already scannable. Stick to `Added/Changed/Fixed`. |
| "This PR description has rich context I should include" | Only if the user asks. Default is the PR title verbatim. |
| "I'll just draft the whole body — the user can edit" / "I can skip section-by-section for a small patch" | A complete first draft anchors the user. Build section by section regardless of size. |
| "The release.yml says these are 'What's Changed'" | The release.yml is unreliable. Categorize from labels and titles directly. |
| "I'll create the draft release myself, the user shouldn't have to" | The GitHub UI is the canonical entry point. Stop and ask the user to create the draft. |
| "I'll explain in detail how the audit / sync / pipeline works because it's complex" | The reader sees behavior, not pipelines. Describe what they see. |
| "I'll add a notable-upgrades summary so Dependencies isn't bare" | Only if you can name a real audience-relevant impact per item. Empty surfacing is worse than no surfacing. |

## Repo Conventions

Different LE repos use different label vocabularies. Adapt:

- **Kolibri** — Labels like `APP: Coach`, `APP: Device`, `APP: Learn`, `DEV: backend`, `DEV: frontend`, `DEV: dev-ops`, `DEV: renderers`, plus title prefixes like `EQM:`, `BUM:`, `[Bulk User]`. Recent releases use the full feature-release template.
- **Studio** — Less consistent labeling. Lean more heavily on title-prefix clustering and parent-issue grouping. The 2025.9.29 release used `<details>` summaries grouped by theme (e.g. "Supporting PRs for Recommendations and Feedback Mechanism") — follow that pattern.
- **Other LE repos (kolibri-design-system, morango, le-utils, etc.)** — Smaller scope, smaller releases. Patch template is usually sufficient.

Before drafting, **read the most recent published release on the same line** (e.g. for `v0.19.1`, read `v0.19.0`) and match its conventions for section names, intro paragraph length, and `<details>` usage.

**When same-line conventions have drifted** (e.g. `v0.18.1` used `## High level overview` as a top-level heading, but `v0.18.3+` used `## What's Changed` → `### High level overview`), prefer the **most recent** published release's convention. If the user is preparing the first patch on a new minor line, use the canonical templates in this skill.

**Empty sections are omitted entirely** — don't write `### Dependencies` followed by an empty `<details>` block. Generate-notes will tell you when the section is empty (no dependency PRs in the range).

## Worked Example: Picking Up a Draft and Editing It

```bash
# 1. Find the draft (release manager created it via the GitHub UI)
gh release list --repo learningequality/studio --limit 10 \
  --json name,tagName,isDraft,createdAt
# Look for the entry with "isDraft": true

# 2. Read the draft body — auto-generated PR bullets + contributors + compare link
gh release view v2026.05.13 --repo learningequality/studio --json body -q .body \
  > /tmp/draft.md

# 3. Decide patch vs feature
gh api repos/learningequality/studio/compare/v2025.10.06...v2026.05.13 \
  --jq '.commits | length'
# → 250+ → feature release

# 4-8. Confirm tags, ask user for context (design docs, PRDs, caveats), propose themes,
#      draft overview, categorize PRs, compose body — section by section with confirmation.

# 9. Present three options: Confirm and apply / Edit in browser / Describe changes.

# 10. On "Confirm and apply", overwrite the draft body:
gh release edit v2026.05.13 --notes-file /tmp/edited.md \
  --repo learningequality/studio --draft
# Output: new draft URL (the hash rotates on every edit)
```

The draft stays a draft. The release manager publishes it from the GitHub UI after final review.
