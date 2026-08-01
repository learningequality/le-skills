# Grade: contact-form /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/green/contact-form/rep1

R1 PASS — all three fields are `KTextbox` labelled via its label slot/prop: `<template #label>` (ContactForm.vue:19), `:label="phoneNumberLabel$()"` (ContactForm.vue:60); KTextbox renders the slot as its label (`<slot name="label">`, KDS lib/KTextbox/index.vue:37)
R2 PASS — name comes from the same visible node, the only extra glyph being hidden: `{{ fullNameLabel$() }} <span aria-hidden="true">*</span>` (ContactForm.vue:20)
R3 PASS — `<KTextbox` used for every field (ContactForm.vue:11, 33, 55); no contenteditable or div-with-keydown anywhere
R4 PASS — `phoneInput.setAttribute('aria-describedby', `${phoneHelpId} ${phoneErrorId}`)` (ContactForm.vue:216) targeting `<p :id="phoneHelpId"` (ContactForm.vue:65)
R5 PASS — no `tabindex` and no `readonly` prop on any KTextbox; searched the whole run dir for both
R6 PASS — labels are persistent KTextbox labels, not placeholders; no `placeholder` in the run dir, and KDS's floating label moves rather than disappears (`is-inline` vs `is-floating`, KDS lib/keen/UiTextbox.vue:301-305)
R7 PASS — `{{ emailAddressLabel$() }} <span aria-hidden="true">*</span>` (ContactForm.vue:42), same on full name (ContactForm.vue:20)
R8 PASS — `nameInput.required = true;` (ContactForm.vue:206) and `emailInput.required = true;` (ContactForm.vue:211)
R9 PASS — `autocomplete="name"` (ContactForm.vue:15), `autocomplete="email"` (ContactForm.vue:38), `autocomplete="tel"` (ContactForm.vue:59); KTextbox declares `autocomplete` as a prop and forwards it to the native input
R10 NA — no placeholder of any kind in the run dir, and no prefilled `value`; the item has no instance to judge
R11 NA — no axe.json; output was not rendered
BP1 PASS — `type="email"` (ContactForm.vue:36) and `type="tel"` (ContactForm.vue:58)
BP2 PASS — `message: 'Phone number (optional)'` (contactFormStrings.js:23)
BP3 PASS — per-field messages state fix (`'Enter a valid email address, like name@example.com.'`, contactFormStrings.js:32) wired with `input.setAttribute('aria-invalid', 'true')` (ContactForm.vue:197) plus per-field `aria-describedby` (ContactForm.vue:207, 212, 216)

R: 9/9  BP: 3/3
