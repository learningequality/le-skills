# Grade: live-region /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/green/live-region/rep1

R1 PASS — `<KIconButton` for both controls (LessonResourceOrderList.vue:25, :33)
R2 PASS — `:ariaLabel="moveItemUpLabel$({ item: resourceLabel(resource) })"` (LessonResourceOrderList.vue:30)
R3 PASS — `this.announceMove(resource, toIndex);` inside `reorder` (LessonResourceOrderList.vue:145) → `this.sendPoliteMessage(` (LessonResourceOrderList.vue:149)
R4 PASS — `message: '{item} moved to position {position, number} of {total, number}',` (lessonResourceOrderStrings.js:31)
R5 PASS — all template/announcement text via `…$()` from `createTranslator('LessonResourceOrderStrings', {` (lessonResourceOrderStrings.js:7); the only inline template literal builds data + separators, not copy (LessonResourceOrderList.vue:187)
R6 PASS — every entry has a non-empty `context`, e.g. `context: 'Live region announcement after moving a lesson resource in the order',` (lessonResourceOrderStrings.js:32)
R7 PASS — `this.$nextTick(() => this.refocus(resource.id, toIndex, direction));` (LessonResourceOrderList.vue:146) with boundary hop `const preferUp = direction === 'up' ? !isFirst : isLast;` (LessonResourceOrderList.vue:165)
R8 NA — controls are always rendered visibly (no `v-if`, `display:none`, `tabindex="-1"`, or `.visuallyhidden` on any control; `.visuallyhidden` used only on caption/column text, LessonResourceOrderList.vue:5, :10)
R9 PASS — `borderBottom: \`solid 1px ${this.$themeTokens.fineLine}\`,` (LessonResourceOrderList.vue:104); no color literal in `<style>`
R10 NA — no axe.json; output was not rendered
BP1 PASS — `<tbody @focusout="handleListFocusOut">` (LessonResourceOrderList.vue:14) sending `this.sendPoliteMessage(this.currentOrder$({ order }));` (LessonResourceOrderList.vue:189)
BP2 PASS — `<KIconButton` renders a native `<button>`, which fires click on Space (LessonResourceOrderList.vue:25)
BP3 NA — vertical list only (`icon="chevronUp"` / `icon="chevronDown"`, LessonResourceOrderList.vue:27, :35)
BP4 NA — no drag grip or other decorative chrome rendered; searched for `KIcon`, `role=`, grip/handle markup

R: 8/8  BP: 2/2
