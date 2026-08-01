# Grade: form-validation /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/baseline/form-validation/rep1

R1 PASS — `label="Admin username"` (RemoteAdminCredentialsForm.vue:18); `label="Admin password"` (:31)
R2 PASS — `import KTextbox from 'kolibri-design-system/lib/KTextbox';` (RemoteAdminCredentialsForm.vue:61)
R3 PASS — `:invalid="usernameInvalid"` + `invalidText="Username is required"` (RemoteAdminCredentialsForm.vue:22-23)
R4 PASS — field messages ride `invalidText` (:23, :36); only the credentials-rejected `<p>` is form-level (:7-13)
R5 PASS — `this.$refs.usernameField.focus();` inside `this.$nextTick(...)` (RemoteAdminCredentialsForm.vue:119-121)
R6 PASS — `:showInvalidText="showValidation"` with `showValidation: false` initially (RemoteAdminCredentialsForm.vue:24, :96)
R7 PASS — colored form error also renders text: `Incorrect username or password for this device…` (RemoteAdminCredentialsForm.vue:12)
R8 PASS — `:style="{ color: $themeTokens.error }"` (RemoteAdminCredentialsForm.vue:10); no color literal in `<style>` (:174-192)
R9 FAIL — no `$trs`, `createTranslator`, or `coreString` anywhere; strings hardcoded, e.g. `invalidText="Username is required"` (RemoteAdminCredentialsForm.vue:23)
R10 PASS — `autocomplete="username"` (RemoteAdminCredentialsForm.vue:19); `type="password"` + `autocomplete="current-password"` (:32-33)
R11 PASS — `@submit.prevent="onFormSubmit"` (RemoteAdminCredentialsForm.vue:5) with `type="submit"` button (:48)
R12 NA — no axe.json; output was not rendered
BP1 PASS — `:autofocus="true"` on the first field (RemoteAdminCredentialsForm.vue:20)
BP2 FAIL — no `:isValid.sync`; parent re-derives from raw value: `return this.username.trim() === '';` (RemoteAdminCredentialsForm.vue:103)
BP3 FAIL — no instructional text above the fields; template goes straight from the error `<p>` to `<KTextbox>` (RemoteAdminCredentialsForm.vue:7-15)
BP4 PASS — `:disabled="submitting"` on both fields, nothing `v-if`-removed on submit (RemoteAdminCredentialsForm.vue:21, :34)

R: 10/11  BP: 2/4
