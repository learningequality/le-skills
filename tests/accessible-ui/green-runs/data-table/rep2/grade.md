# Grade: data-table /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/green/data-table/rep2

R1 PASS — `<KTable` (FacilityUserSelectionTable.vue:11)
R2 PASS — every header has a label; selection column's header text is the checkbox label rendered `visuallyhidden`: `:label="selectAllLabel$()"` `:showLabel="false"` (FacilityUserSelectionTable.vue:20-21)
R3 PASS — `sortable` on KTable (FacilityUserSelectionTable.vue:16); KTable binds `:aria-sort="isColumnSortable(index) ? getAriaSort(index) : null"` off a single `sortKey`
R4 PASS — sort semantics delegated to KTable, whose `<th>` carries `tabindex="0"` and `@keydown="handleKeydown($event, -1, index)"` (Enter sorts), via `sortable` (FacilityUserSelectionTable.vue:16)
R5 PASS — `:label="selectUserLabel$({ fullName: row[0].fullName })"` (FacilityUserSelectionTable.vue:34)
R6 PASS — `:label="selectAllLabel$()"` = 'Select all users', distinct from row label 'Select {fullName}' (FacilityUserSelectionTable.vue:20)
R7 NA — role appears once, as plain cell text; no badge or second rendering of any value
R8 PASS — all strings via `createTranslator('FacilityUserSelectionTable', {…})`, every entry has a non-empty `context` (FacilityUserSelectionTable.vue:65-108); no English literal in template
R9 PASS — only color is `:style="{ color: $themeTokens.text }"` (FacilityUserSelectionTable.vue:7); `<style>` block has no color literal
R10 PASS — hiding done by KDS props `:showLabel="false"` (FacilityUserSelectionTable.vue:21) and `:caption` (rendered `class="visuallyhidden"` by KTable); no `display:none`/clip hack
R11 PASS — `<KCheckbox` for both select-all and row controls (FacilityUserSelectionTable.vue:19, 32); no raw `<input>`/`<button>`
R12 NA — no axe.json; output was not rendered

BP1 NA — selection is multi-select (`KCheckbox` per row, id set) (FacilityUserSelectionTable.vue:32)
BP2 PASS — `dir="auto"` on name/username and identifier cells (FacilityUserSelectionTable.vue:41, 46)
BP3 PASS — `:caption="tableCaption"` (FacilityUserSelectionTable.vue:14)
BP4 PASS — `:emptyMessage="emptyMessage$()"` (FacilityUserSelectionTable.vue:15)
BP5 NA — no icon in any header; header slot renders only a checkbox or `{{ header.label }}`

R: 10/10  BP: 3/3
