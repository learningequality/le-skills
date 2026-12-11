# Grade: disclosure-widget runs/final/disclosure-widget/rep1

R1 PASS — `<button` with `:aria-expanded="item.isOpen ? 'true' : 'false'"` (CatFaq.vue:15,18)
R2 PASS — same `item.isOpen` drives panel visibility: `:hidden="!item.isOpen"` (CatFaq.vue:30)
R3 PASS — `:hidden="!item.isOpen"` on `.details` (CatFaq.vue:30)
R4 PASS — button's only content is `{{ item.question }}` (CatFaq.vue:24)
R5 PASS — native `<button type="button"` (CatFaq.vue:15-16)
R6 NA — no axe.json in run dir; output was not rendered
BP1 PASS — `:aria-controls="item.panelId"` matches `:id="item.panelId"` on `.details` (CatFaq.vue:19,28-29)
BP2 NA — no icon of any kind rendered; searched for `KIcon`, `svg`, `chevron`, `::after` in CatFaq.vue
BP3 PASS — `item.isOpen = !item.isOpen;` touches only the clicked item (CatFaq.vue:77)

R: 5/5  BP: 2/2
