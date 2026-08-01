# Grade: contact-form /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/final/contact-form/rep1

R1 FAIL — name/email supply the label through an undeclared slot, `<template #label>` (ContactForm.vue:24, :47), not the `label` prop, `<label>`, `aria-label`, or `aria-labelledby`
R2 FAIL — only phone sets a real label (`:label="phoneLabelText"`, ContactForm.vue:67); name/email render no accessible name to compare against
R3 PASS — all three fields are `KTextbox` (ContactForm.vue:16, :39, :62); no contenteditable or div-with-keydown anywhere
R4 PASS — `describedBy: ['contact-form-phone-help', …].join(' ')` applied via `input.setAttribute('aria-describedby', …)` (ContactForm.vue:334, :305) targeting `id="contact-form-phone-help"` (ContactForm.vue:72)
R5 PASS — no `tabindex` and no `readonly` occurs anywhere in ContactForm.vue
R6 FAIL — the only label markup for name/email is inside the `#label` slot KTextbox does not declare (ContactForm.vue:24-26, :47-49), so those fields render with no visible label
R7 FAIL — the required marker `<span aria-hidden="true"> *</span>` sits inside that same non-rendering slot (ContactForm.vue:25, :48)
R8 PASS — `input.setAttribute('required', ''); input.setAttribute('aria-required', 'true')` (ContactForm.vue:298-299) called with `required: true` for both fields (ContactForm.vue:321, :328)
R9 PASS — `autocomplete="name"` (ContactForm.vue:20), `autocomplete="email"` (:43), `autocomplete="tel"` (:65)
R10 NA — no `placeholder`, no prefilled `value`, and no overlay element anywhere in ContactForm.vue; the run produced no placeholder to judge
R11 NA — no axe.json; output was not rendered
BP1 PASS — `type="email"` (ContactForm.vue:41) and `type="tel"` (ContactForm.vue:64)
BP2 PASS — `message: 'Phone number (optional)'` (ContactForm.vue:130), bound as the visible label at ContactForm.vue:67
BP3 PASS — `'Error: Enter a valid email address, like name@example.com.'` (ContactForm.vue:148) with `input.setAttribute('aria-invalid', 'true')` plus per-field `describedBy` (ContactForm.vue:310, :329)

R: 5/9  BP: 3/3
