# Grade: checkbox-group runs/final/checkbox-group/rep2

R1 PASS — `<KCheckbox` (ComputerLanguagesQuiz.vue:29)
R2 PASS — `:label="option.label"` (ComputerLanguagesQuiz.vue:34)
R3 PASS — `{ value: 'typescript', label: 'TypeScript' },` — label prop is the visible text (ComputerLanguagesQuiz.vue:76)
R4 PASS — `:label="option.label"` renders KDS's persistent visible label; no placeholder/title used (ComputerLanguagesQuiz.vue:34)
R5 PASS — `<fieldset :aria-describedby="question.help ? helpId(question) : null">` pointing at `:id="helpId(question)"` on the help `<p>` (ComputerLanguagesQuiz.vue:18)
R6 NA — no `required`, `aria-required`, or asterisk anywhere in the run dir
R7 NA — no visible text presents any question or checkbox as required
R8 PASS — `<legend>{{ question.text }}</legend>` inside `<fieldset>` (ComputerLanguagesQuiz.vue:19)
R9 PASS — `<fieldset :aria-describedby=…>` wraps each question's checkbox set (ComputerLanguagesQuiz.vue:18)
R10 PASS — `KCheckbox` renders a native input; no `tabindex` anywhere in the file (ComputerLanguagesQuiz.vue:29)
R11 PASS — native KDS checkbox inputs; no custom `role="checkbox"` element needing a Space handler (ComputerLanguagesQuiz.vue:29)
R12 PASS — no `aria-checked` and no `role="checkbox"` anywhere in the run dir
R13 PASS — `v-model="answers[index]"` (ComputerLanguagesQuiz.vue:32)
R14 NA — no axe.json; output was not rendered
BP1 PASS — `<KButton type="submit" … text="Submit quiz"` (ComputerLanguagesQuiz.vue:39-42)
BP2 PASS — legends carry only `{{ question.text }}`; "Select every answer that applies" sits in the intro `<p>` (ComputerLanguagesQuiz.vue:7,19)

R: 11/11  BP: 2/2
