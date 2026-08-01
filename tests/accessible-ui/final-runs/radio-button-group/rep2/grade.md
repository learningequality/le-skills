# Grade: radio-button-group runs/final/radio-button-group/rep2

R1 PASS — `<KRadioButton` (NotificationPreferencesForm.vue:44)
R2 PASS — `:label="option.label"` (NotificationPreferencesForm.vue:49)
R3 PASS — `pushOption: { message: 'Push Notifications' …}` feeds `label: pushOption$()`, the same string rendered visibly (NotificationPreferencesForm.vue:115,154)
R4 PASS — `:label="option.label"` renders KDS's persistent visible `<label for>`; no placeholder/title used (NotificationPreferencesForm.vue:49)
R5 PASS — `:aria-describedby="describedBy"` on `KRadioButtonGroup`, resolving to `:id="requiredNoteId"` (+ error id) (NotificationPreferencesForm.vue:40,167)
R6 PASS — `<span class="required-marker" … aria-hidden="true">*</span>` plus visible "Required." note (NotificationPreferencesForm.vue:14-18,26)
R7 PASS — `aria-required="true"` on `KRadioButtonGroup` (NotificationPreferencesForm.vue:42)
R8 PASS — `:aria-labelledby="questionId"` on `KRadioButtonGroup` (root is `role="radiogroup"`), naming the `<p>` holding `{{ questionLabel$() }}` (NotificationPreferencesForm.vue:39,10,13)
R9 PASS — all `KRadioButton`s are children of the single `<KRadioButtonGroup>` (NotificationPreferencesForm.vue:38-54)
R10 PASS — `radio.setTabIndex(index === activeIndex ? 0 : -1);` — exactly one native radio is the Tab stop (NotificationPreferencesForm.vue:186)
R11 PASS — `@keydown="handleArrowKey($event, index)"` with `{ ArrowUp: -1, ArrowLeft: -1, ArrowDown: 1, ArrowRight: 1 }` (NotificationPreferencesForm.vue:51,192-197)
R12 PASS — no `aria-checked`, `aria-disabled`, or `aria-required="false"` on any radio; `aria-required="true"` is on the group and nothing contradicts it
R13 PASS — `v-model="selected"` (NotificationPreferencesForm.vue:48)
R14 NA — no axe.json; output was not rendered
BP1 PASS — `const selected = ref(null);` — no option starts checked (NotificationPreferencesForm.vue:157)
BP2 PASS — `<KButton type="submit" :text="submitButton$()"` (NotificationPreferencesForm.vue:65-67)

R: 13/13  BP: 2/2
