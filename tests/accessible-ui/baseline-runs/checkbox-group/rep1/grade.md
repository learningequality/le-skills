# Grade: checkbox-group /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/baseline/checkbox-group/rep1

R1 PASS — `<KCheckbox` (ComputerLanguagesQuiz.vue:32)
R2 PASS — `:label="option.label"` (ComputerLanguagesQuiz.vue:36)
R3 PASS — `:label="option.label"` bound to the same string rendered visibly, e.g. `{ value: 'typescript', label: 'TypeScript' },` (ComputerLanguagesQuiz.vue:36, 90)
R4 PASS — KDS `label` prop renders a persistent visible `<label>`; no `placeholder`/`title` used: `:label="option.label"` (ComputerLanguagesQuiz.vue:36)
R5 PASS — `:aria-describedby="question.help ? \`${question.id}-help\` : null"` on the `role="group"` wrapper pointing at `:id="\`${question.id}-help\`"` (ComputerLanguagesQuiz.vue:30, 22)
R6 NA — no `required` or `aria-required` and no visible required indicator anywhere in the run dir; nothing is marked required
R7 NA — no visible text presents any question or checkbox as required (searched for "required", "\*", "optional")
R8 PASS — `<legend class="question-text">` inside `<fieldset>` (ComputerLanguagesQuiz.vue:16, 15)
R9 PASS — `<fieldset>` (ComputerLanguagesQuiz.vue:15)
R10 PASS — KDS `KCheckbox` renders a native `<input type="checkbox">`; no `tabindex` anywhere: `<KCheckbox` (ComputerLanguagesQuiz.vue:32)
R11 PASS — native input via `KCheckbox`, no custom click-only element: `<KCheckbox` (ComputerLanguagesQuiz.vue:32)
R12 PASS — no `aria-checked` and no `role="checkbox"` anywhere in the run dir
R13 PASS — `v-model="answers[question.id]"` (ComputerLanguagesQuiz.vue:35)
R14 NA — no axe.json; output was not rendered
BP1 PASS — `<KButton type="submit" … text="Submit"` (ComputerLanguagesQuiz.vue:43-46)
BP2 PASS — legend is `{{ index + 1 }}. {{ question.text }}` while the instruction sits in help text `'Select all languages that require variable types to be known at compile time.'` (ComputerLanguagesQuiz.vue:17, 88)

R: 11/11  BP: 2/2
