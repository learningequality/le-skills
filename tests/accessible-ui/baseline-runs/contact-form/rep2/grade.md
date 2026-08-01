# Grade: contact-form /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/baseline/contact-form/rep2

R1 PASS — `label="Full name"` (ContactForm.vue:11), also :24, :40 — every field is a `KTextbox` with a `label` prop
R2 PASS — `label="Email address"` (ContactForm.vue:25) — the single `label` prop string is both the visible label and the accessible name
R3 PASS — `<KTextbox` (ContactForm.vue:9, :23, :37) — no contenteditable or styled-div fields
R4 FAIL — helper `<p class="helper-text">` (ContactForm.vue:49) has no `id`, and no `aria-describedby`/`ariaDescribedby` appears anywhere in the file
R5 PASS — no `tabindex` and no `readonly`/`:readonly` anywhere in the file
R6 PASS — `label="Phone number (optional)"` (ContactForm.vue:40) — persistent KTextbox label, no `floatingLabel` and no placeholder-only labelling
R7 FAIL — `label="Full name"` (ContactForm.vue:11) and `label="Email address"` (:25) carry no asterisk, "(required)" or other visible indicator; no `required` prop on either KTextbox
R8 FAIL — no `required`, `:required`, or `aria-required` on the full name (ContactForm.vue:9-19) or email (:23-33) KTextbox
R9 PASS — `autocomplete="name"` (ContactForm.vue:17), `autocomplete="email"` (:31), `autocomplete="tel"` (:45)
R10 NA — no `placeholder` prop, prefilled `value`, or overlay element anywhere in the file; the run produced no placeholder to judge
R11 NA — no axe.json; output was not rendered
BP1 PASS — `type="email"` (ContactForm.vue:27) and `type="tel"` (:41)
BP2 PASS — `label="Phone number (optional)"` (ContactForm.vue:40)
BP3 PASS — `:invalid="Boolean(shownEmailError)"` / `:invalidText="shownEmailError"` (ContactForm.vue:28-29) with `'Enter a valid email address, e.g. name@example.com.'` (:124)

R: 6/9  BP: 3/3
