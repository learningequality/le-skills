# Grade: radio-button-group runs/final/radio-button-group/rep1

R1 PASS — `<KRadioButton` (NotificationPreferencesForm.vue:65)
R2 PASS — `:label="option.label"` (NotificationPreferencesForm.vue:70)
R3 PASS — `{ value: 'push', label: 'Push Notifications' },` — label prop is the visible text (NotificationPreferencesForm.vue:111)
R4 PASS — `:label="option.label"` renders KDS's persistent visible label; no placeholder/title used (NotificationPreferencesForm.vue:70)
R5 PASS — `:aria-describedby="describedByIds"` on the radiogroup, resolving to `id="notification-method-required-note"` (+ error id) (NotificationPreferencesForm.vue:31,141)
R6 PASS — `<span class="required-marker" aria-hidden="true" …>*</span>` plus visible "Required." text (NotificationPreferencesForm.vue:41-45,53)
R7 PASS — `aria-required="true"` on the radiogroup (NotificationPreferencesForm.vue:32)
R8 PASS — `role="radiogroup" aria-labelledby="notification-method-legend"` naming the `<p>` that holds "How do you prefer to receive notifications?" (NotificationPreferencesForm.vue:29-30,40)
R9 PASS — all radios rendered inside the single `role="radiogroup"` container (NotificationPreferencesForm.vue:29,65-72)
R10 PASS — `btn.setTabIndex(i === idx ? 0 : -1);` — exactly one option is the Tab stop, on native radio inputs (NotificationPreferencesForm.vue:161)
R11 PASS — `const deltas = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 };` in `@keydown="handleGroupKeydown"` (NotificationPreferencesForm.vue:205)
R12 PASS — no `aria-checked`, `aria-disabled`, or `aria-required="false"` on any radio; `aria-required="true"` sits on the group with no `required` attribute contradicting it
R13 PASS — `v-model="notificationMethod"` (NotificationPreferencesForm.vue:69)
R14 NA — no axe.json; output was not rendered
BP1 PASS — `const notificationMethod = ref('');` — no option matches, so none starts checked (NotificationPreferencesForm.vue:132)
BP2 PASS — `<KButton type="submit" text="Save preference"` (NotificationPreferencesForm.vue:85-87)

R: 13/13  BP: 2/2
