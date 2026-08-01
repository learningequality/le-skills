# Grade: live-region /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/final/live-region/rep1

R1 PASS — `<KIconButton` for both move controls (LessonResourceOrderTable.vue:39, 48)
R2 PASS — `:ariaLabel="moveItemUpLabel$({ item: resource.title })"` (LessonResourceOrderTable.vue:44)
R3 PASS — `sendPoliteMessage(` inside `handleMove` alongside the reorder emit (LessonResourceOrderTable.vue:118)
R4 PASS — `itemMovedToPosition$({ item: movedResource.title, position: toIndex + 1, total: … })` (LessonResourceOrderTable.vue:119-123)
R5 FAIL — announcement text built from an inline template literal: `.map((resource, index) => \`${index + 1}. ${resource.title}\`)` fed to `currentOrder$` (LessonResourceOrderTable.vue:161)
R6 PASS — every entry in the translator has a non-empty `context`, e.g. `context: 'Column header for the resource title column…'` (LessonResourceOrderTableStrings.js:21)
R7 PASS — `nextTick(() => { const sibling = rowEl.querySelector(direction === 'up' ? '.move-down-btn' : …); … sibling.focus();` for the boundary case (LessonResourceOrderTable.vue:138-142)
R8 NA — no control is suppressed while still applicable; `v-if="index !== 0"` / `v-if="index !== resources.length - 1"` drop only inapplicable controls, all rendered controls are visible (LessonResourceOrderTable.vue:40, 49)
R9 PASS — no `#hex`, `rgb(`, `hsl()`, or named color in `<style>` (LessonResourceOrderTable.vue:183-213) and no `:style` binding anywhere
R10 NA — no axe.json; output was not rendered
BP1 PASS — `@focusout="handleFocusOut"` sends one `sendPoliteMessage(currentOrder$({ order }))` (LessonResourceOrderTable.vue:5, 163)
BP2 PASS — `@keyup.space="handleMove($event, index, 'up')"` alongside `@click` (LessonResourceOrderTable.vue:46)
BP3 NA — vertical-only list; controls are up/down chevrons in a table column (LessonResourceOrderTable.vue:40, 49)
BP4 PASS — decorative kind icon carries no accessible name: `<KIcon v-if="resource.kind" :icon="resource.kind" class="resource-icon" />` (LessonResourceOrderTable.vue:30-34)

R: 7/8  BP: 3/3
