# Grade: live-region /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/green/live-region/rep2

R1 PASS — `<KIconButton` ×2 for up/down (ReorderRowControls.vue:4,12)
R2 PASS — `:ariaLabel="moveUpLabel"` → `moveResourceUpLabel$({ item: this.itemLabel })` = `'Move {item} up'` (ReorderRowControls.vue:8,66; reorderListStrings.js:16)
R3 PASS — `this.sendPoliteMessage(` inside `reorder()`, same path as the splice (LessonResourceOrderList.vue:109)
R4 PASS — `message: '{item} moved to position {position, number} of {total, number}'` (reorderListStrings.js:25)
R5 PASS — all labels/announcements via `reorderListStrings` `…$({ … })`; no quoted English in templates or handlers (LessonResourceOrderList.vue:110, ReorderRowControls.vue:66)
R6 PASS — every one of the five entries has a non-empty `context:` (reorderListStrings.js:12,17,21,26,31)
R7 PASS — `this.$nextTick(() => { if (this.isFirst) { this.$refs.downBtn.$el.focus(); } …` (ReorderRowControls.vue:82-88, mirrored at 95-101)
R8 NA — both controls always render visibly (disabled, never `v-if`/`display:none`) (ReorderRowControls.vue:9,17)
R9 PASS — only color is `$themeTokens.fineLine`; no literal in `<style>` blocks (LessonResourceOrderList.vue:12)
R10 NA — no axe.json; output was not rendered

BP1 PASS — `@focusout="handleFocusOut"` on the `<ol>` sends `currentResourceOrder$({ order })` once on list exit (LessonResourceOrderList.vue:6,129)
BP2 PASS — `KIconButton` renders a native `<button>`, so `Space` activates it (ReorderRowControls.vue:4)
BP3 NA — vertical list only (`icon="chevronUp"` / `chevronDown`, `<ol>` rows) (ReorderRowControls.vue:5,14)
BP4 PASS — decorative kind icon has no label prop and no accessible name: `<KIcon :icon="resource.kind" />` (LessonResourceOrderList.vue:14-17)

R: 8/8  BP: 3/3
