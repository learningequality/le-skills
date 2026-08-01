# Grade: disclosure-widget /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/baseline/disclosure-widget/rep1

R1 PASS — `<KButton … :aria-expanded="item.isOpen ? 'true' : 'false'"` (CatFaqPage.vue:13,17); KDS `KButton` renders a native `<button>`
R2 PASS — `:aria-expanded="item.isOpen ? 'true' : 'false'"` (CatFaqPage.vue:17) bound to the same `item.isOpen` as `v-show="item.isOpen"` (CatFaqPage.vue:34)
R3 PASS — `v-show="item.isOpen"` (CatFaqPage.vue:34) applies `display:none`, hiding visually and from the a11y tree
R4 PASS — `<span class="question-text">{{ item.question }}</span>` inside the toggle (CatFaqPage.vue:25); icon is a label-less `KIcon` (CatFaqPage.vue:21)
R5 PASS — native `KButton` toggle with `@click="toggle(index)"` (CatFaqPage.vue:19); no `tabindex="-1"` or non-button role anywhere
R6 NA — no axe.json; output was not rendered
BP1 PASS — `:aria-controls="`faq-answer-${item.id}`"` (CatFaqPage.vue:18) → `:id="`faq-answer-${item.id}`" class="details"` (CatFaqPage.vue:30-31)
BP2 PASS — `<KIcon :icon="item.isOpen ? 'chevronUp' : 'chevronDown'"` with no label prop (CatFaqPage.vue:21-24); state carried by `aria-expanded`
BP3 PASS — `this.faqs[index].isOpen = !this.faqs[index].isOpen;` (CatFaqPage.vue:108) touches only the clicked item

R: 5/5  BP: 3/3
