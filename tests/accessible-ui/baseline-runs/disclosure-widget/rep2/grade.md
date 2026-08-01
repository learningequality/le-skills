# Grade: disclosure-widget /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/baseline/disclosure-widget/rep2

R1 PASS — `<button` … `:aria-expanded="item.open ? 'true' : 'false'"` (CatFaq.vue:12,14)
R2 PASS — `:aria-expanded="item.open ? 'true' : 'false'"` bound to same `item.open` as `v-if="item.open"` (CatFaq.vue:14,23)
R3 PASS — `v-if="item.open"` removes the answer from the DOM when collapsed (CatFaq.vue:23)
R4 PASS — `<span class="question-text">{{ item.question }}</span>` inside the button, icon `aria-hidden="true"` (CatFaq.vue:18,19)
R5 PASS — native `<button class="question"` with `@click="toggle(index)"` (CatFaq.vue:12,16)
R6 NA — no axe.json; output was not rendered
BP1 PASS — `:aria-controls="`faq-answer-${index}`"` targets `:id="`faq-answer-${index}`"` on `class="details"` (CatFaq.vue:15,24,25)
BP2 PASS — `<span class="icon" aria-hidden="true">{{ item.open ? '−' : '+' }}</span>` with state on `aria-expanded` (CatFaq.vue:19,14)
BP3 PASS — `this.faqs[index].open = !this.faqs[index].open;` toggles only the clicked item (CatFaq.vue:78)

R: 5/5  BP: 3/3
