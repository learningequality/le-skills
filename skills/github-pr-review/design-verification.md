# Design Verification

**Verify UI implementations against design specs using structured, multi-pass comparison.** Screenshots catch layout and gestalt; DOM inspection catches precise measurements. Neither alone is sufficient.

## Two Modes

### Checklist mode (preferred)
When the linked issue has a Design Checklist, verify each item. This is mechanical and thorough.

### Comparison mode (fallback)
When no checklist exists, compare spec images to implementation directly using the multi-pass methodology below. This is less thorough but catches obvious issues.

Always prefer checklist mode. If you only have spec images, build a checklist first per [design-checklist.md](../writing-github-issues/references/design-checklist.md), then verify against it.

## Scope: Only Verify What Has a Spec

**Only compare elements that appear in the design spec.** If the spec shows two modals, verify those two modals. Do not assess other parts of the UI as "PASS" just because they look reasonable — that's comparing against your imagination, not a spec.

For unspecified elements, note: `**NO SPEC** — Main page layout not covered by provided design specs.`

## Multi-Pass Methodology

Do NOT try to catch everything in a single comparison. Each pass focuses on one category. This prevents the "it looks roughly right" trap where layout differences mask typography issues, which mask color issues.

```dot
digraph passes {
  rankdir=LR;
  "1. Content" -> "2. Layout" -> "3. Typography" -> "4. Colors" -> "5. Spacing" -> "6. States";
}
```

### Pass 1: Content
Compare text content, labels, and copy between spec and implementation.
- Button labels, headings, body text — exact wording
- Placeholder text, helper text, error messages
- Data format (dates, numbers, units)
- Missing or extra text elements

**This is where Claude is strongest.** Content differences are the easiest to spot visually.

### Pass 2: Layout & Structure
Compare the spatial arrangement and hierarchy of elements.
- Element ordering (what's above/below/left/right of what)
- Grouping and containment (is content inside a card/box/section?)
- Alignment (centered, left-aligned, right-aligned)
- Presence/absence of visual containers (borders, boxes, dividers)

### Pass 3: Typography
Compare text styling. **Use DOM inspection for this pass** — screenshot comparison cannot reliably distinguish 14px from 16px or font-weight 500 from 600.

```bash
# Extract computed font properties via browser
drive-browser.py js --session ID "(() => {
  const el = document.querySelector('SELECTOR');
  const s = getComputedStyle(el);
  return { fontFamily: s.fontFamily, fontSize: s.fontSize, fontWeight: s.fontWeight, lineHeight: s.lineHeight, color: s.color };
})()"
```

- Font family, size, weight, line-height
- Text color
- Text transform (uppercase, capitalize)
- Bold/italic where specified in spec

### Pass 4: Colors & Surfaces
Compare colors, backgrounds, borders, shadows. **Use DOM inspection** — screenshots are unreliable for exact color values due to rendering, compression, and display differences.

```bash
# Extract computed colors
drive-browser.py js --session ID "(() => {
  const el = document.querySelector('SELECTOR');
  const s = getComputedStyle(el);
  return { background: s.backgroundColor, border: s.border, borderRadius: s.borderRadius, boxShadow: s.boxShadow, color: s.color };
})()"
```

- Background colors (elements and page)
- Border colors, widths, styles (solid, dashed)
- Border radius
- Box shadows / elevation
- Overlay opacity

### Pass 5: Spacing & Sizing
Compare dimensions and whitespace. **DOM inspection required** — this is impossible to verify accurately from screenshots.

```bash
# Extract dimensions and spacing
drive-browser.py js --session ID "(() => {
  const el = document.querySelector('SELECTOR');
  const s = getComputedStyle(el);
  const r = el.getBoundingClientRect();
  return { width: r.width, height: r.height, padding: s.padding, margin: s.margin, gap: s.gap };
})()"
```

- Element dimensions (width, height)
- Padding, margins, gaps
- Relative sizing between elements

### Pass 6: Interactive States
For each interactive component, trigger and verify each state.

```bash
# Verify hover state
drive-browser.py hover --session ID "SELECTOR"
drive-browser.py screenshot --session ID --output hover-state.png

# Verify focus state
drive-browser.py press --session ID "Tab"
drive-browser.py screenshot --session ID --output focus-state.png
```

- Hover, focus, active, disabled states
- Compare each against spec (if spec shows these states)
- Flag states not shown in spec

## Verification Without a Running App

When you only have screenshots (no live app to inspect), you are limited to **visual comparison only**. Be explicit about what you can and cannot verify:

- **Can verify:** Content, layout/structure, approximate colors, element presence/absence, relative sizing
- **Cannot verify:** Exact pixel measurements, precise colors (compression artifacts), computed styles, interactive states, responsive behavior

Mark findings accordingly:

```markdown
- [ ] **PASS** Title text matches: "Save changes to [date]?"
- [ ] **FAIL** Summary uses inline text instead of bordered box layout
- [ ] **VISUAL ONLY** Colors appear to match but cannot confirm exact values without DOM inspection
- [ ] **CANNOT VERIFY** Hover state — not shown in implementation screenshots
```

## Reporting Findings

### Severity Classification

| Severity | Meaning | Examples |
|---|---|---|
| **mismatch** | Implementation differs from spec | Wrong label, missing element, different layout |
| **imprecise** | Close but not exact — needs DOM verification | Color looks right but might be off, spacing appears correct |
| **missing** | Cannot verify — not captured in screenshots or not in spec | Interactive states, responsive behavior |

### Checklist Mode Report

When verifying against a design checklist, annotate each item:

```markdown
### Design Checklist Verification

#### Modal Container
**Layout:**
- [x] Centered horizontally and vertically — **PASS**
- [ ] Max-width ~480px — **IMPRECISE** (appears correct, needs DOM verification)

**Typography:**
- [ ] Title font-weight: bold — **PASS** (confirmed via DOM: font-weight: 700)
- [ ] Title includes session date/time — **FAIL** (title shows "Save 2 changes?" without date)
```

Post findings as inline review comments with severity labels. Content and layout mismatches (wrong labels, missing elements, different structure) are typically **blocking**. Imprecise matches that need DOM verification are **suggestion** until confirmed.

## Common Mistakes

| Mistake | Fix |
|---|---|
| "Looks like it matches" | Which pass? What specifically did you compare? |
| Single-pass comparison | Use multi-pass: content → layout → typography → colors → spacing → states |
| Trusting screenshots for exact colors/spacing | Use DOM inspection for anything requiring precision |
| Skipping interactive states | Trigger each state and compare |
| Reporting without confidence level | Mark each finding as PASS/FAIL/IMPRECISE/CANNOT VERIFY |
| Comparing when no spec exists | Note "no design spec provided" — don't compare against your imagination |
