# Grade: checkbox-group runs/final/checkbox-group/rep1

R1 PASS — `<KCheckbox` (ComputerLanguagesQuiz.vue:28)
R2 PASS — `:label="option.label"` (ComputerLanguagesQuiz.vue:33)
R3 PASS — `{ value: 'typescript', label: 'TypeScript' },` — label prop is the visible text (ComputerLanguagesQuiz.vue:107)
R4 PASS — `:label="option.label"` renders KDS's persistent visible label, no placeholder/title used (ComputerLanguagesQuiz.vue:33)
R5 PASS — `<fieldset :aria-describedby="question1HelpId">` pointing at `:id="question1HelpId"` on the help `<p>` (ComputerLanguagesQuiz.vue:18)
R6 NA — no `required`, `aria-required`, or asterisk anywhere in the run dir
R7 NA — no visible text presents any question or checkbox as required
R8 PASS — `<legend>1. Which of these are statically typed languages?</legend>` inside `<fieldset>` (ComputerLanguagesQuiz.vue:19)
R9 PASS — `<fieldset>` wraps each question's checkbox set (ComputerLanguagesQuiz.vue:39)
R10 PASS — `KCheckbox` renders a native input; no `tabindex` anywhere in the file (ComputerLanguagesQuiz.vue:28)
R11 PASS — native KDS checkbox inputs; no custom `role="checkbox"` element needing a Space handler (ComputerLanguagesQuiz.vue:28)
R12 PASS — no `aria-checked` and no `role="checkbox"` anywhere in the run dir
R13 PASS — `v-model="answers.question1"` (ComputerLanguagesQuiz.vue:31)
R14 NA — no axe.json; output was not rendered
BP1 PASS — `<KButton type="submit" text="Submit quiz"` (ComputerLanguagesQuiz.vue:67-69)
BP2 PASS — legends carry only the question; "select every option that applies" sits in the intro `<p>` (ComputerLanguagesQuiz.vue:8-9)

R: 11/11  BP: 2/2
