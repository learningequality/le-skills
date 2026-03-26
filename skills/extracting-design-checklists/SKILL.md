---
name: extracting-design-checklists
description: Use when a design spec (image, screenshot, mockup) is provided for a feature and you need to produce verifiable visual acceptance criteria — during issue writing, before implementation, or when reviewing a PR against a design. Covers design token lookup, component decomposition, state coverage, and responsive breakpoints.
---

# Extracting Design Checklists

## Overview

**Convert design specs into structured, mechanically-verifiable visual checklists.** Each item should be specific enough to verify via DOM inspection or screenshot — no hedging, no "consistent with", no "appropriate".

This skill produces checklists. For *verifying* checklists against a running app, see `le-skills:ui-design-verification`.

## When to Use

- Writing a GitHub issue that has a design spec attached
- Breaking a design into sub-issues with visual acceptance criteria
- Preparing to implement a design (checklist = your target)
- Reviewing a PR that should match a design spec

## Core Principle: Visual Properties Only

A design checklist covers what you can **see and measure**:
- Colors, typography, spacing, sizing, borders, shadows, opacity
- Layout, alignment, ordering, responsive behavior
- Component states (hover, focus, active, disabled, error, loading)

It does NOT cover:
- Event handlers, navigation, API calls, data flow
- Keyboard shortcuts, screen reader behavior (separate AC)
- Business logic, validation rules, error messages

**Why:** Mixing visual and behavioral criteria produces checklists that can't be mechanically verified. Keep them separate. Behavioral criteria belong in the issue's main Acceptance Criteria section.

## Token-First Strategy

```dot
digraph token_strategy {
  "Design property identified" -> "Design system in project?";
  "Design system in project?" -> "Find the token" [label="yes"];
  "Design system in project?" -> "Use raw value from spec" [label="no"];
  "Find the token" -> "Token exists?" ;
  "Token exists?" -> "Reference token by name" [label="yes"];
  "Token exists?" -> "Raw value + note: needs token" [label="no"];
  "Reference token by name" -> "Include raw value in parens";
}
```

**When a design system exists:**
1. Check the project for token definitions (search for theme files, token files, design system docs)
2. Reference tokens by name: `$color-brand-primary` not `#0072CE`
3. Include the resolved value in parentheses for verification: `$color-brand-primary (#0072CE)`
4. If no token exists for a value, use the raw value and flag it: `border-radius: 12px (no token — confirm with design)`

**When no design system exists:**
- Use raw values extracted from the spec
- Note assumed values explicitly: `background: #1A73E8 (estimated from spec)`

**When you know the design system but not the exact token names:**
- Do NOT hedge with "use appropriate token" — this is unverifiable
- Do NOT invent plausible token names — `$theme-palette-green` is a guess, not a reference. Guessed names look authoritative but may not exist, leading implementers astray.
- Search the codebase for the actual token. If you can find it, reference it.
- If you cannot search (or the search yields nothing), use the raw value and describe what to look for: `gap: 24px (find the spacing token for 24px)` or `color: green (#4CAF50 estimated — find the success/correct color token)`

## Checklist Structure

Organize by **component**, then by **property category** within each component:

```markdown
### Design Checklist: [Feature Name]

#### [Component Name]
**Layout:**
- [ ] [positioning, dimensions, alignment]

**Typography:**
- [ ] [font family, size, weight, line-height, color]

**Colors & Surfaces:**
- [ ] [backgrounds, borders, shadows, opacity]

**Spacing:**
- [ ] [padding, margins, gaps]

**States:** (if component is interactive)
- [ ] Default: [visual properties]
- [ ] Hover: [what changes]
- [ ] Focus: [what changes]
- [ ] Active/Pressed: [what changes]
- [ ] Disabled: [what changes]
```

**Not every component needs every category.** Skip categories with nothing to specify. A static text element doesn't need a States section.

## State Coverage

For interactive components, build a **state matrix** — don't just describe the default and hope reviewers check the rest.

**Extract every state visible in the spec.** Then ask: are there standard states missing from the spec that should still be covered?

| Common states to check for | Applies to |
|---|---|
| Default, Hover, Focus, Active, Disabled | Buttons, links, inputs |
| Empty, Filled, Error, Success | Form fields |
| Loading, Loaded, Error, Empty | Data containers |
| Collapsed, Expanded | Accordions, dropdowns |
| Selected, Unselected | Tabs, toggles, checkboxes |

If the spec only shows the default state of an interactive component, flag it:
```markdown
- [ ] Hover state: **not specified in design — confirm with designer**
```

## Responsive Breakpoints

If the spec shows multiple viewport sizes:
- Create a separate sub-section per breakpoint
- Specify what **changes** at each breakpoint, not the full description repeated
- Link breakpoint values to design system tokens if they exist

```markdown
#### Card Grid — Responsive
**Desktop (≥1200px):**
- [ ] 4 columns, gap: $spacing-lg (24px)

**Tablet (768–1199px):**
- [ ] 2 columns, gap: $spacing-md (16px)

**Mobile (<768px):**
- [ ] 1 column, gap: $spacing-sm (12px)
- [ ] Card layout changes from vertical to horizontal
```

If the spec shows only one viewport, note it:
```markdown
*Spec shows desktop only — responsive behavior not specified.*
```

## Workflow Integration

### During issue writing (with `writing-github-issues`)
Add the design checklist as a dedicated section **after** the main Acceptance Criteria:

```markdown
## Acceptance Criteria
- [ ] [Behavioral criteria here]

## Design Checklist
[Output of this skill]
```

### During implementation
Use the checklist as your verification target. Check items off as you implement.

### During PR review (with `github-pr-review`)
Compare the running app against each checklist item. This is where `le-skills:ui-design-verification` takes over.

## Extracting from Images

When working from a design spec image (not a live Figma file):

1. **Describe what you see** in each component before writing criteria — this forces you to look carefully
2. **Estimate values you can't measure exactly** and mark them: `font-size: ~16px (estimated)`
3. **Cross-reference with the project's design system** to resolve estimates to tokens
4. **Flag ambiguities** rather than guessing: `shadow: appears to be elevation-2 — confirm`

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| "Uses appropriate spacing" | Name the token or value: `padding: $spacing-md (16px)` |
| "Consistent with design system" | Which token? Look it up. |
| "Button looks correct" | Which properties? Color, size, radius, typography — specify each. |
| Mixing visual + behavioral criteria | Separate into Design Checklist vs Acceptance Criteria |
| Listing only default state | Build state matrix for interactive components |
| Repeating full spec at each breakpoint | Describe only what changes |
| Guessing token names | Search the codebase. If unsure, use raw value + flag. |
| Inventing plausible token names | `$theme-palette-green` looks real but may not exist. Use raw value + "find the [semantic purpose] token" |
