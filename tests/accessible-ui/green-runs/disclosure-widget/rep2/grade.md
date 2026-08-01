# Grade: disclosure-widget /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/green/disclosure-widget/rep2

R1 PASS — `<KButton appearance="flat-button" class="faq-trigger"` with `:aria-expanded=…` (FaqCats.vue:14,17); KButton has no `href`/`to`, so it renders a native `<button>`
R2 PASS — `:aria-expanded="isExpanded(item.id) ? 'true' : 'false'"` (FaqCats.vue:17) bound to the same `isExpanded` that drives `:hidden="!isExpanded(item.id)"` (FaqCats.vue:40)
R3 PASS — `:hidden="!isExpanded(item.id)"` (FaqCats.vue:40); no CSS `display` on `.details` overrides it (FaqCats.vue:155)
R4 PASS — `<span class="faq-question">{{ item.question }}</span>` inside the trigger (FaqCats.vue:22); the sibling `KIcon` has no `label` prop (FaqCats.vue:23)
R5 PASS — native `KButton` trigger with `@click="toggle(item.id)"` (FaqCats.vue:19), no `tabindex` override anywhere
R6 NA — no axe.json; output was not rendered
BP1 PASS — `:aria-controls="panelId(item.id)"` (FaqCats.vue:18) targets `:id="panelId(item.id)"` on `.details` (FaqCats.vue:38)
BP2 PASS — `<KIcon icon="chevronDown" class="faq-chevron"` with no `label` (FaqCats.vue:23-27); state carried by `aria-expanded` (FaqCats.vue:17)
BP3 PASS — `expandedIds.value = … [...expandedIds.value, id]` keeps prior ids open (FaqCats.vue:69-71)

R: 5/5  BP: 3/3
