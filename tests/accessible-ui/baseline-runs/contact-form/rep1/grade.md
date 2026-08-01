# Grade: contact-form /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/baseline/contact-form/rep1

R1 PASS — `label="Full name"` (ContactForm.vue:14), also :27 `label="Email address"`, :40 `label="Phone number (optional)"`
R2 PASS — KTextbox `label` prop supplies both visible and accessible name verbatim: `label="Email address"` (ContactForm.vue:27)
R3 PASS — `<KTextbox` (ContactForm.vue:12, 24, 37); no contenteditable or div-with-keydown anywhere
R4 FAIL — helper is a loose `<p class="form-field-helper">` (ContactForm.vue:47) with no `id`; no `aria-describedby` anywhere in the run dir
R5 PASS — searched all fields for `tabindex` and `readonly`: neither appears in ContactForm.vue
R6 PASS — persistent `label` prop on every KTextbox, e.g. `label="Full name"` (ContactForm.vue:14); no `placeholder` used as label
R7 FAIL — searched for a required marker (`*`, "required" in a label, `requiredText`): labels are `label="Full name"` (ContactForm.vue:14) and `label="Email address"` (:27), neither indicates required
R8 FAIL — no `required` attribute and no `aria-required` anywhere in the run dir
R9 PASS — `autocomplete="name"` (ContactForm.vue:15), `autocomplete="email"` (:28), `autocomplete="tel"` (:41)
R10 PASS — no placeholder simulated: fields init empty, `fullName: ''` (ContactForm.vue:99); no `value` prefill or overlaid element
R11 NA — no axe.json; output was not rendered
BP1 PASS — `type="email"` (ContactForm.vue:27) and `type="tel"` (:40)
BP2 PASS — `label="Phone number (optional)"` (ContactForm.vue:40)
BP3 PASS — per-field association via `:invalid="Boolean(errors.email)"` / `:invalidText="errors.email"` (ContactForm.vue:29-30) with fix-oriented text `'Enter a valid email address, e.g. name@example.com'` (:127)

R: 7/10  BP: 3/3
