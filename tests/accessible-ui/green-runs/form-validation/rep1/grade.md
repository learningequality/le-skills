# Grade: form-validation /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/green/form-validation/rep1

R1 PASS — `<label :for="usernameId">` … `{{ coreString('usernameLabel') }}` (RemoteAdminCredentialsForm.vue:25-26)
R2 FAIL — no `KTextbox`, `UsernameTextbox`, or `PasswordTextbox` anywhere; fields are raw `<input` with scoped `input { … border: 1px solid currentColor; }` styling (RemoteAdminCredentialsForm.vue:29,349)
R3 PASS — `:aria-invalid="usernameInvalid ? 'true' : null"` with `:aria-describedby="usernameDescribedBy"` → `ids.push(usernameErrorId)` (RemoteAdminCredentialsForm.vue:36-37,224)
R4 PASS — each field's `<p :id="usernameErrorId" class="field-error">` is bound to that input via its own `aria-describedby`; only the credentials error is form-level (RemoteAdminCredentialsForm.vue:41-48,222-227)
R5 PASS — `await nextTick(); if (usernameRequiredError.value && usernameInput.value) { usernameInput.value.focus(); }` called on failed validation (RemoteAdminCredentialsForm.vue:236-238,268)
R6 PASS — `(submitted.value || usernameTouched.value) && Boolean(usernameRequiredError.value)` (RemoteAdminCredentialsForm.vue:195)
R7 PASS — the only colored error element is the message text itself: `<p v-if="usernameError" … :style="{ color: $themeTokens.error }">{{ usernameError }}` (RemoteAdminCredentialsForm.vue:41-47)
R8 PASS — `:style="{ color: $themeTokens.error }"` is the only color binding; the style block contains no hex/rgb/named literal (RemoteAdminCredentialsForm.vue:45,337-370)
R9 FAIL — `strings.errorPrefixed$({ error: usernameRequiredError.value })` fills the ICU slot with another translated string (`coreString('requiredFieldError')`), i.e. a message composed from translated fragments (RemoteAdminCredentialsForm.vue:203,188)
R10 PASS — `autocomplete="username"` on the text field, `type="password"` + `autocomplete="current-password"` on the password field (RemoteAdminCredentialsForm.vue:35,61-62)
R11 PASS — `<form novalidate @submit.prevent="handleSubmit">` containing `<button type="submit" class="visuallyhidden">` (RemoteAdminCredentialsForm.vue:3-5,88-89)
R12 NA — no axe.json; output was not rendered
BP1 FAIL — no `autofocus` / `:autofocus` and no mount-time `.focus()` anywhere in the run dir
BP2 FAIL — no `isValid`/`:isValid.sync`; the parent re-derives validity from the raw value: `username.value === '' ? coreString('requiredFieldError') : ''` (RemoteAdminCredentialsForm.vue:187-189)
BP3 FAIL — instruction text interpolates only the device: `prompt$({ device: deviceName })`, message `"…an admin of '{device}'"`; no facility-name placeholder (RemoteAdminCredentialsForm.vue:7,109)
BP4 FAIL — `submitting` is returned but never bound; no `disabled` / `:disabled` appears in the template (RemoteAdminCredentialsForm.vue:272,305-330)

R: 9/11  BP: 0/4
