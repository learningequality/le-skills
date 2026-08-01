# Grade: data-table /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/green/data-table/rep1

R1 PASS — `<KTable` (FacilityUsersTable.vue:3)
R2 PASS — every header has a `label` (FacilityUsersTable.vue:97-101); col 0's is kept as text via `:label="selectAllLabel$()"` + `:showLabel="false"`, which KDS renders in a `visuallyhidden` span (FacilityUsersTable.vue:14-15)
R3 PASS — `sortable` (FacilityUsersTable.vue:8); KTable emits `:aria-sort="isColumnSortable(index) ? getAriaSort(index) : null"` per `<th>` (KDS 5.7.0 KTable/index.vue:35)
R4 PASS — `sortable` (FacilityUsersTable.vue:8); KTable's `<th>` has `tabindex="0"` and `@keydown="handleKeydown($event, -1, index)"` (KDS 5.7.0 KTable/index.vue:34,58)
R5 PASS — `:label="selectUserLabel$({ name: row[1] })"` where `row[1]` is `user.full_name` (FacilityUsersTable.vue:30, 105-111)
R6 PASS — `:label="selectAllLabel$()"` = `'Select all users'` vs row `'Select {name}'` (FacilityUsersTable.vue:15; facilityUsersTableStrings.js:13,18)
R7 NA — role renders once as plain text `roleDisplayMap.value[user.kind]` (FacilityUsersTable.vue:109); no badge or duplicated value
R8 PASS — all strings via `coreStrings` / `createTranslator`; each local entry has a `context` (facilityUsersTableStrings.js:9,14,19); no English literal in the template
R9 PASS — `<style>` contains only `margin-top: 0; margin-bottom: 0;` (FacilityUsersTable.vue:179-180); no `:style` binding
R10 PASS — hiding is delegated to KDS (`:showLabel="false"`, FacilityUsersTable.vue:15; `caption` prop → `<caption class="visuallyhidden">`, KDS KTable/index.vue:22); no `display:none`/`visibility:hidden`/clip hack in the run
R11 PASS — `<KCheckbox` in the cell slot (FacilityUsersTable.vue:27); no raw `<input>`/`<button>`
R12 NA — no axe.json; output was not rendered
BP1 NA — multi-select only: `value` is an array of ids and `toggleUser` adds/removes (FacilityUsersTable.vue:126-136)
BP2 PASS — `:dir="colIndex === 3 ? null : 'auto'"` (FacilityUsersTable.vue:38) — name/username/identifier get `dir="auto"`, only the translated role column opts out
BP3 PASS — `:caption="caption || tableCaption$()"` (FacilityUsersTable.vue:6)
BP4 PASS — `:emptyMessage="noUsersExistLabel$()"` (FacilityUsersTable.vue:7)
BP5 NA — no icon in any header; header slot renders only a checkbox or `{{ header.label }}` (FacilityUsersTable.vue:11-24)

R: 10/10  BP: 3/3
