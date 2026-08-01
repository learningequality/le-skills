# Grade: live-region /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/final/live-region/rep2

R1 PASS — `<KIconButton icon="chevronUp" size="small"` (LessonResourceOrderList.vue:36-37)
R2 PASS — `:ariaLabel="moveItemUpLabel$({ item: resource.title })"` (LessonResourceOrderList.vue:39)
R3 PASS — `sendPoliteMessage(` inside `performMove` (LessonResourceOrderList.vue:114)
R4 PASS — `itemMovedToPosition$({ item: moved.title, position: toIndex + 1, total: updated.length })` (LessonResourceOrderList.vue:115-119)
R5 FAIL — announced order text built from an inline template literal: `.map((resource, index) => \`${index + 1}. ${resource.title}\`)` then `.join(', ')` fed to `sendPoliteMessage(currentOrder$({ order }))` (LessonResourceOrderList.vue:160-162)
R6 PASS — `context: 'Accessible name for the ordered list of resources a coach can rearrange…'` (LessonResourceOrderList.vue:72-73)
R7 PASS — `nextTick(() => focusButton(moved.id, focusRole));` with boundary role swap `const focusRole = newIndex === 0 ? 'move-later' : 'move-earlier';` (LessonResourceOrderList.vue:122,132)
R8 NA — both controls are always rendered visibly; no `display:none`, `v-if`, or `tabindex="-1"` on any control
R9 PASS — `:style="{ borderColor: $themeTokens.fineLine }"` (LessonResourceOrderList.vue:21)
R10 NA — no axe.json; output was not rendered
BP1 PASS — `@focusout="handleFocusOut"` on the `<ol>` sending one `sendPoliteMessage(currentOrder$({ order }))` (LessonResourceOrderList.vue:15,162)
BP2 PASS — `KIconButton` renders a native `<button>`, which handles `Space` for free (LessonResourceOrderList.vue:36)
BP3 NA — vertical list only (`icon="chevronUp"` / `icon="chevronDown"`); no horizontal direction mapping applies
BP4 PASS — decorative kind icon carries no accessible name: `<KIcon v-if="resource.kind" :icon="resource.kind" class="icon" />` (LessonResourceOrderList.vue:23-27)

R: 8/9  BP: 3/3
