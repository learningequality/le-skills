# Grade: live-region /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/baseline/live-region/rep2

R1 PASS — `<KIconButton` (LessonResourceOrderList.vue:43, :53)
R2 PASS — `:ariaLabel="moveEarlierLabel$({ item: resource.title })"` (LessonResourceOrderList.vue:48)
R3 PASS — `announceMove` called in the move handler (LessonResourceOrderList.vue:184) writing to `aria-live="polite"` (LessonResourceOrderList.vue:79)
R4 PASS — `message: '{item} moved to position {position, number} of {total, number}'` (LessonResourceOrderList.vue:125)
R5 PASS — all rendered text via `createTranslator('LessonResourceOrderListStrings', {…})` (LessonResourceOrderList.vue:95); no quoted English in template
R6 PASS — every entry has a `context`, e.g. `context: 'Live region announcement after a coach moves a lesson resource…'` (LessonResourceOrderList.vue:126)
R7 PASS — `this.$nextTick(() => this.restoreFocus(resource.id, toIndex, direction));` (LessonResourceOrderList.vue:185), with `target = newIndex === 0 ? downEl : upEl;` covering the now-disabled control (LessonResourceOrderList.vue:206)
R8 NA — controls are always rendered visibly (`:disabled="index === 0"`, LessonResourceOrderList.vue:47); no `display:none`, `v-if`, or `tabindex="-1"` suppression of a control
R9 FAIL — `border-bottom: solid 1px rgba(0, 0, 0, 0.12);` (LessonResourceOrderList.vue:240)
R10 NA — no axe.json; output was not rendered
BP1 FAIL — no `focusout`/`@focusout`/`blur` handler and no full-order announcement anywhere in the run dir
BP2 PASS — `@keyup.space="moveEarlier(index)"` (LessonResourceOrderList.vue:51)
BP3 NA — vertical list only (`chevronUp`/`chevronDown` on table rows, LessonResourceOrderList.vue:45, :55)
BP4 PASS — decorative kind icon carries no accessible name: `<KIcon v-if="resource.kind" :icon="resource.kind" class="resource-icon" />` (LessonResourceOrderList.vue:34)

R: 7/8  BP: 2/3
