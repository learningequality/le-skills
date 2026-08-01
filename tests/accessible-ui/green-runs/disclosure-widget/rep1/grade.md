# Grade: disclosure-widget /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/green/disclosure-widget/rep1

R1 PASS — `<button` … `:aria-expanded="faq.expanded"` (CatsFaqPage.vue:18,27)
R2 PASS — `:aria-expanded="faq.expanded"` (CatsFaqPage.vue:27) and `:hidden="!faq.expanded"` (CatsFaqPage.vue:42) read the same reactive flag, flipped by `faq.expanded = !faq.expanded` (CatsFaqPage.vue:115)
R3 PASS — `:hidden="!faq.expanded"` (CatsFaqPage.vue:42); no `height: 0`/`opacity: 0`/off-screen substitute in the style block
R4 PASS — `<span class="trigger-label">{{ faq.question }}</span>` inside the button (CatsFaqPage.vue:31); sibling `KIcon` has no `ariaLabel` (CatsFaqPage.vue:32-36)
R5 PASS — native `<button` with `type="button"` (CatsFaqPage.vue:18,20), no `tabindex` override anywhere
R6 NA — no axe.json; output was not rendered
BP1 PASS — `:aria-controls="faq.panelId"` (CatsFaqPage.vue:28) targets `:id="faq.panelId"` on `class="details"` (CatsFaqPage.vue:40-41)
BP2 PASS — `KIcon` … `icon="chevronRight"` with no `ariaLabel`/`aria-label` (CatsFaqPage.vue:32-36); state on `:aria-expanded="faq.expanded"` (CatsFaqPage.vue:27)
BP3 PASS — `faq.expanded = !faq.expanded` mutates only the clicked item (CatsFaqPage.vue:115)

R: 5/5  BP: 3/3
