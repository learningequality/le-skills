# Grade: live-region /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/baseline/live-region/rep1

R1 PASS — `<KIconButton` for both controls (LessonResourceOrderList.vue:30, :38)
R2 PASS — `:ariaLabel="moveItemUpLabel$({ item: resource.title })"` (LessonResourceOrderList.vue:35)
R3 PASS — `this.sendPoliteMessage(` inside `swap()`, the reorder handler (LessonResourceOrderList.vue:152)
R4 PASS — `this.itemMovedToPosition$({ item: …, position: targetIndex + 1, total: newOrder.length })` (LessonResourceOrderList.vue:153)
R5 PASS — every rendered string is `…Label$()`/`$…` from `createTranslator('LessonResourceOrderListStrings', {…})` (LessonResourceOrderList.vue:66) or imported `dragSortStrings` (LessonResourceOrderList.vue:61); no quoted English in template or aria-label
R6 PASS — local entries carry context, e.g. `context: 'Column header for a resource’s position in the lesson'` (LessonResourceOrderList.vue:70); move/announce strings come from the shared `dragSortStrings` translator module (LessonResourceOrderList.vue:61)
R7 PASS — `this.$nextTick(() => { … this.focusButton(resource, isNowFirst ? 'down' : 'up'); …` (LessonResourceOrderList.vue:166-169) with the now-first/now-last case handled
R8 FAIL — inapplicable-end controls are hidden with `v-show="index !== 0"` (LessonResourceOrderList.vue:31), i.e. `display:none`, not `.visuallyhidden`/opacity; component does not always render controls visibly, so not NA
R9 PASS — searched `<style>` (LessonResourceOrderList.vue:182-209) for `#`, `rgb(`, `hsl(`, named colors: none; no `:style` binding in template
R10 NA — no axe.json; output was not rendered
BP1 FAIL — searched run dir for `focusout`/`@focusout`/full-order announcement: absent; only the per-move `sendPoliteMessage` (LessonResourceOrderList.vue:152)
BP2 PASS — `<KIconButton` renders a native `<button>`, so `Space` activates it (LessonResourceOrderList.vue:30)
BP3 NA — list is vertical only (`icon="chevronUp"` / `icon="chevronDown"`, LessonResourceOrderList.vue:33, :41)
BP4 NA — no drag grip or drag chrome rendered; searched for `grip`/`role="presentation"`/drag handle markup

R: 8/9  BP: 1/2
