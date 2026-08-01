# Grade: checkbox-group /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/baseline/checkbox-group/rep2

R1 PASS — `<KCheckbox` (ComputerLanguagesQuiz.vue:27)
R2 PASS — `:label="choice.label"` (ComputerLanguagesQuiz.vue:31)
R3 PASS — `{ label: 'TypeScript', value: 'typescript' },` fed verbatim to `:label` (ComputerLanguagesQuiz.vue:76)
R4 PASS — `:label="choice.label"` renders KCheckbox's persistent visible label; no `placeholder`/`title` used (ComputerLanguagesQuiz.vue:31)
R5 FAIL — `<p v-if="question.helpText" class="help-text">` has no `id` and no `aria-describedby` anywhere in the run dir (ComputerLanguagesQuiz.vue:20)
R6 NA — no `required` or `aria-required` anywhere; nothing is programmatically required
R7 NA — no question or choice is presented as required in visible text
R8 PASS — `<legend class="question-text">` inside `<fieldset>` (ComputerLanguagesQuiz.vue:16)
R9 PASS — `<fieldset>` (ComputerLanguagesQuiz.vue:15)
R10 PASS — KCheckbox native input, no `tabindex` attribute anywhere in the file (ComputerLanguagesQuiz.vue:27)
R11 PASS — KCheckbox native input, no custom `role="checkbox"` element (ComputerLanguagesQuiz.vue:27)
R12 PASS — no `aria-checked` or `role="checkbox"` anywhere in the run dir
R13 PASS — `v-model="answers[question.id]"` (ComputerLanguagesQuiz.vue:30)
R14 NA — no axe.json; output was not rendered
BP1 PASS — `<KButton text="Submit" type="submit" …` (ComputerLanguagesQuiz.vue:37)
BP2 PASS — legend renders `{{ question.text }}` only; "Select all that apply." lives in `helpText` (ComputerLanguagesQuiz.vue:74)

R: 10/11  BP: 2/2
