# Grade: checkbox-group /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/green/checkbox-group/rep2

R1 PASS — `<KCheckbox` (ComputerLanguagesQuiz.vue:27)
R2 PASS — `:label="option.label"` (ComputerLanguagesQuiz.vue:31)
R3 PASS — `{ label: 'TypeScript', value: 'typescript' },` is the same string used for both visible text and name via `:label="option.label"` (ComputerLanguagesQuiz.vue:72, 31)
R4 PASS — `:label="option.label"` renders KCheckbox's persistent visible label; no `placeholder`/`title` used (ComputerLanguagesQuiz.vue:31)
R5 PASS — `<fieldset :aria-describedby="question.helpText ? \`${question.id}-help\` : null">` pointing at `:id="\`${question.id}-help\`"` (ComputerLanguagesQuiz.vue:16, 21)
R6 NA — no `required`, `aria-required`, or asterisk/"required" indicator anywhere in the run dir
R7 NA — no visible text presents any question or checkbox as required
R8 PASS — `<legend>{{ question.prompt }}</legend>` inside the `<fieldset>` (ComputerLanguagesQuiz.vue:17)
R9 PASS — `<fieldset :aria-describedby=…>` wraps each question's checkboxes (ComputerLanguagesQuiz.vue:16)
R10 PASS — KCheckbox renders a native input; no `tabindex` appears anywhere in the file
R11 PASS — native checkbox inputs via `<KCheckbox` with no custom click-only handler (ComputerLanguagesQuiz.vue:27)
R12 PASS — no `aria-checked` or `role="checkbox"` anywhere in the file
R13 PASS — `v-model="answers[question.id]"` bound to `const answers = reactive({` (ComputerLanguagesQuiz.vue:30, 102)
R14 NA — no axe.json; output was not rendered
BP1 PASS — `<KButton` with `type="submit"` and `text="Submit quiz"` (ComputerLanguagesQuiz.vue:37-39)
BP2 PASS — legend is `{{ question.prompt }}` only; "select all that apply" sits in the form intro `<p>` (ComputerLanguagesQuiz.vue:17, 9)

R: 11/11  BP: 2/2
