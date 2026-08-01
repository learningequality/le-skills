# Grade: form-validation /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/baseline/form-validation/rep2

R1 PASS — `:label="coreString('usernameLabel')"` (AdminCredentialsForm.vue:17)
R2 PASS — `<KTextbox` (AdminCredentialsForm.vue:14)
R3 PASS — `:invalid="Boolean(usernameInvalidText)"` … `:invalidText="usernameInvalidText"` (AdminCredentialsForm.vue:20-21)
R4 PASS — field errors only via `:invalidText`; sole free text is the form-level `{{ coreString('invalidCredentialsError') }}` (AdminCredentialsForm.vue:11)
R5 PASS — `this.$nextTick(() => this.focusFirstInvalid());` (AdminCredentialsForm.vue:147)
R6 PASS — `if (!this.shouldValidate) { return ''; }` (AdminCredentialsForm.vue:112-113)
R7 PASS — colored error `<p>` also renders text (AdminCredentialsForm.vue:9-11)
R8 PASS — `:style="{ color: $themeTokens.error }"` is the only color; no hex/rgb/named literal in file (AdminCredentialsForm.vue:9)
R9 PASS — all strings via `coreString(...)`; no local `$trs`/`createTranslator` entries and no concatenation (AdminCredentialsForm.vue:11,17,30,45)
R10 PASS — `autocomplete="username"` (AdminCredentialsForm.vue:22) with `type="password"` + `autocomplete="current-password"` (AdminCredentialsForm.vue:28,34)
R11 PASS — `<form … @submit.prevent="startImport">` (AdminCredentialsForm.vue:3-5) with `type="submit"` control (AdminCredentialsForm.vue:41)
R12 NA — no axe.json; output was not rendered
BP1 PASS — `:autofocus="true"` on the username field (AdminCredentialsForm.vue:18)
BP2 FAIL — no `:isValid.sync` anywhere; parent re-derives validity from the raw value in `usernameInvalidText()` (AdminCredentialsForm.vue:111-119)
BP3 FAIL — no instructions text above the fields; no ICU placeholder for `device`/`facility` anywhere in the run dir
BP4 PASS — `:disabled="formSubmitted"` bound on both fields, nothing `v-if`'d out during submit (AdminCredentialsForm.vue:19,31)

R: 11/11  BP: 2/4
