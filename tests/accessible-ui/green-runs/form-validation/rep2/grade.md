# Grade: form-validation /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/green/form-validation/rep2

R1 PASS — `<template #label>` with `{{ coreString('usernameLabel') }}…` (RemoteImportCredentialsForm.vue:30-31); KTextbox's documented label alternative, no placeholder-only field
R2 PASS — `<KTextbox` used directly for both fields (RemoteImportCredentialsForm.vue:19, 38)
R3 PASS — `:invalid="Boolean(shownUsernameInvalidText)"` + `:invalidText="shownUsernameInvalidText"` (RemoteImportCredentialsForm.vue:24-25)
R4 PASS — only the rejected-credentials error is form level (`v-if="credentialsRejected"`, RemoteImportCredentialsForm.vue:12); required errors go through `:invalidText`
R5 PASS — `return this.$nextTick().then(() => { this.focusFirstInvalidField();…` (RemoteImportCredentialsForm.vue:180-181), `this.$refs.username.focus()` (:208)
R6 PASS — `return this.usernameTouched || this.submitAttempted ? this.usernameInvalidText : ''` (RemoteImportCredentialsForm.vue:156)
R7 PASS — colored form error always accompanied by text `{{ coreString('invalidCredentialsError') }}` (RemoteImportCredentialsForm.vue:16); field errors render `invalidText`
R8 PASS — `:style="{ color: $themeTokens.error }"` (RemoteImportCredentialsForm.vue:14, 33, 52); no hex/rgb/named color anywhere, `<style>` sets only `font-weight` (:241)
R9 PASS — `adminCredentialsPrompt$({ device: device.name })` ICU (RemoteImportCredentialsForm.vue:8); every local entry has a non-empty `context` (remoteImportCredentialsFormStrings.js:22, 26, 32, 36, 41); other strings via `coreString`
R10 PASS — `autocomplete="username"` (RemoteImportCredentialsForm.vue:26); `type="password"` + `autocomplete="current-password"` (:40, 44)
R11 PASS — `<form novalidate @submit.prevent="startImport">` (RemoteImportCredentialsForm.vue:3-5) with `<button type="submit"` (:64-65)
R12 NA — no axe.json; output was not rendered
BP1 PASS — `:autofocus="true"` on the username field (RemoteImportCredentialsForm.vue:22)
BP2 FAIL — no `isValid` binding anywhere; parent re-derives validity from the raw value: `return this.username === '' ? this.coreString('requiredFieldError') : ''` (RemoteImportCredentialsForm.vue:150)
BP3 PASS — `<p>{{ adminCredentialsPrompt$({ device: device.name }) }}</p>` above the fields (RemoteImportCredentialsForm.vue:7-9); no facility in this scenario's props
BP4 PASS — `:disabled="submitting"` bound on both fields, nothing `v-if`-removed during submit (RemoteImportCredentialsForm.vue:23, 42)

R: 11/11  BP: 3/4
