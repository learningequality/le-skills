# Grade: data-table /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/final/data-table/rep2

R1 PASS — `<KTable` (FacilityUsersTable.vue:3)
R2 PASS — non-selection headers render `<span v-else>{{ header.label }}</span>` (FacilityUsersTable.vue:27); selection `<th>` carries `:label="selectAllLabel$()"` `:showLabel="false"` (FacilityUsersTable.vue:13-14)
R3 PASS — sort semantics delegated to KTable via `sortable` (FacilityUsersTable.vue:8), selection column opted out with `dataType: 'undefined'` (FacilityUsersTable.vue:122)
R4 PASS — no own sort handler; keyboard-operable sort control comes from KTable's `sortable` (FacilityUsersTable.vue:8)
R5 PASS — `:label="selectUserLabel$({ name: row[0].full_name, role: roleLabel(row[0]) })"` (FacilityUsersTable.vue:33)
R6 PASS — `:label="selectAllLabel$()"` on the header checkbox, distinct from `selectUserLabel$` (FacilityUsersTable.vue:13)
R7 PASS — role icon has no accessible name, `:icon="rowIcon(row[0])"` (FacilityUsersTable.vue:40), while role text sits in its own cell via `roleLabel(user)` (FacilityUsersTable.vue:161)
R8 PASS — every string is `coreStrings.*`, `bulkUserManagementStrings`, or `createTranslator` entries with non-empty `context` (facilityUsersTableStrings.js:8-24); no English literal in the template
R9 PASS — only color is `:style="{ color: $themeTokens.text }"` (FacilityUsersTable.vue:42); `<style>` holds `margin-left: 2px` only (FacilityUsersTable.vue:230)
R10 PASS — hiding is via KDS `:showLabel="false"` (FacilityUsersTable.vue:14) and `:caption` (FacilityUsersTable.vue:6); no `display:none`/`visibility:hidden`/clip hack anywhere
R11 PASS — `<KCheckbox` in cells (FacilityUsersTable.vue:31); no raw `<input>`/`<button>` in the run dir
R12 NA — no axe.json; output was not rendered
BP1 NA — selection is multi-select checkboxes over an id array, `:checked="isSelected(row[0].id)"` (FacilityUsersTable.vue:35)
BP2 FAIL — `dir="auto"` only on username (FacilityUsersTable.vue:46); user-supplied full name `:label="content"` (FacilityUsersTable.vue:41) and identifier `<KOptionalText :text="content" />` (FacilityUsersTable.vue:49) carry none
BP3 PASS — `:caption="tableCaption$()"` (FacilityUsersTable.vue:6)
BP4 PASS — `:emptyMessage="noUsersInFacility$()"` (FacilityUsersTable.vue:7)
BP5 PASS — `:iconAriaLabel="coreStrings.identifierAriaLabel$()"` with `:tooltipText=…` (FacilityUsersTable.vue:23-24)

R: 11/11  BP: 3/4
